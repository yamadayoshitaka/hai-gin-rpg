"""Apply reviewed sparse offsets to region-owned source vertices."""
import math

def deform(source,ownership,offset_report,radius,max_shift):
    if radius<=0 or max_shift<=0: raise ValueError("positive limits required")
    coords=source["coordinates"]
    offsets=offset_report["offsets"]
    out={}
    for region,ids in ownership["owners"].items():
        controls=[(coords[k],v["delta"]) for k,v in offsets.items() if v["region"]==region]
        for i in ids:
            key=str(i)
            p=coords[key]
            weighted=[]
            for origin,delta in controls:
                d=math.dist(p,origin)
                if d<radius: weighted.append(((1-d/radius)**2,delta))
            total=sum(w for w,_ in weighted)
            if not total: continue
            delta=[sum(w*v[j] for w,v in weighted)/max(1,total) for j in range(3)]
            norm=math.sqrt(sum(v*v for v in delta))
            if not math.isfinite(norm): raise ValueError("nonfinite deformation")
            if norm>max_shift: delta=[v*max_shift/norm for v in delta]
            out[key]=[a+b for a,b in zip(p,delta)]
    return {"coordinates":out,"changedVertexCount":len(out),"reviewRequired":True,"topologyChanged":False}
