#!/usr/bin/env python3
"""Offline GLB/LOD/mobile preflight. No claims about actual Android GPU performance."""
import argparse, json, struct
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("--input",type=Path,required=True)
p.add_argument("--output",type=Path,required=True)
p.add_argument("--lane",required=True)
a=p.parse_args()
manifest=json.loads((a.input/"manifest.json").read_text())
assert manifest["lane"]==a.lane and manifest["approved"] is False
# Initial engineering screening limits, not measured Pixel 8a acceptance limits.
LIMITS={"near":{"bytes":8_000_000,"triangles":40_000,"textureBytes":8_000_000},
        "mid":{"bytes":4_000_000,"triangles":20_000,"textureBytes":4_000_000},
        "far":{"bytes":2_000_000,"triangles":8_000,"textureBytes":2_000_000}}
groups={};rows=[]
for item in manifest["outputs"]:
 path=a.input/item["file"];blob=path.read_bytes()
 assert blob[:4]==b"glTF" and struct.unpack_from("<I",blob,8)[0]==len(blob)
 json_len,typ=struct.unpack_from("<I4s",blob,12)
 assert typ==b"JSON"
 doc=json.loads(blob[20:20+json_len])
 accessors=doc.get("accessors",[])
 tris=0;verts=0;draws=0
 for mesh in doc.get("meshes",[]):
  for prim in mesh.get("primitives",[]):
   draws+=1
   mode=prim.get("mode",4)
   if mode!=4:continue
   attrs=prim.get("attributes",{})
   vi=attrs.get("POSITION")
   if vi is not None:verts+=accessors[vi]["count"]
   idx=prim.get("indices")
   tris+=(accessors[idx]["count"] if idx is not None else accessors[vi]["count"])//3 if vi is not None else 0
 images=doc.get("images",[])
 texture_bytes=0
 for im in images:
  view=im.get("bufferView")
  if view is not None:texture_bytes+=doc["bufferViews"][view]["byteLength"]
  elif im.get("uri","").startswith("data:"):texture_bytes+=len(im["uri"])*3//4
 budget=LIMITS[item["lod"]]
 flags=[]
 if len(blob)>budget["bytes"]:flags.append("glb_size_over_screening_budget")
 if tris>budget["triangles"]:flags.append("triangle_count_over_screening_budget")
 if texture_bytes>budget["textureBytes"]:flags.append("embedded_texture_over_screening_budget")
 if not doc.get("materials"):flags.append("missing_material")
 if item["lod"]=="near" and not images:flags.append("no_image_based_pbr_textures")
 row={"candidateId":item["candidateId"],"lod":item["lod"],"glbBytes":len(blob),
      "triangles":tris,"vertices":verts,"drawCallsEstimate":draws,
      "materials":len(doc.get("materials",[])),"textures":len(doc.get("textures",[])),
      "embeddedTextureBytes":texture_bytes,"flags":flags,
      "screeningPass":not flags,"photorealApproved":False,"placementAllowed":False}
 rows.append(row);groups.setdefault(item["candidateId"],{})[item["lod"]]=row
for cid,lods in groups.items():
 if set(lods)!={"near","mid","far"}:raise ValueError("missing LOD: "+cid)
 if lods["mid"]["triangles"]>lods["near"]["triangles"]:
  lods["mid"]["flags"].append("mid_more_triangles_than_near")
 if lods["far"]["triangles"]>lods["mid"]["triangles"]:
  lods["far"]["flags"].append("far_more_triangles_than_mid")
for row in rows:row["screeningPass"]=not row["flags"]
report={"lane":a.lane,"limits":LIMITS,"count":len(rows),
 "passed":sum(r["screeningPass"] for r in rows),
 "results":rows,"pixel8aMeasuredFps":None,"pixel8aMeasuredGpuMemory":None,
 "deviceValidationRequired":True,"sceneWideValidationRequired":True,
 "photorealApproved":False,"placementAllowed":False}
a.output.parent.mkdir(parents=True,exist_ok=True)
a.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
print("V2_MOBILE_PREFLIGHT",a.lane,report["passed"],"/",len(rows))
