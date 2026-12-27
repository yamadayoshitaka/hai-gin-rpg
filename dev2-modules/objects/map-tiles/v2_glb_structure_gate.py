#!/usr/bin/env python3
"""Consolidated live-output GLB structural gate, replacing stale artifact audits."""
import argparse,json,struct
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument("--input",type=Path,required=True)
p.add_argument("--backlog",type=Path,required=True);p.add_argument("--lane",required=True)
p.add_argument("--output",type=Path,required=True);a=p.parse_args()
m=json.loads((a.input/"manifest.json").read_text())
b=json.loads(a.backlog.read_text())
ids={x["proposedCandidateId"] for x in b["candidates"] if x["lane"]==a.lane}
assert ids and m["lane"]==a.lane
assert m["approved"] is False and m["placementAllowed"] is False and m["photorealApproved"] is False
assert {(x["candidateId"],x["lod"]) for x in m["outputs"]}=={(i,l) for i in ids for l in ("near","mid","far")}
report=[]
for x in m["outputs"]:
 assert x["approved"] is False and x["placementAllowed"] is False and x["photorealApproved"] is False
 data=(a.input/x["file"]).read_bytes()
 assert len(data)>1024 and data[:4]==b"glTF"
 magic,version,total=struct.unpack_from("<4sII",data,0)
 assert version==2 and total==len(data)
 n,kind=struct.unpack_from("<I4s",data,12)
 assert kind==b"JSON" and 20+n<=len(data)
 gltf=json.loads(data[20:20+n])
 assert gltf.get("meshes") and gltf.get("nodes") and gltf.get("scenes")
 assert gltf.get("asset",{}).get("version")=="2.0"
 assert all(x.get("primitives") for x in gltf["meshes"])
 report.append({"candidateId":x["candidateId"],"lod":x["lod"],"bytes":len(data),
   "meshCount":len(gltf["meshes"]),"status":"structure_pass_not_photoreal_approval"})
a.output.parent.mkdir(parents=True,exist_ok=True)
a.output.write_text(json.dumps({"lane":a.lane,"count":len(report),"results":report,
 "photorealApproved":False,"placementAllowed":False},indent=2)+"\n")
print("LIVE_GLB_STRUCTURE_AUDIT",a.lane,len(report))
