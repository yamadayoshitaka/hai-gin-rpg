"""Character-independent measurement from ten hair-only silhouettes.

This is a geometric classifier, not a semantic braid/accessory recognizer.
A binary silhouette cannot establish crossings, pigment, or curl texture.
Unknown is intentionally distinct from absent. All outputs are review-only.
"""
import base64,json
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi

VIEWS=("front","right_45","right","right_rear_45","back","left_rear_45","left","left_45","top","bottom")

def measure(masks):
    assert set(VIEWS)<=set(masks), "missing required oblique or cardinal view"
    m={n:np.asarray(masks[n],bool) for n in VIEWS}
    for n,a in m.items():
        assert a.ndim==2 and a.sum()>30, "empty view: "+n
    def bbox(a):
        y,x=np.where(a);return [int(x.min()),int(y.min()),int(x.max()),int(y.max())]
    def features(a):
        x0,y0,x1,y1=bbox(a);w=x1-x0+1;h=y1-y0+1
        b=a[y0:y1+1,x0:x1+1]
        spans=np.array([np.count_nonzero(row) for row in b])/w
        def band(l,r):return b[int(h*l):max(int(h*l)+1,int(h*r))]
        lower=band(.62,1.)
        cols=np.where(lower.any(0))[0]
        labels,count=ndi.label(lower)
        sizes=np.bincount(labels.ravel())[1:]
        return {"bbox":[x0,y0,x1,y1],"width":w,"height":h,"aspect":float(h/w),
                "lower_fill":float(lower.mean()),"bottom_width":float(spans[int(.80*h):].mean()),
                "mid_width":float(spans[int(.20*h):max(int(.20*h)+1,int(.55*h))].mean()),
                "lower_components":int((sizes>=max(3,w*.12)).sum()),
                "bottom_center":float(lower[:,int(.35*w):max(int(.35*w)+1,int(.65*w))].mean())}
    f={n:features(a) for n,a in m.items()}
    # Separate hanging side locks by measured low columns in the front
    # silhouette; left/right stay independent, no symmetry requirement.
    a=m["front"];x0,y0,x1,y1=f["front"]["bbox"];w=x1-x0+1;h=y1-y0+1
    b=a[y0:y1+1,x0:x1+1]
    fringe={}
    for side,l,r in [("left",0,.34),("right",.66,1.)]:
        xlo=int(w*l);xhi=max(xlo+1,int(w*r));p=b[:,xlo:xhi]
        low=p[int(.56*h):];yy,xx=np.where(low)
        present=bool(len(yy)>=max(5,.035*w*h) and (low.sum()/max(1,low.size))>.04)
        fringe[side]={"state":"candidate" if present else "not_detected",
                      "lower_extent":float((yy.max()+int(.56*h))/(max(1,h-1))) if len(yy) else 0.,
                      "width_fraction":float((xx.max()-xx.min()+1)/w) if len(xx) else 0.,
                      "center_fraction":float((xx.mean()+xlo)/max(1,w-1)) if len(xx) else .5}
    # The open face silhouette can bound a center opening, but cannot
    # distinguish a true centre part from a swept/fringe style reliably.
    upper=b[:max(2,int(.30*h))]
    center=upper[:,int(.40*w):max(int(.40*w)+1,int(.60*w))]
    crown_fill=float(upper.mean())
    # Rear / rear-oblique silhouette support for lower volume.
    backs=[f[n] for n in ("back","left_rear_45","right_rear_45")]
    rear_aspect=float(np.median([p["aspect"] for p in backs]))
    rear_fill=float(np.median([p["lower_fill"] for p in backs]))
    bottom_width=float(np.median([p["bottom_width"] for p in backs]))
    if rear_aspect>1.45 and rear_fill>.36 and bottom_width>.23: length="long_candidate"
    elif rear_aspect>1.12: length="medium_candidate"
    else:length="short_candidate"
    gathered=bool(rear_aspect>1.15 and bottom_width<.60 and rear_fill>.16)
    # Distinguish observed measurements from non-identifiable semantics.
    return {"schema":"hair-structure-v1","review_only":True,"input_kind":"binary_masks",
            "views":f,"front_fringe":fringe,
            "crown":{"fill":crown_fill,"center_fill":float(center.mean()),"parting":"unknown"},
            "rear":{"length_class":length,"aspect":rear_aspect,"lower_fill":rear_fill,
                    "bottom_width":bottom_width,"gathered_candidate":gathered},
            "semantic":{"braid":"unknown","ponytail":"unknown","bun":"unknown","ribbon":"unknown","wave":"unknown","color":"unknown"},
            "reason":"Binary masks measure silhouette only. Crossings, material, and internal strand direction require RGB/flow evidence.",
            "production_ready":False}
def load(path):
    d=json.loads(Path(path).read_text())
    w,h=d["mask_size"]
    masks={n:np.unpackbits(np.frombuffer(base64.b64decode(v),np.uint8))[:h*w].reshape(h,w).astype(bool) for n,v in d["masks"].items()}
    return measure(masks)
if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("source");p.add_argument("output");a=p.parse_args()
    r=load(a.source);Path(a.output).parent.mkdir(parents=True,exist_ok=True);Path(a.output).write_text(json.dumps(r,indent=2));print(json.dumps(r))
