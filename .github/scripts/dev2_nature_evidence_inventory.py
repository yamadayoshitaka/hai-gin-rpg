#!/usr/bin/env python3
"""Read-only audit of existing nature review evidence. Never grants approval."""
import argparse
import json
from pathlib import Path

GROUPS={
    "vegetation":("grassland","flowermeadow","grass","shrub","forestfloor"),
    "rock_mountain":("rock","snowmountain","cliff"),
    "roads":("road","cobblestone"),
    "water":("river","waterfall","shallows"),
    "other_terrain":("sand","snow","ice","mud","wasteland","lava"),
}

def inspect(root,group):
    rows=json.loads((root/"registry.json").read_text(encoding="utf-8"))["items"]
    byid={row["id"]:row for row in rows}
    results=[]
    for key in GROUPS[group]:
        base="NATURE_REBUILD_"+key.upper()
        oid=base+"_REVISION" if base+"_REVISION" in byid or byid.get(base,{}).get("status")=="approved" else base
        row=byid.get(oid)
        if row is None:
            results.append({"key":key,"objectId":oid,"state":"missing_registry","visualApproval":False})
            continue
        paths={"nearGLB":row.get("candidateModel")}
        for lod,p in (row.get("reviewImages") or {}).items():
            paths[lod+"Image"]=p
        evidence={}
        for kind,rel in paths.items():
            path=root/rel if isinstance(rel,str) and rel else None
            exists=bool(path and path.is_file())
            valid=False
            if exists:
                header=path.open("rb").read(12)
                valid=header[:4]==b"glTF" and len(header)==12 if kind.endswith("GLB") else header[:3]==bytes((255,216,255))
            evidence[kind]={"present":exists,"signatureValid":valid,"path":rel}
        results.append({
            "key":key,"objectId":oid,"status":row.get("status"),
            "visualReview":row.get("visualReview"),"revisionCycle":row.get("photorealRevisionCycle",0),
            "revisionLimit":row.get("photorealRevisionLimit",5),
            "qualityReview":row.get("qualityReview"),"evidence":evidence,
            "visualApproval":False,"placementAllowed":False,"publicationAllowed":False,
        })
    return {"group":group,"candidateCount":len(results),"approvalGranted":False,
            "items":results}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--root",type=Path,default=Path("dev2-modules/objects"))
    p.add_argument("--group",choices=GROUPS,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    result=inspect(a.root,a.group)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"group":a.group,"candidates":len(result["items"]),
                      "missingEvidence":sum(not x["signatureValid"] for item in result["items"] for x in item.get("evidence",{}).values()),
                      "missingRegistry":sum(x["state"]=="missing_registry" for x in result["items"] if "state" in x)},ensure_ascii=False))
if __name__=="__main__":
    main()
