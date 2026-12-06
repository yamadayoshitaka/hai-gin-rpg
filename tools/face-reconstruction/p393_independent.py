"""P393 independent reference relief meshes + multi-view crown volume.
No generated radial bundles; head is used only for registration/cavity/placement.
The hidden depth of single-image panels is inferred, not measured.
Runs inside Blender."""
import bpy,bmesh,math,os,json
import numpy as np
from pathlib import Path
from PIL import Image,ImageDraw
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path("work/p389")
def clean(im):
    arr=np.asarray(im.convert("RGBA")).copy();r,g,b=arr[:,:,:3].astype(float).transpose(2,0,1)
    pink=(r>g+25)&(b>g+16)&(b>r*.52)
    m=(arr[:,:,3]>127)&~pink
    # Keep meaningful disconnected locks; reject edge specks and chart markings.
    labs,num=ndi.label(m);cnt=np.bincount(labs.ravel());cnt[0]=0
    m=np.isin(labs,np.flatnonzero(cnt>=max(12,m.size*.001)))
    m=ndi.binary_closing(m,iterations=1)
    assert m.sum()>50,"no usable independent silhouette"
    return arr[:,:,:3],m
def texture(name,rgb,m,O,material):
    # Fill padding only from the same part, never from other views or ribbon.
    safe=ndi.binary_erosion(m,iterations=1)
    if safe.sum()<20:safe=m
    ix=ndi.distance_transform_edt(~safe,return_distances=False,return_indices=True)
    arr=rgb[ix[0],ix[1]]
    p=O/("p393_tex_"+name+".png");Image.fromarray(arr).resize((1024,1024),Image.Resampling.LANCZOS).save(p)
    mat=material("P393 isolated "+name,(.65,.49,.39));nodes=mat.node_tree.nodes;bs=nodes.get("Principled BSDF")
    tx=nodes.new("ShaderNodeTexImage");tx.image=bpy.data.images.load(str(p.resolve()),check_existing=False);tx.image.pack();tx.interpolation="Linear";nodes.active=tx
    mat.node_tree.links.new(tx.outputs["Color"],bs.inputs["Base Color"]);bs.inputs["Roughness"].default_value=.62
    return mat
