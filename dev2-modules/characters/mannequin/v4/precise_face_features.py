"""Independent, observed-only supplemental frontal features.
MediaPipe's iris/brow landmarks are estimates, not pixel segmentation or
evidence for hidden ear/neck/depth/hair. Anatomical R = image left.
"""
import numpy as np
from PIL import Image
from landmarks_v4 import detect, LandmarkFailure

IDS={}
for side,ids in {
    "R":{"brow":(70,63,105,66,107,55,65,52,53,46),"iris":(468,469,470,471,472),"eye":(33,133,159,145)},
    "L":{"brow":(300,293,334,296,336,285,295,282,283,276),"iris":(473,474,475,476,477),"eye":(263,362,386,374)}
}.items():
    for region,indices in ids.items():
        for j,i in enumerate(indices):IDS[f"{side}_{region}_{j}"]=i

def observe(path):
    with Image.open(path) as im:w,h=im.size
    points={k:np.asarray(v)*[w,h] for k,v in detect(path,IDS).items()}
    eye={s:np.stack([points[f"{s}_eye_{i}"] for i in range(4)]) for s in "RL"}
    centers={s:eye[s][:2].mean(0) for s in "RL"}
    x=centers["L"]-centers["R"];ipd=np.linalg.norm(x)
    if ipd<24:raise LandmarkFailure("Too small supplemental landmarks")
    x=x/ipd;y=np.array([-x[1],x[0]])
    result={}
    for s in "RL":
        brow=np.stack([points[f"{s}_brow_{i}"] for i in range(10)])
        iris=np.stack([points[f"{s}_iris_{i}"] for i in range(5)])
        b=(brow-centers[s])@np.stack([x,y],axis=1)/ipd
        e=(iris-centers[s])@np.stack([x,y],axis=1)/ipd
        span=float(np.ptp(b[:,0]));radius=float(np.mean(np.linalg.norm(e[1:]-e[0],axis=1)))
        # Low confidence geometry is never treated as an image observation.
        if not (.18<span<.95 and .025<radius<.20):
            raise LandmarkFailure("Unreliable brow or iris geometry")
        result[s]={"brow_height":float(-b[:,1].mean()),"brow_width":span,
          "brow_arch":float(np.ptp(b[:5,1])),"brow_thickness":float(np.mean(np.abs(b[:5,1]-b[5:,1]))),
          "brow_horizontal":float(b[:,0].mean()),"iris_radius":radius,
          "iris_x":float(e[0,0]),"iris_z":float(-e[0,1])}
    return result

def compare(reference,actual):
    errors={s:{k:abs(v-actual[s][k]) for k,v in reference[s].items()} for s in "RL"}
    return {"state":"measured_landmark_proxy","errors_ipd":errors,
            "mean_error_ipd":float(np.mean([v for q in errors.values() for v in q.values()])),
            "not_measured":["pupil_size","lashes_density","ear_occluded","neck_depth","hairline","skin_texture"]}

def propose(reference,actual,defs):
    """Bounded initial hypotheses, subsequently rendered and compared.
    Never infer depth, occluded ear/neck, hair or true pupil diameter."""
    values={}
    for s in "RL":
        a,b=reference[s],actual[s]
        for field,span in (("height",.12),("width",.18),("arch",.10),("thickness",.06),("horizontal",.12)):
            key=f"brow_{s}_{field}"
            if key in defs:
                d=defs[key];v=(a["brow_"+field]-b["brow_"+field])/span
                if abs(v)>.08:values[key]=float(np.clip(v,d["min"],d["max"]))
        k="iris_scale_"+s
        if k in defs:
            d=defs[k];v=a["iris_radius"]/max(b["iris_radius"],1e-6)
            if abs(v-1)>.05:values[k]=float(np.clip(v,d["min"],d["max"]))
    return values
