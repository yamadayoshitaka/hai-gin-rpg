"""P496 source-only hair build; restore head only AFTER source export."""
import os,json,base64,zlib,sys,math
from pathlib import Path
import bpy,numpy as np
from scipy import ndimage as ndi
from scipy.interpolate import PchipInterpolator
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from PIL import Image,ImageDraw
sys.path.insert(0,str(Path(__file__).resolve().parent))
from p495_source_geometry import make_views,source_shell,lift_rails,project,ray,sample
from p496_ribbon import ribbon
from p496_local_regression import ribbon_parts,nape_bun
from p494_regression import optimize,mount,build,iou
O=Path(os.environ["GROOM_OUT"]).resolve();O.mkdir(parents=True,exist_ok=True)
D=json.loads(zlib.decompress(base64.b64decode(Path(os.environ["GROOM_TEN"]).read_text())))
assert D["schema"]=="p489-ten-view-boundary-review-v1"
A={"revision":"P496","review_only":True,"releaseApproved":False,"quality_pass":False,"completed":False,"geometry_generated":False,"source_sha256":D["source_sha256"],"limitations":["Local ribbon and nape/bun correction uses bounded candidate search on sampled source silhouettes; attachment and exact internal topology remain estimates","Independent drawn views, uncalibrated cameras and inferred cavity/depth","Existing native-resolution source masks and candidate rails, not new image generation or true higher-resolution source","Part-local masks are approximate source regions, not manually verified semantic segmentation","No physical strand identity, no rig or hair simulation"]}
def save():(O/"audit.json").write_text(json.dumps(A,indent=2,allow_nan=False))
save()
# Factory scene, explicitly no head mesh.
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
def decode(m,key):
    w,h=m["size"]
    return np.unpackbits(np.frombuffer(zlib.decompress(base64.b64decode(m[key])),np.uint8))[:w*h].reshape(h,w).astype(bool)
masks={n:(decode(m,"hair_mask_zlib_b64"),decode(m,"accessory_mask_zlib_b64")) for n,m in D["masks"].items()}
views=make_views(masks);H=1.;C=np.zeros(3)
A["source_camera"]={"source_scale":views["front"]["sc"],"head_used":False,"per_view":{n:{"cx":v["cx"],"cy":v["cy"],"flip":v["flip"]} for n,v in views.items()}}
tracks=[];rails={}
for tr in D["tracks"]:
    n=tr["view"];v=views[n];N=tr["station_count"]
    co=np.frombuffer(zlib.decompress(base64.b64decode(tr["coordinates_i16_halfpx_zlib_b64"])),dtype="<i2").reshape(N,3,2).astype(float)*.5
    ok=np.unpackbits(np.frombuffer(base64.b64decode(tr["confidence_bits_b64"]),np.uint8))[:N].astype(bool)
    if v["flip"]:co[:,:,0]=v["m"].shape[1]-1-co[:,:,0]
    ok&=sample(v["sdf"],co[:,1])>0
    tracks.append((tr["id"],n,tr["semantic_group"],co,ok))
    fine=np.linspace(0,1,N*10);idx=np.minimum(N-2,np.floor(fine*(N-1)).astype(int))
    rails[tr["id"]]=PchipInterpolator(np.linspace(0,1,N),co,axis=0)(fine).astype(np.float32)
    rails[tr["id"]+"_supported"]=ok[idx]&ok[idx+1]
np.savez_compressed(O/"refined_source_rails.npz",**rails)
A["source_rails"]={"native_stations":sum(len(t[3]) for t in tracks),"interpolated_stations":sum(len(t[3])*10 for t in tracks),"native_detail_increased":False}
def material(name,rgb):
    m=bpy.data.materials.new(name);m.use_nodes=True
    bs=m.node_tree.nodes.get("Principled BSDF");bs.inputs["Base Color"].default_value=(*rgb,1);bs.inputs["Roughness"].default_value=.42;m.diffuse_color=(*rgb,1)
    return m
