#!/usr/bin/env python3
"""Immutable-evidence, fail-closed V2 revision ledger; never approves or places assets."""
import argparse,json
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("--backlog",type=Path,required=True)
p.add_argument("--reports",type=Path,nargs="+",required=True)
p.add_argument("--output",type=Path,required=True)
a=p.parse_args()
backlog=json.loads(a.backlog.read_text())
ids={x["proposedCandidateId"] for x in backlog["candidates"]}
history={cid:[] for cid in ids}
for revision,path in enumerate(a.reports):
 if revision>5:raise ValueError("five redesign attempts exceeded")
 report=json.loads(path.read_text())
 seen=set()
 for row in report["candidates"]:
  cid=row["candidateId"]
  if cid not in ids or cid in seen:raise ValueError("unknown/duplicate candidate "+cid)
  seen.add(cid)
  if history[cid] and not history[cid][-1]["regressionRequired"]:
   continue
  history[cid].append({"revision":revision,"technicalImagePass":row["technicalImagePass"],
   "mobileStaticScreenPass":row["mobileStaticScreenPass"],"regressionRequired":row["regressionRequired"],
   "actions":row["regressionActions"],"photorealApproved":False,"placementAllowed":False})
 if not seen:raise ValueError("empty regression report")
 if len(seen)!=len([x for x in backlog["candidates"] if x["lane"]==report["lane"]]):raise ValueError("incomplete lane report")
out=[]
for cid in sorted(ids):
 h=history[cid]
 if not h:continue
 last=h[-1]
 out.append({"candidateId":cid,"generatedRedesignPrototypes":len(h)-1,"humanReviewedRedesignAttempts":0,"maxRedesignAttempts":5,
  "history":h,"technicalScreenPass":last["technicalImagePass"] and last["mobileStaticScreenPass"],
  "awaitsHumanPhotorealReview":True,"unreviewedRevisionsDoNotConsumeFiveReviewSlots":True,"photorealApproved":False,"placementAllowed":False,
  "regressionExhausted":last["revision"]>=5 and last["regressionRequired"],
  "nextAction":("redesign_exhausted_manual_review" if last["revision"]>=5 and last["regressionRequired"] else "manual_photoreal_review" if not last["regressionRequired"] else "further_causal_redesign_required")})
result={"schemaVersion":1,"candidateCount":len(out),"candidates":out,
 "photorealApproved":False,"placementAllowed":False,"registryWriteAllowed":False,
 "twoDWriteAllowed":False,"note":"Static/image screening is not photoreal approval; no automatic 2D mutation."}
a.output.parent.mkdir(parents=True,exist_ok=True)
a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
print("V2_REGRESSION_LEDGER",len(out),"candidates")