def normals(ob):
    bm=bmesh.new();bm.from_mesh(ob.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(ob.data);bm.free()
    for f in ob.data.polygons:f.use_smooth=True
    ob.data.update()
def obj_from(name,V,F,UV,mat,mesh):
    ob=mesh("Character_hair_"+name,V,F,mat);normals(ob)
    uv=ob.data.uv_layers.new(name="Independent source UV")
    for p in ob.data.polygons:
        for li in p.loop_indices:uv.data[li].uv=UV[ob.data.loops[li].vertex_index]
    return ob
def panel_volume(m):
    # 2D signed distance produces a real closed, rounded relief of the
    # observed silhouette, including the negative spaces between locks.
    # No fixed number of hair strands or generated tube centers.
    W,H=160,160
    mm=np.asarray(Image.fromarray(m.astype(np.uint8)*255).resize((W,H),Image.Resampling.NEAREST))>127
    mm=np.pad(mm,2);s=ndi.distance_transform_edt(mm)-ndi.distance_transform_edt(~mm)
    # Cross-section depth goes to zero at the original silhouette boundary.
    depth=np.sqrt(np.clip(s/max(1,np.quantile(s[mm],.85)),0,1))*.87+.08
    zz=np.linspace(-1,1,25)
    field=np.minimum(s[:,:,None],(depth[:,:,None]-abs(zz)[None,None,:])*8)
    v,f,_,_=marching_cubes(field.astype(np.float32),0,allow_degenerate=False)
    u=np.clip((v[:,1]-2)/(W-1),0,1);t=np.clip((v[:,0]-2)/(H-1),0,1);q=np.interp(v[:,2],np.arange(len(zz)),zz)
    return np.stack((u,t,q),axis=1),f
def bbox(m):
    y,x=np.nonzero(m);return int(x.min()),int(y.min()),int(x.max()+1),int(y.max()+1)
def view_coord(hd,v,x,y):
    return (x*hd["scale"]+hd["offset"][0]-v["cx"])/v["h"],1-(y*hd["scale"]+hd["offset"][1]-v["q"]["top"])/v["h"]
def region(data,views,n,x0,y0,x1,y1):
    hd=data[n];m=hd["clean_mask"];bx,by,ex,ey=bbox(m);w=ex-bx;h=ey-by
    yy,xx=np.indices(m.shape);sel=m&(xx>=bx+x0*w)&(xx<bx+x1*w)&(yy>=by+y0*h)&(yy<by+y1*h)
    if sel.sum()<20:raise RuntimeError("empty observed region "+n+str((x0,y0,x1,y1)))
    x,y,X,Y=bbox(sel);lo,top=view_coord(hd,views[n],x,y);hi,bot=view_coord(hd,views[n],X,Y)
    return (lo,hi,bot,top)
def fit_face(head,neck,target,seam,O):
    # Actual geometry repair, not just texture shading. Smooth high
    # frequency bumps while anchoring detected feature curves and the rim.
    V=np.array([tuple(head.matrix_world@v.co) for v in head.data.vertices]);F=[tuple(p.vertices) for p in head.data.polygons]
    tree=BVHTree.FromPolygons([Vector(x) for x in V],F,all_triangles=False)
    groups={"eyes":[33,7,163,144,145,153,154,155,133,173,157,158,159,160,161,246,263,249,390,373,374,380,381,382,362,398,384,385,386,387,388,466],"nose":[1,2,4,5,6,19,94,97,98,327,326,168,195,197],"lips":[61,185,40,39,37,0,267,269,270,409,291,308,415,310,311,312,13,14,78,17,84,91],"jaw":[152,172,136,150,149,176,148,377,400,378,379,365,397]}
    pts={};allp=[]
    for n,ids in groups.items():
        hits=[]
        for i in ids:
            x,z=target[i];p,_,_,_=tree.ray_cast(Vector((float(x),-3,float(z))),Vector((0,1,0)),6)
            if p is not None:hits.append(tuple(p))
        assert hits,n;pts[n]=np.asarray(hits);allp.extend(hits)
    aa=[];bb=[]
    for f in F:
        for i,j in enumerate(f):k=f[(i+1)%len(f)];aa.extend([j,k]);bb.extend([k,j])
    a=np.array(aa);b=np.array(bb);degree=np.maximum(1,np.bincount(a,minlength=len(V)))[:,None]
    def avg(x):
        mean=np.zeros_like(x);np.add.at(mean,a,x[b]);return mean/degree
    d=cKDTree(allp).query(V)[0]
    # Keep anatomical feature curves and seam fixed; allow surrounding
    # cheek/jaw/forehead/temple/neck transition to relax without shrink.
    protect=np.exp(-.5*(d/.0055)**2);w=(1-protect)*np.clip((V[:,2]-seam)/.045,0,1)
    w*=np.where(V[:,1]<.12,1.,.65)
    initial=np.linalg.norm(V-avg(V),axis=1);out=V.copy()
    for _ in range(8):
        for lam in (.42,-.43):
            diff=avg(out)-out;mag=np.linalg.norm(diff,axis=1);diff*=np.minimum(1,.0015/np.maximum(mag,1e-9))[:,None]
            out+=lam*w[:,None]*diff
        shift=out-V;length=np.linalg.norm(shift,axis=1);out=V+shift*np.minimum(1,.004/np.maximum(length,1e-9))[:,None]
    final=np.linalg.norm(out-avg(out),axis=1)
    region=w>.6;accepted=bool(region.any() and np.median(final[region])<=np.median(initial[region]))
    if not accepted:out=V.copy()
    inv=head.matrix_world.inverted()
    for v,q in zip(head.data.vertices,out):v.co=inv@Vector(q)
    head.data.update()
    rec={"method":"feature anchored nonshrinking Taubin mesh smoothing","accepted":accepted,"vertices":len(V),"before_median_laplacian":float(np.median(initial[region])) if region.any() else None,"after_median_laplacian":float(np.median(final[region])) if region.any() else None,"max_displacement":float(np.max(np.linalg.norm(out-V,axis=1))),"feature_hits":{k:len(p) for k,p in pts.items()},"visual_verified":False}
    (O/"p393_mesh_correction.json").write_text(json.dumps(rec,indent=2));return rec
def build(headV,headF,skin,hairdata,views,mesh,material,O,montage):
    data={d["name"]:d for d in hairdata}
    for n,hd in data.items():
        im=Image.open(Path(os.environ["FACE_SHEET"]).parent/"hair_only"/(n+".png"))
        rgb,m=clean(im);hd["rgb"]=rgb;hd["clean_mask"]=m;hd["color_mask"]=m
    # Use actual registered references for absolute placement. Independently
    # framed panels have no ruler, so their dimensions are normalized to
    # observed regions on corresponding hairstyle views.
    Vskin=[skin.matrix_world@v.co for v in skin.data.vertices];Fskin=[tuple(p.vertices) for p in skin.data.polygons]
    tree=BVHTree.FromPolygons(Vskin,Fskin,all_triangles=False)
    parts=[];records={};movable={}
    def scan(V):
        bad=[];worst=0.
        for q in V:
            p,n,_,_=tree.find_nearest(Vector(q))
            if p is not None:
                s=float((Vector(q)-p).dot(n))
                if s<-.001:bad.append(-s);worst=max(worst,-s)
        return len(bad),worst
    def place(ob,direction):
        # Move a complete component along its outward direction rather than
        # independently snapping vertices. Crown cavity handled separately.
        V=np.array([tuple(v.co) for v in ob.data.vertices]);direction=np.asarray(direction,float);direction/=np.linalg.norm(direction)
        before=scan(V);best=before;chosen=0.
        for s in np.linspace(0,.13,27):
            q=scan(V+direction*s)
            if (q[0],q[1])<best:best=q;chosen=float(s)
            if q[0]==0:chosen=float(s);best=q;break
        if chosen:
            for v,p in zip(ob.data.vertices,V+direction*chosen):v.co=Vector(p)
        ob.data.update()
        return {"before":list(before),"after":list(best),"whole_part_shift":chosen,"oriented_surface_proxy":True}
    def panel(name,n,box,depth,side=0,move=True,file=None):
        im=Image.open(file or ROOT/("part_"+name+".png")).convert("RGBA");rgb,m=clean(im)
        x,y,X,Y=bbox(m);rgb=rgb[y:Y,x:X];m=m[y:Y,x:X]
        # Preserve negative spaces and the original part's contour.
        q,F=panel_volume(m);lo,hi,bot,top=box
        u,t,k=q.T;horiz=lo+(hi-lo)*u;z=top-(top-bot)*t
        if n=="front":
            # Smooth curved frontal relief fitted to the actual frontal head
            # envelope with a bounded inferred thickness, not vertex snaps.
            Y0=np.full(len(u),float(np.quantile(headV[:,1],.15))-.012)
            for i in range(len(u)):
                hit,_,_,_=tree.ray_cast(Vector((float(horiz[i]),-2,float(z[i]))),Vector((0,1,0)),4)
                if hit is not None:Y0[i]=min(Y0[i],float(hit.y)-depth-.004)
            # A fitted smooth depth grid shared across all vertices.
            # Fit low order surface rather than transferring each vertex hit.
            M=np.stack((np.ones(len(u)),u,t,u*u,t*t,u*t),axis=1)
            fit=np.linalg.lstsq(M,Y0,rcond=None)[0];Y0=M@fit
            V=np.stack((horiz,Y0+k*depth,z),axis=1);direction=(0,-1,0)
        elif n=="back":
            rear=float(np.quantile(headV[:,1],.94))+.014+depth
            V=np.stack((-horiz,rear+k*depth,z),axis=1);direction=(0,1,0)
        else:
            # Profile image horizontal coordinate is the actual Y coordinate.
            x0=side*(float(np.quantile(abs(headV[:,0]),.90))+.005+depth)
            Y0=horiz if n=="left90" else -horiz
            V=np.stack((np.full(len(u),x0)+k*depth,Y0,z),axis=1);direction=(side,0,0)
        mat=texture(name,rgb,m,O,material);ob=obj_from(name,V,F,np.stack((u,1-t),axis=1),mat,mesh)
        collision=place(ob,direction);parts.append(ob);movable[ob.name]=move
        records[name]={"native_panel":list(m.shape[::-1]),"box":list(box),"vertices":len(V),"faces":len(F),"depth_inferred":depth,"collision":collision,"method":"signed silhouette closed relief"}
        return ob
    # Crown independent 3D volume: intersect measured upper silhouette
    # cross-sections in five views, without using scalp as the outer model.
    # Build in source normalized world coordinates, then subtract a closed
    # convex cranial cavity made from the actual bald head.
    crown_rgb,crown_m=clean(Image.open(ROOT/"crown_detail.png").convert("RGBA"))
    # Crown detail is a texture source; actual outer shape is multi-view.
    topz=max(view_coord(d,views[n],0,bbox(d["clean_mask"])[1])[1] for n,d in data.items())
    front=region(data,views,"front",0,0,1,.34);bot=max(.57,min(.79,front[2]-.035))
    z=np.linspace(bot,topz+.012,86);grid=np.linspace(-.55,.55,116);X,Y,Z=np.meshgrid(grid,grid,z,indexing="ij")
    field=np.full(X.shape,10.,np.float32)
    for n,d in data.items():
        v=views[n];ang=math.radians(d["angle"]);px=(v["cx"]+(X*math.cos(ang)+Y*math.sin(ang))*v["h"]-d["offset"][0])/d["scale"];py=(v["q"]["top"]+(1-Z)*v["h"]-d["offset"][1])/d["scale"]
        m=d["clean_mask"].copy();yy,xx=np.nonzero(m)
        # For crown outer volume fill only interior horizontal gaps;
        # fringe and lower locks are reconstructed separately from panels.
        for j in range(m.shape[0]):
            ids=np.flatnonzero(m[j])
            if len(ids)>3:m[j,ids.min():ids.max()+1]=True
        s=ndi.distance_transform_edt(m)-ndi.distance_transform_edt(~m)
        sample=ndi.map_coordinates(s,[py,px],order=1,mode="constant",cval=-100)*d["scale"]/v["h"]
        field=np.minimum(field,sample)
    # A one-voxel padding is explicit; no open top/bottom surfaces.
    field=np.minimum(field,(Z-bot));field=np.minimum(field,topz-Z)
    field[[0,-1],:,:]=-.02;field[:,[0,-1],:]=-.02;field[:,:,[0,-1]]=-.02
    field=ndi.gaussian_filter(field,.65)
    assert field.max()>0,"registered crown silhouettes have no common volume"
    cv,cf,_,_=marching_cubes(field,0,spacing=(grid[1]-grid[0],grid[1]-grid[0],z[1]-z[0]),allow_degenerate=False)
    cv+=np.array([grid[0],grid[0],z[0]])
    cu=np.stack((np.clip((np.arctan2(cv[:,1],cv[:,0])+math.pi)/(2*math.pi),0,1),np.clip((cv[:,2]-bot)/max(.01,topz-bot),0,1)),axis=1)
    crown=obj_from("crown",cv,cf,cu,texture("crown",crown_rgb,crown_m,O,material),mesh)
    # Cavity is a conservative convex envelope of the actual bald head.
    # Whole-volume Boolean subtraction avoids per-vertex dents.
    scalp=headV[headV[:,2]>bot-.09];center=scalp.mean(axis=0)
    cavity=mesh("P393_attachment_cavity",center+(scalp-center)*1.035,[])
    bm=bmesh.new();bm.from_mesh(cavity.data);res=bmesh.ops.convex_hull(bm,input=list(bm.verts),use_existing_faces=False)
    discard=[x for x in res["geom_unused"]+res["geom_interior"] if isinstance(x,bmesh.types.BMVert) and x.is_valid]
    if discard:bmesh.ops.delete(bm,geom=list(set(discard)),context="VERTS")
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(cavity.data);bm.free()
    bpy.ops.object.select_all(action="DESELECT");crown.select_set(True);bpy.context.view_layer.objects.active=crown
    mod=crown.modifiers.new("Bald head clearance cavity","BOOLEAN");mod.operation="DIFFERENCE";mod.solver="EXACT";mod.object=cavity
    bpy.ops.object.modifier_apply(modifier=mod.name);bpy.data.objects.remove(cavity,do_unlink=True);normals(crown)
    assert len(crown.data.polygons)>30,"crown cavity subtraction empty"
    # Reassign UVs after Boolean; all texels remain crown-only.
    uv=crown.data.uv_layers.active
    for p in crown.data.polygons:
        for li in p.loop_indices:
            q=crown.data.vertices[crown.data.loops[li].vertex_index].co
            uv.data[li].uv=((math.atan2(q.y,q.x)+math.pi)/(2*math.pi),float(np.clip((q.z-bot)/max(.01,topz-bot),0,1)))
    parts.append(crown);movable[crown.name]=False
    cb=scan(np.array([tuple(v.co) for v in crown.data.vertices]));records["crown"]={"method":"multiview signed outer silhouette intersection + conservative scalp cavity Boolean","vertices":len(crown.data.vertices),"faces":len(crown.data.polygons),"collision":{"after":list(cb)}}
    # The ROI fractions below describe this registered sheet's visible
    # anatomical regions; independent silhouettes determine shape, not tubes.
    panel("fringe","front",region(data,views,"front",.06,0,.94,.53),.013,move=False)
    panel("sideburn_left","front",region(data,views,"front",0,.26,.33,1),.009)
    panel("sideburn_right","front",region(data,views,"front",.67,.26,1,1),.009)
    panel("side_lock_left","left90",region(data,views,"left90",.53,.35,1,1),.016,side=-1)
    panel("side_lock_right","right90",region(data,views,"right90",0,.35,.47,1),.016,side=1)
    panel("rear_hair","back",region(data,views,"back",.05,.35,.95,1),.027)
    panel("braid_left","left90",region(data,views,"left90",.12,.08,.95,.42),.018,side=-1)
    panel("braid_right","right90",region(data,views,"right90",.05,.08,.88,.42),.018,side=1)
    # Ribbon: isolate from the original back crop with explicit navy/gold/
    # pale flower region; never reuse hair texture for ribbon or vice versa.
    rp=Image.open(ROOT/"ribbon_detail.png").convert("RGBA");r=np.asarray(rp).copy();rr,gg,bb=r[:,:,:3].astype(float).transpose(2,0,1)
    navy=(bb>gg*1.08)&(bb>rr*.9)&(rr<130)
    gold=(rr>bb+25)&(gg>bb+12)&(rr>110)
    near=ndi.binary_dilation(navy,iterations=12);flower=(rr>140)&(gg>135)&(bb>130)&near
    rm=ndi.binary_closing(navy|(gold&near)|flower,iterations=2);r[:,:,3]=rm*255
    rf=O/"p393_ribbon_isolated.png";Image.fromarray(r).save(rf)
    panel("ribbon","back",region(data,views,"back",.24,.20,.76,.56),.012,file=rf)
    (O/"p393_independent_parts.json").write_text(json.dumps(records,indent=2))
    return parts,movable,records
def regression(parts,hairdata,views,scene,render,material,montage,O):
    # Actual Blender hair-only silhouettes at the observed calibrated
    # angles; no head visibility can hide missing or excess hair.
    prev={o:o.hide_render for o in scene.objects if o.type=="MESH"};mats={o:list(o.data.materials) for o in parts}
    world=tuple(scene.world.color);white=material("P393 mask white",(1,1,1));black=material("P393 mask black",(0,0,0))
    items=[];scores={}
    try:
        for o in prev:o.hide_render=o not in parts
        for o in parts:
            for i in range(len(o.data.materials)):o.data.materials[i]=black if o.name.endswith("_ribbon") else white
        scene.world.color=(0,0,0)
        for hd in hairdata:
            n=hd["name"];v=views[n];k=1.24*v["h"]/512;sc=hd["scale"];off=hd["offset"]
            af=(k/sc,0,(v["cx"]-k*256-off[0])/sc,0,k/sc,(v["q"]["top"]+v["h"]/2-k*256-off[1])/sc)
            expected=np.asarray(Image.fromarray(hd["clean_mask"].astype(np.uint8)*255).transform((512,512),Image.Transform.AFFINE,af,Image.Resampling.NEAREST))>127
            got=np.asarray(render("p393_hair_mask_"+n+".png",hd["angle"],kind="MATERIAL",flat=True).convert("RGB")).max(axis=2)>127
            score=float((got&expected).sum()/max(1,(got|expected).sum()))
            # Render-based bounded whole-assembly translation trial in the
            # horizontal plane is deliberately not accepted unless every
            # available view and collision are checked; report only here.
            diag=np.zeros((512,512,3),np.uint8);diag[got&expected]=[70,220,145];diag[expected&~got]=[255,70,70];diag[got&~expected]=[70,155,255]
            items.append((Image.fromarray(diag),n+" %.1f%%"%(100*score)));scores[n]=score
    finally:
        for o,x in prev.items():o.hide_render=x
        for o,ms in mats.items():
            for i,m in enumerate(ms):o.data.materials[i]=m
        scene.world.color=world
    montage(items,"p393_hair_overlay.jpg",cols=5,cell=300)
    (O/"p393_hair_iou.json").write_text(json.dumps(scores,indent=2));return scores
def rig(parts,movable,scene):
    arm=bpy.data.armatures.new("P393 independent hair rig");rig=bpy.data.objects.new("Character_hair_rig",arm);scene.collection.objects.link(rig)
    bpy.ops.object.select_all(action="DESELECT");rig.select_set(True);bpy.context.view_layer.objects.active=rig;bpy.ops.object.mode_set(mode="EDIT")
    root=arm.edit_bones.new("hair_root");root.head=(0,0,.8);root.tail=(0,0,1)
    chains={}
    for o in parts:
        if not movable[o.name]:continue
        V=np.array([tuple(v.co) for v in o.data.vertices]);top=float(V[:,2].max());bot=float(V[:,2].min())
        if top-bot<.025:continue
        q=[]
        for t in (0,.33,.67,1):
            z=top-(top-bot)*t;ids=np.argsort(abs(V[:,2]-z))[:max(8,len(V)//50)];p=V[ids].mean(axis=0);p[2]=z;q.append(p)
        parent=root;names=[]
        for i in range(3):
            bone=arm.edit_bones.new(o.name+"_sway_"+str(i));bone.head=q[i];bone.tail=q[i+1];bone.parent=parent;bone.use_connect=i>0;names.append(bone.name);parent=bone
        chains[o.name]=(names,top,bot)
    bpy.ops.object.mode_set(mode="OBJECT")
    for o in parts:
        o.parent=rig;mod=o.modifiers.new("Hair sway","ARMATURE");mod.object=rig
        rootvg=o.vertex_groups.new(name="hair_root")
        if o.name not in chains:rootvg.add(list(range(len(o.data.vertices))),1,"REPLACE");continue
        names,top,bot=chains[o.name];groups=[rootvg]+[o.vertex_groups.new(name=n) for n in names]
        for v in o.data.vertices:
            t=float(np.clip((top-v.co.z)/max(.001,top-bot),0,1))*3;i=min(2,int(t));f=t-i;groups[i].add([v.index],1-f,"REPLACE");groups[i+1].add([v.index],f,"REPLACE")
    # No dynamic clearance validation yet; animation amplitude is zero until
    # a safe motion is evaluated. Bones remain accessible in GLB.
    rig["safe_sway_amplitude_proxy"]=0.
    return rig,chains