base_mat=material("P496_base_silver",[.24,.21,.19])
mats=[material("P496_silver_%d"%i,list(np.array([.34,.30,.28])*k)) for i,k in enumerate(np.linspace(.78,1.17,7))]
shell,source_tree,GC=source_shell(views,scene,base_mat,A);save()
print("P496_SOURCE_SHELL",A["source_shell"],flush=True)
rng=np.random.default_rng(495);curveobjs=[]
def bundle(name,p,w,region,n=12):
    p=np.asarray(p);w=np.asarray(w)
    arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    uniq,idx=np.unique(arc,return_index=True)
    if len(uniq)<5:return
    N=int(np.clip(arc[-1]/.0028,40,240))
    ts=np.linspace(0,arc[-1],N);p=PchipInterpolator(uniq,p[idx],axis=0)(ts);w=np.interp(ts,uniq,w[idx])
    axis=np.gradient(p,axis=0);axis/=np.maximum(1e-9,np.linalg.norm(axis,axis=1,keepdims=True))
    normal=p-GC;normal-=axis*np.sum(normal*axis,axis=1)[:,None];normal/=np.maximum(1e-9,np.linalg.norm(normal,axis=1,keepdims=True))
    for i in range(1,N):
        if normal[i]@normal[i-1]<0:normal[i]*=-1
    lat=np.cross(axis,normal);lat/=np.maximum(1e-9,np.linalg.norm(lat,axis=1,keepdims=True))
    t=np.linspace(0,1,N);taper=.18+.82*np.minimum(1,np.minimum(t/.065,(1-t)/.15))
    cu=bpy.data.curves.new(name,"CURVE");cu.dimensions="3D";cu.bevel_depth=.003;cu.bevel_resolution=1;cu.use_fill_caps=True
    for m in mats:cu.materials.append(m)
    # Rounded central lock with finer outer fibres; no head clipping.
    paths=[(p,np.maximum(.0006,w*.31*taper))]
    for j in range(n):
        a=2*j/max(1,n-1)-1;phase=float(rng.uniform(0,2*np.pi))
        off=w*(.84*a+.015*np.sin(t*2*np.pi+phase))*taper
        height=w*(.30*np.sqrt(max(0,1-a*a))+.025*np.sin(t*2*np.pi+phase))
        q=p+lat*off[:,None]+normal*height[:,None]
        rr=np.maximum(.00035,w*(1.20/n)*taper)
        paths.append((q,rr))
    for j,(q,rr) in enumerate(paths):
        sp=cu.splines.new("POLY");sp.points.add(len(q)-1);sp.material_index=(j+len(name))%len(mats)
        for pt,x,r in zip(sp.points,q,rr):pt.co=(*x,1);pt.radius=float(r/.003)
    ob=bpy.data.objects.new(name,cu);scene.collection.objects.link(ob);ob["groom_region"]=region;curveobjs.append(ob)
lift_rails(tracks,views,source_tree,scene,mats,bundle,A)
accessories=ribbon(views,scene,A);save()
print("P496_RIBBON",A["ribbon_measurements"],flush=True)
# Save editable sources before generating evaluated meshes.
bpy.ops.wm.save_as_mainfile(filepath=str(O/"P496_source_editable.blend"))
def evaluate(objects):
    out=[];bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
    for ob in objects:
        me=bpy.data.meshes.new_from_object(ob.evaluated_get(dg),depsgraph=dg)
        o=bpy.data.objects.new(ob.name+"_mesh",me);scene.collection.objects.link(o);o.matrix_world=ob.matrix_world.copy();o["groom_region"]=ob["groom_region"];out.append(o)
    return out
