"""Resume DEV2 from the durable checkpoint without approving candidates."""
import argparse, hashlib, json
from pathlib import Path
from PIL import Image

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--report",type=Path,required=True)
    p.add_argument("--advance-intake",action="store_true")
    a=p.parse_args()
    root=Path(__file__).resolve().parent.parent
    state=json.loads((root/"unified/RESUME.json").read_text())
    assert state["policy"]["branch"]=="dev2-objects"
    assert state["pending"] and state["next"]==state["pending"][0]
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
    domains={"BUILDING_REF_001":"building","MAP_TILE_REF_001":"map_tile","PERSON_REF_001":"person"}
    by_id={x["assetId"]:x for x in verified}
    intake_path=root/"unified/reference-inputs/intake-report.json"
    confirmed=[]
    if intake_path.exists():
        intake=json.loads(intake_path.read_text())
        original=root/"unified/reference-inputs/three-domain-sheet.png"
        assert hashlib.sha256(original.read_bytes()).hexdigest()==intake["sourceSha256"]
        with Image.open(original) as im:
            assert list(im.size)==intake["sourceSizePx"]
            for e in intake["references"]:
                assert domains[e["assetId"]]==e["domain"]
                v=by_id[e["assetId"]]
                assert e["sha256"]==v["sha256"] and e["path"]==v["path"]
                l,t,r,b=e["cropPx"]
                assert 0<=l<r<=im.width and 0<=t<b<=im.height
                with Image.open(root/v["path"]) as crop:
                    assert crop.convert("RGB").tobytes()==im.crop((l,t,r,b)).convert("RGB").tobytes()
                confirmed.append(e["domain"])
    missing=sorted(set(domains.values())-set(confirmed))
    advanced=False
    if a.advance_intake and state["next"]=="reference-intake":
        assert not missing and any(x["assetId"]=="CHAIR_001" for x in verified)
        state["stageEvidence"]["reference-intake"]={"status":"verified_bytes_review_required","verifiedReferenceCount":len(verified),"missingDomains":[],"sourceSha256":intake["sourceSha256"],"run":__import__("os").environ.get("GITHUB_RUN_ID")}
        state["stageEvidence"]["missing-reference-image-generation"]={"status":"generated_and_registered","sourceSha256":intake["sourceSha256"]}
        state["generatedReference"]["status"]="registered_review_required"
        state["generatedReference"]["sourceSha256"]=intake["sourceSha256"]
        state["pending"]=[s for s in state["pending"] if s not in ("reference-intake","missing-reference-image-generation")]
        state["next"]=state["pending"][0]
        (root/"unified/RESUME.json").write_text(json.dumps(state,ensure_ascii=False,indent=2)+"\\n")
        doc=root.parents[1]/"docs/design/DETAIL-DESIGN.md"
        with doc.open("a",encoding="utf-8") as f:
            f.write("\\n- DEV2 reference intake verified: "+str(len(verified))+" primary references, source SHA256 "+intake["sourceSha256"]+"; run "+str(__import__("os").environ.get("GITHUB_RUN_ID"))+". Three generated panels registered, byte and crop equality checked. Next recognition-to-domain-template. Dimensions and geometry remain review-required, no automatic approval.\\n")
        advanced=True
    report={"stage":state["next"],"status":"review_required","verifiedReferences":verified,
            "missingDomainReferences":missing,
            "nextAction":state["next"],"checkpointAdvanced":advanced}
    a.report.parent.mkdir(parents=True,exist_ok=True)
    a.report.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(report,ensure_ascii=False))
if __name__=="__main__": main()
