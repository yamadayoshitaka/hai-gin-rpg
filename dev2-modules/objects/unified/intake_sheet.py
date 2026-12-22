"""Split a supplied generated concept sheet and register verified PNG bytes."""
import argparse, hashlib, json, shutil, tempfile
from pathlib import Path
from PIL import Image
import sys
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/"registration"))
from register_reference import register

ASSETS=[("BUILDING_REF_001","building"),("MAP_TILE_REF_001","map_tile"),("PERSON_REF_001","person")]

def main():
    p=argparse.ArgumentParser()
    p.add_argument("sheet",type=Path)
    p.add_argument("--cuts",nargs=2,type=int,required=True,help="Pixel boundaries between three panels")
    p.add_argument("--root",type=Path,default=ROOT)
    a=p.parse_args()
    root=a.root.resolve()
    source=a.sheet.read_bytes()
    with Image.open(a.sheet) as im:
        im.load()
        w,h=im.size
        x1,x2=a.cuts
        if not (0<x1<x2<w): raise ValueError("invalid panel boundaries")
        if min(x1,x2-x1,w-x2,h)<128: raise ValueError("panel too small")
        with tempfile.TemporaryDirectory() as tmp:
            t=Path(tmp)
            shutil.copyfile(root/"asset-transfer.json",t/"asset-transfer.json")
            entries=[]
            for (oid,domain),left,right in zip(ASSETS,[0,x1,x2],[x1,x2,w]):
                rel=Path("references")/oid/"reference.png"
                dest=root/rel
                if dest.exists(): raise FileExistsError(dest)
                f=t/rel
                f.parent.mkdir(parents=True)
                im.crop((left,0,right,h)).convert("RGB").save(f)
                entry=register(t,oid,"reference.png","Generated concept sheet "+domain)["entry"]
                entries.append(dict(entry,domain=domain,cropPx=[left,0,right,h]))
            original=root/"unified/reference-inputs/three-domain-sheet.png"
            if original.exists(): raise FileExistsError(original)
            original.parent.mkdir(parents=True,exist_ok=True)
            original.write_bytes(source)
            for e in entries:
                f=root/e["path"]
                f.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(t/e["path"],f)
            shutil.copyfile(t/"asset-transfer.json",root/"asset-transfer.json")
            report={"sourceSha256":hashlib.sha256(source).hexdigest(),"sourceSizePx":[w,h],"provenance":"generated_concept_not_measured","references":entries,"reviewRequired":True}
            (root/"unified/reference-inputs/intake-report.json").write_text(json.dumps(report,indent=2)+"\n")
            print(json.dumps(report))
if __name__=="__main__": main()
