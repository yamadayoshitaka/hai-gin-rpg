#!/usr/bin/env python3
"""Single entry point for all 66 V2 candidates x 3 LOD across seven parallel CI lanes.
Technical auto-repair only. Actual image/AI photoreal decisions remain a separate gate.
Never writes registry, 2D map or approval flags.
"""
import argparse,json,os,subprocess,sys
from pathlib import Path
ROOT=Path("dev2-modules/objects/map-tiles")
LANES=("terrain","relief","vegetation","water","road","transition","detail")
def run(*cmd,env=None):
 print("PIPELINE",*map(str,cmd),flush=True)
 subprocess.run(list(map(str,cmd)),check=True,env=env)
def build(lane,folder,revision=0,diagnostics=None,shape_feedback=None):
 cmd=["blender","-b","-t","2","--python-exit-code","1","--python",ROOT/"build_phase1_v2_redesign.py","--",
      "--backlog",ROOT/"phase1-v2-redesign-backlog.json","--output",folder,"--lane",lane,"--revision",revision]
 if diagnostics:cmd+=["--diagnostics",diagnostics]
 if shape_feedback:cmd+=["--shape-feedback",shape_feedback]
 run(*cmd)
 manifest=json.loads((folder/"manifest.json").read_text())
 expected=sum(x["lane"]==lane for x in json.loads((ROOT/"phase1-v2-redesign-backlog.json").read_text())["candidates"])*3
 assert len(manifest["outputs"])==expected,(lane,len(manifest["outputs"]),expected)
 assert all(not x["approved"] and not x["placementAllowed"] for x in manifest["outputs"])
 run(sys.executable,ROOT/"v2_glb_structure_gate.py","--input",folder,"--backlog",ROOT/"phase1-v2-redesign-backlog.json","--lane",lane,"--output",folder/"structure-audit.json")
def inspect(lane,folder,evidence):
 evidence.mkdir(parents=True,exist_ok=True)
 run(sys.executable,ROOT/"v2_mobile_budget_audit.py","--input",folder,"--output",folder/"mobile-preflight.json","--lane",lane)
 env=dict(os.environ,V2_INPUT=str(folder.resolve()),V2_OUTPUT=str(evidence.resolve()),V2_LANE=lane)
 run("bash",ROOT/"run_v2_free_review_batch.sh",env=env)
 combined=evidence/"combined-regression.json"
 run(sys.executable,ROOT/"v2_combined_regression_gate.py","--visual",evidence/"free-visual-qa.json",
     "--mobile",folder/"mobile-preflight.json","--output",combined)
 run(sys.executable,ROOT/"v2_photoreal_review_queue.py","--evidence-dir",evidence,"--combined",combined,
     "--output",evidence/"photoreal-review-queue.json")
 return json.loads(combined.read_text())
def main():
 ap=argparse.ArgumentParser();ap.add_argument("--lane",choices=LANES,required=True)
 ap.add_argument("--work",type=Path,required=True);a=ap.parse_args()
 a.work.mkdir(parents=True,exist_ok=True)
 base=a.work/"v2";base.mkdir(exist_ok=True)
 evidence=a.work/"evidence"
 build(a.lane,base)
 report=inspect(a.lane,base,evidence)
 # No silent fallback: a rule-only diagnosis is not an AI self-repair batch.
 if not (os.environ.get("V2_VISION_ENDPOINT") and os.environ.get("V2_VISION_MODEL")):
  raise SystemExit("SELF_REPAIR_BLOCKED: V2_VISION_ENDPOINT and V2_VISION_MODEL required")
 reports=[evidence/"combined-regression.json"]
 previous=evidence
 last_folder=base
 completed=0
 for revision in range(1,6):
  shape_plan=previous/"shape-repair-plan.json"
  run(sys.executable,ROOT/"v2_vision_shape_review.py","--evidence-dir",previous,
      "--lane",a.lane,"--output",shape_plan)
  diagnosis=json.loads(shape_plan.read_text())
  if not all(x["aiImageInspected"] for x in diagnosis["candidates"]):
   raise SystemExit("SELF_REPAIR_BLOCKED: incomplete real-image diagnosis")
  if not any(x["shapeActions"] for x in diagnosis["candidates"]):
   print("NO_SUPPORTED_GEOMETRY_ACTIONS; stop without automatic approval")
   break
  revised=a.work/("regression-r"+str(revision));revised.mkdir(exist_ok=True)
  revised_evidence=a.work/("regression-evidence-r"+str(revision))
  build(a.lane,revised,revision,previous/"combined-regression.json",shape_plan)
  inspect(a.lane,revised,revised_evidence)
  reports.append(revised_evidence/"combined-regression.json")
  completed=revision
  previous=revised_evidence
  last_folder=revised
  print("AI_DIAGNOSED_SHAPE_REVISION",a.lane,revision,"of 5")
 # Every revision has real render evidence; no automatic photoreal approval.
 run(sys.executable,ROOT/"v2_regression_ledger.py","--backlog",ROOT/"phase1-v2-redesign-backlog.json",
     "--reports",*reports,"--output",evidence/"regression-ledger.json")
 summary={"lane":a.lane,"generated":len(json.loads((base/"manifest.json").read_text())["outputs"]),
          "photorealApproved":False,"twoDWriteAllowed":False,"aiVisualReview":"model_inspected_actual_png","geometryRevisions":completed,
          "next":"inspect actual GLB-rendered PNGs and diagnose each candidate before another revision"}
 (evidence/"unified-pipeline-summary.json").write_text(json.dumps(summary,indent=2)+"\n")
 print("UNIFIED_PIPELINE_COMPLETE",json.dumps(summary))
if __name__=="__main__":main()
