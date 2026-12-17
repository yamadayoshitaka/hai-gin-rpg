"""Candidate LOD budgets; does not decimate or approve assets."""
import json, argparse
from pathlib import Path
def budgets(triangles):
    if not isinstance(triangles,int) or triangles<1: raise ValueError("invalid triangle count")
    return {"status":"candidate","lods":[{"level":i,"triangle_budget":max(1,round(triangles*r)),"ratio":r} for i,r in enumerate((1,.55,.25,.10))],"preserve":["anchors","material_slots","rig","morph_targets"],"device_verified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("triangles",type=int);p.add_argument("output",type=Path);a=p.parse_args();a.output.write_text(json.dumps(budgets(a.triangles),indent=2))
