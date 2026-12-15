"""P587 original-image-only new head and hair; GLB review deliverable."""
import sys,json,math
from pathlib import Path
import bpy,cv2,numpy as np
from scipy.ndimage import gaussian_filter,binary_fill_holes
from geometry import surface
from masks import extract,head_silhouette
from calibration import calibrate
from regression import evaluate,regress
from calibration import propose
from texture import bake
from p587_face_relief import refine

source,out,model=map(Path,sys.argv[sys.argv.index("--")+1:])
out.mkdir(parents=True,exist_ok=True)
audit={"revision":"P587","reviewOnly":True,"releaseApproved":False,"source":"independent original images only","stages":{}}
def checkpoint(name,data):
    audit["stages"][name]=data
    (out/"audit.json").write_text(json.dumps(audit,indent=2))
    print("P587",name,json.dumps(data),flush=True)
def save(name):
    pass  # Requested output is GLB only.
angles={"front":0,"front_left":45,"left":90,"back_left":135,"back":180,"back_right":225,"right":270,"front_right":315}
sr=cv2.dnn_superres.DnnSuperResImpl_create()
sr.readModel(str(model));sr.setModel("fsrcnn",4)
cells=json.loads((source/"registration_review.json").read_text())["cells"]
views={}
for c in cells:
    if not c["geometry_reference"]: continue
    group,name=c["group"],c["direction"]
    img=cv2.imread(str(source/c["file"]))
    if img is None: raise ValueError(c["file"])
    native=img.shape[:2]
    if max(native)<1024: img=sr.upsample(img)
    h,w=img.shape[:2]; ratio=4096/max(h,w)
    img=cv2.resize(img,(round(w*ratio),round(h*ratio)),interpolation=cv2.INTER_LANCZOS4)
    rgb=cv2.cvtColor(img,cv2.COLOR_BGR2RGB)
    mask,_=(head_silhouette(rgb) if group=="bald" else extract(rgb))
    if group in ("hair","bald"):
        mask=cv2.imread(str(source/"sam_masks"/(group+"_"+name+".png")),0)
        if mask is None or mask.shape!=rgb.shape[:2]: raise ValueError("Missing SAM mask "+name)
    y,x=np.where(mask>0)
    views.setdefault(group,{})[name]={"name":name,"rgb":rgb,"mask":mask,"bbox":[int(x.min()),int(y.min()),int(x.max()),int(y.max())],"native":list(native)}
    folder=out/"sources"/group;folder.mkdir(parents=True,exist_ok=True)
    cv2.imwrite(str(folder/(name+".jpg")),img)
    cv2.imwrite(str(folder/(name+"_mask.png")),mask)
checkpoint("4k",{g:{n:{"native":v["native"],"processed":list(v["mask"].shape)} for n,v in vs.items()} for g,vs in views.items()})
# Calibrate hair against the assembled reference, preserving relative image scale.
for g,vs in views.items():
    for n,v in vs.items():
        ref=views["bald"].get(n,views["bald"]["front"])
        x0,y0,x1,y1=ref["bbox"]
        rh,rw=ref["mask"].shape;h,w=v["mask"].shape
        scale=(y1-y0)/.24
        p,d=calibrate(n,[(x0+x1)/2,(y0+y1)/2],scale)
        p[0]*=w/rw;p[1]*=h/rh
        if g=="hair" and (n in angles or n in views["assy"]):
            candidates=sorted((angles[k],k) for k in views["assy"] if k in angles)
            if not candidates: raise ValueError("No horizontal Assy references")
            a=angles.get(n,0)
            if n in views["assy"]:
                pair=[(n,1.)]
            else:
                j=next((i for i,(b,k) in enumerate(candidates) if b>a),0)
                b,k2=candidates[j];q,k1=candidates[j-1]
                t=((a-q)%360)/max(1,(b-q)%360)
                pair=[(k1,1-t),(k2,t)]
            bounds=np.zeros(4)
            for k,weight in pair:
                av=views["assy"][k];ah,aw=av["mask"].shape
                bounds+=weight*np.array(av["bbox"])/np.array([aw,ah,aw,ah])
            ah,aw=h,w
            ax0,ay0,ax1,ay1=bounds*np.array([aw,ah,aw,ah])
            v["assy_calibration_sources"]=pair
            hx0,hy0,hx1,hy1=v["bbox"]
            # Match crown and horizontal extent to the assembled image, not an arbitrary world height.
            ap,_=calibrate(n,[(x0+x1)/2,(y0+y1)/2],scale)
            ap[0]*=aw/rw;ap[1]*=ah/rh
            ratio=math.sqrt((hx1-hx0)/max(1,ax1-ax0)*(hy1-hy0)/max(1,ay1-ay0))
            p=ap.copy()*ratio
            p[0,3]=hx0+(ap[0,3]-ax0)*ratio
            p[1,3]=hy0+(ap[1,3]-ay0)*ratio
        v.update(projection=p,direction=d)
