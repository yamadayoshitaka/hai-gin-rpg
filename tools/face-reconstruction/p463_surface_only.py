"""P463: untextured surface fit against 360 one-degree interpolated
silhouette targets, using the reproducible P462 initial mesh.
No new source viewpoints are asserted; intermediate masks are predictions.
No 360 full Blender renders: projected surface constraints, actual Blender
renders at eight inspection angles. No texture, GLB, or face assembly.
"""
from pathlib import Path
base_path=Path("tools/face-reconstruction/p462_magenta_hair.py")
base=base_path.read_text()
anchor="# Select source texture per triangle using facing and foreground support."
assert base.count(anchor)==1
prefix=base.split(anchor)[0].replace('O=Path("work/p462")','O=Path("work/p463")').replace('"p462_"+name+"_review.jpg"','"p463_"+name+"_review.jpg"')
# Reproduce the same P462 surface (before material creation), rather than
# importing the GLB with split material primitives.
exec(compile(prefix,str(base_path),"exec"),globals())
import bmesh
from scipy import sparse
from scipy.interpolate import CubicSpline
A.update({"revision":"P463","surface_only":True,"texture_used":False,"glb_exported":False,
          "initial_surface":"P462 pre-texture geometry algorithm, reproduced from identical source and face checkpoint",
          "initial_boundary_clipped_voxels":boundary,"completed":False,"interpolated_angle_count":0,
          "iterations":[],"actual_render_views":{},"releaseApproved":False})
save()
me=bpy.data.meshes.new("P463 initial surface");me.from_pydata(vv.tolist(),[],ff.tolist());me.update()
ob=bpy.data.objects.new("P463 initial surface",me);scene.collection.objects.link(ob)
bpy.ops.object.select_all(action="DESELECT");ob.select_set(True);bpy.context.view_layer.objects.active=ob
if len(me.polygons)>50000:
    mod=ob.modifiers.new("Same as P462 initial decimation","DECIMATE");mod.ratio=50000/len(me.polygons);bpy.ops.object.modifier_apply(modifier=mod.name)
me=ob.data
for f in me.polygons:f.use_smooth=True
orig=np.array([tuple(v.co) for v in me.vertices],dtype=np.float64)
tris=np.array([tuple(f.vertices) for f in me.polygons],dtype=np.int32)
assert tris.shape[1]==3
# Actual source masks, in a common orthographic projection coordinate
# system. Exclude blue accessory pigment and nearby saturated gold pixels;
# this is a color heuristic, not a validated semantic ornament separator.
N=512
center3=np.array([float(mid[0]),float(mid[1]),float(zmax-.70*H)])
W=2.15*H
angles_full=np.arange(360,dtype=float)
anchor_sdf=[];anchor_masks={};clean_pics=[]
for n,v in data.items():
    raw=v["raw"].astype(np.int16);r0,g0,b0=np.moveaxis(raw,2,0)
    blue=(b0>r0*.95)&(b0>g0*1.10)&(r0<145)&(b0>35)
    gold=(r0>g0+12)&(g0>b0+24)&(r0>b0+60)&(g0>75)
    ornament=(blue| (gold&ndi.binary_dilation(blue,iterations=8)))&v["native_mask"]
    ornament=ndi.binary_closing(ornament,iterations=1)
    nm=v["native_mask"]&~ornament
    # Remove small components created by cutting ribbon pixels.
    lab,k=ndi.label(nm);cnt=np.bincount(lab.ravel());cnt[0]=0
    nm=np.isin(lab,np.flatnonzero(cnt>=max(12,int(nm.size*.0005))))
    m=cv2.resize(nm.astype(np.uint8),(v["mask"].shape[1],v["mask"].shape[0]),interpolation=cv2.INTER_NEAREST)
    sx=m.shape[1]/nm.shape[1];sy=m.shape[0]/nm.shape[0];sc=v["world_per_pixel"]
    u0=(v["u0"]+(center3@v["right"]-v["uc"]-W/2+W/(2*N))/sc+.5)*sx-.5
    y0=(v["v0"]+(v["zt"]-center3[2]-W/2+W/(2*N))/sc+.5)*sy-.5
    tf=np.array([[W/N/sc*sx,0,u0],[0,W/N/sc*sy,y0]])
    mask=cv2.warpAffine(m,tf,(N,N),flags=cv2.INTER_NEAREST|cv2.WARP_INVERSE_MAP)>0
    assert mask.any(),n
    # Positive outside, negative inside. Smooth only a little to suppress
    # native pixel stair steps.
    sdf=cv2.distanceTransform((~mask).astype(np.uint8),cv2.DIST_L2,5)-cv2.distanceTransform(mask.astype(np.uint8),cv2.DIST_L2,5)
    anchor_sdf.append(ndi.gaussian_filter(sdf,.65).astype(np.float32))
    anchor_masks[n]=mask
    A["source_views"][n]["accessory_pixels_excluded_native"]=int(ornament.sum())
    clean_pics.append((n,Image.fromarray(np.uint8(mask)*255).convert("RGB")))
