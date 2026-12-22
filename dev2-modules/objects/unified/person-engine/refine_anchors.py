"""Diagnostic correspondence refinement; never grants approval."""
import numpy as np
from evaluate_projection import evaluate

def refine(record,source,ownership,iterations=4):
    current=dict(record,anchors=[dict(a) for a in record["anchors"]])
    baseline=evaluate(current,source)
    history=[baseline]
    for _ in range(iterations):
        if history[-1]["status"]!="diagnostic": break
        matrix=np.asarray(history[-1]["rows"])
        used=set()
        updated=[]
        for a in current["anchors"]:
            pool=ownership["owners"].get(a["region"],[])
            target=np.asarray(a["pixel"])
            choices=[]
            for v in pool:
                if v in used: continue
                xyz=source["coordinates"][str(v)]
                error=float(np.linalg.norm(matrix@np.r_[xyz,1.]-target))
                choices.append((error,v))
            if not choices: break
            error,v=min(choices)
            used.add(v)
            updated.append(dict(a,sourceVertex=v,projectionErrorPx=error,reviewed=False))
        if len(updated)!=len(current["anchors"]): break
        trial=dict(current,anchors=updated,identityReviewed=False)
        score=evaluate(trial,source)
        if score["status"]!="diagnostic" or score["heldOutRmsePx"]>=history[-1]["heldOutRmsePx"]: break
        current=trial
        history.append(score)
    return {"record":current,"evaluations":history,"reviewRequired":True,"approved":False}
