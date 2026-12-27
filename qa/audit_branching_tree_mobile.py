#!/usr/bin/env python3
"""Fail-closed tree GLB mobile preflight; not physical Pixel 8a validation."""
import json,sys,struct
from pathlib import Path
root=Path(sys.argv[1]); manifest=json.loads((root/"tree-manifest.json").read_text())
assert manifest["approved"] is False and manifest["registryMutation"] is False
limits={"near":(8_000_000,40000),"mid":(4_000_000,20000),"far":(2_000_000,8000)}
rows=[];groups={}
for item in manifest["models"]:
 b=(root/item["file"]).read_bytes()
 assert b[:4]==b"glTF" and struct.unpack_from("<I",b,8)[0]==len(b)
 n,t=struct.unpack_from("<I4s",b,12);assert t==b"JSON"
 doc=json.loads(b[20:20+n]);lod=item["lod"]
 tris=item["triangles"];maxbytes,maxtri=limits[lod]
 flags=[]
 if len(b)>maxbytes:flags.append("GLB_SIZE_OVER_PROVISIONAL_BUDGET")
 if tris>maxtri:flags.append("TRIANGLES_OVER_PROVISIONAL_BUDGET")
 if not doc.get("materials"):flags.append("MISSING_PBR_MATERIAL")
 if not doc.get("images"):flags.append("NO_IMAGE_BASED_PBR")
 row={"name":item["name"],"lod":lod,"bytes":len(b),"triangles":tris,
      "drawCallsEstimate":sum(len(x.get("primitives",[])) for x in doc.get("meshes",[])),
      "images":len(doc.get("images",[])),"flags":flags,"pass":not flags,
      "approved":False,"pixel8aDeviceValidated":False}
 rows.append(row);groups.setdefault(item["name"],{})[lod]=row
for name,g in groups.items():
 assert set(g)=={"near","mid","far"}
 if not(g["near"]["triangles"]>g["mid"]["triangles"]>g["far"]["triangles"]):
  for r in g.values():r["flags"].append("LOD_TRIANGLE_ORDER_FAILED");r["pass"]=False
report={"count":len(rows),"staticPassed":sum(x["pass"] for x in rows),
 "results":rows,"photorealApproved":False,"deviceValidated":False,
 "placementAllowed":False,"thresholdsProvisional":True}
(root/"tree-mobile-preflight.json").write_text(json.dumps(report,indent=2)+"\n")
print("TREE_MOBILE_PREFLIGHT",report["staticPassed"],"/",len(rows))
