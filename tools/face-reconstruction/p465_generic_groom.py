"""Generic six-view groom measurement and Blender review. No character coordinates.
Input contract: green 6x6 sheet, rows 0 hair+head, 1 bald, 2 hair-only;
columns front, left-facing, right-facing, back, top, underside.
Orthographic registration is inferred, not calibrated photogrammetry.
"""
import os, json, math, hashlib
from pathlib import Path
import bpy
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from skimage.measure import marching_cubes
from mathutils import Vector
SRC=Path(os.environ["GROOM_SHEET"]).resolve()
OUT=Path(os.environ.get("GROOM_OUT","work/p465")).resolve()
OUT.mkdir(parents=True,exist_ok=True)
NAMES=["front","left","right","back","top","bottom"]
A={"source":str(SRC),"sha256":hashlib.sha256(SRC.read_bytes()).hexdigest(),"character":os.environ.get("CHARACTER_ID","unknown"),"review_only":True,"releaseApproved":False,"views":{},"parts":[],"method":"multi-view registered signed-distance envelope, scalp subtraction, projected flow, measured dangling lock candidates","native_detail_increased":False}
def save():
    (OUT/"audit.json").write_text(json.dumps(A,indent=2,allow_nan=False))
save()
sheet=Image.open(SRC).convert("RGB")
raw=np.asarray(sheet)
# Use white grid lines when present; do not count them as foreground.
def edges(axis):
    white=(raw.min(2)>235)&(np.ptp(raw.astype(np.int16),axis=2)<18)
    rate=white.mean(axis=axis)
    idx=np.flatnonzero(rate>.72)
    groups=np.split(idx,np.where(np.diff(idx)>1)[0]+1) if len(idx) else []
    mid=[int(np.mean(g)) for g in groups if len(g)]
    L=len(rate)
    ans=[0]
    for j in range(1,6):
        target=j*L/6
        q=[v for v in mid if abs(v-target)<.065*L]
        ans.append(min(q,key=lambda v:abs(v-target)) if q else round(target))
    ans.append(L)
    assert min(np.diff(ans))>30
    return ans
xs=edges(0);ys=edges(1)
A["grid"]={"x":xs,"y":ys,"sheet_size":list(sheet.size)}
data={}
def mask_of(im):
    # Resample before chroma segmentation. 4K is interpolation, not new detail.
    w,h=im.size
    sc=4096/max(w,h)
    big=np.asarray(im.resize((round(w*sc),round(h*sc)),Image.Resampling.LANCZOS))
    r,g,b=np.moveaxis(big.astype(np.int16),2,0)
    green=(g>90)&(g-np.maximum(r,b)>32)
    white=(np.minimum(np.minimum(r,g),b)>235)&(np.maximum(np.maximum(r,g),b)-np.minimum(np.minimum(r,g),b)<18)
    m=~(green|white)
    # 512-grid signed fields for bounded runtime; preserve native-scale strands.
    sz=(round(w*512/max(w,h)),round(h*512/max(w,h)))
    mask=np.asarray(Image.fromarray(m.astype(np.uint8)*255).resize(sz,Image.Resampling.BOX))>110
    lab,_=ndi.label(mask);count=np.bincount(lab.ravel());count[0]=0
    mask=np.isin(lab,np.flatnonzero(count>=max(5,int(mask.size*.00008))))
    rgb=np.asarray(im.resize(sz,Image.Resampling.LANCZOS)).copy()
    assert .015<mask.mean()<.95,("invalid crop",im.size,mask.mean())
    return rgb,mask
def bbox(m):
    y,x=np.where(m);return [int(x.min()),int(y.min()),int(x.max()),int(y.max())]
def runs(row):
    ix=np.flatnonzero(row)
    return [(int(v[0]),int(v[-1])) for v in np.split(ix,np.where(np.diff(ix)>1)[0]+1) if len(v)]
