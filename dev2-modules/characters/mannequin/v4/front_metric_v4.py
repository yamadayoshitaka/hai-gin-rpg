"""Frontal 2D shape gate. All distances use actual pixel aspect, not identity.
No score from hair, RGB similarity, or feature heuristics. Missing landmarks fail closed.
"""
import numpy as np
from PIL import Image,ImageDraw
from landmarks_v4 import POINTS,detect,LandmarkFailure

POINT_IDS = dict(POINTS, left_eye_upper_inner=158,left_eye_upper_outer=160,
    left_eye_lower_inner=153,left_eye_lower_outer=144,right_eye_upper_inner=385,
    right_eye_upper_outer=387,right_eye_lower_inner=380,right_eye_lower_outer=373,
    nose_mid=6,nose_lower=2,nose_ala_left=129,nose_ala_right=358,
    lip_upper_outer=0,lip_lower_outer=17,lip_upper_left=40,lip_upper_right=270,
    lip_lower_left=91,lip_lower_right=321,jaw_left=172,jaw_right=397,
    chin_left=149,chin_right=378,temple_left=127,temple_right=356)
# Avoid counting duplicate anatomical locations twice.
del POINT_IDS["mouth_center"],POINT_IDS["temple_left"],POINT_IDS["temple_right"]
GROUPS={
    "eyes":[n for n in POINT_IDS if "eye" in n or "pupil" in n],
    "nose":[n for n in POINT_IDS if n.startswith("nose")],
    "mouth":[n for n in POINT_IDS if n.startswith(("mouth","lip"))],
    "contour":[n for n in POINT_IDS if n.startswith(("chin","cheek","face","jaw"))]}
ANCHORS=("left_eye_inner","left_eye_outer","right_eye_inner","right_eye_outer")
TARGET=.95

def read_front(path):
    with Image.open(path) as im: w,h=im.size
    pts=detect(path,POINT_IDS)
    # Equal physical pixels on both axes even for portrait vs square renders.
    p={k:np.asarray(v,dtype=float)*[w,h] for k,v in pts.items()}
    a,b,c,d=(p[k] for k in ANCHORS)
    left,right=(a+b)/2,(c+d)/2
    axis=right-left; unit=float(np.linalg.norm(axis))
    if unit<24: raise LandmarkFailure("Face too small for reliable front fitting")
    x=axis/unit; y=np.array([-x[1],x[0]])
    n=(p["nose_tip"]-(left+right)/2)/unit
    widths=[np.linalg.norm(a-b),np.linalg.norm(c-d)]
    # Conservative 2D screening, not full 3D pose estimation.
    if min(widths)<.12*unit or abs(float(n@x))>.20 or not .16<float(n@y)<1.1 or min(widths)/max(widths)<.60:
        raise LandmarkFailure("Nonfrontal/occluded face or unreliable eye landmarks")
    if abs(float(x[1]))>.34: raise LandmarkFailure("Excessive image roll")
    return p

def compare_front(ref,render,target=TARGET):
    if not 0<target<=1: raise ValueError("target out of range")
    keys=list(POINT_IDS)
    a=np.array([ref[k] for k in keys],float); b=np.array([render[k] for k in keys],float)
    if not np.isfinite(a).all() or not np.isfinite(b).all(): raise LandmarkFailure("Invalid points")
    idx=[keys.index(k) for k in ANCHORS]
    u,v=b[idx],a[idx]; um,vm=u.mean(0),v.mean(0)
    uc,vc=u-um,v-vm
    den=float((uc**2).sum())
    ipd=float(np.linalg.norm(v[:2].mean(0)-v[2:].mean(0)))
    if den<1e-8 or ipd<1e-8:raise LandmarkFailure("Degenerate anchors")
    U,_,Vt=np.linalg.svd(uc.T@vc)
    Q=U@np.diag([1.,np.linalg.det(U@Vt)])@Vt
    scale=float(np.sum((uc@Q)*vc)/den)
    if not np.isfinite(scale) or scale<=0:raise LandmarkFailure("Invalid alignment")
    aligned=(b-um)@Q*scale+vm
    err=np.linalg.norm(a-aligned,axis=1)/ipd
    per=dict(zip(keys,map(float,err)))
    groups={k:float(np.mean([per[n] for n in names])) for k,names in GROUPS.items()}
    scores={k:max(0.,1.-e) for k,e in groups.items()}
    score=min(scores.values())
    return {"score":score,"target":target,"region_scores":scores,"per_point_error":per,
            "landmark_mean":float(err.mean()),"worst_point_error":float(err.max()),
            "target_met":bool(score>=target and err.max()<=.10),
            "approved":False,"method":"min region mean agreement; max point error <= 0.10 IPD",
            "aligned_render":dict(zip(keys,aligned.tolist())),
            "alignment":{"scale":scale,"rotation":Q.tolist(),"source_center":um.tolist(),"target_center":vm.tolist()}}

