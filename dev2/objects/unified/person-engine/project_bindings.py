"""Propose source vertex correspondences using explicitly calibrated projection."""
import math

def propose(candidate,source,ownership,semantics,projection,max_error_px):
    if projection.get("reviewed") is not True or max_error_px<=0:
        raise ValueError("reviewed projection required")
    rows=projection["rows"]
    if len(rows)!=2 or any(len(r)!=4 for r in rows):
        raise ValueError("expected two affine projection rows")
    points=source["coordinates"]
    proposals={}
    used=set()
    for region,ids in semantics["regions"].items():
        ids=sum(ids.values(),[]) if isinstance(ids,dict) else ids
        pool=ownership["owners"].get(region,[])
        for landmark in ids:
            target=candidate["landmarksPx"].get(str(landmark))
            if target is None: continue
            choices=[]
            for vertex in pool:
                if vertex in used: continue
                v=points[str(vertex)]+[1]
                px=[sum(a*b for a,b in zip(row,v)) for row in rows]
                error=math.dist(px,target)
                if math.isfinite(error): choices.append((error,vertex))
            if not choices: continue
            error,vertex=min(choices)
            if error<=max_error_px:
                proposals.setdefault(region,{})[str(landmark)]={"vertex":vertex,"errorPx":error}
                used.add(vertex)
    return {"regions":proposals,"reviewRequired":True,"approved":False}
