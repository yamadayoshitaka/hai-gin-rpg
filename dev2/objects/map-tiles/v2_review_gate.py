#!/usr/bin/env python3
"""Fail-closed V2 visual-review ledger. Automated checks NEVER imply photoreal approval.

Usage:
  python3 v2_review_gate.py --backlog ... --evidence-dir ... --output ...
  python3 v2_review_gate.py --backlog ... --evidence-dir ... --reviews reviews.json --output ...
Review schema: {"reviews":[{"candidateId":"...", "round":1,
 "verdict":"reject"|"approve", "reviewer":"human-or-identified-vision-system",
 "evidence":"file.png", "reason":"specific visible finding"}]}
Approvals from untrusted or missing review evidence remain review-pending.
"""
import argparse, json, struct, zlib
from pathlib import Path

p=argparse.ArgumentParser()
p.add_argument("--backlog",type=Path,required=True)
p.add_argument("--evidence-dir",type=Path,required=True)
p.add_argument("--lane",choices=["terrain","relief","vegetation","water","road","transition","detail"])
p.add_argument("--reviews",type=Path)
p.add_argument("--output",type=Path,required=True)
a=p.parse_args()
backlog=json.loads(a.backlog.read_text())
candidates={c["proposedCandidateId"]:c for c in backlog["candidates"] if not a.lane or c["lane"]==a.lane}
assert len(candidates)>0
assert backlog["approved"] is False and backlog["placementAllowed"] is False
review_data=json.loads(a.reviews.read_text()) if a.reviews else {"reviews":[]}
reviews=review_data["reviews"]
history={}
for review in reviews:
    cid=review["candidateId"]
    assert cid in candidates
    assert review["verdict"] in ("approve","reject")
    assert isinstance(review["round"],int) and 1<=review["round"]<=5
    assert review.get("reviewer") and review.get("reason") and review.get("evidence")
    history.setdefault(cid,[]).append(review)
for cid,records in history.items():
    records.sort(key=lambda x:x["round"])
    assert [r["round"] for r in records]==list(range(1,len(records)+1)),cid
    assert not any(r["verdict"]=="approve" for r in records[:-1]),cid

def valid_png(path):
    if not path.is_file():return False,"missing"
    b=path.read_bytes()
    if len(b)<1000 or b[:8]!=b"\x89PNG\r\n\x1a\n":return False,"invalid_png"
    if b[12:16]!=b"IHDR":return False,"missing_IHDR"
    w,h=struct.unpack(">II",b[16:24])
    if w<512 or h<384:return False,"resolution_below_evidence_minimum"
    if not b.endswith(b"IEND\xaeB\x60\x82"):return False,"truncated_png"
    return True,"structural_png_pass"

result=[]
for cid,c in candidates.items():
    png=a.evidence_dir/(cid+"_near.png")
    ok,check=valid_png(png)
    records=history.get(cid,[])
    for r in records:
        assert r["evidence"]==png.name,(cid,r["evidence"])
    last=records[-1] if records else None
    # A recorded approval is evidence of a reviewer verdict, NOT an automatic registry approval.
    state=("image_missing" if not ok else
           "awaiting_visual_review" if not last else
           "reviewed_approved_pending_registry_gate" if last["verdict"]=="approve" else
           "frozen_after_five_reviews" if len(records)>=5 else "rejected_requires_feedback_revision")
    result.append({"candidateId":cid,"lane":c["lane"],"roundsReviewed":len(records),
                   "remainingReviewRounds":5-len(records),"evidence":png.name,
                   "pngCheck":check,"status":state,"photorealApproved":False,
                   "placementAllowed":False,"registryModified":False})
a.output.parent.mkdir(parents=True,exist_ok=True)
a.output.write_text(json.dumps({"schemaVersion":1,"count":len(result),
 "status":"review_evidence_only_no_automatic_approval",
 "reviewProviderConfigured":False,"approved":False,"placementAllowed":False,
 "results":result},ensure_ascii=False,indent=2)+"\n")
print("V2_REVIEW_GATE",len(result),"evidence_ready",sum(x["pngCheck"]=="structural_png_pass" for x in result))
