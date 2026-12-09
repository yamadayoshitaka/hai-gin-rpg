"""P453 generic contour-first hair reconstruction inside Blender.
Smooth closed spline contours -> continuous multi-view implicit surface ->
bounded tessellation -> source texture -> components / uncovered fine cards.
Orthogonal images are not enough to recover exact hidden hair depth.
"""
import bpy, math, json
import numpy as np
import cv2
from scipy import ndimage as ndi
from scipy.interpolate import splprep,splev
from skimage.measure import marching_cubes
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image,ImageDraw

def spline_mask(m):
    # 4K is a processing resolution, not a claim of extra native detail.
    h,w=m.shape;scale=4096/max(h,w)
    W,H=max(1,round(w*scale)),max(1,round(h*scale))
    up=cv2.resize(np.uint8(m)*255,(W,H),interpolation=cv2.INTER_CUBIC)
    contours,hierarchy=cv2.findContours(np.uint8(up>=128),cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE)
    out=np.zeros((H,W),np.uint8);used=0
    if hierarchy is None:return m.copy(),0,(W,H)
    hierarchy=hierarchy[0]
    for i,c in enumerate(contours):
        if hierarchy[i,3]>=0:continue
        if len(c)<5 or cv2.contourArea(c)<max(12,scale*scale*3):continue
        # Preserve fine elongated strands; smooth in native-pixel units.
        for j in [i]+[k for k,t in enumerate(hierarchy) if t[3]==i]:
            p=contours[j][:,0,:].astype(float)
            if len(p)<5:continue
            step=max(1,int(scale*1.8));p=p[::step]
            if len(p)<5:continue
            p=np.vstack((p,p[0]))
            try:
                tck,_=splprep(p.T,s=len(p)*(.5*scale)**2,per=True,k=3)
                q=np.column_stack(splev(np.linspace(0,1,max(24,len(p)*3)),tck))
            except (ValueError,TypeError):q=p
            q=np.rint(q).astype(np.int32)
            cv2.fillPoly(out,[q],255 if j==i else 0)
            used+=1
    down=cv2.resize(out,(w,h),interpolation=cv2.INTER_AREA)>=100
    # A missing thin source trace is not discarded simply by smoothing.
    # Retain long narrow source traces lost by interpolation, not isolated dots.
    lost=m&~down
    lab,num=ndi.label(lost,structure=np.ones((3,3),int))
    for sl in ndi.find_objects(lab):
        if sl is None:continue
        a,b=sl
        if max(a.stop-a.start,b.stop-b.start)>=max(5,round(min(h,w)*.012)):
            down[sl]|=lost[sl]
    return down,used,(W,H)

