#!/usr/bin/env python3
"""Compare an actual V4 render with the canonical portrait; no invented landmarks.

Both images must be real. Uses FaceMesh for image landmarks, aligns rendered face
to reference by similarity transform, writes transparent overlay and metrics.
This is QA evidence, not approval or an automatic 3D identity score.
"""
import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from extract_face_landmarks import detect, ratios

ANCHORS=(33,263,1,61,291,152,234,454)
FEATURES=("nose_width_ratio","nose_length_ratio","mouth_width_ratio",
          "upper_lip_ratio","lower_lip_ratio","eye_spacing_ratio",
          "eye_height_ratio","chin_length_ratio")

def points(path, image):
    if path:
        data=json.loads(Path(path).read_text())
        data=data.get("landmarks",data)
        return {int(k):tuple(map(float,v[:2])) for k,v in data.items()}
    return detect(image)

def transform(src,dst):
    a=np.array(src,dtype=float);b=np.array(dst,dtype=float)
    ac=a-a.mean(0);bc=b-b.mean(0)
    u,s,vt=np.linalg.svd(ac.T@bc)
    d=np.eye(2)
    if np.linalg.det(u@vt)<0:d[-1,-1]=-1
    rot=u@d@vt
    scale=float(np.sum(s*np.diag(d))/np.sum(ac*ac))
    if not np.isfinite(scale) or scale<=0:raise ValueError("Invalid face alignment")
    offset=b.mean(0)-scale*a.mean(0)@rot
    return scale*rot,offset

def run(args):
    ref=Image.open(args.reference).convert("RGBA")
    render=Image.open(args.render).convert("RGBA")
    a=points(args.reference_landmarks,args.reference)
    b=points(args.render_landmarks,args.render)
    for pts in (a,b):
        if not all(k in pts for k in ANCHORS):raise ValueError("Missing required alignment landmarks")
    ra=np.array([np.array(a[k])*ref.size for k in ANCHORS])
    rb=np.array([np.array(b[k])*render.size for k in ANCHORS])
    m,t=transform(rb,ra)
    inv=np.linalg.inv(m)
    coeff=tuple(inv[0].tolist()+[-float(inv[0]@t)]+inv[1].tolist()+[-float(inv[1]@t)])
    aligned=render.transform(ref.size,Image.Transform.AFFINE,coeff,resample=Image.Resampling.BICUBIC)
    out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
    Image.blend(ref,aligned,.5).save(out/"overlay_50.png")
    aligned.save(out/"aligned_render.png")
    marks=Image.blend(ref,aligned,.5).convert("RGB")
    draw=ImageDraw.Draw(marks)
    for k in ANCHORS:
        x,y=ra[ANCHORS.index(k)]
        v=rb[ANCHORS.index(k)]@m+t
        draw.line((x,y,float(v[0]),float(v[1])),fill=(255,220,0),width=2)
        for px,py,color in ((x,y,(0,255,100)),(v[0],v[1],(255,50,50))):
            draw.ellipse((px-3,py-3,px+3,py+3),fill=color)
    marks.save(out/"landmark_residuals.png")
    ar=ratios(a);br=ratios(b)
    error={k:{"reference":ar[k],"render":br[k],"delta":br[k]-ar[k]} for k in FEATURES}
    residual=float(np.sqrt(np.mean(np.sum((rb@m+t-ra)**2,axis=1))))
    report={"approved":False,"publicationAllowed":False,
            "method":"actual_render_2d_landmark_overlay",
            "alignment_residual_px":residual,"feature_errors":error,
            "reference":str(args.reference),"render":str(args.render),
            "limitations":["2D perspective/pose not fully controlled",
                           "Hair, skin texture, depth and likeness require human review",
                           "No synthetic landmarks or automatic approval"]}
    (out/"overlay_report.json").write_text(json.dumps(report,indent=2)+"\n")
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--reference",required=True)
    p.add_argument("--render",required=True)
    p.add_argument("--out",required=True)
    p.add_argument("--reference-landmarks")
    p.add_argument("--render-landmarks")
    print(json.dumps(run(p.parse_args()),indent=2))
