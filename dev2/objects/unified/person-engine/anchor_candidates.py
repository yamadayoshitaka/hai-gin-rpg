"""Generate unapproved front-view anchor candidates by region-normalized geometry."""
def propose(record,source,ownership,horizontal_axis,vertical_axis):
    if horizontal_axis not in (0,1,2) or vertical_axis not in (0,1,2) or horizontal_axis==vertical_axis:
        raise ValueError("distinct explicit axes required")
    coords=source["coordinates"]
    result=[]
    used=set()
    for region in sorted({a["region"] for a in record["anchors"]}):
        anchors=[a for a in record["anchors"] if a["region"]==region]
        ids=ownership["owners"].get(region,[])
        if not ids or len(anchors)<2: continue
        def normalize(points):
            lo=[min(p[i] for p in points) for i in (0,1)]
            hi=[max(p[i] for p in points) for i in (0,1)]
            return [[(p[i]-lo[i])/max(hi[i]-lo[i],1e-9) for i in (0,1)] for p in points]
        targets=normalize([a["pixel"] for a in anchors])
        vertices=normalize([[coords[str(v)][horizontal_axis],-coords[str(v)][vertical_axis]] for v in ids])
        for a,t in zip(anchors,targets):
            choices=[(sum((x-y)**2 for x,y in zip(t,p)),v) for v,p in zip(ids,vertices) if v not in used]
            if not choices: continue
            error,v=min(choices)
            used.add(v)
            result.append(dict(a,sourceVertex=v,normalizedError=error**0.5,reviewed=False))
    return {"anchors":result,"identityReviewed":False,"reviewRequired":True,"method":"region-normalized heuristic; not calibrated"}
