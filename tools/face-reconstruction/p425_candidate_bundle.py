"""Validate user-uploaded Lucia candidate ZIP without promoting unreviewed images."""
import hashlib, io, json, sys, zipfile
from pathlib import Path
from PIL import Image
import numpy as np
P=Path("assets/face-jobs/lucia/chroma36-input.zip")
O=Path("work/p425")
O.mkdir(parents=True,exist_ok=True)
def sha(b): return hashlib.sha256(b).hexdigest()
def run():
    rows=[]
    with zipfile.ZipFile(P) as z:
        names=z.namelist()
        assert len(names)==len(set(names)), "Duplicate ZIP entry"
        a=json.loads(z.read("audit.json"))
        source=z.read("source.png")
        assert sha(source)==a["source_sha256"], "Source hash mismatch"
        with Image.open(io.BytesIO(source)) as im:
            assert list(im.size)==a["source_size"], "Source size mismatch"
        assert sorted(x["number"] for x in a["cells"])==list(range(1,37))
        seen=set()
        for x in sorted(a["cells"],key=lambda x:x["number"]):
            n=x["number"]
            b=z.read(f"cells/cell_{n:02d}.png")
            h=sha(b)
            with Image.open(io.BytesIO(b)) as im:
                im.load()
                size=list(im.size)
                rgb=np.array(im.convert("RGB"),dtype=np.int16)
                r,g,bl=rgb.transpose(2,0,1)
                green=float(((g>100)&(g-np.maximum(r,bl)>60)).mean())
                valid=im.format=="PNG" and size==x["size"] and min(size)>=512 and h==x["sha256"] and h not in seen and green>.025
            seen.add(h)
            rows.append({"number":n,"size":size,"sha256":h,"green_fraction":green,"file_gate":valid,"content_status":x.get("content_status"),"formal_content_pass":False})
    report={"source_sha256":a["source_sha256"],"bundle_sha256":sha(P.read_bytes()),"file_pass_count":sum(r["file_gate"] for r in rows),"formal_pass_count":0,"blender_allowed":False,"status":"REVIEW_REQUIRED","cells":rows,"note":"Candidate package verification only. No independent content acceptance or native parent proof; do not promote to P424 or publish."}
    (O/"audit.json").write_text(json.dumps(report,indent=2))
    print(json.dumps({k:v for k,v in report.items() if k!="cells"},ensure_ascii=False))
    return 2 if report["file_pass_count"]==36 else 1
if __name__=="__main__":
    sys.exit(run())
