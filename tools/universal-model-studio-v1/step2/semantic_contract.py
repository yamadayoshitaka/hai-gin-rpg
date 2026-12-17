"""Validate externally supplied semantic observations; never infer names from color alone."""
import math
VIEWS=("front","right","back","left")
def validate_observations(records,allowed_types):
    seen=set(); groups={}
    for r in records:
        pid=r["part_id"];view=r["view"];kind=r["type"]
        if not isinstance(pid,str) or not pid or view not in VIEWS or kind not in allowed_types:raise ValueError("invalid semantic observation")
        key=(pid,view)
        if key in seen:raise ValueError("duplicate observation")
        seen.add(key)
        box=r["bbox"]
        if len(box)!=4 or not all(math.isfinite(x) and 0<=x<=1 for x in box) or not(box[0]<box[2] and box[1]<box[3]):raise ValueError("invalid normalized bbox")
        confidence=r["confidence"]
        if not math.isfinite(confidence) or not 0<=confidence<=1:raise ValueError("invalid confidence")
        if r["source"] not in ("manual","model","template"):raise ValueError("invalid provenance")
        g=groups.setdefault(pid,{"type":kind,"observations":{}})
        if g["type"]!=kind:raise ValueError("inconsistent part type")
        g["observations"][view]=dict(r)
    return [{"part_id":pid,**g,"missing_views":[v for v in VIEWS if v not in g["observations"]],"status":"candidate","auto_approve":False} for pid,g in sorted(groups.items())]