def overlay(reference,render,ref,metrics,destination):
    """Separate unblended render, overlay and error evidence, with explicit labels."""
    im=Image.open(reference).convert("RGB"); other=Image.open(render).convert("RGB")
    m=metrics["alignment"]; U=np.asarray(m["rotation"]); scale=m["scale"]
    # PIL transform maps output reference pixels back into the input render.
    inv=U/scale
    t=np.asarray(m["source_center"])-inv@np.asarray(m["target_center"])
    coeff=(inv[0,0],inv[0,1],t[0],inv[1,0],inv[1,1],t[1])
    warped=other.transform(im.size,Image.Transform.AFFINE,coeff,Image.Resampling.BICUBIC)
    blended=Image.blend(im,warped,.5); annotated=blended.copy();d=ImageDraw.Draw(annotated)
    for name,point in ref.items():
        x,y=point;xx,yy=metrics["aligned_render"][name]
        d.line((x,y,xx,yy),fill="yellow",width=2)
        d.ellipse((x-3,y-3,x+3,y+3),fill="lime")
        d.ellipse((xx-3,yy-3,xx+3,yy+3),fill="red")
    # Output preserves full native proportions; no stretching/cropping.
    panel=Image.new("RGB",(im.width*4,im.height+24),"#20262d")
    label=ImageDraw.Draw(panel)
    for i,(img,name) in enumerate(zip((im,warped,blended,annotated),("REFERENCE","ACTUAL GLB - ALIGNED","50% OVERLAY - NOT GLB","LANDMARK ERRORS"))):
        panel.paste(img,(i*im.width,24))
        label.text((i*im.width+4,5),name,fill="white")
    panel.save(destination)


# Dense anatomical boundary estimates from the actual rendered image.
# These remain detector-derived proxies, not pixel segmentation or material approval.
DENSE_PATHS = {
 "left_eye": (33,160,158,133,153,144),
 "right_eye": (362,385,387,263,373,380),
 "outer_lip": (61,40,37,0,267,270,291,321,314,17,84,91),
 "inner_lip": (78,82,13,312,308,317,14,87),
 "nose": (168,6,197,195,5,4,1,2,98,97,326,327),
 "jaw": (234,93,132,58,172,136,150,149,176,148,152,377,400,378,379,365,397,288,361,323,454),
}
def read_dense(path):
    ids = {str(i): i for path in DENSE_PATHS.values() for i in path}
    # Additional local points from audited neutral anatomy, not a user JSON.
    from pathlib import Path
    import json
    anchor=Path(__file__).resolve().parent/"numeric"/"dense_surface_anchors_v4.json"
    if anchor.is_file():
        for i in json.loads(anchor.read_text())["xy_m"]:ids[i]=int(i)
    with Image.open(path) as im: w,h=im.size
    return {k:np.asarray(v,float)*[w,h] for k,v in detect(path,ids).items()}

