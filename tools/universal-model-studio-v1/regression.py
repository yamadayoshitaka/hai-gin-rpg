"""Select improved immutable candidates; never promote to approved master."""
import math
VIEWS=("front","right","back","left")
def scores(report):
    if not report.get("structural_pass") or not report.get("alignment_verified"): raise ValueError("unverified candidate")
    values=[report["views"][v]["iou"] for v in VIEWS]
    if any(not isinstance(x,(int,float)) or not math.isfinite(x) or not 0<=x<=1 for x in values): raise ValueError("invalid IoU")
    return values
def select(baseline,candidates,min_gain=.001):
    if not math.isfinite(min_gain) or min_gain<=0: raise ValueError("invalid gain")
    best=baseline;current=scores(baseline);history=[]
    for candidate in candidates:
        try:
            if candidate["reference_fingerprint"]!=baseline["reference_fingerprint"]: raise ValueError("different reference")
            if candidate["framing_fingerprint"]!=baseline["framing_fingerprint"]: raise ValueError("different framing")
            values=scores(candidate)
            accepted=all(a>=b for a,b in zip(values,current)) and sum(values)/4>=sum(current)/4+min_gain
            reason="improved" if accepted else "no sufficient improvement or view regression"
            if accepted: best=candidate;current=values
        except (ValueError,KeyError,TypeError) as e:
            accepted=False;reason=str(e)
        history.append({"id":candidate.get("id"),"accepted":accepted,"reason":reason})
    return {"selected_id":best["id"],"baseline_id":baseline["id"],"mean_iou":sum(current)/4,"history":history,"status":"candidate","auto_approve":False}
