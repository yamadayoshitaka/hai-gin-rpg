import json,sys
from pathlib import Path
import numpy as np

def compare(vertices,dimensions):
    v=np.asarray(vertices,float)
    lo,hi=v[:,1].min(),v[:,1].max()
    height=hi-lo
    assert height>0
    t=(hi-v[:,1])/height
    result={}
    for name,record in dimensions.items():
        rows=[]
        for r in record.get("rows",[]):
            p=v[np.abs(t-r["heightFraction"])<=.015]
            if len(p)<8: continue
            width=np.ptp(p[:,0])/height
            depth=np.ptp(p[:,2])/height
            if min(width,depth)<=1e-8: continue
            rows.append(dict(heightFraction=r["heightFraction"],meshWidth=float(width),meshDepth=float(depth),referenceWidth=r["widthOverHeight"],referenceDepth=r["depthOverHeight"],widthRatio=float(r["widthOverHeight"]/width),depthRatio=float(r["depthOverHeight"]/depth)))
        result[name]=dict(rows=rows,reviewRequired=True,approved=False,applyToAnatomy=False)
    return result

if __name__=="__main__":
    source,dim,out=map(Path,sys.argv[1:])
    v=np.array([[float(x) for x in l.split()[1:4]] for l in (source/"base.obj").read_text().splitlines() if l.startswith("v ")])
    for l in (source/"adult-male.target").read_text().splitlines():
        p=l.split()
        if len(p)==4 and p[0].isdigit(): v[int(p[0])]+=np.array(list(map(float,p[1:])))
    result=compare(v,json.loads(dim.read_text()))
    out.write_text(json.dumps(result,indent=2))
    print("Envelope comparison rows:",{k:len(v["rows"]) for k,v in result.items()})