def build(scene,skin,parts,records,sources,original_sources,head,tree,H,z0,mid,O,A,rgbmat,coords,sample,add_card,bow,raw,montage,save,config=None,feedback=None):
    config=config or {};feedback=feedback or {}
    import runpy
    helper=runpy.run_path('tools/face-reconstruction/p455_mesh_rebuild.py')
    sources=helper['clean_sources'](sources,A)
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get();ev=skin.evaluated_get(dg);hm=ev.to_mesh()
    try:
        hm.calc_loop_triangles();headtri=np.array([tuple(t.vertices) for t in hm.loop_triangles],int)
    finally:ev.to_mesh_clear()
    order=("front","left90","right90","back","top","underside")
    root=np.array([mid[0],mid[1],z0+.70*H]);smooth={};fields={};fullfields={};root_pics=[];report={}
    def sdf(mask):
        return (ndi.distance_transform_edt(mask)-ndi.distance_transform_edt(~mask)).astype(np.float32)
    # Measure a root boundary on the actual scalp with forehead/temple/ear/nape
    # height priors, adjusted using source evidence, not fixed image pixels.
    roots=[]
    for a in np.linspace(0,2*np.pi,128,endpoint=False):
        sd=np.array([math.sin(a),-math.cos(a),0.]);front=max(0,math.cos(a));rear=max(0,-math.cos(a))
        low=z0+(.56+.15*front-.12*rear+config.get('root_shift',0.))*H
        candidates=[]
        for z in np.linspace(low-.025*H,low+.08*H,18):
            p=np.array([mid[0],mid[1],z])
            hit,_,_,_=tree.ray_cast(Vector(p+2*H*sd),Vector(-sd),4*H)
            if hit is None:continue
            q=np.array(hit);vals=[]
            for n,(v,d,m,rgb,pol) in sources.items():
                if pol or np.dot(d,sd)<.45:continue
                vals.append(float(sample(v,m,q[None,:],pol)[0]))
            if vals and np.mean(vals)>.45:candidates.append(q)
        if candidates:roots.append(candidates[0])
        else:
            p=np.array([mid[0],mid[1],low])
            hit,_,_,_=tree.ray_cast(Vector(p+2*H*sd),Vector(-sd),4*H)
            roots.append(np.array(hit) if hit is not None else p+sd*.25*H)
    roots=ndi.gaussian_filter1d(np.array(roots),2.,axis=0,mode="wrap")
    # Fit smooth contour fields in image plane before any polygon generation.
    for n in order:
        v,d,m,rgb,pol=sources[n]
        sm,k,res=spline_mask(m);smooth[n]=sm
        x,y=coords(v,head,pol);xy=np.rint(np.column_stack((x,y))).astype(np.int32)
        bald=np.zeros(m.shape,np.uint8)
        for t in xy[headtri]:cv2.fillConvexPoly(bald,t,1)
        # Outer volume must allow the bald head to occlude hair in opposing views.
        full=sm|bald.astype(bool)
        pixel=float(min(v["sx"],v["sy"]) if pol else v["h"])
        fields[n]=sdf(sm)/pixel
        fullfields[n]=sdf(full)/pixel
        report[n]={"spline_contours":k,"processing_resolution":list(res),"native_registered_resolution":[m.shape[1],m.shape[0]],"native_detail_increased":False}
        if not pol:
            color=np.uint8(np.clip(rgb*255,0,255));color[~m]=65
            im=Image.fromarray(color);draw=ImageDraw.Draw(im)
            rx,ry=coords(v,roots,False);p=list(zip(rx.tolist(),ry.tolist()));draw.line(p+[p[0]],fill=(40,220,120),width=2)
            root_pics.append((im,n+" measured root line (inferred)"))
    montage(root_pics,"p455_root_line_review.jpg",cols=2,cell=640)
    # Infer outer hair volume from three orthogonal silhouette pairs.
    # Opposite views are allowed to occlude each other; the source is not
    # treated as six opaque sheets. Use an implicit continuous distance field.
    bounds=[]
    for n in order:
        v,d,m,rgb,pol=sources[n];yy,xx=np.where(smooth[n])
        if len(xx)<3:continue
        if pol:
            x=(xx-v["cx"])/v["sx"];y=(v["cy"]-yy)/(v["sign"]*v["sy"])
            bounds.append((0,x.min(),x.max()));bounds.append((1,y.min(),y.max()))
        else:
            axis=int(np.argmax(abs(v["axis"][:2])))
            x=(xx-v["cx"])/v["h"]*v["axis"][axis]
            z=1-(yy-v["top"])/v["h"]
            bounds.append((axis,x.min(),x.max()));bounds.append((2,z.min(),z.max()))
    lo=head.min(axis=0);hi=head.max(axis=0)
    for ax,a,b in bounds:lo[ax]=min(lo[ax],a);hi[ax]=max(hi[ax],b)
    lo-=.035*H;hi+=.035*H
    spacing=H/144.
    dims=np.maximum(8,np.ceil((hi-lo)/spacing).astype(int)+1)
    assert np.prod(dims)<10000000,("volume exceeds bounded preview grid",dims)
    axis=[lo[i]+np.arange(dims[i])*spacing for i in range(3)]
    grid=np.stack(np.meshgrid(*axis,indexing="ij"),axis=-1)
    q=grid.reshape(-1,3)
    def lookup(n,field):
        v,d,m,rgb,pol=sources[n];x,y=coords(v,q,pol)
        return ndi.map_coordinates(field,[y,x],order=1,mode="constant",cval=-.3*H).reshape(tuple(dims))
    hp=[];fp=[]
    for a,b in (("front","back"),("left90","right90"),("top","underside")):
        hp.append(np.maximum(lookup(a,fields[a]),lookup(b,fields[b])))
        fp.append(np.maximum(lookup(a,fullfields[a]),lookup(b,fullfields[b])))
    # Two independent axes of hair evidence; constrain outside complete
    # head+hair silhouettes. No flat polar cap and no row-envelope slabs.
    hair=np.median(np.stack(hp),axis=0)
    outer=np.minimum.reduce(fp)
    field=np.minimum(outer,hair+config.get("base_thickness",.004)*H)
    # Back-project actual false-negative and false-positive image regions
    # separately into the continuous field. Correct local shape before mesh.
    if feedback:
        pos=[];neg=[]
        for a,b in (("front","back"),("left90","right90"),("top","underside")):
            p=[];n=[]
            for name in (a,b):
                f=feedback[name]
                p.append(np.maximum(0,lookup(name,f["missing"])))
                n.append(np.maximum(0,lookup(name,f["extra"])))
            pos.append(np.maximum(p[0],p[1]))
            neg.append(np.minimum(n[0],n[1]))
        missing=np.maximum.reduce(pos)
        extra=np.maximum.reduce(neg)
        field+=H*(config.get("expand",.012)*missing-config.get("shrink",.008)*extra)
        field=np.minimum(field,outer+config.get("outer_slack",.003)*H)
        del pos,neg,missing,extra
    del grid,q,hp,fp,hair,outer
    # Continuous regularization before mesh tessellation. 4K and tessellation
    # are independent. Two-scale filtering avoids steps and disconnected specks.
    field=ndi.gaussian_filter(field,config.get("field_smooth",1.25))
    inside=field>0
    labels,n=ndi.label(inside);counts=np.bincount(labels.ravel());counts[0]=0
    keep=counts>=max(12,int(inside.sum()*.00025));keep[0]=False
    # Preserve elongated components even below the volume-size threshold.
    for i,sl in enumerate(ndi.find_objects(labels),1):
        if sl and counts[i]>=8 and max(x.stop-x.start for x in sl)>=8:keep[i]=True
    field[inside&~keep[labels]]=-spacing
    assert (field>0).any(),"no multi-view supported hair volume"
    vv,ff,_,_=marching_cubes(field,level=0,spacing=(spacing,spacing,spacing),allow_degenerate=False)
    vv+=lo
    # Orient exterior via implicit gradient (marching-cubes orientation can
    # differ by library); trim surfaces inside skin and below the root only
    # where no outward-facing source confirms hair.
    centers=vv[ff].mean(axis=1)
    normals=np.cross(vv[ff[:,1]]-vv[ff[:,0]],vv[ff[:,2]]-vv[ff[:,0]])
    normals/=np.maximum(np.linalg.norm(normals,axis=1,keepdims=True),1e-9)
    def val(points):
        return ndi.map_coordinates(field,((points-lo)/spacing).T,order=1,mode="constant",cval=-.3*H)
    reverse=val(centers+normals*spacing)>val(centers-normals*spacing)
    ff[reverse]=ff[reverse][:,::-1];normals[reverse]*=-1
    # Evaluate source support by outward view; avoid face-shaped artifacts
    # from the union silhouette. Hair is not copied from skin geometry.
    positive=np.zeros(len(ff));facing=np.zeros(len(ff))
    for n in order:
        v,d,m,rgb,pol=sources[n];w=np.maximum(0,normals@d)**2
        positive+=w*sample(v,smooth[n],centers,pol);facing+=w
    confidence=positive/np.maximum(facing,1e-8)
    dist=np.empty(len(ff));signed=np.empty(len(ff))
    for i,c in enumerate(centers):
        hit,no,_,dd=tree.find_nearest(Vector(c))
        dist[i]=dd if hit is not None else H
        signed[i]=(Vector(c)-hit).dot(no) if hit is not None else H
    angle=np.mod(np.arctan2(centers[:,0]-mid[0],-(centers[:,1]-mid[1])),2*np.pi)
    rz=np.interp(angle,np.linspace(0,2*np.pi,len(roots)+1),np.r_[roots[:,2],roots[0,2]])
    threshold=config.get("support",.39)
    accepted=(signed>=.0015*H)&((confidence>threshold)|((centers[:,2]>rz+.018*H)&(confidence>max(.18,threshold-.16))&(dist<.18*H)))
    # Suppress long flat artifacts whose outward-facing source is absent.
    ff=ff[accepted]
    conf=confidence[accepted]
    # Remove disconnected geometry only when small AND unsupported by
    # outward-facing source. Source-supported narrow locks remain protected.
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    ee=np.concatenate((ff[:,[0,1]],ff[:,[1,2]],ff[:,[2,0]]))
    graph=coo_matrix((np.ones(len(ee)),(ee[:,0],ee[:,1])),shape=(len(vv),len(vv))).tocsr()
    nc,vl=connected_components(graph,directed=False)
    labels_f=vl[ff[:,0]];size=np.bincount(labels_f,minlength=nc)
    mean=np.bincount(labels_f,weights=conf,minlength=nc)/np.maximum(size,1)
    drop=(size[labels_f]<max(18,int(len(ff)*.0006)))&(mean[labels_f]<.45)
    removed_faces=int(drop.sum());ff=ff[~drop]
    assert len(ff)>100,"surface trim removed hair"
    used,idx=np.unique(ff,return_inverse=True);vv=vv[used];ff=idx.reshape(-1,3)
    me=bpy.data.meshes.new("P453 continuous contour surface");me.from_pydata(vv.tolist(),[],ff.tolist());me.update()
    ob=bpy.data.objects.new("P455_whole_hair",me);scene.collection.objects.link(ob)
    # Bound mesh cost without linking tessellation to 4K image dimensions.
    bpy.context.view_layer.objects.active=ob
    ob.select_set(True)
    if len(me.polygons)>24000:
        mod=ob.modifiers.new("Bounded review tessellation","DECIMATE");mod.ratio=24000/len(me.polygons)
        bpy.ops.object.modifier_apply(modifier=mod.name)
        me=ob.data
    # Weld/smooth whole mesh before any source ownership. No added subdivision.
    sm=ob.modifiers.new("Continuous surface fairing","SMOOTH");sm.factor=config.get("fairing",.38);sm.iterations=4
    bpy.ops.object.modifier_apply(modifier=sm.name)
    me=ob.data
    ob.select_set(False);me.update()
    vv=np.array([tuple(v.co) for v in me.vertices])
    # Restore exterior clearance after fairing, with bounded movement.
    adjusted=0
    for v in me.vertices:
        hit,no,_,dd=tree.find_nearest(v.co)
        if hit is not None:
            gap=(v.co-hit).dot(no)
            if gap<.002*H and dd<.03*H:
                v.co+=no*min(.012*H,.002*H-gap);adjusted+=1
    me.update();vv=np.array([tuple(v.co) for v in me.vertices])
    # Reconstruct small accidental holes in the continuous static shell,
    # keeping the large facial aperture and unsupported boundaries open.
    import bmesh
    bm=bmesh.new();bm.from_mesh(me)
    boundary={e for e in bm.edges if e.is_boundary}
    filled=0
    while boundary:
        seed=boundary.pop();loop=[seed];stack=[seed]
        while stack:
            e=stack.pop()
            for vtx in e.verts:
                for nb in vtx.link_edges:
                    if nb in boundary:
                        boundary.remove(nb);loop.append(nb);stack.append(nb)
        if len(loop)<3 or len(loop)>32:continue
        verts=list({v for e in loop for v in e.verts})
        if any(sum(e in loop for e in v.link_edges)!=2 for v in verts):continue
        q=np.array([tuple(v.co) for v in verts])
        if np.linalg.norm(np.ptp(q,axis=0))>.065*H:continue
        c=q.mean(axis=0);hit,no,_,dd=tree.find_nearest(Vector(c))
        if hit is not None and (Vector(c)-hit).dot(no)<.001*H:continue
        votes=sum(float(sample(v,m,c[None,:],pol)[0])>.5 for v,d,m,rgb,pol in sources.values())
        if votes<2:continue
        try:
            new=bmesh.ops.holes_fill(bm,edges=loop,sides=32).get("faces",[])
            filled+=len(new)
        except ValueError:pass
    bm.normal_update();bm.to_mesh(me);bm.free();me.update()
    vv=np.array([tuple(v.co) for v in me.vertices])
    # Retain high-resolution source UVs. Material ownership does not split
    # topology; sharp view transitions remain a review risk.
    uv=me.uv_layers.new(name="Registered original source UV")
    centers=np.array([tuple(f.center) for f in me.polygons]);normals=np.array([tuple(f.normal) for f in me.polygons])
    owner=np.zeros(len(me.polygons),int);best=np.full(len(me.polygons),-100.);validbest=np.zeros(len(me.polygons),bool)
    for i,n in enumerate(order):
        v,d,m,rgb,pol=sources[n]
        valid=sample(v,m,centers,pol)>.5;sc=normals@d+2*valid
        take=sc>best;owner[take]=i;best[take]=sc[take];validbest[take]=valid[take]
        mat=rgbmat("p455_surface_"+n,rgb,m)
        bs=mat.node_tree.nodes.get("Principled BSDF")
        for lk in list(bs.inputs["Alpha"].links):mat.node_tree.links.remove(lk)
        bs.inputs["Alpha"].default_value=1.
        me.materials.append(mat)
    for f in me.polygons:
        n=order[owner[f.index]];v,d,m,rgb,pol=sources[n]
        f.material_index=int(owner[f.index]);f.use_smooth=True
        p=[me.loops[i].vertex_index for i in f.loop_indices]
        x,y=coords(v,vv[p],pol);h,w=m.shape
        for li,a,b in zip(f.loop_indices,x,y):uv.data[li].uv=((a+.5)/w,1-(b+.5)/h)
    parts.append(ob);records.append({"object":ob.name,"source":"multi_view","region":"whole_contour_surface","faces":len(me.polygons),"uv_preserved":True})
    free_report=helper["free_mesh"](scene,parts,records,sources,smooth,me,tree,H,z0,mid,coords,sample,feedback,config,rgbmat)
    # Existing accessory detector is optional; no ribbon required for other
    # hairstyles. The accessory itself is not fused into the hair surface.
    accessory_attached=0
    if bow.any():
        before=len(parts);add_card("back",bow,raw,False,True)
        # Fit accessory attachment against the reconstructed hair rather than
        # the farthest silhouette envelope of a different view.
        hull=BVHTree.FromPolygons([Vector(p) for p in vv],[tuple(f.vertices) for f in me.polygons])
        new=parts[before:]
        if new:
            points=np.array([tuple(v.co) for a in new for v in a.data.vertices])
            c=np.median(points,axis=0)
            hit,no,_,_=hull.ray_cast(Vector(c+np.array([0,2*H,0])),Vector((0,-1,0)),4*H)
            if hit is None:
                hit,no,_,_=tree.ray_cast(Vector(c+np.array([0,2*H,0])),Vector((0,-1,0)),4*H)
            if hit is not None:
                shift=float(np.clip(hit.y+.006*H-c[1],-.12*H,.12*H))
                for a in new:
                    for v in a.data.vertices:v.co.y+=shift
                    a.data.update()
                    accessory_attached+=1
    A["p454_contour"]={"source_views":report,"root_xyz":roots.tolist(),"root_line_inferred":True,"grid":dims.tolist(),"whole_surface_faces":len(me.polygons),"source_supported_faces":int(validbest.sum()),"surface_clearance_adjustments":adjusted,"fine_cards":free_report,"accessory_parts_depth_adjusted":accessory_attached,"head_faces_copied":0,"smooth_before_tessellation":True,"full_strand_segmentation_done":False,"fps_verified":False,"hidden_depth_inferred":True,"removed_unsupported_faces":removed_faces,"generation_parameters":config,"small_supported_seam_faces":filled,"source_constrained_triangulation":True}
    save();print("P453_CONTOUR", {k:v for k,v in A["p454_contour"].items() if k!="root_xyz"},flush=True)
