"""Original analytic wave normals for water only; not photographic terrain."""
import math,json,hashlib,os
from pathlib import Path
from PIL import Image
ROOT=Path('/tmp/dev2-photo-pbr')
def main():
    entries=[]
    registry=json.loads((Path(__file__).resolve().parents[1]/'registry.json').read_text())
    for row in registry['items']:
        requirements=row.get('materialCandidateRequirements',{})
        if not(row.get('active') is True and row.get('approved') is True and requirements.get('surfaceType')=='water'):continue
        tile=row['tileId'];amplitude=min(.12,.025+.02*float(requirements.get('flowSpeedMps',0)))
        folder=ROOT/tile;folder.mkdir(parents=True,exist_ok=True)
        n=512; normal=Image.new('RGB',(n,n)); pixels=[]
        for y in range(n):
            for x in range(n):
                u=2*math.pi*x/n;v=2*math.pi*y/n
                dx=amplitude*(math.cos(2*u+3*v)+.35*math.cos(7*u-5*v))
                dy=amplitude*(math.cos(2*u+3*v)-.25*math.cos(7*u-5*v))
                length=math.sqrt(dx*dx+dy*dy+1)
                pixels.append(tuple(round(127.5*(1+k/length)) for k in (-dx,-dy,1)))
        normal.putdata(pixels)
        maps={}
        for kind,im in [('normal',normal),('basecolor',Image.new('RGB',(n,n),(105,155,165))),('roughness',Image.new('L',(n,n),55))]:
            dest=folder/(kind+'.jpg');im.save(dest,quality=95,subsampling=0)
            maps[kind]={'path':str(dest.relative_to(ROOT)),'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'size':[n,n]}
        entries.append({'tileId':tile,'sourceAsset':'original-analytic-water-v1','license':'project-original','maps':maps,'approved':False})
    manifest=ROOT/'manifest.json'
    if os.environ.get('DEV2_APPEND_WATER')=='1' and manifest.exists():
        prior=json.loads(manifest.read_text());entries=prior['entries']+entries;failures=prior.get('failures',[])
    else:failures=[]
    manifest.write_text(json.dumps({'entries':entries,'failures':failures,'status':'unapproved'},indent=2))
if __name__=='__main__':main()
