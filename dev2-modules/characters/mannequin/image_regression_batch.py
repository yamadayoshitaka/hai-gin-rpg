"""Per-region reference/render QA; proposes adjustments but never claims visual approval.
Requires aligned PNGs and explicitly provided masks for each visible region.
"""
import argparse,json,pathlib
from image_match_qa import compare
from revision_gate import record,MAX_REVISIONS

def assess(reference,candidate,masks,ledger,candidate_id,revision_note,mode="reference_candidate"):
    if mode != "reference_candidate":
        raise ValueError("image recognition/regression requires reference_candidate mode; generic mannequins must not be scored")
    if not masks:raise ValueError("at least one actual region mask is required")
    if not revision_note.strip():raise ValueError("revision note required")
    results={}
    for region,mask in sorted(masks.items()):
        if not pathlib.Path(mask).is_file():raise FileNotFoundError(mask)
        results[region]=compare(reference,candidate,mask)
    ranked=sorted(results,key=lambda k:(results[k]["silhouette_iou"],-results[k]["overlap_rgb_mae"] if results[k]["overlap_rgb_mae"] is not None else 0))
    worst=ranked[0]
    score=min(results[k]["silhouette_iou"] for k in results)
    mae=max((results[k]["overlap_rgb_mae"] or 0) for k in results)
    entry=record(ledger,candidate_id,score,mae,"pending")
    return {"candidate_id":candidate_id,"revision":entry["revision"],"revision_limit":MAX_REVISIONS,
            "reference":reference,"render":candidate,"region_metrics":results,"worst_regions":ranked,
            "suggested_next_region":worst,"next_step":"human_review_actual_render_then_modify_mesh_or_material_then_rerender",
            "revision_note":revision_note,"quality_approved":False,"automatic_revision_executed":False}
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--reference",required=True);p.add_argument("--render",required=True)
    p.add_argument("--masks",required=True,help="JSON mapping region name to aligned mask PNG")
    p.add_argument("--ledger",required=True);p.add_argument("--candidate-id",required=True)
    p.add_argument("--revision-note",required=True);p.add_argument("--out",required=True)
    p.add_argument("--mode",choices=("reference_candidate","generic_mannequin"),default="reference_candidate")
    a=p.parse_args()
    with open(a.masks) as f:masks=json.load(f)
    result=assess(a.reference,a.render,masks,a.ledger,a.candidate_id,a.revision_note,mode=a.mode)
    with open(a.out,"w") as f:json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))
if __name__=="__main__":main()