checkpoint("calibration",{g:{n:{"projection":v["projection"].tolist(),"assy_sources":v.get("assy_calibration_sources",[])} for n,v in vs.items()} for g,vs in views.items()})
def volume(vs,min_fraction=1.,horizontal_only=False):
    axis=np.linspace(-.20,.20,256)
    selected=[v for v in vs.values() if not horizontal_only or v["name"] in angles]
    votes=np.zeros((256,256,256),np.uint8)
    for v in selected:
        p=v["projection"];m=v["mask"]
        for i in range(0,256,8):
            xyz=np.stack(np.meshgrid(axis[i:i+8],axis,axis,indexing="ij"),-1)
            uv=np.rint(xyz@p[:,:3].T+p[:,3]).astype(int)
            x,y=uv[...,0],uv[...,1]
            valid=(x>=0)&(x<m.shape[1])&(y>=0)&(y<m.shape[0])
            hit=np.zeros(valid.shape,bool);hit[valid]=m[y[valid],x[valid]]>0
            votes[i:i+8]+=hit
    occ=votes>=math.ceil(len(selected)*min_fraction)
    if not occ.any():raise ValueError("Empty carved volume")
    return occ,[axis]*3
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
headvol,axes=volume(views["bald"])
head=surface("UnifiedHead",headvol,axes)
save("01_head")
bpy.ops.object.select_all(action="DESELECT")
head.select_set(True)

checkpoint("head",{"vertices":len(head.data.vertices)})
# Hair-only silhouettes are preferred; Assy is used to bound the external volume.
hairvol,_=volume(views["hair"],.75,False)
outer,_=volume(views["assy"],.875,False)
from scipy.ndimage import binary_erosion
hairvol &= outer & ~binary_erosion(headvol,iterations=2)
# Recover only supported crown gaps near existing hair, not an unrestricted shell.
from scipy.ndimage import binary_dilation
crown=np.broadcast_to((axes[2]>.045)[None,None,:],headvol.shape)
hairvol |= outer & ~binary_erosion(headvol,iterations=2) & crown & binary_dilation(hairvol,iterations=8) & binary_dilation(headvol,iterations=8)
from scipy.ndimage import label,binary_closing
checkpoint("hair_carving",{"method":"assy calibrated hair votes with head exclusion","assy_fill":"bounded crown repair","vertical_calibration_pending":any(n not in views["assy"] for n in ("top","bottom"))})
hairvol=binary_closing(hairvol,iterations=2)
labels,n=label(hairvol);counts=np.bincount(labels.ravel());counts[0]=0
hairvol=np.isin(labels,np.flatnonzero(counts>=max(64,counts.max()*.001)))
if not hairvol.any():raise ValueError("Empty independent hair")
hair=surface("UnifiedHair",hairvol,axes)
hair.data.validate(verbose=True)
hair.data.update()
for obj,color in ((head,(.65,.42,.32,1)),(hair,(.42,.37,.32,1))):
    mat=bpy.data.materials.new(obj.name+" Review");mat.diffuse_color=color;mat.use_nodes=True
    mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value=color
    obj.data.materials.clear();obj.data.materials.append(mat)
    for poly in obj.data.polygons:poly.use_smooth=True
checkpoint("hair",{"voxels":int(hairvol.sum()),"vertices":len(hair.data.vertices)})
# Bound UV island count before baking; retain original 4K source images.
for obj in (head,hair):
    bpy.context.view_layer.objects.active=obj
    mod=obj.modifiers.new("Texture review topology","DECIMATE")
    mod.ratio=min(1.,18000/max(1,len(obj.data.polygons)))
    bpy.ops.object.modifier_apply(modifier=mod.name)

save("geometry_checkpoint")
head.data.validate(verbose=True)
hair.data.validate(verbose=True)
head_before=evaluate([head],views["bald"])
snapshot=[v.co.copy() for v in head.data.vertices]
relief=refine(head,views["bald"])
bpy.context.view_layer.update()
head_after=evaluate([head],views["bald"])
if any(head_after[k]["iou"] < head_before[k]["iou"]-.002 for k in head_before):
    for v,p in zip(head.data.vertices,snapshot): v.co=p
    head.data.update()
    bpy.context.view_layer.update()
    relief["rolled_back"]=True
checkpoint("facial_relief",relief)
hair_review=regress([hair],views["hair"],propose,None,limit=12,seconds=120,threshold=.95)
assy_review=evaluate([head,hair],views["assy"],None)
head_review=evaluate([head],views["bald"],None)
checkpoint("silhouette_review",{"hair":hair_review,"assy":assy_review,"head":head_review})
checkpoint("texture_head",bake(head,list(views["bald"].values()),size=4096,unlit=False))
save("texture_head_checkpoint")
checkpoint("texture_hair",bake(hair,list(views["hair"].values()),size=4096,unlit=True))
bpy.ops.object.select_all(action="DESELECT")
head.select_set(True)
hair.select_set(True)
head["source"]="original bald references"
hair["source"]="original independent hair references"
head["review_only"]=True
hair["review_only"]=True
path=out/"lucia_P587.glb"
bpy.ops.export_scene.gltf(filepath=str(path),export_format="GLB",use_selection=True)
# Reimport the actual deliverable, not merely check for file existence.
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(path))
meshes=[o for o in bpy.context.scene.objects if o.type=="MESH"]
assert any(o.name.startswith("UnifiedHead") for o in meshes)
assert any(o.name.startswith("UnifiedHair") for o in meshes)
assert all(len(o.data.vertices)>0 and len(o.data.polygons)>0 for o in meshes)
checkpoint("outputs",{"glb":str(path),"bytes":path.stat().st_size,"reimport_pass":True,"meshes":len(meshes),"qualityVerified":False,"geometryOnly":False,"silhouetteGate":hair_review["silhouette_gate"] and all(r["iou"]>=.95 for r in assy_review.values()) and all(r["iou"]>=.95 for r in head_review.values()),"rigged":False,"review_only":True})
