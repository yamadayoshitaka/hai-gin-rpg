#!/usr/bin/env python3
"""Vision-based, evidence-bound shape diagnosis. Requires an explicitly configured
OpenAI-compatible local vision endpoint (e.g. self-hosted OSS VLM).
No API key is assumed, no model is downloaded, and failures are fail-closed.
"""
import argparse,base64,json,os,urllib.request
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("--evidence-dir",type=Path,required=True)
p.add_argument("--lane",required=True)
p.add_argument("--output",type=Path,required=True)
p.add_argument("--model",default=os.environ.get("V2_VISION_MODEL",""))
p.add_argument("--endpoint",default=os.environ.get("V2_VISION_ENDPOINT",""))
a=p.parse_args()
if not a.model or not a.endpoint:
 raise SystemExit("VISION_NOT_CONFIGURED: provide V2_VISION_MODEL and V2_VISION_ENDPOINT; refusing fake AI diagnosis")
if not a.endpoint.startswith(("http://127.0.0.1:","http://localhost:","https://")):
 raise SystemExit("VISION_ENDPOINT_REJECTED: local HTTP or HTTPS only")
manifest=json.loads((a.evidence_dir/"render-evidence-manifest.json").read_text())
assert manifest["lane"]==a.lane
allowed={"increase_relief_and_erosion","replace_symbolic_primitives","improve_silhouette",
         "add_geological_strata","add_branch_leaf_structure","reshape_water_shoreline",
         "add_road_ruts_and_banks","reshape_cave_entrance"}
rows=[]
for item in manifest["results"]:
 img=a.evidence_dir/item["image"]
 assert img.is_file() and img.stat().st_size>1000
 encoded=base64.b64encode(img.read_bytes()).decode("ascii")
 prompt=("You are inspecting an actual GLB render for photoreal 3D game assets. "
 "Identify structural silhouette and geometry flaws, not just brightness/color. "
 "Reply with ONLY a JSON object with keys: verdict ('fail' or 'needs_human_review'), "
 "reason (specific visible geometry defect), shapeActions (array from this allowed set: "
 +", ".join(sorted(allowed))+"). Never claim photoreal approval.")
 body={"model":a.model,"temperature":0,"messages":[{"role":"user","content":[
  {"type":"text","text":f"Asset {item['candidateId']} lane {a.lane}. "+prompt},
  {"type":"image_url","image_url":{"url":"data:image/png;base64,"+encoded}}]}]}
 request=urllib.request.Request(a.endpoint.rstrip("/")+"/chat/completions",
   data=json.dumps(body).encode(),headers={"Content-Type":"application/json",
   **({"Authorization":"Bearer "+os.environ["V2_VISION_TOKEN"]} if os.environ.get("V2_VISION_TOKEN") else {})})
 try:
  with urllib.request.urlopen(request,timeout=120) as response:
   payload=json.load(response)
  raw=payload["choices"][0]["message"]["content"].strip()
  if raw.startswith("```"):raw=raw.split("\n",1)[1].rsplit("```",1)[0]
  verdict=json.loads(raw)
  actions=verdict["shapeActions"]
  if verdict["verdict"] not in ("fail","needs_human_review") or not isinstance(actions,list) or any(x not in allowed for x in actions):
   raise ValueError("invalid AI diagnosis")
  if not verdict.get("reason"):raise ValueError("missing geometry reason")
 except Exception as e:
  raise SystemExit(f"VISION_REVIEW_FAILED_CLOSED {item['candidateId']}: {e}")
 rows.append({"candidateId":item["candidateId"],"shapeActions":actions,
   "hypothesis":verdict["reason"],"basis":"vision_model_actual_png",
   "aiImageInspected":True,"model":a.model,"render":item["image"],
   "photorealApproved":False})
assert len(rows)==len(manifest["results"])
a.output.parent.mkdir(parents=True,exist_ok=True)
a.output.write_text(json.dumps({"lane":a.lane,"candidates":rows,
 "status":"vision_shape_diagnosed_not_approved","photorealApproved":False},indent=2)+"\n")
print("VISION_SHAPE_DIAGNOSES",a.lane,len(rows))
