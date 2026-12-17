"""Fuse supplied semantic part boxes in aligned orthographic views. No automatic segmentation."""
import math
def fuse_part(part_id, boxes, frames, height_m):
    if not math.isfinite(height_m) or height_m<=0: raise ValueError("positive reference height required")
    estimates=[]
    for view,box in boxes.items():
        if view not in ("front","back","left","right"): raise ValueError("invalid view")
        x0,y0,x1,y1=box
        fx0,fy0,fx1,fy1=frames[view]
        if not all(math.isfinite(v) for v in (*box,*frames[view])) or not (fx0<=x0<x1<=fx1 and fy0<=y0<y1<=fy1): raise ValueError("invalid part bounds")
        s=height_m/(fy1-fy0)
        horizontal=((x0+x1-fx0-fx1)/2)*s
        z=(fy1-(y0+y1)/2)*s
        axis="x" if view in ("front","back") else "y"
        # Front camera at -Y, right camera at +X; image right is +X/+Y respectively.
        sign=1 if view in ("front","right") else -1
        estimates.append({"view":view,"axis":axis,"center":horizontal*sign,"span":(x1-x0)*s,"z":z,"height":(y1-y0)*s})
    if not estimates: raise ValueError("no observations")
    def mean(values): return sum(values)/len(values) if values else None
    def spread(values): return max(values)-min(values) if values else None
    result={"id":part_id,"status":"candidate","coordinate":"Z-up","units":"m","dimensions":{},"center":{},"disagreement":{},"observations":estimates,"anchors":[],"review_required":True}
    for axis,dimension in (("x","width"),("y","depth")):
        rows=[r for r in estimates if r["axis"]==axis]
        result["dimensions"][dimension]=mean([r["span"] for r in rows])
        result["center"][axis]=mean([r["center"] for r in rows])
        result["disagreement"][dimension]=spread([r["span"] for r in rows])
    result["dimensions"]["height"]=mean([r["height"] for r in estimates])
    result["center"]["z"]=mean([r["z"] for r in estimates])
    result["disagreement"]["height"]=spread([r["height"] for r in estimates])
    return result
def anchor_offset(parent_anchor,child_anchor):
    """Translation only; anchors must already be in the same oriented coordinate frame."""
    if len(parent_anchor)!=3 or len(child_anchor)!=3 or not all(math.isfinite(v) for v in (*parent_anchor,*child_anchor)): raise ValueError("invalid anchors")
    return [a-b for a,b in zip(parent_anchor,child_anchor)]
