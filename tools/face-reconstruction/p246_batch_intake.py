"""P246: per-character fail-closed batch intake. Does not run 3D generation."""
import argparse,json,hashlib
from pathlib import Path
from p243_image_intake import SPECS,intake
CAST={"commander-male":"new","lucia":"new","iris":"new","shion":"rebuild","garan":"rebuild"}
def audit(source,output):
    output.mkdir(parents=True,exist_ok=True)
    records={}
    for cid,mode in CAST.items():
        src=source/cid
        missing={}
        for group,(_,_,names) in SPECS.items():
            if not (src/(group+".png")).is_file():
                m=[n for n in names if not (src/group/(n+".png")).is_file()]
                if m:missing[group]=m
        record={"mode":mode,"required":sum(len(s[2]) for s in SPECS.values()),"missing_cells":sum(map(len,missing.values())),"missing":missing,"generation_allowed":False,"format_pass":False}
        if not missing:
            try:
                manifest=intake(src,output/cid)
                record["format_pass"]=manifest["material_format_pass"]
                record["state"]="CONTENT_REVIEW_REQUIRED"
            except Exception as exc:
                record.update(state="FORMAT_REJECTED",error=str(exc))
        else:record["state"]="MISSING_MATERIALS"
        records[cid]=record
    result={"schema":"P246","characters":records,"generation_allowed":False,"releaseApproved":False,"note":"No character enters geometry generation until identity, calibration and anatomy review are implemented and passed."}
    (output/"batch-audit.json").write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return result
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("source",type=Path);p.add_argument("output",type=Path);a=p.parse_args()
    result=audit(a.source,a.output)
    if not all(x["generation_allowed"] for x in result["characters"].values()):raise SystemExit(2)
