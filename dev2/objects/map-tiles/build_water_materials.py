"""Original analytic wave normals for water only; not photographic terrain."""
import math,json,hashlib
from pathlib import Path
from PIL import Image
ROOT=Path('/tmp/dev2-photo-pbr')
def main():
    entries=[]
    for tile,amplitude in [('river',.22),('shallows',.12),('waterfall',.35)]:
        folder=ROOT/tile;folder.mkdir(parents=True,exist_ok=True)
        n=512; normal=Image.new('RGB',(n,n)); pixels=[]
        for y in range(n):
            for x in range(n):
                u=2*math.pi*x/n;v=2*math.pi*y/n
                dx=amplitude*(math.cos(3*u+5*v)+.5*math.cos(11*u-7*v))
                dy=amplitude*(math.cos(3*u+5*v)-.4*math.cos(11*u-7*v))
                length=math.sqrt(dx*dx+dy*dy+1)
                pixels.append(tuple(round(127.5*(1+k/length)) for k in (-dx,-dy,1)))
        normal.putdata(pixels)
        maps={}
        for kind,im in [('normal',normal),('basecolor',Image.new('RGB',(n,n),(105,155,165))),('roughness',Image.new('L',(n,n),55))]:
            dest=folder/(kind+'.jpg');im.save(dest,quality=95,subsampling=0)
            maps[kind]={'path':str(dest.relative_to(ROOT)),'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'size':[n,n]}
        entries.append({'tileId':tile,'sourceAsset':'original-analytic-water-v1','license':'project-original','maps':maps,'approved':False})
    (ROOT/'manifest.json').write_text(json.dumps({'entries':entries,'failures':[],'status':'unapproved'},indent=2))
if __name__=='__main__':main()
