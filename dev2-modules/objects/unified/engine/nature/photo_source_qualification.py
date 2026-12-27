"""Read-only photo source research. Never emits GLB or changes registry/revision."""
import argparse,hashlib,json,urllib.request
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
from fetch_sources import fetch
PHOTOS=[
 {"id":"baikal","author":"Ted.ns","license":"CC-BY-4.0","licenseUrl":"https://creativecommons.org/licenses/by/4.0/","sourcePage":"https://commons.wikimedia.org/w/index.php?title=File:Трещина_на_льду_Байкала.jpg&oldid=1312449563","url":"https://upload.wikimedia.org/wikipedia/commons/1/16/%D0%A2%D1%80%D0%B5%D1%89%D0%B8%D0%BD%D0%B0_%D0%BD%D0%B0_%D0%BB%D1%8C%D0%B4%D1%83_%D0%91%D0%B0%D0%B9%D0%BA%D0%B0%D0%BB%D0%B0.jpg","sha1":"5c8558019f63b611c950175c6248d33a16447540","size":5766439,"dimensions":[3200,2132],"role":"top-down solid lake ice photograph; not calibrated PBR"},
 {"id":"ice-cave","author":"Jenn Richardson","license":"CC0-1.0","licenseUrl":"https://creativecommons.org/publicdomain/zero/1.0/","sourcePage":"https://commons.wikimedia.org/w/index.php?title=File:Ice_Texture.jpg&oldid=1291549481","url":"https://upload.wikimedia.org/wikipedia/commons/8/81/Ice_Texture.jpg","sha1":"6403e007ab9b704b38927da4f740a364d31a920e","size":3275694,"dimensions":[5000,3333],"role":"ice thickness and absorption reference only; not a top-down tile"}]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def periodic(a,band):
    a=a.copy()
    assert 1<band<min(a.shape[:2])//2
    for axis in (0,1):
        v=np.swapaxes(a,0,axis)
        for i in range(band):
            t=(1-i/(band-1))**2
            lo=v[i].copy();hi=v[-1-i].copy();avg=(lo+hi)*.5
            v[i]=lo*(1-t)+avg*t;v[-1-i]=hi*(1-t)+avg*t
    return a
def test_periodic():
    a=np.random.default_rng(71).random((64,64,3)); b=periodic(a,8)
    assert np.array_equal(b[0],b[-1]) and np.array_equal(b[:,0],b[:,-1])
    assert np.array_equal(a[8:-8,8:-8],b[8:-8,8:-8])
def src_photo(row,root):
    req=urllib.request.Request(row["url"],headers={"User-Agent":"SilverReign-DEV2-PhotoResearch/1.0 (commercial-game CC source validation)"})
    with urllib.request.urlopen(req,timeout=45) as res: data=res.read(row["size"]+1)
    assert len(data)==row["size"] and hashlib.sha1(data).hexdigest()==row["sha1"],"original photo hash mismatch"
    p=root/(row["id"]+".jpg");p.write_bytes(data)
    with Image.open(p) as im:
        assert list(im.size)==row["dimensions"];im.verify()
    return dict(row,sha256=sha(p),file=p.name)
def save(a,p):
    Image.fromarray(np.rint(np.clip(a,0,1)*255).astype(np.uint8)).save(p)
    return {"file":p.name,"sha256":sha(p)}
def ice(root):
    rows=[src_photo(s,root) for s in PHOTOS];test_periodic()
    with Image.open(root/"baikal.jpg") as im:
        w,h=im.size; n=min(w,h); x=(w-n)//2;y=(h-n)//2
        a=np.asarray(im.convert("RGB").crop((x,y,x+n,y+n)).resize((1024,1024),Image.Resampling.LANCZOS),dtype=np.float32)/255
    c=periodic(a,96)
    # White fracture/frost mask from photo only. Not physical depth/roughness measurement.
    lum=c.mean(axis=2);sat=c.max(axis=2)-c.min(axis=2)
    mask=periodic(np.clip((lum-.32)*1.6-(sat-.10)*.8,0,1),96)
    # Approximate material hypotheses for a source review; no registration or final candidate.
    p=Image.fromarray(np.rint(mask*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2))
    field=periodic(np.asarray(p,dtype=np.float32)/255,96)
    rough=periodic(.13+.56*field,96)
    height=periodic(.018*field,96)
    dy,dx=np.gradient(height,4/1023);normal=np.stack((-dx,-dy,np.ones_like(dx)),axis=2)
    normal/=np.linalg.norm(normal,axis=2,keepdims=True);normal=periodic(normal*.5+.5,96)
    maps={"color":save(c,root/"tile-color.png"),"crackMask":save(mask,root/"crack-mask.png"),"roughnessHypothesis":save(rough,root/"roughness-hypothesis.png"),"normalHypothesis":save(normal,root/"normal-hypothesis.png")}
    assert np.max(np.abs(c[0]-c[-1]))==0 and np.max(np.abs(c[:,0]-c[:,-1]))==0
    return {"photos":rows,"maps":maps,"notes":["Photo crop and edge blending; inferred mask/normal/roughness only; no metric photogrammetry or calibrated PBR","CC BY 4.0 credit: Ted.ns; original link and license in photos; modifications: crop, resize, edge blend, derived maps","Jenn Richardson CC0 cave image is reference only"],"edgeColorDifference":0,"finalAttemptAllowed":False}
def pbr(group,root):
    assets={"vegetation":["Bark005","LeafSet030"],"roadside":["Wood080","Rock051"]}[group]
    rows=[fetch(a,root) for a in assets]
    return {"sources":rows,"limitations": "leaf species and canopy geometry not verified" if group=="vegetation" else "wood/stone verified separately; suitable iron source and curved guardrail review still needed"}
def main():
    p=argparse.ArgumentParser();p.add_argument("group",choices=["ice","vegetation","roadside"]);p.add_argument("output",type=Path);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    result=ice(a.output) if a.group=="ice" else pbr(a.group,a.output)
    result.update({"group":a.group,"visualApproved":False,"registryMutation":False,"placementAllowed":False,"publicationAllowed":False,"revisionConsumed":False})
    (a.output/"qualification.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
if __name__=="__main__":main()
