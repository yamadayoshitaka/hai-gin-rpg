"""Actual triangle UV rasterization with independent hair-object UV tiles.
Blender BVH source-view visibility and barycentric surface interpolation.
"""
import bpy, numpy as np, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy import ndimage as ndi
from p334_texture import uv_coords

def pack_hair_uv(objects,budget):
    # Each object gets a disjoint tile. Smart projection splits internal folds/islands.
    cols=int(math.ceil(math.sqrt(len(objects))));rows=int(math.ceil(len(objects)/cols));audit=[]
    for i,ob in enumerate(objects):
        budget()
        bpy.ops.object.select_all(action="DESELECT");ob.select_set(True);bpy.context.view_layer.objects.active=ob
        bpy.ops.object.mode_set(mode="EDIT");bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(66),island_margin=.025)
        bpy.ops.object.mode_set(mode="OBJECT")
        layer=ob.data.uv_layers.active
        if layer is None:raise RuntimeError("missing hair UV "+ob.name)
        # Reserve gutters at the atlas tile boundary.
        x=i%cols;y=i//cols;pad=.022
        for l in layer.data:
            u,v=l.uv;l.uv=((x+pad+(1-2*pad)*u)/cols,(y+pad+(1-2*pad)*v)/rows)
        audit.append({"object":ob.name,"tile":[x,y],"grid":[cols,rows],"loops":len(layer.data)})
    return audit

def triangles(objects,prefix):
    xyz=[];norm=[];uv=[];allverts=[];allfaces=[];offset=0
    for ob in objects:
        me=ob.data;me.update();me.calc_loop_triangles()
        v=np.array([tuple(q.co) for q in me.vertices],np.float32);n=np.array([tuple(q.normal) for q in me.vertices],np.float32)
        ids=np.array([tuple(t.vertices) for t in me.loop_triangles],np.int32)
        if prefix=="bald_":
            u=uv_coords(v)[ids].astype(np.float32)
            split=np.ptp(u[:,:,0],axis=1)>.5
            u[:,:,0]+=((u[:,:,0]<.5)&split[:,None])
        else:
            layer=me.uv_layers.active
            q=np.array([tuple(l.uv) for l in layer.data],np.float32)
            u=q[np.array([tuple(t.loops) for t in me.loop_triangles],np.int32)]
        xyz.append(v[ids]);norm.append(n[ids]);uv.append(u)
        allverts.extend(v.tolist());allfaces.extend((ids+offset).tolist());offset+=len(v)
    return np.concatenate(xyz),np.concatenate(norm),np.concatenate(uv),BVHTree.FromPolygons(allverts,allfaces,all_triangles=True)

def source_depth(tree,c):
    h,w=c["mask"].shape;cam=np.asarray(c["cam"]);right=np.asarray(c["right"])
    zbuf=np.full((h,w),-np.inf,np.float32);ys,xs=np.nonzero(c["mask"])
    for y,x in zip(ys,xs):
        q=right*((x-c["cx"])/c["ppu"])+np.array([0,0,2-(y-c["top"]+.5)/c["ppu"]])
        loc,_,_,_=tree.ray_cast(Vector(q+cam*6),Vector(-cam),12)
        if loc is not None:zbuf[y,x]=np.dot(loc,cam)
    return ndi.maximum_filter(zbuf,size=3)

def raster(objects,prefix,W,budget):
    pos,norm,uv,tree=triangles(objects,prefix)
    # Store triangle index and two barycentric weights for each actual UV texel.
    ix=np.full((W,W),-1,np.int32);ab=np.zeros((W,W,2),np.float32)
    overlap=0
    for i,q0 in enumerate(uv):
        if i%2048==0:budget()
        for shift in ((0,-1) if prefix=="bald_" and q0[:,0].max()>1 else (0,)):
            q=q0.copy();q[:,0]+=shift
            q[:,0]=q[:,0]*W-.5;q[:,1]=(1-q[:,1])*W-.5
            x0=max(0,int(np.ceil(q[:,0].min())));x1=min(W-1,int(np.floor(q[:,0].max())))
            y0=max(0,int(np.ceil(q[:,1].min())));y1=min(W-1,int(np.floor(q[:,1].max())))
            if x1<x0 or y1<y0:continue
            d=q[1]-q[0];e=q[2]-q[0];den=d[0]*e[1]-d[1]*e[0]
            if abs(den)<1e-8:continue
            yy,xx=np.ogrid[y0:y1+1,x0:x1+1];dx=xx-q[0,0];dy=yy-q[0,1]
            u=(dx*e[1]-dy*e[0])/den;v=(d[0]*dy-d[1]*dx)/den
            inside=(u>=-1e-5)&(v>=-1e-5)&(u+v<=1.00001)
            reg=ix[y0:y1+1,x0:x1+1];weights=ab[y0:y1+1,x0:x1+1]
            overlap+=int((inside&(reg>=0)).sum())
            # If cylindrical folds overlap, select the exterior radial surface.
            if prefix=="bald_" and np.any(inside&(reg>=0)):
                existing=np.maximum(reg,0);pold=pos[existing,0]*(1-weights[:,:,0,None]-weights[:,:,1,None])+pos[existing,1]*weights[:,:,0,None]+pos[existing,2]*weights[:,:,1,None]
                pnew=pos[i,0]+u[:,:,None]*(pos[i,1]-pos[i,0])+v[:,:,None]*(pos[i,2]-pos[i,0])
                inside &= (reg<0)|(np.sum(pnew[:,:,:2]**2,axis=2)>np.sum(pold[:,:,:2]**2,axis=2))
            reg[inside]=i;weights[:,:,0][inside]=u[inside];weights[:,:,1][inside]=v[inside]
    return pos,norm,tree,ix,ab,overlap

def interpolate_rows(pos,norm,ix,ab,y0,y1):
    ids=np.maximum(ix[y0:y1].ravel(),0);w=ab[y0:y1].reshape(-1,2);u=w[:,0,None];v=w[:,1,None]
    p=pos[ids,0]*(1-u-v)+pos[ids,1]*u+pos[ids,2]*v
    n=norm[ids,0]*(1-u-v)+norm[ids,1]*u+norm[ids,2]*v
    return p,n,ix[y0:y1].ravel()>=0
