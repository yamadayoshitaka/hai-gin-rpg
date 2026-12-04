"""P272 Blender neutral face review from measured cross-sections + face landmarks.
No claim of finished anatomy, P245 equivalence or release."""
import bpy,sys,math,json,hashlib
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter1d,median_filter
from scipy.interpolate import LinearNDInterpolator
from PIL import Image
from mathutils import Vector
root=Path(sys.argv[sys.argv.index("--")+1]);out=root/"review";out.mkdir(parents=True,exist_ok=True)
im=Image.open(root/"bald.webp").convert("RGB")
angles=[0,45,90,180,270,315]
views=[np.asarray(im.crop((i%3*512,i//3*512,(i%3+1)*512,(i//3+1)*512))).copy() for i in range(6)]
masks=[];centers=[];tops=[]
for a in views:
    f=a.astype(float);m=(f[:,:,0]-f[:,:,2]>12)&(f[:,:,0]-f[:,:,1]>5)
    m[:3]=False;m[-3:]=False;m[:,:3]=False;m[:,-3:]=False
    top=int(np.flatnonzero(m.sum(1)>15)[0]);tops.append(top)
    centers.append(float(np.median(np.where(m[top+10:top+65])[1])));masks.append(m)
lm=json.loads((root/"landmarks.json").read_text())
p=np.array(lm["01_bald/0"]["landmarks"])[:468]
h0=p[:,1]-tops[0];x0=p[:,0]-centers[0]
def bounds(i,h):
    row=int(round(tops[i]+h));xs=np.flatnonzero(masks[i][row])
    if len(xs)<3:raise RuntimeError("unobserved source row")
    return xs[0]-centers[i],xs[-1]-centers[i]
levels=np.arange(2,405,2,dtype=float);params=[]
for h in levels:
    l,r=bounds(0,h);l2,r2=bounds(3,h);s,t=bounds(2,h);s2,t2=bounds(4,h)
    xlo=(l-r2)/2;xhi=(r-l2)/2;ylo=(s-t2)/2;yhi=(t-s2)/2
    params.append([(xhi+xlo)/2,(xhi-xlo)/2,ylo,yhi])
params=np.array(params); raw=params.copy()
# Smooth the core scalp and profile; ears, nose and lips must not expand entire rows.
params[:,0]=gaussian_filter1d(params[:,0],4)
params[:,1]=gaussian_filter1d(median_filter(params[:,1],size=21),6)
params[:,2]=gaussian_filter1d(median_filter(params[:,2],size=25),7)
params[:,3]=gaussian_filter1d(median_filter(params[:,3],size=9),4)
oval=[10,338,297,332,284,251,389,356,454,323,361,288,397,365,379,378,400,377,152,148,176,149,150,136,172,58,132,93,234,127,162,21,54,103,67,109]
ov=p[oval]
for j,h in enumerate(levels):
    yy=h+tops[0]
    hits=[]
    for a,b in zip(ov,np.roll(ov,-1,axis=0)):
        if min(a[1],b[1])<=yy<max(a[1],b[1]):
            hits.append(a[0]+(yy-a[1])*(b[0]-a[0])/(b[1]-a[1])-centers[0])
    if len(hits)>=2:
        w=(max(hits)-min(hits))/2
        # Suppress ear-row width while retaining broad temples and jaw.
        if p[10,1]+45<yy<p[152,1]-7:
            params[j,1]=min(params[j,1],w+9)
params[:,1]=gaussian_filter1d(params[:,1],3)
# Fit local facial depth from relative detector depth. Anchor actual profile at nose and chin.
nose=1;chin=152
noseh=h0[nose];chinh=h0[chin]
ynose=np.interp(noseh,levels,raw[:,2]);ychin=np.interp(chinh,levels,raw[:,2])
den=p[chin,2]-p[nose,2]
zscale=np.clip((ychin-ynose)/den,.5,2.5) if abs(den)>1 else 1
depth=ynose+(p[:,2]-p[nose,2])*zscale
# Incorporate independent oblique observations using robust x-y projection residual.
samples=[]
for a in (45,315):
    record=lm[f"01_bald/{a}"]
    if not record["detected"]:continue
    q=np.array(record["landmarks"])[:468];i=angles.index(a);t=math.radians(a)
    refh=q[:,1]-tops[i]
    # Align the crown-scale and face vertical scale (estimated orthographic).
    scale,shift=np.linalg.lstsq(np.column_stack((refh,np.ones(len(refh)))),h0,rcond=None)[0]
    if not .85<=scale<=1.15:continue
    u=(q[:,0]-centers[i])*scale
    yy=(u-np.cos(t)*x0)/np.sin(t)
    yy+=ynose-yy[nose]
    samples.append(yy)
if samples:
    estimate=np.median(np.array(samples),axis=0)
    depth=.65*depth+.35*np.clip(estimate,depth-23,depth+23)
interp=LinearNDInterpolator(np.column_stack((x0,h0)),depth,fill_value=np.nan)
# Additional local face geometry as a smooth patch, not whole-ring protrusion.
n=192;scale=.00070;verts=[];faces=[];patch_count=0
for h,(cx,rx,ylo,yhi) in zip(levels,params):
    cy=(ylo+yhi)/2;ry=(yhi-ylo)/2
    for k in range(n):
        t=2*math.pi*k/n;x=cx+rx*math.cos(t);y=cy+ry*math.sin(t)
        if math.sin(t)<0:
            target=float(interp(x,h))
            if math.isfinite(target):
                w=min(1,max(0,(-math.sin(t)-.17)/.35))
                # Feather boundaries against smooth head and neck.
                w*=min(1,max(0,(h-min(h0))/15),max(0,(max(h0)-h)/12))
                y=y*(1-w)+target*w;patch_count+=w>.5
        verts.append((x*scale,y*scale,(levels[-1]-h)*scale))
for j in range(len(levels)-1):
    for k in range(n):
        a=j*n+k;b=j*n+(k+1)%n;faces.append((a,a+n,b+n,b))
faces.extend([tuple(range(n)),tuple((len(levels)-1)*n+k for k in reversed(range(n)))])
bpy.ops.wm.read_factory_settings(use_empty=True)
mesh=bpy.data.meshes.new("Iris_source_constrained_surface");mesh.from_pydata(verts,[],faces);mesh.update()
assert not mesh.validate()
obj=bpy.data.objects.new("Iris_P272_neutral_REVIEW",mesh);bpy.context.collection.objects.link(obj)
bpy.context.view_layer.objects.active=obj;obj.select_set(True)
bpy.ops.object.mode_set(mode="EDIT");bpy.ops.mesh.select_all(action="SELECT");bpy.ops.mesh.normals_make_consistent(inside=False);bpy.ops.object.mode_set(mode="OBJECT")
for p in mesh.polygons:p.use_smooth=True
v=np.array([tuple(q.co) for q in mesh.vertices])/scale
norm=np.array([tuple(q.normal) for q in mesh.vertices]);acc=np.zeros((len(v),3));weights=np.zeros(len(v))
for i,a in enumerate(angles):
    t=math.radians(a);right=np.array([math.cos(t),math.sin(t),0]);cam=np.array([math.sin(t),-math.cos(t),0])
    uv=np.column_stack((v@right+centers[i],tops[i]+levels[-1]-v[:,2]))
    px=np.rint(uv[:,0]).astype(int);py=np.rint(uv[:,1]).astype(int);valid=(px>=0)&(px<512)&(py>=0)&(py<512)
    px=np.clip(px,0,511);py=np.clip(py,0,511);valid&=masks[i][py,px]
    d=v@cam;zb=np.full(512*512,-1e9);idx=py*512+px;np.maximum.at(zb,idx[valid],d[valid])
    w=np.maximum(norm@cam,0)**7*valid*(d>=zb[idx]-3)
    if a==0:w*=6
    acc+=views[i][py,px]*w[:,None];weights+=w
good=weights>1e-9;rgb=np.tile(np.array([202,160,136],float),(len(v),1));rgb[good]=acc[good]/weights[good,None]
rgb=np.clip(rgb/255,0,1);linear=np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
col=mesh.color_attributes.new(name="SourceRGB",type="FLOAT_COLOR",domain="POINT");col.data.foreach_set("color",np.c_[linear,np.ones(len(v))].astype(np.float32).ravel());mesh.color_attributes.active_color=col
mat=bpy.data.materials.new("Projected_skin_REVIEW");mat.use_nodes=True;nodes=mat.node_tree.nodes;vc=nodes.new("ShaderNodeVertexColor");vc.layer_name=col.name;bs=nodes.get("Principled BSDF");mat.node_tree.links.new(vc.outputs["Color"],bs.inputs["Base Color"]);bs.inputs["Roughness"].default_value=.5;mesh.materials.append(mat)
scene=bpy.context.scene;scene.render.engine="BLENDER_WORKBENCH";scene.render.resolution_x=640;scene.render.resolution_y=640;scene.render.resolution_percentage=100
scene.render.image_settings.file_format="JPEG";scene.render.image_settings.quality=95;scene.world=bpy.data.worlds.new("ReviewWorld");scene.world.color=(.09,.09,.09);scene.view_settings.view_transform="Standard"
sh=scene.display.shading;sh.background_type="WORLD";sh.show_shadows=False;sh.show_specular_highlight=False
bpy.ops.object.camera_add();camera=bpy.context.object;camera.data.type="ORTHO";camera.data.ortho_scale=.37;scene.camera=camera;center=Vector((0,0,float(v[:,2].max()*scale/2)))
for mode in ("clay","color"):
    sh.light="STUDIO" if mode=="clay" else "FLAT";sh.color_type="SINGLE" if mode=="clay" else "VERTEX";sh.single_color=(.68,.65,.61)
    for a in angles:
        t=math.radians(a);camera.location=center+Vector((math.sin(t),-math.cos(t),0));camera.rotation_euler=(center-camera.location).to_track_quat("-Z","Y").to_euler();scene.render.filepath=str((out/f"{mode}_{a:03}.jpg").resolve());bpy.ops.render.render(write_still=True)
bpy.ops.object.select_all(action="DESELECT");obj.select_set(True);bpy.context.view_layer.objects.active=obj
bpy.ops.wm.save_as_mainfile(filepath=str((out/"iris_P272_NEUTRAL_REVIEW.blend").resolve()))
glb=out/"iris_P272_NEUTRAL_REVIEW.glb";bpy.ops.export_scene.gltf(filepath=str(glb.resolve()),export_format="GLB",use_selection=True)
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(glb.resolve()));assert any(o.type=="MESH" for o in bpy.data.objects)
report={"stage":"P272_NEUTRAL_REVIEW_ONLY","blender_version":bpy.app.version_string,"source_sha256":hashlib.sha256((root/"bald.webp").read_bytes()).hexdigest(),"used_images":[{"set":"01_bald","angle":a,"purpose":"section/profile and color" if a in (0,90,180,270) else "oblique landmark fit if detected and color"} for a in angles],"landmark_depth_samples":len(samples),"local_patch_vertices":int(patch_count),"vertices":len(verts),"faces":len(faces),"projected_color_fraction":float(good.mean()),"glb_reimported":True,"releaseApproved":False,"limitations":["approximate depth from generated images","ears, eyeballs, lids, oral cavity, hair and action not integrated","no P245 quality parity or verified anatomical topology"]}
(out/"used_images_and_audit.json").write_text(json.dumps(report,indent=2));print(json.dumps(report))
