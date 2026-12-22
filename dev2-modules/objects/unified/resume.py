"""Resume DEV2 from the durable checkpoint without approving candidates."""
import argparse, hashlib, json
from pathlib import Path
from PIL import Image

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--report",type=Path,required=True)
    a=p.parse_args()
    root=Path(__file__).resolve().parent.parent
    state=json.loads((root/"unified/RESUME.json").read_text())
    assert state["policy"]["branch"]=="dev2-objects"
    assert state["pending"] and state["next"]==state["pending"][0]
    if state["next"]!="reference-intake":
        raise SystemExit("Stage handler not implemented: "+state["next"])
    manifest=json.loads((root/"asset-transfer.json").read_text())
    verified=[]
    for x in manifest["files"]:
        if x["role"]!="reference-primary": continue
        f=(root/x["path"]).resolve()
        if not f.is_relative_to(root/"references"): raise ValueError("unsafe path")
        b=f.read_bytes()
        if len(b)!=x["sizeBytes"] or hashlib.sha256(b).hexdigest()!=x["sha256"]:
            raise ValueError("reference digest mismatch: "+str(f))
        with Image.open(f) as im:
            size=list(im.size)
            im.verify()
        verified.append({"assetId":x["assetId"],"path":x["path"],"size":size,"sha256":x["sha256"]})
    report={"stage":state["next"],"status":"review_required","verifiedReferences":verified,
            "missingDomainReferences":["building","map_tile","person"],
            "nextAction":"Generate and register domain reference sheets; validate domain association before advancing.",
            "checkpointAdvanced":False}
    a.report.parent.mkdir(parents=True,exist_ok=True)
    a.report.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(report,ensure_ascii=False))
if __name__=="__main__": main()