board(clean_pics,"hair_targets")
# Periodic cubic interpolation of the signed-distance images. The result is
# a continuous 360-degree target field with exact anchor angle values.
# Bound interpolation overshoot to neighboring anchors; preserve signed gaps.
a=np.array([0,45,90,180,270,315,360],dtype=float)
stack=np.stack(anchor_sdf+[anchor_sdf[0]])
spline=CubicSpline(a,stack,axis=0,bc_type="periodic")
# Store 360 targets in float16 to limit memory; only shape, no texture morph.
targets=np.empty((360,N,N),dtype=np.float16)
for i in range(360):
    k=int(np.searchsorted(a,i,side="right")-1)
    t=(i-a[k])/(a[k+1]-a[k]);linear=(1-t)*stack[k]+t*stack[k+1]
    z=spline(i)
    z=np.clip(z,np.minimum(stack[k],stack[k+1])-3,np.maximum(stack[k],stack[k+1])+3)
    # Blend a little linear interpolation to limit hallucinated excursions.
    targets[i]=(.75*z+.25*linear).astype(np.float16)
A["interpolated_angle_count"]=360
A["interpolation"]={"type":"periodic signed-distance mask interpolation","actual_original_angles":[0,45,90,180,270,315],"synthetic_angles":354,"resolution":[N,N],"source_masks_preprocessed_at_4k":True,"not_novel_view_photo_generation":True}
board([(str(i)+" deg "+("source" if i in a else "inferred"),Image.fromarray(np.uint8(targets[i]<0)*255).convert("RGB")) for i in range(0,360,30)],"interpolated_targets",4,360)
save()
# Smooth graph on surface only. Uniform Laplacian with alternating
# shrink/inflate steps, weak displacement constraint to avoid melting shape.
edges=np.array([tuple(e.vertices) for e in me.edges],dtype=np.int32)
u=np.r_[edges[:,0],edges[:,1]];v=np.r_[edges[:,1],edges[:,0]]
G=sparse.csr_matrix((np.ones(len(u)),(u,v)),shape=(len(orig),len(orig)))
degree=np.maximum(1,np.asarray(G.sum(axis=1)).ravel())
def lap(p):return (G@p)/degree[:,None]-p
def smooth(p,steps=5):
    for _ in range(steps):
        p=p+.45*lap(p);p=p-.47*lap(p)
    return p
def normal(p):
    t=p[tris];n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);out=np.zeros_like(p)
    for j in range(3):np.add.at(out,tris[:,j],n)
    return out/np.maximum(np.linalg.norm(out,axis=1,keepdims=True),1e-10)
