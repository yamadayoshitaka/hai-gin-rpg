#!/usr/bin/env python3
"""Read-only mobile GLB audit: structural evidence, NOT visual approval or FPS proof."""
import argparse
import json
import struct
from pathlib import Path

LEVELS = ("near", "mid", "far")
def inspect(path):
    raw=Path(path).read_bytes()
    if len(raw)<20 or raw[:4]!=b"glTF":
        raise ValueError(f"{path}: not a GLB")
    version,length=struct.unpack_from("<II",raw,4)
    if version!=2 or length!=len(raw):
        raise ValueError(f"{path}: invalid GLB version or length")
    size,kind=struct.unpack_from("<II",raw,12)
    if kind!=0x4E4F534A or size>len(raw)-20:
        raise ValueError(f"{path}: missing JSON chunk")
    doc=json.loads(raw[20:20+size])
    meshes=doc.get("meshes",[])
    prims=[p for m in meshes for p in m.get("primitives",[])]
    accessors=doc.get("accessors",[])
    triangles=0
    skinned=0
    for p in prims:
        mode=p.get("mode",4)
        if mode!=4: continue
        ix=p.get("indices")
        count=accessors[ix]["count"] if isinstance(ix,int) else accessors[p["attributes"]["POSITION"]]["count"]
        triangles+=count//3
        if "JOINTS_0" in p.get("attributes",{}): skinned+=1
    return {"bytes":len(raw),"meshes":len(meshes),"primitives":len(prims),
            "triangles":triangles,"materials":len(doc.get("materials",[])),
            "textures":len(doc.get("textures",[])),"skins":len(doc.get("skins",[])),
            "skinned_primitives":skinned,"animations":len(doc.get("animations",[])),
            "nodes":len(doc.get("nodes",[]))}

def audit_folder(folder):
    paths={lod:folder/(lod+".glb") for lod in LEVELS}
    missing=[str(p) for p in paths.values() if not p.is_file()]
    if missing:return {"folder":str(folder),"status":"missing","missing":missing}
    lods={lod:inspect(path) for lod,path in paths.items()}
    issues=[]
    for before,after in zip(LEVELS,LEVELS[1:]):
        if lods[after]["triangles"]>lods[before]["triangles"]:
            issues.append(f"{after} triangle count exceeds {before}")
    for lod,row in lods.items():
        if row["triangles"]==0:issues.append(f"{lod} no triangles")
        if row["skins"] and not row["skinned_primitives"]:
            issues.append(f"{lod} skin without JOINTS_0 geometry")
    return {"folder":str(folder),"status":"fail" if issues else "structural_pass_unapproved",
            "lods":lods,"issues":issues}

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("folders",nargs="+",type=Path)
    parser.add_argument("--report",type=Path)
    args=parser.parse_args()
    results=[audit_folder(p) for p in args.folders]
    report={"schema":"dev2-mobile-glb-audit-v1","approvalGranted":False,
            "fpsMeasured":False,"results":results}
    output=json.dumps(report,ensure_ascii=False,indent=2)
    if args.report:
        args.report.parent.mkdir(parents=True,exist_ok=True)
        args.report.write_text(output+"\n",encoding="utf-8")
    print(output)
    if any(row["status"]!="structural_pass_unapproved" for row in results):
        raise SystemExit(1)