hair=shell+evaluate(curveobjs);access=evaluate(accessories)
# Preserve shell seam geometry: all shell pieces receive identical
# affine transform, rather than optimizing their seams independently.
regions=[ob["groom_region"] for ob in shell]
for ob in shell:ob["groom_region"]="source_shell"
optimize(hair,access,views,ray,1.,C,GC,O,A)
for ob,r in zip(shell,regions):ob["groom_region"]=r
save()
nape_bun(hair,tracks,views,ray,A);save()
ribbon_parts(access,views,ray,A);save()
def export(objects,path):
    bpy.ops.object.select_all(action="DESELECT")
    for ob in objects:ob.hide_set(False);ob.hide_render=False;ob.select_set(True)
    bpy.context.view_layer.objects.active=objects[0]
    bpy.ops.export_scene.gltf(filepath=str(path),export_format="GLB",use_selection=True,export_animations=False,export_draco_mesh_compression_enable=False)
def review(hair,access,views,prefix,skin_tree=None):
    ht=build(hair);at=build(access);data={}
    for n,v in views.items():
        target=v["m"];h,w=target.shape;hp=np.zeros_like(target);ap=np.zeros_like(target);rgb=np.zeros((h,w,3),np.uint8)+35
        for y in range(h):
            for x in range(w):
                p,d=ray(v,(x,y));hh,hn,_,dh=ht.ray_cast(p,d,5.);ah,an,_,da=at.ray_cast(p,d,5.)
                hp[y,x]=hh is not None;ap[y,x]=ah is not None;hits=[]
                if hh is not None:hits.append((dh,hn,np.array([183,172,160])))
                if ah is not None:hits.append((da,an,np.array([55,77,118])))
                if skin_tree is not None:
                    sh,sn,_,ds=skin_tree.ray_cast(p,d,5.)
                    if sh is not None:hits.append((ds,sn,np.array([205,165,145])))
                if hits:
                    _,no,col=min(hits,key=lambda z:z[0]);rgb[y,x]=np.uint8(col*(.42+.58*abs(float(no.dot(-d)))))
        Image.fromarray(rgb).save(O/(n+"_"+prefix+"_projection.jpg"),quality=95)
        if skin_tree is None:
            data[n]={"hair_only_iou":iou(hp,target),"ribbon_only_iou":iou(ap,v["acc"]) if v["acc"].any() else None}
            pic=np.zeros((h,w,3),np.uint8)+35;pic[target&hp]=[190,190,190];pic[target&~hp]=[230,65,60];pic[hp&~target]=[60,140,230]
            Image.fromarray(pic).save(O/(n+"_hair_only_fit.png"))
            if v["acc"].any():
                tgt=v["acc"];pic[:]=35;pic[tgt&ap]=[190,190,190];pic[tgt&~ap]=[230,65,60];pic[ap&~tgt]=[60,140,230]
                Image.fromarray(pic).save(O/(n+"_ribbon_only_fit.png"))
    return data
A["hair_only_full_resolution"]=review(hair,access,views,"hair_only");save()
# Independent local measurement: derive rear lower region from the
# source bun rails and outer mask. Report as a proxy, not ground-truth
# segmentation; it includes adjacent gathered hair.
v=views["back"];pts=[]
for tid,n,g,co,ok in tracks:
    if n=="back" and g=="bun":pts.extend(co[ok].reshape(-1,2))
pts=np.asarray(pts);assert len(pts)>10
y0=max(0,int(np.quantile(pts[:,1],.05)));y1=min(v["m"].shape[0],int(np.quantile(pts[:,1],.98))+8)
x0=max(0,int(np.quantile(pts[:,0],.02))-8);x1=min(v["m"].shape[1],int(np.quantile(pts[:,0],.98))+8)
roi=np.zeros_like(v["m"]);roi[y0:y1,x0:x1]=True
target=roi&v["m"];part=[ob for ob in hair if ob["groom_region"] in ("nape_base","bun","rear_base","braid")]
ptree=build(part);pred=np.zeros_like(target)
for y in range(y0,y1):
    for x in range(x0,x1):
        p,d=ray(v,(x,y));pred[y,x]=ptree.ray_cast(p,d,5.)[0] is not None