rights=np.stack([np.cos(np.deg2rad(angles_full)),np.sin(np.deg2rad(angles_full)),np.zeros(360)],axis=1)
dirs=np.stack([np.sin(np.deg2rad(angles_full)),-np.cos(np.deg2rad(angles_full)),np.zeros(360)],axis=1)
def evaluate(p,fit=False):
    # Use the projected surface extrema by image row, not a texture or
    # phantom 3D face from each image. No claim of full raster visibility.
    nrm=normal(p) if fit else None
    delta=np.zeros_like(p);weight=np.zeros(len(p));loss=[];anchor_loss=[]
    py=(.5-(p[:,2]-center3[2])/W)*N-.5
    row=np.clip(np.rint(py).astype(int),0,N-1)
    for i in range(360):
        right=rights[i];px=((p-center3)@right/W+.5)*N-.5
        mn=np.full(N,np.inf);mx=np.full(N,-np.inf)
        np.minimum.at(mn,row,px);np.maximum.at(mx,row,px)
        # Real outer extrema in each occupied row; sample nearby vertices
        # so the force is distributed smoothly rather than punching holes.
        edge=(px<=mn[row]+3)|(px>=mx[row]-3)
        ids=np.flatnonzero(edge)
        if len(ids)==0:continue
        sdf=targets[i].astype(np.float32)
        x=px[ids];y=py[ids]
        d=ndi.map_coordinates(sdf,[y,x],order=1,mode="constant",cval=24)
        err=float(np.mean(np.minimum(np.abs(d),40)))
        loss.append(err)
        if i in a:anchor_loss.append(err)
        if not fit:continue
        # Signed-distance gradient drives outer contours toward target.
        gx=(ndi.map_coordinates(sdf,[y,x+1],order=1,mode="nearest")-ndi.map_coordinates(sdf,[y,x-1],order=1,mode="nearest"))*.5
        gy=(ndi.map_coordinates(sdf,[y+1,x],order=1,mode="nearest")-ndi.map_coordinates(sdf,[y-1,x],order=1,mode="nearest"))*.5
        g2=np.maximum(.20,gx*gx+gy*gy)
        # Conservative expansion, stronger contraction of protrusions;
        # synthetic views less authoritative than source anchors.
        drive=np.clip(d,-4,12)*W/N
        move=(-drive*gx/g2)[:,None]*right+np.column_stack((np.zeros(len(ids)),np.zeros(len(ids)),drive*gy/g2))
        tangent=np.clip(1-np.abs(nrm[ids]@dirs[i]),.15,1.)
        aw=2.0 if i in a else .60
        w=tangent*aw
        delta[ids]+=move*w[:,None];weight[ids]+=w
    return {"mean_projected_contour_error_px":float(np.mean(loss)),"source_angle_error_px":float(np.mean(anchor_loss))},delta/np.maximum(1e-8,weight[:,None]),weight
def skin_clear(p):
    # Do not drive surface through the reference skull/face. Inferred
    # nearest-surface signed distance, not a complete collision test.
    fixed=0
    for i in range(len(p)):
        hit,no,_,dist=tree.find_nearest(Vector(p[i]))
        if hit is None or dist>.10*H:continue
        sig=(Vector(p[i])-hit).dot(no)
        if sig<.002*H:
            p[i]=np.array(hit+no*.0025*H);fixed+=1
    return p,fixed
p=orig.copy()
initial,_,_=evaluate(p);best=p.copy();best_score=initial
A["initial_projected_error"]=initial
# Fit directly on the same surface; no fresh visual-hull volume is created.
for it in range(6):
    current,d,w=evaluate(p,True)
    # Diffuse correction from contour to adjacent surface vertices.
    for _ in range(3):d=.55*d+.45*(G@d)/degree[:,None]
    lim=.018*H;length=np.linalg.norm(d,axis=1);d*=np.minimum(1,lim/np.maximum(length,1e-10))[:,None]
    candidate=smooth(p+.65*d,6)
    candidate=.997*candidate+.003*orig
    candidate,collisions=skin_clear(candidate)
    score,_,_=evaluate(candidate)
    accepted=score["mean_projected_contour_error_px"]<=best_score["mean_projected_contour_error_px"]+.10 and score["source_angle_error_px"]<=initial["source_angle_error_px"]+1.0
    A["iterations"].append({"iteration":it+1,**score,"skin_clearance_adjusted_vertices":collisions,"accepted":bool(accepted),"max_surface_displacement":float(np.linalg.norm(candidate-orig,axis=1).max())})
    if accepted:
        best=candidate.copy();best_score=score;p=candidate
    else:p=best.copy()
    save();print("P463_ITERATION",A["iterations"][-1],flush=True)
# Final fairing, accepted only against actual anchor error constraints.
final=smooth(best.copy(),8);final,fix=skin_clear(final);score,_,_=evaluate(final)
if score["mean_projected_contour_error_px"]<=best_score["mean_projected_contour_error_px"]+.15 and score["source_angle_error_px"]<=initial["source_angle_error_px"]+1.0:best=final;best_score=score
A["final_projected_error"]=best_score
A["vertex_count"]=len(best);A["initial_face_count"]=len(tris)
A["initial_surface_displacement_max"]=float(np.linalg.norm(best-orig,axis=1).max())
# Remove only truly small disconnected components; preserve connected
# narrow locks. Both baseline and candidate are available for comparison.
out=ob.copy();out.data=ob.data.copy();scene.collection.objects.link(out);out.name="P463 corrected surface"
out.data.vertices.foreach_set("co",best.astype(np.float32).ravel());out.data.update()
bm=bmesh.new();bm.from_mesh(out.data);seen=set();components=[]
for seed in bm.verts:
    if seed in seen:continue
    component=[];queue=[seed];seen.add(seed)
    while queue:
        z=queue.pop();component.append(z)
        for e in z.link_edges:
            x=e.other_vert(z)
            if x not in seen:seen.add(x);queue.append(x)
    components.append(component)
