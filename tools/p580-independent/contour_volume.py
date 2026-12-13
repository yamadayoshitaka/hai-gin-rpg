"""Source contour constrained local volumetric reconstruction in Blender."""
import bpy
import cv2
import numpy as np
from scipy.ndimage import gaussian_filter, distance_transform_edt, map_coordinates, binary_fill_holes, label
from scipy.interpolate import splprep, splev
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from geometry import surface
from regression import project

def rebuild(obj,views,out):
    xyz=np.array([tuple(v.co) for v in obj.data.vertices])
    lo=xyz.min(0); span=np.maximum(np.ptp(xyz,axis=0),1e-8)
    axes=[np.linspace(lo[i]-.008,lo[i]+span[i]+.008,n) for i,n in enumerate((160,160,192))]
    shape=tuple(map(len,axes))
    fields=[]; refs={}
    for name,v in views.items():
        if name in ("top","bottom"): continue
        m=v["raw_mask"]>0; p=v["projection"]; scale=np.linalg.norm(p[0,:3])
        contours,_=cv2.findContours(m.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
        if not contours: continue
        c=max(contours,key=cv2.contourArea)[:,0,:].astype(float)
        if len(c)<20: continue
        # Fit periodic source curve in physical units; remove narrow segmentation spikes.
        c=np.vstack((c,c[0]))
        tck,_=splprep(c.T,s=len(c)*(scale*.0012)**2,per=True)
        curve=np.array(splev(np.linspace(0,1,max(1024,len(c)),endpoint=False),tck)).T
        clean=np.zeros(m.shape,np.uint8)
        cv2.fillPoly(clean,[np.rint(curve).astype(np.int32)],1)
        clean=clean>0
        sdf=(distance_transform_edt(clean)-distance_transform_edt(~clean)).astype(np.float32)/scale
        f=np.empty(shape,np.float32)
        for i in range(0,shape[0],8):
            pts=np.stack(np.meshgrid(axes[0][i:i+8],axes[1],axes[2],indexing="ij"),-1)
            uv=pts@p[:,:3].T+p[:,3]
            f[i:i+8]=map_coordinates(sdf,[uv[...,1],uv[...,0]],order=1,mode="constant",cval=-.1)
        fields.append(f); refs[name]=(clean,p)
    if len(fields)<4: return obj,{"status":"blocked","reason":"insufficient contours"}
    # Strict intersection of independently fitted contours, with subvoxel rounding.
    target=gaussian_filter(np.minimum.reduce(fields),1.1)
    del fields
    tree=BVHTree.FromObject(obj,bpy.context.evaluated_depsgraph_get())
    old=np.zeros(shape,bool)
    for i,x in enumerate(axes[0]):
        for j,y in enumerate(axes[1]):
            z=float(axes[2][0]); hits=[]
            for _ in range(24):
                loc,_,_,_=tree.ray_cast(Vector((x,y,z)),Vector((0,0,1)))
                if loc is None: break
                hits.append(loc.z); z=loc.z+1e-6
            for a,b in zip(hits[::2],hits[1::2]): old[i,j]|=(axes[2]>=a)&(axes[2]<=b)
    spacing=[a[1]-a[0] for a in axes]
    old_sdf=(distance_transform_edt(old,sampling=spacing)-distance_transform_edt(~old,sampling=spacing)).astype(np.float32)
    z=(axes[2]-lo[2])/span[2]; y=(axes[1]-lo[1])/span[1]
    jaw=np.clip((.48-z)/.09,0,1)*np.clip((z-.035)/.06,0,1)
    crown=np.clip((z-.63)/.13,0,1)
    rear=np.clip((y-.65)/.18,0,1)[None,:,None]*np.clip((z-.35)/.15,0,1)[None,None,:]
    w=np.maximum(np.maximum(jaw,crown)[None,None,:],rear)
    w=w*w*(3-2*w)
    solid=binary_fill_holes(gaussian_filter(old_sdf*(1-w)+target*w,1.0)>=0)
    labs,n=label(solid)
    if not n: return obj,{"status":"blocked","reason":"empty reconstruction"}
    counts=np.bincount(labs.ravel()); counts[0]=0
    candidate=surface("Source_curve_rebuilt_head",labs==counts.argmax(),axes)
    bpy.context.view_layer.objects.active=candidate
    mod=candidate.modifiers.new("Review topology","DECIMATE"); mod.ratio=min(1.,30000/max(1,len(candidate.data.polygons)))
    bpy.ops.object.modifier_apply(modifier=mod.name)
    report={}
    for name,(m,p) in refs.items():
        ratio=min(1.,1024/max(m.shape))
        m=cv2.resize(m.astype(np.uint8),(round(m.shape[1]*ratio),round(m.shape[0]*ratio)),interpolation=cv2.INTER_NEAREST)>0
        p=p*ratio
        before=project([obj],p,m.shape)>0; after=project([candidate],p,m.shape)>0
        z=(np.arange(m.shape[0])[:,None]-p[1,3])/p[1,2]
        report[name]={}
        for region,roi in {"jaw":(z>lo[2]+.035*span[2])&(z<lo[2]+.48*span[2]),"crown":z>lo[2]+.63*span[2]}.items():
            def score(t): return float(np.count_nonzero(t&m&roi)/max(1,np.count_nonzero((t|m)&roi)))
            report[name][region]={"before":score(before),"after":score(after)}
        img=np.full((*m.shape,3),235,np.uint8); img[m&after]=170; img[m&~after]=[255,80,40]; img[after&~m]=[40,40,255]
        cv2.imwrite(str(out/f"curve_{name}_difference.jpg"),img)
    bpy.data.objects.remove(obj,do_unlink=True)
    for poly in candidate.data.polygons: poly.use_smooth=True
    return candidate,{"status":"review_candidate","scores":report,"verified":False}
