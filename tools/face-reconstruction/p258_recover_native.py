"""Recover native candidate cells from the user-approved original archive.
Candidate staging only. Does not overwrite formal inputs or certify material quality.
"""
from pathlib import Path
import hashlib, json, io, zipfile
from PIL import Image
from p243_image_intake import SPECS
root=Path(__file__).resolve().parents[2]
bundle=root/"P258-native-source.zip"
out=root/"work/p258-native"
out.mkdir(parents=True,exist_ok=True)
def digest(b): return hashlib.sha256(b).hexdigest()
report={"generation_allowed":False,"releaseApproved":False,"cells":[]}
with zipfile.ZipFile(bundle) as z:
    m=json.loads(z.read("manifest.json"))
    assert m["schema"]=="P258-native-source-v1"
    assert m["classification"]=="CANDIDATES_ONLY"
    assert sum(i.file_size for i in z.infolist())<30_000_000
    for k,v in m["files"].items():
        b=z.read(k)
        assert len(b)==v["bytes"] and digest(b)==v["sha256"],k
    composite=z.read("P254/approved_composite.webp")
    assert digest(composite)=="f7f0a52d2f5ed571668ddab2c3e31cc3915854363d8ab5a7b02fae77b11538f9"
    im=Image.open(io.BytesIO(composite)).convert("RGB")
    a=json.loads(z.read("P254/audit.json"))
    assert a["source_sha256"]==digest(composite)
    assert len(a["cells"])==296
    def store(cid,group,name,image,rect,source_hash):
        assert cid in {"commander-male","iris","lucia","shion","garan"}
        assert group in SPECS
        assert name.isalnum() or (name.replace("_","").isalnum() and "/" not in name)
        dest=out/cid/group/(name+".png")
        assert not dest.exists()
        dest.parent.mkdir(parents=True,exist_ok=True)
        image.save(dest)
        report["cells"].append({"character":cid,"group":group,"candidate":name,
            "source_sha256":source_hash,"rect":rect,"native_size":list(image.size),
            "native_square_512":image.width==image.height and image.width>=512,
            "content_pass":False,"png_sha256":digest(dest.read_bytes())})
    for c in a["cells"]:
        x0,y0,x1,y1=c["source_rect"]
        assert 0<=x0<x1<=im.width and 0<=y0<y1<=im.height
        cell=im.crop((x0,y0,x1,y1))
        assert list(cell.size)==c["native_size"]
        store(c["character"],c["set"],c["candidate_id"],cell,c["source_rect"],digest(composite))
    for group in ("01_bald","02_hair","03_groom"):
        b=z.read("male/"+group+".png")
        src=Image.open(io.BytesIO(b)).convert("RGB")
        cols,rows,names=SPECS[group]
        assert src.width%cols==0 and src.height%rows==0
        w,h=src.width//cols,src.height//rows
        for i,name in enumerate(names):
            x,y=i%cols*w,i//cols*h
            rect=[x,y,x+w,y+h]
            store("commander-male",group,name,src.crop(rect),rect,digest(b))
    assert len(report["cells"])==314
    report["native_square_512_count"]=sum(c["native_square_512"] for c in report["cells"])
    report["content_pass_count"]=0
    report["source_archive_sha256"]=digest(bundle.read_bytes())
(out/"audit.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
print("Recovered 314 native candidate cells; none are content-approved. No 3D generation permitted.")
