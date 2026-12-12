"""Extract facial landmark regions from original images; reject unsupported views."""
import cv2
import numpy as np
import mediapipe as mp

REGIONS={
 "eye_left":(33,160,158,133,153,144),
 "eye_right":(362,385,387,263,373,380),
 "brow_left":(70,63,105,66,107,55,65,52,53,46),
 "brow_right":(336,296,334,293,300,276,283,282,295,285),
 "nose":(168,193,122,196,3,51,45,220,115,48,64,98,97,2,326,327,294,278,344,440,275,281,248,419,351,417),
 "lips":(61,40,37,0,267,270,291,321,314,17,84,91),
 "mouth":(78,81,13,311,308,402,14,178)
}

def recognize(rgb, detector):
    h,w=rgb.shape[:2]
    result=detector.process(np.ascontiguousarray(rgb))
    if not result.multi_face_landmarks or len(result.multi_face_landmarks)!=1:
        raise ValueError("Exactly one recognizable face required")
    points=np.array([(p.x*w,p.y*h) for p in result.multi_face_landmarks[0].landmark])
    masks={}
    for name,indices in REGIONS.items():
        polygon=np.rint(points[list(indices)]).astype(np.int32)
        mask=np.zeros((h,w),np.uint8)
        cv2.fillPoly(mask,[polygon],255)
        if not mask.any():
            raise ValueError("Empty landmark region: "+name)
        masks[name]=mask
    return points,masks

def detect_views(views):
    results={}
    failures={}
    with mp.solutions.face_mesh.FaceMesh(static_image_mode=True,max_num_faces=1,refine_landmarks=True,min_detection_confidence=.7) as detector:
        for name,view in views.items():
            try:
                points,masks=recognize(view["rgb"],detector)
                results[name]={"points":points,"masks":masks,"projection":view["projection"]}
            except ValueError as exc:
                failures[name]=str(exc)
    return results,failures

def triangulate(observations,max_error=4.0):
    """Solve a shared 3D landmark from independently calibrated 2D observations."""
    if len(observations)<2:
        raise ValueError("At least two views required")
    a=np.concatenate([np.asarray(p)[:,:3] for p,xy in observations])
    b=np.concatenate([np.asarray(xy)-np.asarray(p)[:,3] for p,xy in observations])
    xyz,_,rank,_=np.linalg.lstsq(a,b,rcond=None)
    if rank<3:
        raise ValueError("Degenerate landmark geometry")
    errors=np.linalg.norm((a@xyz-b).reshape(-1,2),axis=1)
    if float(errors.max())>max_error:
        raise ValueError("Landmark reprojection error exceeds tolerance")
    return xyz,errors.tolist()

def part_inputs(results,bounds):
    output={}
    for name in REGIONS:
        if name not in bounds:
            continue
        views=[{"mask":r["masks"][name],"projection":r["projection"]} for r in results.values()]
        if len(views)>=2:
            output[name]={"views":views,"bounds":bounds[name]}
    return output
