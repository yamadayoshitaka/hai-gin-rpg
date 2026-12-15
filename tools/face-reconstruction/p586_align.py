import json,sys
from pathlib import Path
import numpy as np
from PIL import Image
from p586_compare import VIEWS
def fit(src,dst):
    a,b=np.asarray(src,float),np.asarray(dst,float)
    if a.shape!=b.shape or a.ndim!=2 or a.shape[1]!=2 or len(a)<3: raise ValueError("At least three paired anatomical landmarks required")
    ac,bc=a.mean(0),b.mean(0)
    x,y=a-ac,b-bc
    if np.linalg.matrix_rank(x)<2: raise ValueError("Collinear landmarks")
    u,s,v=np.linalg.svd(x.T@y)
    d=np.eye(2); d[-1,-1]=np.sign(np.linalg.det(u@v))
    r=u@d@v
    scale=float((s*np.diag(d)).sum()/(x*x).sum())
    if not .25<=scale<=4: raise ValueError("Implausible scale")
    m=scale*r.T
    t=bc-m@ac
    residual=np.linalg.norm(a@m.T+t-b,axis=1)
    return m,t,residual
def main():
    refs,landmarks,out=map(Path,sys.argv[1:4])
    cfg=json.loads(landmarks.read_text())
    out.mkdir(parents=True,exist_ok=True)
    audit={}
    for view in VIEWS:
        pairs=cfg[view]
        keys=sorted(pairs)
        m,t,err=fit([pairs[k]["reference"] for k in keys],[pairs[k]["render"] for k in keys])
        if float(err.max())>40: raise ValueError(view+": landmark residual exceeds 40px")
        inv=np.linalg.inv(m)
        offset=-inv@t
        with Image.open(refs/(view+".png")) as im:
            im.convert("L").transform((4096,4096),Image.Transform.AFFINE,(*inv[0],offset[0],*inv[1],offset[1]),resample=Image.Resampling.NEAREST).save(out/(view+".png"))
        audit[view]={"matrix":m.tolist(),"translation":t.tolist(),"max_error_px":float(err.max()),"landmarks":keys}
    (out/"alignment_audit.json").write_text(json.dumps(audit,indent=2))
if __name__=="__main__": main()
