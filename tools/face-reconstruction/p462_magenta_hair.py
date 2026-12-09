"""Independent P389 magenta-only geometry trial. No green hair masks, no
polar source, no old hair meshes or plane cards. Face checkpoint is reused
for neutral scalp/animation. Inferred alignment and visual hull are review
only, not true photogrammetry or verified strand/part reconstruction."""
import bpy,cv2,math,json,hashlib,runpy
import numpy as np
from pathlib import Path
from PIL import Image,ImageDraw
from scipy import ndimage as ndi
from skimage.measure import marching_cubes
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path("work/p462");O.mkdir(parents=True,exist_ok=True)
src=Path("tools/face-reconstruction/reference/p389/lucia_hair.jpg")
A={"source":str(src),"sha256":hashlib.sha256(src.read_bytes()).hexdigest(),"new_hair_geometry":False,"green_hair_used":False,"polar_images_used":False,"face_checkpoint_reused":True,"source_views":{},"source_parts":{},"render_scores":{},"reimport_views":{},"releaseApproved":False,"quality_pass":False}
def save(): (O/"audit.json").write_text(json.dumps(A,indent=2,allow_nan=False))
def board(items,name,cols=3,cell=640):
    out=Image.new("RGB",(cols*cell,math.ceil(len(items)/cols)*(cell+25)),(35,35,39));d=ImageDraw.Draw(out)
    for i,(label,im) in enumerate(items):
        im=im.copy();im.thumbnail((cell,cell));x=i%cols*cell;y=i//cols*(cell+25)
        out.paste(im,(x+(cell-im.width)//2,y+(cell-im.height)//2));d.text((x+5,y+cell+4),label,fill="white")
    out.save(O/("p462_"+name+"_review.jpg"),quality=93)
def crop_mask(box):
    raw=np.array(sheet.crop(box));r,g,b=np.moveaxis(raw.astype(np.int16),2,0)
    bg=(r-g>38)&(b-g>24)&(r>80)&(b>65)
    m=~bg
    # Discard isolated label/border/JPEG specks. Preserve holes and slender
    # connected tips. Border-touching large subjects remain reviewable.
    lab,_=ndi.label(m);cnt=np.bincount(lab.ravel());cnt[0]=0
    m=np.isin(lab,np.flatnonzero(cnt>=max(14,int(m.size*.0007))))
    assert .06<m.mean()<.92
    w,h=raw.shape[1],raw.shape[0];scale=4096/max(w,h)
    size=(round(w*scale),round(h*scale))
    # Extend foreground edge color before resampling, so magenta cannot
    # enter texture through bicubic filtering.
    _,ii=ndi.distance_transform_edt(~m,return_indices=True)
    rgb=raw.copy();rgb[~m]=rgb[ii[0][~m],ii[1][~m]]
    color=cv2.resize(rgb,size,interpolation=cv2.INTER_CUBIC)
    mk=cv2.resize(m.astype(np.uint8),size,interpolation=cv2.INTER_NEAREST)>0
    return raw,m,color,mk
sheet=Image.open(src).convert("RGB");assert sheet.size==(1536,1024)
names=("front","left45","left90","back","right90","right45")
angles=(0,45,90,180,270,315)
edges=[90,327,565,807,1046,1294,1535]
data={};pics=[]
for j,n in enumerate(names):
    box=(edges[j]+4,64,edges[j+1]-4,373);raw,m,color,mk=crop_mask(box)
    pic=raw.copy();pic[~m]=45;pics.append((n,Image.fromarray(pic)))
    A["source_views"][n]={"crop":box,"native_size":[raw.shape[1],raw.shape[0]],"processed_size":[color.shape[1],color.shape[0]],"native_detail_increased":False,"foreground_fraction":float(m.mean())}
    data[n]={"raw":raw,"native_mask":m,"rgb":color,"mask":mk,"angle":angles[j]}
board(pics,"input")
edges=[90,286,449,609,784,976,1186,1360,1535]
pics=[]
for j,n in enumerate(("fringe","sideburn_left","sideburn_right","side_lock_left","side_lock_right","rear_hair","braid_left","braid_right")):
    box=(edges[j]+4,424,edges[j+1]-4,605);raw,m,color,mk=crop_mask(box)
    pic=raw.copy();pic[~m]=45;pics.append((n,Image.fromarray(pic)))
    A["source_parts"][n]={"crop":box,"native_size":[raw.shape[1],raw.shape[0]],"processed_size":[color.shape[1],color.shape[0]],"role":"diagnostic reference only; not independent 3D part geometry"}
    del color,mk
board(pics,"parts",4,480);save()
bpy.ops.wm.open_mainfile(filepath=str(Path("work/p386/complete_candidate_INCOMPLETE.blend").resolve()))
scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update()
skin=bpy.data.objects["Character_skin_continuous"];assert skin.data.shape_keys
faces=[o for o in scene.objects if o.type=="MESH" and (o==skin or o.name.startswith("Character_")) and not o.name.startswith("Character_hair_")]
assert not any(o.name.startswith("Character_hair_") for o in scene.objects)
dg=bpy.context.evaluated_depsgraph_get();ev=skin.evaluated_get(dg);me=ev.to_mesh()
head=np.array([tuple(ev.matrix_world@v.co) for v in me.vertices])
tree=BVHTree.FromPolygons([Vector(x) for x in head],[tuple(f.vertices) for f in me.polygons])
ev.to_mesh_clear()
H=float(np.ptp(head[:,2]));zmax=float(head[:,2].max());z0=float(head[:,2].min());assert H>.5
mid=np.median(head[:,:2],axis=0)
# Register crown independently to the actual bald head. Do not use full
# hairstyle height to fit the skull: the P389 reference has longer hair.
for n,v in data.items():
    a=math.radians(v["angle"]);v["d"]=np.array([math.sin(a),-math.cos(a),0.]);v["right"]=np.array([math.cos(a),math.sin(a),0.])
    m=v["native_mask"];yy,xx=np.where(m);y0=yy.min();height=yy.max()-y0+1
    spans=[];centers=[]
    for row in m[y0+round(.12*height):y0+round(.24*height)]:
        q=np.flatnonzero(row)
        if len(q)>5:spans.append(q[-1]-q[0]+1);centers.append((q[-1]+q[0])/2)
    assert spans,n
    p=head[(head[:,2]>zmax-.34*H)&(head[:,2]<zmax-.14*H)]@v["right"]
    assert len(p)>20
    width=float(np.quantile(p,.985)-np.quantile(p,.015))
    # Preserve actual source crown silhouette, with modest scalp clearance.
    sc=width*1.10/float(np.median(spans))
    v["world_per_pixel"]=sc;v["u0"]=float(np.median(centers));v["v0"]=float(y0)
    v["uc"]=float((np.quantile(p,.985)+np.quantile(p,.015))/2)
    v["zt"]=zmax+.035*H
    A["source_views"][n]["registration"]={"world_per_native_px":sc,"crown_width":width,"source_crown_width":float(np.median(spans)),"crown_top":v["zt"],"inferred":True}
def project(v,q):
    sx=v["mask"].shape[1]/v["native_mask"].shape[1];sy=v["mask"].shape[0]/v["native_mask"].shape[0]
    u=(v["u0"]+(q@v["right"]-v["uc"])/v["world_per_pixel"]+.5)*sx-.5
    y=(v["v0"]+(v["zt"]-q[:,2])/v["world_per_pixel"]+.5)*sy-.5
    return u,y
# Use a continuous intersection of silhouettes, with one-view disagreement
# tolerated. No independent 2D image planes are ever turned into meshes.
lo=np.array([mid[0]-.7*H,mid[1]-.7*H,z0-.65*H]);hi=np.array([mid[0]+.7*H,mid[1]+.7*H,zmax+.15*H])
step=H/130.;dims=np.ceil((hi-lo)/step).astype(int)+1
assert np.prod(dims)<12000000
axes=[lo[i]+np.arange(dims[i])*step for i in range(3)]
q=np.stack(np.meshgrid(*axes,indexing="ij"),axis=-1).reshape(-1,3).astype(np.float32)
shape=tuple(dims);hair_fields=[];outer_fields=[]
for n,v in data.items():
    # Work on exact 4K source masks, using efficient Euclidean distance transform.
    m=v["mask"];pix=v["world_per_pixel"]*v["native_mask"].shape[0]/m.shape[0]
    x,y=project(v,q)
    sdf=(cv2.distanceTransform(m.astype(np.uint8),cv2.DIST_L2,5)-cv2.distanceTransform((~m).astype(np.uint8),cv2.DIST_L2,5))*pix
    hair_fields.append(ndi.map_coordinates(sdf,[y,x],order=1,mode="constant",cval=-H).astype(np.float32))
    # Allow a bald head to occlude hair in the opposite view. Its silhouette
    # is not counted as positive hair evidence.
    u,z=project(v,head);hull=cv2.convexHull(np.rint(np.column_stack((u,z))).astype(np.int32))
    bald=np.zeros(m.shape,np.uint8);cv2.fillConvexPoly(bald,hull,1)
    full=m|(bald>0)
    sdf=(cv2.distanceTransform(full.astype(np.uint8),cv2.DIST_L2,5)-cv2.distanceTransform((~full).astype(np.uint8),cv2.DIST_L2,5))*pix
    outer_fields.append(ndi.map_coordinates(sdf,[y,x],order=1,mode="constant",cval=-H).astype(np.float32))
    print("P462_SOURCE_PROJECTION",n,flush=True)
    del sdf,bald,full,x,y
hs=np.stack(hair_fields);os=np.stack(outer_fields);del hair_fields,outer_fields
# Require at least 3 source directions, including diagonal evidence.
field=np.minimum(np.partition(hs,3,axis=0)[3]+.004*H,np.partition(os,1,axis=0)[1]+.003*H)
del hs,os
# Crown rounding follows upper bald skull envelope; no flat polar planes.
upper=head[head[:,2]>zmax-.46*H];pmin=np.quantile(upper,.01,axis=0);pmax=np.quantile(upper,.99,axis=0)
center=(pmin+pmax)/2;center[2]=zmax-.28*H
r=np.maximum((pmax-pmin)/2,.08*H);r[2]=zmax-center[2]
r*=max(1.,float(np.quantile(np.sqrt(np.sum(((upper-center)/r)**2,axis=1)),.92)))
r+=.055*H
cap=(1-np.sqrt(np.sum(((q-center)/r)**2,axis=1)))*min(r)
blend=np.clip((q[:,2]-(zmax-.2*H))/(.15*H),0,1)
field=((1-blend)*field+blend*np.minimum(field,cap)).astype(np.float32)
del cap,blend
# Subtract the actual head using signed nearest surface. Round the field
# before contour extraction; remove small disconnected positive components.
for i in np.flatnonzero(field>-.025*H):
    p=Vector(q[i]);hit,no,_,dist=tree.find_nearest(p)
    if hit is not None and dist<.24*H:
        signed=float((p-hit).dot(no))
        field[i]=min(field[i],signed-.0015*H)
del q
field=ndi.gaussian_filter(field.reshape(shape),1.15)
inside=field>0;lab,k=ndi.label(inside);cnt=np.bincount(lab.ravel());cnt[0]=0
keep=cnt>=max(45,int(inside.sum()*.002));keep[0]=False
removed=int((inside&~keep[lab]).sum());field[inside&~keep[lab]]=-step
# Close volume on boundary if hairstyle reaches it; disclose clipping.
boundary=sum(int((np.take(field,i,axis=j)>0).sum()) for j in range(3) for i in (0,-1))
for j in range(3):
    sl=[slice(None)]*3;sl[j]=0;field[tuple(sl)]=-step;sl[j]=-1;field[tuple(sl)]=-step
assert (field>0).sum()>200,"no source-supported hair volume"
vv,ff,_,_=marching_cubes(field,0,spacing=(step,step,step),allow_degenerate=False);vv+=lo
# Consistent outward normals based on implicit field sign.
cent=vv[ff].mean(1);norm=np.cross(vv[ff[:,1]]-vv[ff[:,0]],vv[ff[:,2]]-vv[ff[:,0]])
norm/=np.maximum(np.linalg.norm(norm,axis=1,keepdims=True),1e-9)
def val(p):return ndi.map_coordinates(field,((p-lo)/step).T,order=1,mode="constant",cval=-step)
rev=val(cent+norm*step)>val(cent-norm*step);ff[rev]=ff[rev][:,::-1]
# Select source texture per triangle using facing and foreground support.
me=bpy.data.meshes.new("P462 closed multi-view volume");me.from_pydata(vv.tolist(),[],ff.tolist());me.update()
ob=bpy.data.objects.new("P462_hair_volume",me);scene.collection.objects.link(ob)
bpy.context.view_layer.objects.active=ob
bpy.ops.object.select_all(action="DESELECT");ob.select_set(True)
if len(me.polygons)>50000:
    mod=ob.modifiers.new("Bounded review mesh","DECIMATE");mod.ratio=50000/len(me.polygons);bpy.ops.object.modifier_apply(modifier=mod.name)
me=ob.data;vv=np.array([tuple(v.co) for v in me.vertices]);cent=np.array([tuple(f.center) for f in me.polygons]);norm=np.array([tuple(f.normal) for f in me.polygons])
uv=me.uv_layers.new(name="MagentaSourceUV");scores=[];uvs=[]
for n,v in data.items():
    u,y=project(v,cent);m=v["mask"]
    evidence=ndi.map_coordinates(m.astype(np.float32),[y,u],order=1,mode="constant",cval=0)
    scores.append(norm@v["d"]+2*evidence)
    x,y=project(v,vv);uvs.append(np.column_stack(((x+.5)/m.shape[1],1-(y+.5)/m.shape[0])))
    mat=bpy.data.materials.new("P462 "+n);mat.use_nodes=True
    image=bpy.data.images.new("P462 "+n,width=v["rgb"].shape[1],height=v["rgb"].shape[0],alpha=False)
    # Save packed texture directly; original pixel resolution is disclosed.
    path=O/(n+"_texture.jpg");Image.fromarray(v["rgb"]).save(path,quality=93)
    bpy.data.images.remove(image);image=bpy.data.images.load(str(path.resolve()));image.pack()
    tex=mat.node_tree.nodes.new("ShaderNodeTexImage");tex.image=image;tex.extension="EXTEND"
    mat.node_tree.nodes.active=tex
    bs=mat.node_tree.nodes.get("Principled BSDF");bs.inputs["Roughness"].default_value=.6
    mat.node_tree.links.new(tex.outputs["Color"],bs.inputs["Base Color"]);me.materials.append(mat)
choice=np.argmax(np.stack(scores),axis=0)
for f in me.polygons:
    k=int(choice[f.index]);f.material_index=k;f.use_smooth=True
    for li in f.loop_indices:uv.data[li].uv=uvs[k][me.loops[li].vertex_index]
A.update({"new_hair_geometry":True,"geometry":{"grid":dims.tolist(),"removed_isolated_voxels":removed,"boundary_clipped_voxels":boundary,"vertices":len(me.vertices),"faces":len(me.polygons),"hair_modifiers":len(ob.modifiers),"closed_volume":True,"separate_semantic_locks":False,"source_plane_cards":0,"crown_ellipsoid_radii":r.tolist()}})
save()
# Actual 4K reviews. Include two diagonal sources; top/bottom are render-only.
cam=scene.camera
if cam is None:
    cam=bpy.data.objects.new("P462 camera",bpy.data.cameras.new("P462 camera"));scene.collection.objects.link(cam);scene.camera=cam
c=Vector((float(mid[0]),float(mid[1]),float(zmax-.70*H)));W=1.85*H;R=4096
scene.render.engine="BLENDER_WORKBENCH";scene.render.resolution_x=scene.render.resolution_y=R;scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG";scene.render.film_transparent=False;cam.data.type="ORTHO";cam.data.ortho_scale=W
sh=scene.display.shading;sh.background_type="WORLD";sh.show_shadows=False;sh.show_cavity=False;sh.show_specular_highlight=False
if scene.world is None:scene.world=bpy.data.worlds.new("P462 world")
scene.world.color=(.13,.13,.13);scene.view_settings.view_transform="Standard";scene.view_settings.gamma=1.
white=bpy.data.materials.new("P462 white");white.diffuse_color=(1,1,1,1)
black=bpy.data.materials.new("P462 black");black.diffuse_color=(0,0,0,1)
directions={n:v["d"] for n,v in data.items()};directions.update(top=np.array([0.,0.,1.]),underside=np.array([0.,0.,-1.]))
def draw(n,tag,objects,mode="TEXTURE"):
    d=Vector(directions[n]);cam.location=c+d*3;cam.rotation_euler=((0,0,0) if d.z>0 else (math.pi,0,0)) if abs(d.z)>.99 else (-d).to_track_quat("-Z","Y").to_euler()
    for o in scene.objects:
        if o.type=="MESH":o.hide_render=o not in objects
    sh.color_type=mode;sh.light="FLAT" if mode=="MATERIAL" else "STUDIO";scene.display.render_aa="OFF" if mode=="MATERIAL" else "FXAA"
    scene.view_settings.exposure=0 if mode=="MATERIAL" else -.35
    path=O/("render_temp.png");scene.render.filepath=str(path.resolve());bpy.ops.render.render(write_still=True)
    im=Image.open(path).convert("RGB").copy();assert im.size==(R,R);return im
def small(im):return im.resize((768,768),Image.Resampling.LANCZOS)
bare=[];assembly=[];hair=[];errors=[];pre={}
for n in (*names,"top","underside"):
    a=draw(n,"assembly",faces+[ob]);h=draw(n,"hair",[ob]);s=draw(n,"bare",faces)
    pre[n]=small(a);assembly.append((n,pre[n]));hair.append((n,small(h)));bare.append((n,small(s)))
    if n not in data:continue
    v=data[n];m=v["mask"];sx=m.shape[1]/v["native_mask"].shape[1];sy=m.shape[0]/v["native_mask"].shape[0]
    # Direct camera-to-4K source mapping.
    u0=(v["u0"]+(float(np.dot(np.array(c),v["right"]))-v["uc"]-W/2+W/(2*R))/v["world_per_pixel"]+.5)*sx-.5
    y0=(v["v0"]+(v["zt"]-float(c.z)-W/2+W/(2*R))/v["world_per_pixel"]+.5)*sy-.5
    tf=np.array([[W/R/v["world_per_pixel"]*sx,0,u0],[0,W/R/v["world_per_pixel"]*sy,y0]])
    t=cv2.warpAffine(m.astype(np.uint8),tf,(R,R),flags=cv2.INTER_NEAREST|cv2.WARP_INVERSE_MAP)>0
    mats={o:list(o.data.materials) for o in faces+[ob]}
    try:
        for o,ms in mats.items():
            for i in range(len(ms)):o.data.materials[i]=white if o==ob else black
        got=np.asarray(draw(n,"mask",faces+[ob],"MATERIAL"))[:,:,0]>170
    finally:
        for o,ms in mats.items():
            for i,mat in enumerate(ms):o.data.materials[i]=mat
    A["render_scores"][n]={"iou":float((got&t).sum()/max(1,(got|t).sum())),"blue":int((got&~t).sum()),"red":int((t&~got).sum())}
    pic=np.full((R,R,3),45,np.uint8);pic[t&got]=(165,165,165);pic[t&~got]=(235,60,55);pic[got&~t]=(60,165,230)
    errors.append((n,small(Image.fromarray(pic))));save()
    del a,h,s,t,got,pic
for items,n in ((bare,"skin_only"),(assembly,"assembly"),(hair,"hair_only"),(errors,"error")):board(items,n,3)
# Export only the actual new mesh, no unapplied hair modifiers. Then
# reimport the GLB into the same scene, hide all originals, and render.
A["glb"]=runpy.run_path("tools/face-reconstruction/p457_export_preview.py")["export"](scene,faces,[ob],O)
before=set(scene.objects)
bpy.ops.import_scene.gltf(filepath=str((O/"head_review_INCOMPLETE.glb").resolve()))
imported=[o for o in scene.objects if o not in before and o.type=="MESH"];assert imported
scene.frame_set(1);bpy.context.view_layer.update()
items=[]
for n in ("front","left45","top"):
    post=small(draw(n,"reimport",imported))
    diff=np.abs(np.array(pre[n],dtype=float)-np.array(post,dtype=float))
    A["reimport_views"][n]={"mean_absolute_rgb_difference":float(diff.mean()),"rendered":True}
    items.extend([(n+" Blender before GLB",pre[n]),(n+" reimported GLB",post)])
board(items,"glb_reimport",2)
A["glb_reimport_executed"]=True;A["reimport_mesh_count"]=len(imported);A["quality_pass"]=False
A["limitations"]=["P389 hairstyle differs from green reference (longer rear hair)","native crops only ~230 x 309, upscaled not native 4K","source part panels extracted for reference, not separately constructed","face checkpoint not regenerated","hair motion not implemented","visual hull approximation, not strand geometry"]
save();print("P462_REVIEW",json.dumps(A),flush=True)
