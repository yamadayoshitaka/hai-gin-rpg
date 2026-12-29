"""Read-only nose-anchored similarity registration for diagnostic images.
Eyes specify one uniform scale and rotation; nose is the translation anchor.
No per-part warp and no mannequin/material changes. Manual points must be
identified as approximate and cannot be used as a formal similarity score.
"""
import argparse,json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

def alignment(ref, candidate):
    a=np.asarray(ref,float);b=np.asarray(candidate,float)
    if a.shape!=(3,2) or b.shape!=(3,2) or not np.isfinite(a).all() or not np.isfinite(b).all():
        raise ValueError('Expected finite left eye/right eye/nose points')
    x=a[1]-a[0];y=b[1]-b[0]
    nx=np.linalg.norm(x);ny=np.linalg.norm(y)
    if min(nx,ny)<24:raise ValueError('Eye baseline too short')
    theta=np.arctan2(x[1],x[0])-np.arctan2(y[1],y[0])
    s=nx/ny;c=np.cos(theta);d=np.sin(theta)
    A=s*np.array([[c,-d],[d,c]]);t=a[2]-A@b[2]
    mapped=(A@b.T).T+t
    return A,t,mapped

def evidence(reference,render,pointfile,output,receipt):
    if Path(output).exists() or Path(receipt).exists():raise ValueError('Use fresh paths')
    p=json.loads(Path(pointfile).read_text())
    ref=Image.open(reference).convert('RGB');cand=Image.open(render).convert('RGB')
    A,t,mapped=alignment(p['reference'],p['candidate'])
    inv=np.linalg.inv(A);u=-inv@t
    warped=cand.transform(ref.size,Image.Transform.AFFINE,
        (inv[0,0],inv[0,1],u[0],inv[1,0],inv[1,1],u[1]),
        Image.Resampling.BICUBIC,fillcolor=(20,20,20))
    blend=Image.blend(ref,warped,.5)
    annotated=blend.copy();d=ImageDraw.Draw(annotated)
    for a,b in zip(p['reference'],mapped):
        x,y=a;u,v=b
        d.line((x,y,u,v),fill='yellow',width=3)
        d.ellipse((x-5,y-5,x+5,y+5),outline='lime',width=3)
        d.ellipse((u-5,v-5,u+5,v+5),outline='red',width=3)
    # Diagnostics: separate images; not a rendering or UV projection.
    w=540;h=round(ref.height*w/ref.width);label_h=24
    canvas=Image.new('RGB',(w*4,h+label_h),'#1b1e22');d=ImageDraw.Draw(canvas)
    for i,(im,name) in enumerate(zip((ref,warped,blend,annotated),
       ('REFERENCE','V7 REAL GLB / NOSE ALIGNED','50% OVERLAY','MANUAL ANCHORS / APPROXIMATE'))):
        canvas.paste(im.resize((w,h),Image.Resampling.LANCZOS),(i*w,label_h))
        d.text((i*w+8,6),name,fill='white')
    canvas.save(output)
    r={'reference_points':p['reference'],'candidate_points':p['candidate'],'mapped_candidate':mapped.tolist(),
       'matrix':A.tolist(),'translation':t.tolist(),'scale':float(np.linalg.norm(A[:,0])),
       'reference_nose_alignment_error_px':float(np.linalg.norm(mapped[2]-p['reference'][2])),
       'point_origin':p['point_origin'],'formal_similarity_score':None,'regression_started':False,
       'method':'2D nose anchor / eye-axis scale and rotation; no stretch, no part warp'}
    Path(receipt).write_text(json.dumps(r,indent=2));return r

if __name__=='__main__':
    a=argparse.ArgumentParser()
    for k in ('reference','render','pointfile','output','receipt'):a.add_argument(k)
    print(json.dumps(evidence(**vars(a.parse_args())),indent=2))
