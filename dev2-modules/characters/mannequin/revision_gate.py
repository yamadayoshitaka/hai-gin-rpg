"""Per-candidate manual-gated mannequin revision ledger; never auto-approve.
Usage: python3 revision_gate.py ledger.json candidate-id 0.78 19.2 --review pending
"""
import argparse,json,os
MAX_REVISIONS=5
def record(path,candidate,iou,mae,review):
    if review not in ("pending","pass","fail"):raise ValueError("invalid review")
    if not 0<=iou<=1 or mae<0:raise ValueError("invalid metric")
    ledger=json.load(open(path)) if os.path.isfile(path) else {}
    history=ledger.get(candidate,[])
    if len(history)>=MAX_REVISIONS:raise ValueError("five-revision limit reached; new design/new ID requires authorization")
    if history and history[-1]["review"]=="pending":
        raise ValueError("previous rendered image needs manual review before next revision")
    if history and history[-1]["review"]=="pass":
        raise ValueError("already passed; do not revise approved candidate")
    history.append({"revision":len(history)+1,"silhouette_iou":iou,
                    "rgb_mae":mae,"review":review,"automated_approval":False})
    ledger[candidate]=history
    with open(path,"w") as f:json.dump(ledger,f,indent=2)
    return history[-1]
def main():
    p=argparse.ArgumentParser()
    p.add_argument("ledger");p.add_argument("candidate")
    p.add_argument("iou",type=float);p.add_argument("mae",type=float)
    p.add_argument("--review",choices=("pending","pass","fail"),default="pending")
    a=p.parse_args();print(json.dumps(record(a.ledger,a.candidate,a.iou,a.mae,a.review)))
if __name__=="__main__":main()
