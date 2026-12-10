"""P503 exact native input intake. No prior model or prior measurements.
Only registered candidate pixels are used; generated view identity and depth
remain unverified. Native PNG stays immutable, derived alpha is separate.
"""
import argparse,base64,hashlib,json,zipfile,io,re
from pathlib import Path
import numpy as np,cv2
from scipy import ndimage as ndi
from PIL import Image,ImageDraw,ImageOps
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument("--character",required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    assert re.fullmatch(r"[A-Za-z0-9_-]+",a.character)
    asset=Path("assets/face-jobs")/a.character
    parts=sorted((asset/"three-sheet-v1/p503-native").glob("part-*.b64"))
    assert parts,"missing registered candidate package; do not restore previous character"
    raw=base64.b64decode("".join(x.read_text().strip() for x in parts),validate=True)
    root=a.out;native=root/"native";corrected=root/"corrected"
    native.mkdir(parents=True,exist_ok=True);corrected.mkdir(parents=True,exist_ok=True)
    t=json.loads(Path("tools/face-reconstruction/templates/three-sheet-v1/manifest.json").read_text())
    ids={s+"/"+v["id"] for s,q in t["sheets"].items() for v in q["slots"]}
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        m=json.loads(z.read("candidate_manifest.json"))
        assert m["character"]==a.character and m["identity_sha256"]==sha(asset/"source.webp")
        assert set(m["slots"])==ids,"candidate contract incomplete"
        original=json.loads(json.dumps(m));report={}
        for k,r in m["slots"].items():
            rel=Path(r["path"]);assert not rel.is_absolute() and ".." not in rel.parts
            b=z.read(str(rel));assert hashlib.sha256(b).hexdigest()==r["sha256"]
            f=native/rel;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b)
            a0=np.array(Image.open(f).convert("RGBA"));assert list(a0.shape[:2][::-1])==r["native_size"]
            rgb=a0[:,:,:3];old=a0[:,:,3]>=128;mask=old.copy()
            # Recover color evidence that the original gray-screen GrabCut
            # incorrectly erased. Keep original frontal/bottom openings.
            if k.startswith("hair/") and k.split("/")[1] in ("front","right_45","right","right_rear_45","back","left_rear_45","left","left_45","top","bottom"):
                h,w=old.shape;edges=np.concatenate((rgb[:3].reshape(-1,3),rgb[:,:3].reshape(-1,3),rgb[:,-3:].reshape(-1,3),rgb[-3:].reshape(-1,3)))
                bg=np.median(edges,axis=0);delta=np.linalg.norm(rgb.astype(np.float32)-bg,axis=2)
                env=ndi.binary_fill_holes(ndi.binary_closing(old,iterations=2))
                connected=ndi.binary_propagation(old,mask=old|((delta>13)&ndi.binary_dilation(old,iterations=5)))
                extra=(env&~old)&(delta>9)
                if k not in ("hair/front","hair/bottom"):
                    lab,n=ndi.label(env&~old);cnt=np.bincount(lab.ravel())
                    for i in range(1,n+1):
                        region=lab==i
                        if cnt[i]<=max(25,int(old.sum()*.065)) and float((delta[region]>7).mean())>.38:extra|=region
                mask=old|extra|connected
                # Do not trim real fine hairs: remove only tiny disconnected
                # components with no source foreground connection.
                lab,n=ndi.label(mask);cnt=np.bincount(lab.ravel())
                for i in range(1,n+1):
                    if cnt[i]<3 and not (old&(lab==i)).any():mask[lab==i]=False
                a0[:,:,3]=np.where(mask,255,0).astype(np.uint8)
            # All original RGB pixels unchanged; preserve source and mask history.
            q=corrected/rel;q.parent.mkdir(parents=True,exist_ok=True);Image.fromarray(a0).save(q,compress_level=3)
            assert np.array_equal(np.array(Image.open(q))[:,:,:3],rgb)
            report[k]={"original_png_sha256":r["sha256"],"corrected_png_sha256":sha(q),"native_size":r["native_size"],"alpha_added":int((mask&~old).sum()),"alpha_removed":int((old&~mask).sum()),"semantic_approved":False}
            r["original_png_sha256"]=r["sha256"];r["sha256"]=sha(q);r["semantic_approved"]=False
    (native/"candidate_manifest.json").write_text(json.dumps(original,indent=2))
    (corrected/"candidate_manifest.json").write_text(json.dumps(m,indent=2))
    (root/"intake_audit.json").write_text(json.dumps({"character":m["character"],"identity_sha256":m["identity_sha256"],"package_sha256":hashlib.sha256(raw).hexdigest(),"count":len(report),"slots":report,"old_model_used":False,"review_only":True},indent=2))
    print("P503_NATIVE_VERIFIED",len(report),hashlib.sha256(raw).hexdigest(),flush=True)
if __name__=="__main__":main()