def dense_boundary_metrics(reference, render, alignment, reference_dense=None):
    a=read_dense(reference) if reference_dense is None else reference_dense
    b=read_dense(render)
    Q=np.asarray(alignment["rotation"]); scale=alignment["scale"]
    u=np.asarray(alignment["source_center"]); v=np.asarray(alignment["target_center"])
    ipd=np.linalg.norm((a["33"]+a["133"]-a["362"]-a["263"])/2)
    if not np.isfinite(ipd) or ipd<24: raise LandmarkFailure("Invalid dense boundary scale")
    def area(x):
        return abs(float(np.sum(x[:,0]*np.roll(x[:,1],-1)-x[:,1]*np.roll(x[:,0],-1))))/2
    def turns(x,closed):
        d=np.diff(np.vstack([x[-1:],x,x[:1]]) if closed else x,axis=0)
        if np.any(np.linalg.norm(d,axis=1)<1e-6): raise LandmarkFailure("Degenerate boundary")
        t=np.arctan2(d[:,1],d[:,0]); return np.diff(t)
    result={}
    for name,path in DENSE_PATHS.items():
        x=np.array([a[str(i)] for i in path]); y=(np.array([b[str(i)] for i in path])-u)@Q*scale+v
        closed=name not in ("nose","jaw")
        e=np.linalg.norm(x-y,axis=1)/ipd
        t=turns(x,closed)-turns(y,closed)
        curvature=float(np.mean(np.abs(np.arctan2(np.sin(t),np.cos(t))))/np.pi)
        item={"boundary_mean_error_ipd":float(e.mean()),"boundary_max_error_ipd":float(e.max()),"turn_angle_error":curvature}
        if closed:
            aa,bb=area(x),area(y)
            item["area_agreement"]=min(aa,bb)/max(aa,bb) if max(aa,bb)>1e-6 else None
        result[name]=item
    axis=((a["362"]+a["263"])-(a["33"]+a["133"]))/2
    axis=axis/ipd;basis=np.array([axis,[-axis[1],axis[0]]]).T
    residual={k:((np.asarray(a[k])-((np.asarray(b[k])-u)@Q*scale+v))@basis/ipd).tolist()
              for k in a.keys() & b.keys()}
    return {"method":"dense_detector_boundary_proxy","regions":result,"local_residual_ipd":residual,"appearance_approved":False}


def pixel_edge_diagnostics(reference, render, ref_points, metric):
    """Compare actual image gradients in aligned facial ROIs, without blending.
    Diagnostic only: illumination, makeup and occlusion can change these edges.
    """
    from scipy.ndimage import gaussian_filter, sobel, distance_transform_edt
    im=Image.open(reference).convert("L")
    other=Image.open(render).convert("L")
    m=metric["alignment"]; inv=np.asarray(m["rotation"])/m["scale"]
    t=np.asarray(m["source_center"])-inv@np.asarray(m["target_center"])
    coeff=(inv[0,0],inv[0,1],t[0],inv[1,0],inv[1,1],t[1])
    warped=other.transform(im.size,Image.Transform.AFFINE,coeff,Image.Resampling.BICUBIC)
    valid=Image.new("L",other.size,255).transform(im.size,Image.Transform.AFFINE,coeff,Image.Resampling.NEAREST)
    a,b=np.asarray(im,float),np.asarray(warped,float)
    valid=np.asarray(valid)>0
    a1,a2,b1,b2=(np.asarray(ref_points[k],float) for k in ANCHORS)
    ipd=float(np.linalg.norm((a1+a2-b1-b2)/2))
    if ipd<24: raise LandmarkFailure("Invalid edge scale")
    def edges(x):
        x=gaussian_filter(x,max(.8,ipd*.005))
        return np.hypot(sobel(x,axis=0),sobel(x,axis=1))
    ga,gb=edges(a),edges(b)
    regions={}
    for group,names in GROUPS.items():
        pts=np.array([ref_points[n] for n in names]); pad=ipd*.06
        x0,y0=np.maximum(0,np.floor(pts.min(0)-pad)).astype(int)
        x1,y1=np.minimum([im.width,im.height],np.ceil(pts.max(0)+pad)).astype(int)
        sl=np.s_[y0:y1,x0:x1]
        aa,bb=ga[sl],gb[sl]
        if aa.size<64 or not valid[sl].all():
            regions[group]={"state":"unobservable"};continue
        ea=aa>=max(12.,float(np.quantile(aa,.85)))
        eb=bb>=max(12.,float(np.quantile(bb,.85)))
        if ea.sum()<8 or eb.sum()<8:
            regions[group]={"state":"insufficient_edges"};continue
        d1=distance_transform_edt(~eb)[ea];d2=distance_transform_edt(~ea)[eb]
        regions[group]={"state":"measured","symmetric_edge_error_ipd":float((d1.mean()+d2.mean())/(2*ipd)),
                        "edge_count_ratio":float(min(ea.sum(),eb.sum())/max(ea.sum(),eb.sum()))}
    return {"method":"aligned_pixel_gradient_diagnostic","regions":regions,"appearance_approved":False}


