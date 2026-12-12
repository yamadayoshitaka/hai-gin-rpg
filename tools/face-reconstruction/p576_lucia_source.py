"""Restore the exact successful Lucia original cells, not a prior mesh."""
import base64,io,zipfile,json,hashlib
from pathlib import Path
from p545_current_reference_quality import DETAIL
def restore_lucia(c,src):
    assert c=="lucia"
    root=Path("assets/face-jobs/lucia/three-sheet-v1/p503-native")
    raw=base64.b64decode("".join(p.read_text().strip() for p in sorted(root.glob("part-*.b64"))),validate=True)
    assert hashlib.sha256(raw).hexdigest()=="d2ee7a6490faf1707ec16db1da5db106a4bb301e8dcc58face60e4ed6e6d1b05"
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        m=json.loads(z.read("candidate_manifest.json"))
        assert m["character"]==c and len(m["slots"])==60
        for k,r in m["slots"].items():
            b=z.read(r["path"]);assert hashlib.sha256(b).hexdigest()==r["sha256"]
            dest=src/(k+".png");dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b)
            r.update(path=k+".png",member_sha256=r["sha256"],kind="detail" if k.split("/")[-1] in DETAIL else "silhouette")
    from PIL import Image
    import numpy as np
    sheet=Path("assets/face-jobs/lucia/triptych_style_product_sheet_on_bright_green_chro.png")
    raw=sheet.read_bytes()
    assert hashlib.sha1(("blob "+str(len(raw))+"\0").encode()+raw).hexdigest()=="df55bd0d29ac0d940c0b5905461c9add49151b50"
    im=Image.open(io.BytesIO(raw)).convert("RGB")
    w,h=im.size
    for i,k in enumerate(("hair/braid","hair/clasp","hair/side_left")):
        crop=im.crop((round(i*w/3),0,round((i+1)*w/3),h))
        a=np.asarray(crop).astype(np.int16)
        fg=(a[:,:,1]-np.maximum(a[:,:,0],a[:,:,2])<45)
        yy,xx=np.where(fg)
        assert len(xx)>100
        box=(max(0,int(xx.min())-8),max(0,int(yy.min())-8),min(crop.width,int(xx.max())+9),min(h,int(yy.max())+9))
        crop=crop.crop(box)
        assert min(crop.size)>=64
        dest=src/(k+".png");crop.save(dest)
        digest=hashlib.sha256(dest.read_bytes()).hexdigest()
        m["slots"][k].update(path=k+".png",sha256=digest,member_sha256=digest,native_size=list(crop.size),kind="silhouette",source_sheet=str(sheet),source_sheet_sha256=hashlib.sha256(raw).hexdigest(),semantic_review_required=True)
    (src/"candidate_manifest.json").write_text(json.dumps(m))
    return m,{}