cut=[v for comp in components if len(comp)<max(20,len(best)*.0008) for v in comp]
if cut:bmesh.ops.delete(bm,geom=cut,context="VERTS")
bm.normal_update();bm.to_mesh(out.data);bm.free();out.data.update()
for f in out.data.polygons:f.use_smooth=True
A["removed_small_component_vertices"]=len(cut);A["final_face_count"]=len(out.data.polygons)
A["components_before_cleanup"]=len(components);save()
# Completely untextured Blender rendering. All face/old scene meshes hidden.
cam=scene.camera
if cam is None:
    cam=bpy.data.objects.new("P463 camera",bpy.data.cameras.new("P463 camera"));scene.collection.objects.link(cam);scene.camera=cam
scene.render.engine="BLENDER_WORKBENCH";scene.render.resolution_x=scene.render.resolution_y=4096;scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG";scene.render.film_transparent=False
cam.data.type="ORTHO";cam.data.ortho_scale=W
sh=scene.display.shading;sh.background_type="WORLD";sh.show_shadows=False;sh.show_cavity=True;sh.cavity_type="BOTH";sh.show_specular_highlight=False;sh.color_type="SINGLE"
if scene.world is None:scene.world=bpy.data.worlds.new("P463 world")
scene.world.color=(.09,.09,.09);scene.view_settings.view_transform="Standard";scene.view_settings.gamma=1.;scene.view_settings.exposure=0.
directions={n:v["d"] for n,v in data.items()};directions.update(top=np.array([0.,0.,1.]),underside=np.array([0.,0.,-1.]))
def draw(n,obj,mask=False,res=4096):
    d=Vector(directions[n]);cam.location=Vector(center3)+d*3;cam.rotation_euler=((0,0,0) if d.z>0 else (math.pi,0,0)) if abs(d.z)>.99 else (-d).to_track_quat("-Z","Y").to_euler()
    for o in scene.objects:
        if o.type=="MESH":o.hide_render=o!=obj
    scene.render.resolution_x=scene.render.resolution_y=res
    sh.light="FLAT" if mask else "STUDIO";sh.show_cavity=not mask
    sh.single_color=(1.,1.,1.) if mask else (.64,.64,.64);scene.display.render_aa="OFF" if mask else "FXAA"
    path=O/"render_temp.png";scene.render.filepath=str(path.resolve());bpy.ops.render.render(write_still=True)
    im=Image.open(path).convert("RGB").copy();assert im.size==(res,res)
    return im
before_after=[];shaded=[];silhouettes=[];errors=[]
for n in (*names,"top","underside"):
    before=draw(n,ob,res=1024)
    after=draw(n,out)
    sil=draw(n,out,True)
    thumb=lambda im:im.resize((768,768),Image.Resampling.LANCZOS)
    before_after.extend([(n+" P462 initial",thumb(before)),(n+" P463 surface",thumb(after))])
    shaded.append((n,thumb(after)));silhouettes.append((n,thumb(sil)))
    rec={"shaded_actual_4k":True,"silhouette_actual_4k":True,"baseline_shaded_resolution":1024}
    if n in anchor_masks:
        t=anchor_masks[n];g=np.asarray(sil.resize((N,N),Image.Resampling.NEAREST))[:,:,0]>180
        rec.update({"source_mask_iou":float((g&t).sum()/max(1,(g|t).sum())),"blue_px":int((g&~t).sum()),"red_px":int((t&~g).sum())})
        pic=np.full((N,N,3),45,np.uint8);pic[t&g]=(165,165,165);pic[t&~g]=(235,60,55);pic[g&~t]=(60,165,230)
        errors.append((n,Image.fromarray(pic)))
    A["actual_render_views"][n]=rec;save()
for name,items,cols in (("before_after",before_after,2),("shaded",shaded,3),("silhouette",silhouettes,3),("source_error",errors,3)):
    board(items,name,cols,640)
A["completed"]=True;A["quality_pass"]=False
A["limitations"]=["354 inferred silhouettes, not independently observed angles","fit uses projected outer row extrema, not 360 fully rendered views","P462 initial lower boundary clipping remains a possible limitation","color heuristic cannot guarantee complete ornament removal","no texture or assembled face displayed; no GLB or motion","JPG contact sheets downsampled from actual 4K final renders"]
save();print("P463_COMPLETE",json.dumps(A),flush=True)
