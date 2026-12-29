"""One measured frontal projection proposal from manually supplied visible anchors.
No original texture is copied. Unknown depth is not fit. A proposal is not
automatically accepted: render the exported GLB and compare under fixed material.
"""
import argparse,json
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from scipy.optimize import lsq_linear
from local_mannequin_v5 import Model,effective,kernel,part_field,candidate_ids,AXES
def fit(neutral,prior,master_path,points_path,out,report,trust=.28):
    if not 0<trust<=1:raise ValueError("Invalid trust region")
    master=json.loads(Path(master_path).read_text());data=json.loads(Path(points_path).read_text())
    prev=Model(prior);base=Model(neutral);n="ContinuousBody"; v=effective(prev,n); raw=base.v[n]
    scale=data["scale_m"];cx,cy=data["center_m"];size=data["size_px"]
    projected=np.column_stack(((v[:,0]-cx)*size/scale+size/2,(cy-v[:,1])*size/scale+size/2))
    front=np.flatnonzero((v[:,1]>1.4)&(v[:,2]>.085));tree=cKDTree(projected[front])
    anchors=[];observations=[]
    for a in data["points"]:
        ds,ix=tree.query(a["prior_px"],k=8);ds=np.atleast_1d(ds);ix=np.atleast_1d(ix)
        ids=front[ix];valid=ds<=min(ds)+2.0
        # nearest visible skin, prefer the front of a projected overlap.
        j=ids[valid][np.argmax(v[ids[valid],2])]
        anchors.append((a,j));observations.extend(np.array(a["target_px"])-a["prior_px"])
    npts=len(anchors);axes=[];columns=[];bounds=[]
    allids=list(candidate_ids(master,front_only=True))
    for k in allids:
        col=np.zeros((npts,2))
        if k in master["local_shape_controls"]:
            s=master["local_shape_controls"][k]
            if s["mesh"]!=n:continue
            for i,(a,j) in enumerate(anchors):
                if s["group"] not in a["groups"]:continue
                w=kernel(np.linalg.norm(raw[j]-s["center"])/s["radius"])
                col[i,s["axis"]]=w*s["amplitude"]*size/scale*(1 if s["axis"]==0 else -1)
            lim=trust
        else:
            s=master["part_controls"][k]
            p=master["part_frames"][s["part"]]
            if p["mesh"]!=n:continue
            lim=s["max"]*trust
            settings={op:np.zeros(3) for op in ("translate","rotate","scale","pivot")}
            settings[s["operation"]][s["axis"]]=lim
            move=part_field(base,p,settings)
            for i,(a,j) in enumerate(anchors):
                if s["part"] not in a["groups"]:continue
                col[i]=move[j,:2]*[size/scale,-size/scale]
            # normalized fit variable [-1,1], actual limit applied afterwards
        if k in master["local_shape_controls"]:col*=lim
        if np.linalg.norm(col)>.01:axes.append(k);columns.append(col.ravel());bounds.append(lim)
    if not columns:raise ValueError("No visible projection response")
    A=np.stack(columns,axis=1);y=np.asarray(observations)
    # ridge regularization avoids a large set of extreme, equivalent controls.
    reg=.40; M=np.vstack((A,reg*np.eye(len(axes))));target=np.r_[y,np.zeros(len(axes))]
    sol=lsq_linear(M,target,bounds=(-1,1),lsmr_tol="auto",max_iter=100)
    if not sol.success:raise ValueError("Solver failure "+sol.message)
    profile={k:float(q*b) for k,q,b in zip(axes,sol.x,bounds) if abs(q)>.02}
    pred=A@sol.x
    r={"role":"manual-visible-anchor initial projection proposal, not calibrated likeness","trust_fraction":trust,"anchors":len(anchors),"eligible_master_ids":len(allids),"nonzero_response_columns":len(axes),"active_profile_controls":len(profile),"initial_point_residual_rms_px":float(np.sqrt(np.mean(y*y))),"linearized_predicted_rms_px":float(np.sqrt(np.mean((pred-y)**2))),"predicted_not_measured":True,"approved":False,"points":[{"label":a["label"],"vertex":int(j),"prior_px":a["prior_px"],"target_px":a["target_px"]} for a,j in anchors]}
    Path(out).write_text(json.dumps(profile,indent=2));Path(report).write_text(json.dumps(r,indent=2));return r
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("neutral","prior","master","points","output","report"):p.add_argument(k)
    p.add_argument("--trust",type=float,default=.28);a=p.parse_args()
    print(json.dumps(fit(a.neutral,a.prior,a.master,a.points,a.output,a.report,a.trust),indent=2))