A["rear_nape_bun_local"]={"bbox":[x0,y0,x1,y1],"iou":iou(pred,target),"target_pixels":int(target.sum()),"coverage":float((pred&target).sum()/max(1,target.sum())),"proxy_region":True}
pic=np.zeros((*target.shape,3),np.uint8)+35;pic[target&pred]=[190,190,190];pic[target&~pred]=[230,65,60];pic[pred&~target]=[60,140,230]
Image.fromarray(pic).save(O/"back_nape_bun_local_fit.png")
# Part-only independent review.
for label,obs in [("nape", [o for o in hair if o["groom_region"]=="nape_base"]),("bun",[o for o in hair if o["groom_region"]=="bun"]),("ribbon",access)]:
    if not obs:continue
    t=build(obs);panels=[]
    for n in ("back","right","left","right_rear_45","left_rear_45"):
        v=views[n];h,w=v["m"].shape;im=np.zeros((h,w,3),np.uint8)+35
        for y in range(h):
            for x in range(w):
                p,d=ray(v,(x,y));hit,no,_,_=t.ray_cast(p,d,5.)
                if hit is not None:im[y,x]=np.uint8(np.array([56,78,118] if label=="ribbon" else [182,171,159])*(.42+.58*abs(float(no.dot(-d)))))
        panels.append(Image.fromarray(im))
    sheet=Image.new("RGB",(sum(i.width for i in panels),max(i.height for i in panels)+22),(35,35,35));dr=ImageDraw.Draw(sheet);off=0
    for n,p in zip(("back","right","left","right_rear_45","left_rear_45"),panels):dr.text((off+3,4),n,fill="white");sheet.paste(p,(off,22));off+=p.width
    sheet.save(O/("part_"+label+"_review.jpg"),quality=95)
export(hair+access,O/"P496_hair_only_review.glb")
# Save evaluated hair collection, and record original coordinates.
names=[ob.name for ob in hair+access];hairnames={ob.name for ob in hair}
crown=np.array([tuple(ob.matrix_world@v.co) for ob in shell for v in ob.data.vertices])
crown=crown[crown[:,2]>.70];assert len(crown)>100
bounds={"lo":np.quantile(crown,.005,axis=0).tolist(),"hi":np.quantile(crown,.995,axis=0).tolist()}
A["source_export_before_head"]=True;A["source_crown_bounds"]=bounds;A["geometry_generated"]=True;save()
bpy.ops.wm.save_as_mainfile(filepath=str(O/"P496_source_geometry.blend"))
print("P496_SOURCE_COMPLETE",A["rear_nape_bun_local"],flush=True)
# Only now read the head checkpoint and append the finished source hair.
bpy.ops.wm.open_mainfile(filepath=os.environ["GROOM_FACE_BLEND"])
scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update()
skin=bpy.data.objects["Character_skin_continuous"]
faceparts=[o for o in scene.objects if o.type=="MESH" and o.name.startswith("Character_") and not o.name.startswith("Character_hair_")]
dg=bpy.context.evaluated_depsgraph_get();ev=skin.evaluated_get(dg);me=ev.to_mesh()
head=np.array([tuple(ev.matrix_world@v.co) for v in me.vertices])
tree=BVHTree.FromPolygons([Vector(p) for p in head.tolist()],[tuple(p.vertices) for p in me.polygons]);ev.to_mesh_clear()
lo=head.min(0);hi=head.max(0);H=float(hi[2]-lo[2]);C=(lo+hi)*.5;headgc=np.array([C[0],C[1],lo[2]+.69*H])
skull=head[head[:,2]>lo[2]+.72*H];hlo=np.quantile(skull,.005,axis=0);hhi=np.quantile(skull,.995,axis=0)
clo=np.asarray(bounds["lo"]);chi=np.asarray(bounds["hi"])
# One uniform scale chosen by crown width/depth; no clipping or
# deformation of the already exported source-only hair.
scale=float(np.mean((hhi[:2]-hlo[:2])/(chi[:2]-clo[:2]))*1.10)
shift=np.r_[((hhi+hlo)*.5-scale*(chi+clo)*.5)[:2],hi[2]+.025*H-scale*chi[2]]
mat=Matrix.Diagonal((scale,scale,scale,1.));mat.translation=Vector(shift)
# Blender's library loader replaces requested name entries with RNA objects.
# Keep a separate immutable name manifest and classify loaded objects by
# their saved semantic property, not by the mutable request list.
manifest=tuple(names)
expected_hair=len(hairnames)
with bpy.data.libraries.load(str(O/"P496_source_geometry.blend"),link=False) as (src,dst):
    missing=set(manifest)-set(src.objects)
    assert not missing, "source objects missing: "+str(sorted(missing))
    dst.objects=list(manifest)
