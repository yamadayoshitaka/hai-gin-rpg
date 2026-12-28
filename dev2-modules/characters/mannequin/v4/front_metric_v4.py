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
    """Three panels: actual reference, similarity-aligned actual render overlay, point errors."""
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
    panel=Image.new("RGB",(im.width*3,im.height))
    for i,img in enumerate((im,blended,annotated)):panel.paste(img,(i*im.width,0))
    panel.save(destination)