for j,n in enumerate(NAMES):
    d={}
    for row,key in enumerate(("full","bald","hair")):
        # proportional margin avoids the white separator and image labels
        mx=max(2,round((xs[j+1]-xs[j])*.018));my=max(2,round((ys[row+1]-ys[row])*.018))
        box=(xs[j]+mx,ys[row]+my,xs[j+1]-mx,ys[row+1]-my)
        im=sheet.crop(box);rgb,m=mask_of(im)
        d[key]={"rgb":rgb,"mask":m,"box":bbox(m),"native":list(im.size),"crop":box}
    data[n]=d
    A["views"][n]={k:{"native_size":v["native"],"mask_size":list(v["mask"].shape[::-1]),"bbox":v["box"],"rows":[runs(r) for r in v["mask"]]} for k,v in d.items()}
    print("MEASURED",n,flush=True)
save()
# Infer registration: align isolated hair to full head+crown by upper outline,
# full and bald by common skull width; use one normalized coordinate system.
# Coordinate conventions x right in front, y rear, z up.
# Use original pixels consistently within each view; no assumption of common
# physical scale between independently generated images.
def band(m,lo=.13,hi=.34):
    x0,y0,x1,y1=bbox(m);h=y1-y0+1
    vals=[]
    for r in m[y0+round(lo*h):y0+round(hi*h)+1]:
        q=np.flatnonzero(r)
        if len(q)>5: vals.append((q[-1]-q[0]+1,(q[-1]+q[0])/2))
    return np.median(vals,axis=0)
# All 4 vertical views aligned to a normalized scalp width/depth. Use bald
# crown height as scale rather than length of hairstyle.
vertical=NAMES[:4]
baldbands={n:band(data[n]["bald"]["mask"]) for n in vertical}
# width/depth ratio inferred from skull silhouette aspect ratios.
ratios=[]
for n in vertical:
    b=data[n]["bald"]["box"];ratios.append(baldbands[n][0]/max(1,b[3]-b[1]+1))
depth=float(np.clip(np.mean(ratios[1:3])/np.mean([ratios[0],ratios[3]]),.65,1.5))
A["scalp_depth_to_width_estimate"]=depth
dirs={"front":(1,0),"left":(0,1),"right":(0,-1),"back":(-1,0)}
for n in vertical:
    d=data[n];b=d["bald"];f=d["full"];h=d["hair"]
    bw,bc=baldbands[n];fw,fc=band(f["mask"]);hw,hc=band(h["mask"])
    target=depth if n in ("left","right") else 1.
    bs=target/bw
    # full/crown widths reflect the hair volume: source hair+head and
    # isolated hair may use different zoom, so align their crown bands.
    # Full vs bald scale from total head extent when available; bounded.
    bh=b["box"][3]-b["box"][1]+1;fh=f["box"][3]-f["box"][1]+1
    fs=bs*np.clip(bh/fh,.65,1.5)
    hs=fs*fw/hw
    crown= (b["box"][1]-f["box"][1])*bs
    crown=float(np.clip(crown,.02,.20))
    for k,s,u,z in (("bald",bs,bc,0.),("full",fs,fc,crown),("hair",hs,hc,crown)):
        d[k]["reg"]=(float(s),float(u),float(d[k]["box"][1]),float(z))
    A["views"][n]["registration"]={k:list(d[k]["reg"]) for k in ("bald","full","hair")}
# Accessory color only a candidate, do not hard-code blue or braid.
# Detect distinct saturated contiguous regions relative to dominant hair color.
# Keep them in the source envelope; report as candidates, never discard by color.
for n in NAMES:
    d=data[n]["hair"];rgb=d["rgb"].astype(float);m=d["mask"]
    sat=(rgb.max(2)-rgb.min(2))/np.maximum(rgb.max(2),1)
    med=float(np.median(sat[m]))
    cand=m&(sat>max(.42,med+.24))
    lab,k=ndi.label(cand);cnt=np.bincount(lab.ravel());cnt[0]=0
    comps=[]
    for i in np.flatnonzero(cnt>max(25,m.sum()*.006)):
        comps.append({"bbox":bbox(lab==i),"area":int(cnt[i])})
    A["views"][n]["distinct_color_candidates"]=comps