loaded=list(dst.objects)
assert len(loaded)==len(manifest), "source object load count mismatch"
hair=[];access=[]
for ob in loaded:
    assert ob is not None and ob.type=="MESH", "invalid source mesh"
    scene.collection.objects.link(ob);ob.matrix_world=mat@ob.matrix_world
    (access if ob.get("groom_region")=="accessory" else hair).append(ob)
assert len(hair)==expected_hair and len(access)==len(manifest)-expected_hair and hair and access, "source part classification mismatch"
A["mount_import"]={"hair_objects":len(hair),"accessory_objects":len(access),"manifest_count":len(manifest)}
print("P496_MOUNT_IMPORT",A["mount_import"],flush=True);save()
for ob in list(scene.objects):
    if ob.type=="MESH" and ob not in faceparts+hair+access:bpy.data.objects.remove(ob,do_unlink=True)
bpy.context.view_layer.update()
for v in views.values():
    v["sc"]*=scale;v["sy"]*=scale
    v["rc"]=v["rc"]*scale+float(shift@v["r"]);v["uc"]=v["uc"]*scale+float(shift@v["u"])
A["initial_mount"]={"scale":scale,"shift":shift.tolist(),"head_read_after_source_export":True}
mount(hair,access,head,views,project,sample,headgc,H,A,O);save()
review(hair,access,views,"mounted",tree)
export(faceparts+hair+access,O/"P496_assembled_review.glb")
bpy.ops.wm.save_as_mainfile(filepath=str(O/"P496_mounted_review.blend"))
hair_scores=[v["hair_only_iou"] for v in A["hair_only_full_resolution"].values()]
acc_scores=[v["ribbon_only_iou"] for v in A["hair_only_full_resolution"].values() if v["ribbon_only_iou"] is not None]
A["hair_only_score"]={"mean":float(np.mean(hair_scores)),"minimum":float(min(hair_scores)),"ribbon_mean":float(np.mean(acc_scores))}
A["quality_gates"]={"hair_only_min_90":bool(min(hair_scores)>=.90),"ribbon_mean_90":bool(np.mean(acc_scores)>=.90),"rear_nape_bun_proxy_90":bool(A["rear_nape_bun_local"]["iou"]>=.90),"mount_coverage_99":bool(A["mount_regression"]["after"]["uncovered_fraction"]<=.01),"mount_gap_below_1":bool(A["mount_regression"]["after"]["excessive_gap_fraction"]<=.01),"hair_topology_preserved":True}
A["quality_pass"]=all(A["quality_gates"].values());A["completed"]=True;save()
print("P496_REVIEW_COMPLETE",A["hair_only_score"],A["quality_gates"],flush=True)
if not A["quality_pass"]:raise RuntimeError("P496 review exported; independent source and mount quality gates not met")
