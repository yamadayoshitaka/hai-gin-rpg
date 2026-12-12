"""Measure isolated source hair bundles without reusing existing meshes."""
import numpy as np
import cv2
from recognition import triangulate
from geometry import ribbon

def sections(mask, root, tip, count=32):
    root=np.asarray(root,dtype=float)
    tip=np.asarray(tip,dtype=float)
    axis=tip-root
    length=np.linalg.norm(axis)
    if length<2 or count<3:
        raise ValueError("Invalid bundle axis")
    axis/=length
    normal=np.array([-axis[1],axis[0]])
    y,x=np.nonzero(mask)
    points=np.column_stack((x,y))-root
    along=points@axis
    across=points@normal
    edges=[]
    for t in np.linspace(0,length,count):
        ids=np.abs(along-t)<=max(2,length/(count-1))
        if not ids.any():
            raise ValueError("Missing bundle cross section")
        a,b=np.percentile(across[ids],[1,99])
        center=root+axis*t
        edges.append((center+normal*a,center+normal*b))
    return np.asarray(edges)

def reconstruct_bundle(name, observations, thickness, count=32, max_error=8):
    if len(observations)<2:
        raise ValueError("At least two isolated calibrated bundle views required")
    samples=[]
    for view in observations:
        edge=sections(view["mask"],view["root"],view["tip"],count)
        if view.get("reverse_edges",False):
            edge=edge[:,::-1,:]
        samples.append((view["projection"],edge))
    left,right=[],[]
    errors=[]
    for i in range(count):
        for side,target in ((0,left),(1,right)):
            point,error=triangulate([(p,e[i,side]) for p,e in samples],max_error)
            target.append(point)
            errors.extend(error)
    obj=ribbon(name,left,right,thickness)
    return obj,{"max_reprojection_error":max(errors),"sections":count,
                "fixed_roots":[0,1],"movable_indices":list(range(2,2*count))}

def isolated_components(mask,min_area=64):
    n,labels,stats,_=cv2.connectedComponentsWithStats((mask>0).astype(np.uint8),8)
    return [(labels==i).astype(np.uint8)*255 for i in range(1,n)
            if stats[i,cv2.CC_STAT_AREA]>=min_area]

def ear_outline(mask):
    contours,_=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
    if len(contours)!=1:
        raise ValueError("Ear requires one isolated source outline")
    contour=contours[0][:,0,:]
    x,y,w,h=cv2.boundingRect(contours[0])
    return {"outline":contour.tolist(),"bbox":[x,y,x+w,y+h],
            "area":float(cv2.contourArea(contours[0]))}