# Sample per-view signed distances on a bounded isotropic grid.
# Use bald and hair+head to disambiguate occlusions, not intersection of
# hair-only masks (which incorrectly removes rear hair hidden by the head).
zs=[]
for n in vertical:
    s,u,v,z=data[n]["hair"]["reg"];b=data[n]["hair"]["box"];zs.extend([z,z-(b[3]-v)*s])
lo=np.array([-1.15,-1.15*depth,min(zs)-.09]);hi=np.array([1.15,1.15*depth,max(zs)+.07])
step=max(.012,(hi[2]-lo[2])/165)
axes=[np.arange(lo[i],hi[i]+step,step,dtype=np.float32) for i in range(3)]
X,Y,Z=np.meshgrid(*axes,indexing="ij",sparse=True)
def sdf(m):
    return (ndi.distance_transform_edt(m)-ndi.distance_transform_edt(~m)).astype(np.float32)
def vertical_field(n,k):
    d=data[n][k];s,u,v,z=d["reg"];dx,dy=dirs[n]
    U=u+(dx*X+dy*Y)/s;V=v+(z-Z)/s
    a,b=np.broadcast_arrays(U,V)
    a,b=np.broadcast_to(a,tuple(map(len,axes))),np.broadcast_to(b,tuple(map(len,axes)))
    return ndi.map_coordinates(sdf(d["mask"]),[b,a],order=1,mode="constant",cval=-500).astype(np.float32)*s
hf=[];bf=[];of=[]
for n in vertical:
    h=vertical_field(n,"hair");b=vertical_field(n,"bald");f=vertical_field(n,"full")
    hf.append(h);bf.append(b);of.append(np.maximum(h,b))
    del f
# Two opposed observations per axis: average avoids inconsistent crop scale.
hstack=np.stack(hf);bstack=np.stack(bf);ostack=np.stack(of)
del hf,bf,of
outer=np.minimum((ostack[0]+ostack[3])*.5,(ostack[1]+ostack[2])*.5)
skull=np.minimum((bstack[0]+bstack[3])*.5,(bstack[1]+bstack[2])*.5)
# Rounded cross sections: visual hull corners are softened with a superellipse
# fitted from registered outer spans at each level.
for k,z in enumerate(axes[2]):
    f=outer[:,:,k]>0
    if not f.any():continue
    xx,yy=np.where(f);cx=(axes[0][xx.min()]+axes[0][xx.max()])/2;cy=(axes[1][yy.min()]+axes[1][yy.max()])/2
    rx=max(step,(axes[0][xx.max()]-axes[0][xx.min()])/2);ry=max(step,(axes[1][yy.max()]-axes[1][yy.min()])/2)
    r=((np.abs((axes[0][:,None]-cx)/rx)**3+np.abs((axes[1][None,:]-cy)/ry)**3)**(1/3))
    # Preserve measured outlying long locks rather than eroding them.
    if z>-.95:outer[:,:,k]=np.minimum(outer[:,:,k],(1.04-r)*min(rx,ry)+step)
# Polar silhouette is used only as a soft bound, not as a planar surface.
# Infer orientation from template and use independent fitted scales.
for n in ("top","bottom"):
    d=data[n]["hair"];m=d["mask"];x0,y0,x1,y1=d["box"]
    sx=(x1-x0+1)/1.30;sy=(y1-y0+1)/(1.30*depth)
    uu=(x0+x1)/2+X*sx;vv=(y0+y1)/2+Y*sy*(-1 if n=="top" else 1)
    uu,vv=np.broadcast_arrays(uu,vv)
    p=ndi.map_coordinates(sdf(m),[vv[...,0],uu[...,0]],order=1,mode="constant",cval=-500)*min(1/sx,1/sy)
    outer=np.minimum(outer,p[:,:,None]+.12)
    A["views"][n]["registration"]="soft normalized footprint, uncalibrated"
# Require hair support in at least two projections, subtract scalp.
evidence=np.partition(hstack,2,axis=0)[2]
field=np.minimum(outer,np.minimum(evidence+.035,-skull+.024))
del hstack,bstack,ostack,evidence,outer,skull
field=ndi.gaussian_filter(field,.85)
lab,k=ndi.label(field>0);cnt=np.bincount(lab.ravel());cnt[0]=0
keep=cnt>=max(15,int((field>0).sum()*.0003))
field[(field>0)&~keep[lab]]=-step
for ax in range(3):
    q=[slice(None)]*3;q[ax]=0;field[tuple(q)]=-step;q[ax]=-1;field[tuple(q)]=-step
