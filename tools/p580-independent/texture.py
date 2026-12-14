"""Bake source photographs into a Blender UV atlas without legacy assets."""
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def unwrap(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active=obj
    bpy.ops.object.mode_set(mode="EDIT")
    try:
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(island_margin=0.02)
    finally:
        bpy.ops.object.mode_set(mode="OBJECT")

def bake(obj, views, size=4096, unlit=False):
    """Views contain RGB uint8, mask, world-to-pixel 2x4 projection, outward camera direction."""
    if not views:
        raise ValueError("No source texture views")
    mesh=obj.data
    if not mesh.uv_layers.active:
        unwrap(obj)
    mesh.calc_loop_triangles()
    uv=mesh.uv_layers.active.data
    coords=np.array([tuple(obj.matrix_world@v.co) for v in mesh.vertices])
    normals=np.array([tuple(v.normal) for v in mesh.vertices])
    tree=BVHTree.FromPolygons([Vector(v) for v in coords],[tuple(p.vertices) for p in mesh.polygons])
    atlas=np.zeros((size,size,4),np.float32)
    total=0
    occupied=np.zeros((size,size),np.uint8)
    # Compare colors only at shared visible surface samples, never whole-image averages.
    color_samples=[]
    for view in views:
        rgb=view["rgb"]; mask=view["mask"]>0
        sample=rgb[::16,::16][mask[::16,::16]]
        color_samples.append(np.median(sample,axis=0).tolist() if len(sample) else None)
    # Register sensitive facial regions to the neutral front image's actual surface hits.
    from recognition import detect_views, REGIONS
    facial={v["name"]:v for v in views if not unlit and v.get("name") in ("front","front_left","front_right")}
    detected,failures=detect_views(facial)
    anchors=[]
    if "front" in detected:
        f=detected["front"]; p=f["projection"]; d=np.asarray(facial["front"]["direction"])
        inv=np.linalg.pinv(p[:,:3])
        for region,ids in REGIONS.items():
            for idx in ids:
                q=inv@(f["points"][idx]-p[:,3])
                hit=tree.ray_cast(Vector(q+d*2),Vector(-d))[0]
                if hit is not None: anchors.append((idx,np.array(hit),region))
    registration={}
    for name,det in detected.items():
        if name=="front" or len(anchors)<6: continue
        p=det["projection"]; xyz=np.array([a[1] for a in anchors])
        pred=xyz@p[:,:3].T+p[:,3]
        target=det["points"][[a[0] for a in anchors]]
        delta=target-pred
        scale=np.linalg.norm(p[0,:3])
        keep=np.linalg.norm(delta,axis=1)<scale*.025
        if keep.sum()>=6:
            registration[name]=(pred[keep],delta[keep],scale)
    skin=np.median(np.asarray([c for c in color_samples if c is not None]),axis=0)/255
    offsets={v.get("name",""):np.clip(skin-np.asarray(c)/255,-.10,.10) for v,c in zip(views,color_samples) if c is not None}
    # Sample local skin from the side originals; smooth only the mandibular underside.
    import cv2
    jaw_sources=[]
    for v in views:
        if v.get("name") not in ("left","right","front_left","front_right"): continue
        m=(v["mask"]>0).astype(np.float32)
        rgb=v["rgb"].astype(np.float32)/255
        sigma=max(2.,np.linalg.norm(v["projection"][0,:3])*.008)
        den=cv2.GaussianBlur(m,(0,0),sigma)
        smooth_rgb=cv2.GaussianBlur(rgb*m[:,:,None],(0,0),sigma)/np.maximum(den[:,:,None],1e-6)
        jaw_sources.append((v,smooth_rgb,den))
    # Neck cut and underside are skin, never a second projected face.
    zlo,zhi=coords[:,2].min(),coords[:,2].max()
    for tri in mesh.loop_triangles:
        xy=np.array([tuple(uv[i].uv) for i in tri.loops])*size-.5
        lo=np.maximum(np.floor(xy.min(axis=0)).astype(int),0)
        hi=np.minimum(np.ceil(xy.max(axis=0)).astype(int),size-1)
        if np.any(hi<lo):
            continue
        mat=np.stack([xy[1]-xy[0],xy[2]-xy[0]],axis=1)
        if abs(np.linalg.det(mat))<1e-10:
            continue
        xx,yy=np.meshgrid(np.arange(lo[0],hi[0]+1),np.arange(lo[1],hi[1]+1))
        pixels=np.stack([xx.ravel(),yy.ravel()],axis=1)
        ab=(pixels-xy[0])@np.linalg.inv(mat).T
        valid=(ab>=-1e-6).all(axis=1)&(ab.sum(axis=1)<=1+1e-6)
        pixels=pixels[valid]; ab=ab[valid]
        if not len(pixels):
            continue
        total+=len(pixels)
        occupied[pixels[:,1],pixels[:,0]]=1
        vertices=coords[list(tri.vertices)]
        points=vertices[0]+ab@(vertices[1:]-vertices[0])
        normal=np.cross(vertices[1]-vertices[0],vertices[2]-vertices[0])
        norm=np.linalg.norm(normal)
        if norm<1e-12:
            continue
        normal/=norm
        ns=normals[list(tri.vertices)]
        smooth=ns[0]+ab@(ns[1:]-ns[0])
        smooth/=np.maximum(np.linalg.norm(smooth,axis=1)[:,None],1e-9)
        sums=np.zeros((len(points),3)); weights=np.zeros(len(points))
        # Front facial detail has one authoritative source, not averaged duplicate eyes/lips.
        protected=np.zeros(len(points),dtype=float)
        if anchors:
            for _,a,_ in anchors:
                protected=np.maximum(protected,np.exp(-.5*(np.linalg.norm(points-a,axis=1)/.005)**2))
        for view in views:
            direction=np.asarray(view["direction"],dtype=float)
            direction/=np.linalg.norm(direction)
            weight=np.maximum(0,smooth@direction)**2
            # Vertical reference photographs are oblique and must not paint the neck or scalp.
            if not unlit and view.get("name") in ("top","bottom"): continue
            # Front facial pixels must never wrap onto the rear half of the head.
            if not unlit and view.get("name") in ("front","front_left","front_right"):
                weight[points[:,1]>np.median(coords[:,1])]=0
            if not np.any(weight>1e-5): continue
            projection=np.asarray(view["projection"])
            rgb=view["rgb"]; mask=view["mask"]
            name=view.get("name","")
            if name!="front":
                weight*=1-.97*protected
            # Assign lateral ear/temple texels to the matching profile only.
            # Prevent oblique and frontal ear images from appearing on the cheek.
            mid=(coords.min(0)+coords.max(0))/2
            span=np.maximum(np.ptp(coords,axis=0),1e-8)
            lateral=np.clip((np.abs(points[:,0]-mid[0])/span[0]-.24)/.12,0,1)
            ear_band=np.clip((points[:,2]-coords[:,2].min())/span[2]-.32,0,.12)/.12
            ear_band*=np.clip((.76-(points[:,2]-coords[:,2].min())/span[2])/.12,0,1)
            ear_zone=lateral*ear_band
            matching=((points[:,0]-mid[0])*direction[0]>0) & (abs(direction[0])>.9)
            if not unlit: weight*=1-ear_zone*(~matching)*.98
            projected=points@projection[:,:3].T+projection[:,3]
            if name in registration:
                centers,delta,scale=registration[name]
                dist=np.linalg.norm(projected[:,None,:]-centers[None,:,:],axis=2)
                influence=np.exp(-.5*(dist/max(scale*.012,1))**2)
                projected+=influence@delta/np.maximum(influence.sum(axis=1)[:,None],1.)
            px=np.rint(projected).astype(int)
            x,y=px.T
            ids=np.flatnonzero((x>=0)&(y>=0)&(x<rgb.shape[1])&(y<rgb.shape[0]))
            ids=ids[(mask[y[ids],x[ids]]>0)&(weight[ids]>1e-5)]
            for i in ids:
                ray=Vector(direction)
                hit=tree.ray_cast(Vector(points[i])+ray*1e-5,ray)
                if hit[0] is not None:
                    continue
                sums[i]+=np.clip(rgb[y[i],x[i],:3]/255+(0 if unlit else offsets.get(name,0))*(1-protected[i]),0,1)*weight[i]
                weights[i]+=weight[i]
        underside=np.clip((-smooth[:,2]-.25)/.5,0,1)
        neck=np.clip((zlo+.10*(zhi-zlo)-points[:,2])/max(.06*(zhi-zlo),1e-8),0,1)
        blend=np.zeros(len(points)) if unlit else np.maximum(underside,neck)
        local=np.zeros_like(sums); lw=np.zeros(len(points))
        for v,rgb,den in jaw_sources:
            p=v["projection"]; xyj=np.rint(points@p[:,:3].T+p[:,3]).astype(int)
            jx,jy=xyj.T
            ids=np.flatnonzero((jx>=0)&(jy>=0)&(jx<rgb.shape[1])&(jy<rgb.shape[0])&(blend>0))
            ids=ids[den[jy[ids],jx[ids]]>.5]
            wt=np.maximum(0,smooth[ids]@np.asarray(v["direction"]))+.05
            local[ids]+=rgb[jy[ids],jx[ids]]*wt[:,None]; lw[ids]+=wt
        jaw_color=np.tile(skin,(len(points),1))
        has=lw>0
        jaw_color[has]=local[has]/lw[has,None]
        good=(weights>0)|(blend>.5)
        base_color=np.tile(skin,(len(points),1))
        has=weights>0
        base_color[has]=sums[has]/weights[has,None]
        x,y=pixels[good].T
        atlas[y,x,:3]=base_color[good]*(1-blend[good,None])+jaw_color[good]*blend[good,None]
        atlas[y,x,3]=1
    coverage=float(np.count_nonzero((atlas[:,:,3]>0)&(occupied>0))/max(np.count_nonzero(occupied),1))
    # Extend valid texels into UV gutters without counting padding as source coverage.
    import cv2
    valid=(atlas[:,:,3]>0).astype(np.uint8)
    missing=(occupied>0)&(valid==0)
    if missing.any() and valid.any():
        from scipy.ndimage import distance_transform_edt
        # Never copy arbitrary facial pixels across unrelated UV islands.
        skin=np.median(np.asarray([c for c in color_samples if c is not None]),axis=0)/255
        if unlit:
            _,nearest=distance_transform_edt(valid==0,return_indices=True)
            atlas[missing,:3]=atlas[nearest[0][missing],nearest[1][missing],:3]
        else:
            atlas[missing,:3]=skin
        atlas[missing,3]=1
    valid=(atlas[:,:,3]>0).astype(np.uint8)
    padded=valid.copy()
    kernel=np.ones((3,3),np.uint8)
    for _ in range(8):
        expanded=cv2.dilate(padded,kernel)
        new=(expanded>0)&(padded==0)
        if not new.any():
            break
        count=cv2.filter2D(padded.astype(np.float32),-1,kernel.astype(np.float32))
        for channel in range(3):
            sums=cv2.filter2D(atlas[:,:,channel]*padded,-1,kernel.astype(np.float32))
            atlas[:,:,channel][new]=sums[new]/count[new]
        padded=expanded
    atlas[:,:,3]=padded
    image=bpy.data.images.new(obj.name+"_atlas",width=size,height=size,alpha=True)
    image.pixels.foreach_set(atlas.ravel())
    image.update()
    image.pack()
    material=bpy.data.materials.new(obj.name+"_source")
    material.use_nodes=True
    nodes=material.node_tree.nodes
    links=material.node_tree.links
    tex=nodes.new("ShaderNodeTexImage")
    tex.image=image
    shader=nodes.get("Principled BSDF")
    if unlit:
        emission=nodes.new("ShaderNodeEmission")
        bsdf=nodes.get("Principled BSDF")
        links.new(tex.outputs["Color"],bsdf.inputs["Base Color"])
        links.new(tex.outputs["Color"],bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value=1.0
        links.new(bsdf.outputs[0],nodes.get("Material Output").inputs["Surface"])
    else:
        links.new(tex.outputs["Color"],shader.inputs["Base Color"])
    obj.data.materials.clear()
    obj.data.materials.append(material)
    return {"coverage":coverage,"filled_missing_texels":int(missing.sum()),"atlas_size":size,"unlit":unlit,"gutter_pixels":8,"color_seam_verified":False,"source_color_medians":color_samples,
            "landmark_registration_views":list(registration),"landmark_surface_hits":len(anchors),"landmark_detection_failures":failures,"releaseApproved":False}
