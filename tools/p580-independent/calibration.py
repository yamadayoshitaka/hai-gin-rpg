"""Explicit orthographic calibration and conservative silhouette correction."""
import numpy as np
import cv2
from mathutils import Vector

DIRECTIONS={"front":(0,-1,0),"back":(0,1,0),"left":(1,0,0),"right":(-1,0,0),"top":(0,0,1),"bottom":(0,0,-1),"front_left":(1,-1,0),"front_right":(-1,-1,0),"back_left":(1,1,0),"back_right":(-1,1,0)}

def calibrate(name, origin_px, pixels_per_unit):
    if pixels_per_unit<=0:
        raise ValueError("Invalid calibration scale")
    d=np.asarray(DIRECTIONS[name],dtype=float)
    d/=np.linalg.norm(d)
    up=np.array([0.,0.,1.]) if abs(d[2])<.99 else np.array([0.,1.,0.])
    right=np.cross(up,d)
    right/=np.linalg.norm(right)
    up=np.cross(d,right)
    matrix=np.column_stack((np.stack((right,-up))*pixels_per_unit,np.asarray(origin_px,dtype=float)))
    validate_projection(matrix,d)
    # Source labels describe the nose direction in the image, not camera side.
    nose=np.array([0.,-1.,0.])
    if name in ("left","front_left") and matrix[0,:3]@nose>=0: raise ValueError("Left source nose direction mismatch")
    if name in ("right","front_right") and matrix[0,:3]@nose<=0: raise ValueError("Right source nose direction mismatch")
    return matrix,d

def prepare_views(cells):
    views={}
    for cell in cells:
        name=cell["direction"]
        if name in views:
            raise ValueError("Duplicate calibrated view: "+name)
        if "origin_px" not in cell or "pixels_per_unit" not in cell:
            raise ValueError("Missing shared coordinate calibration: "+name)
        matrix,direction=calibrate(name,cell["origin_px"],cell["pixels_per_unit"])
        views[name]={"projection":matrix,"direction":direction,"mask":cell["mask"],"rgb":cell["rgb"]}
    if set(views)!=set(DIRECTIONS):
        raise ValueError("Ten calibrated views required")
    return views

def propose(objects,views,report,iteration):
    """Correct projected excess only; acceptance remains governed by all-view IoU."""
    name=min(report,key=lambda k:report[k]["iou"])
    view=views[name]
    mask=view["mask"]
    matrix=np.asarray(view["projection"],dtype=float)
    _,labels=cv2.distanceTransformWithLabels((mask==0).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)
    ys,xs=np.nonzero(mask)
    if not len(xs):
        raise ValueError("Empty correction reference")
    lookup=np.zeros((int(labels.max())+1,2),dtype=float)
    lookup[labels[ys,xs]]=np.stack((xs,ys),axis=1)
    inverse=np.linalg.pinv(matrix[:,:3])
    for obj in objects:
        world=obj.matrix_world
        inv=world.inverted()
        for v in obj.data.vertices:
            p=np.asarray(tuple(world@v.co))
            uv=matrix[:,:3]@p+matrix[:,3]
            x,y=np.rint(uv).astype(int)
            if not (0<=x<mask.shape[1] and 0<=y<mask.shape[0]) or mask[y,x]:
                continue
            delta=inverse@(lookup[labels[y,x]]-uv)
            length=np.linalg.norm(delta)
            if length>0:
                delta*=min(.25,.0005/length)
                v.co=inv@Vector(p+delta)
        obj.data.update()


def validate_projection(p,d):
    p=np.asarray(p); d=np.asarray(d)
    a,b=p[:,:3]
    scale=np.linalg.norm(a)
    if not np.isfinite(p).all() or scale<=0 or abs(np.linalg.norm(b)/scale-1)>1e-6:
        raise ValueError("Invalid projection scale")
    if abs(a@d)/scale>1e-6 or abs(b@d)/scale>1e-6 or abs(a@b)/scale**2>1e-6:
        raise ValueError("Invalid projection axes")
    if abs(d[2])<.99 and b[2]>=0:
        raise ValueError("Image vertical axis inverted")
    if np.dot(np.cross(a,-b),d)<=0: raise ValueError("Mirrored camera basis")
    return True