assert (field>0).sum()>100,"no supported hair surface"
verts,faces,_,_=marching_cubes(field,0,spacing=(step,step,step),allow_degenerate=False)
verts+=lo
# Orient normals by signed-distance field.
c=verts[faces].mean(1);norm=np.cross(verts[faces[:,1]]-verts[faces[:,0]],verts[faces[:,2]]-verts[faces[:,0]])
norm/=np.maximum(np.linalg.norm(norm,axis=1,keepdims=True),1e-9)
def val(q):return ndi.map_coordinates(field,((q-lo)/step).T,order=1,mode="nearest")
rev=val(c+norm*step)>val(c-norm*step);faces[rev]=faces[rev][:,::-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
def mesh(name,v,f):
    m=bpy.data.meshes.new(name);m.from_pydata(v.tolist(),[],f.tolist());m.update()
    o=bpy.data.objects.new(name,m);scene.collection.objects.link(o)
    for p in m.polygons:p.use_smooth=True
    return o
# Separate disconnected source-supported volumes, but do not falsely label
# an inferred surface as a recovered braid/strand. Attach editable UVs.
ob=mesh("Measured_groom_envelope",verts,faces)
bpy.context.view_layer.objects.active=ob;ob.select_set(True)
if len(ob.data.polygons)>80000:
    mod=ob.modifiers.new("Review decimation","DECIMATE");mod.ratio=80000/len(ob.data.polygons);bpy.ops.object.modifier_apply(modifier=mod.name)
me=ob.data
v=np.array([tuple(x.co) for x in me.vertices]);c=np.array([tuple(p.center) for p in me.polygons]);norm=np.array([tuple(p.normal) for p in me.polygons])
uv=me.uv_layers.new(name="Source_projected")
sc=[];uvs=[]
for n in vertical:
    d=data[n]["hair"];m=d["mask"];s,u0,v0,z=d["reg"];dx,dy=dirs[n];hh,ww=m.shape
    def proj(q):return u0+(q[:,0]*dx+q[:,1]*dy)/s,v0+(z-q[:,2])/s
    u,w=proj(c);good=ndi.map_coordinates(m.astype(np.float32),[w,u],order=1,mode="constant",cval=0)
    facing={"front":(0,-1,0),"left":(-1,0,0),"right":(1,0,0),"back":(0,1,0)}[n]
    sc.append(norm@np.array(facing)+3*good)
    u,w=proj(v);uvs.append(np.column_stack(((u+.5)/ww,1-(w+.5)/hh)))
    rgb=d["rgb"].copy();_,ii=ndi.distance_transform_edt(~m,return_indices=True);rgb[~m]=rgb[ii[0][~m],ii[1][~m]]
    p=OUT/(n+"_texture.png");Image.fromarray(rgb).save(p)
    mat=bpy.data.materials.new(n+"_projected");mat.use_nodes=True
    tex=mat.node_tree.nodes.new("ShaderNodeTexImage");tex.image=bpy.data.images.load(str(p));tex.image.pack();tex.extension="EXTEND"
    bs=mat.node_tree.nodes.get("Principled BSDF");bs.inputs["Roughness"].default_value=.62
    mat.node_tree.links.new(tex.outputs["Color"],bs.inputs["Base Color"]);me.materials.append(mat)
choice=np.argmax(np.stack(sc),axis=0)
for p in me.polygons:
    i=int(choice[p.index]);p.material_index=i
    for li in p.loop_indices:uv.data[li].uv=uvs[i][me.loops[li].vertex_index]
# Preserve loose connected components as independently editable candidates.
bpy.ops.object.mode_set(mode="EDIT");bpy.ops.mesh.select_all(action="SELECT");bpy.ops.mesh.separate(type="LOOSE");bpy.ops.object.mode_set(mode="OBJECT")
for o in list(scene.objects):
    if o.type=="MESH":
        A["parts"].append({"name":o.name,"vertices":len(o.data.vertices),"role":"connected geometry candidate"})
# Collect frontal dangling-lock guide curves from the actual row intervals.
# These are editable non-rendering guides, not falsely certified hair strands.
d=data["front"]["hair"];m=d["mask"];s,u0,v0,z=d["reg"];b=d["box"];height=b[3]-b[1]+1
for side in (-1,1):
    points=[]
    for j in range(b[1]+round(height*.48),b[3]+1):
        rs=[(l,r) for l,r in runs(m[j]) if (l+r)/2*side>u0*side and r-l+1<.26*(b[2]-b[0]+1)]
        if rs:
            l,r=min(rs,key=lambda p:abs((p[0]+p[1])/2-(points[-1][0]/s+u0 if points else u0+side*.3/s)))
            points.append(((l+r)/2*s-u0*s,(r-l+1)*s,z-(j-v0)*s))
    if len(points)>=8:
        A["parts"].append({"role":"front lower lock candidate trace","side":side,"samples_x_width_z":points})
# Actual render before GLB. Fit camera automatically from resulting mesh.
meshes=[o for o in scene.objects if o.type=="MESH"]
center=Vector(tuple((verts.min(0)+verts.max(0))/2));scale=float(max(np.ptp(verts,axis=0))*1.19)
scene.render.engine="BLENDER_WORKBENCH";scene.display.shading.light="STUDIO";scene.display.shading.color_type="TEXTURE";scene.display.shading.show_cavity=True;scene.display.shading.show_shadows=True
scene.world=bpy.data.worlds.new("Review");scene.world.color=(.12,.12,.12);scene.display.shading.background_type="WORLD"
scene.render.resolution_x=640;scene.render.resolution_y=640;scene.render.resolution_percentage=100;scene.render.image_settings.file_format="JPEG"
bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.type="ORTHO";cam.data.ortho_scale=scale;scene.camera=cam
views=[("front",(0,-1,0)),("left",(-1,0,0)),("right",(1,0,0)),("back",(0,1,0)),("top",(0,0,1)),("bottom",(0,0,-1)),("diagonal",(1,-1,.55))]
def camera(vec):
    cam.location=center+Vector(vec).normalized()*5;cam.rotation_euler=(center-cam.location).to_track_quat("-Z","Y").to_euler()
camera(views[0][1])
A["blender"]=bpy.app.version_string;A["mesh_count"]=len(meshes);A["geometry_generated"]=True
A["limitations"]=["No calibrated depth or verified semantic braid reconstruction","Projected textures and connected-part candidates; no rig","4K interpolation not native detail","Source orientations inferred from template; polar bounds approximate"]
save()
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"groom_review.blend"))
for n,vec in views:
    camera(vec);scene.render.filepath=str(OUT/(n+".jpg"));bpy.ops.render.render(write_still=True)
board=Image.new("RGB",(4*640,2*665),(40,40,40));draw=ImageDraw.Draw(board)
for i,(n,_) in enumerate(views):
    im=Image.open(OUT/(n+".jpg"));x=i%4*640;y=i//4*665;board.paste(im,(x,y));draw.text((x+8,y+642),n,fill="white")
board.save(OUT/"review.jpg",quality=93)
# Native source and measurement comparison board.
board=Image.new("RGB",(3*512,2*540),(40,40,40));draw=ImageDraw.Draw(board)
for i,n in enumerate(NAMES):
    d=data[n]["hair"];im=Image.fromarray(d["rgb"]);x=i%3*512;y=i//3*540
    im.thumbnail((512,512));board.paste(im,(x,y));draw.text((x+8,y+515),n+" native "+str(d["native"]),fill="white")
board.save(OUT/"input_review.jpg",quality=93)
bpy.ops.object.select_all(action="DESELECT")
for o in meshes:o.select_set(True)
bpy.context.view_layer.objects.active=meshes[0]
bpy.ops.export_scene.gltf(filepath=str(OUT/"groom_review.glb"),export_format="GLB",use_selection=True,export_draco_mesh_compression_enable=False)
A["completed"]=True;save()
