"""P582 review-only unified reconstruction; no legacy meshes."""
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

source,out,model=map(Path,sys.argv[sys.argv.index("--")+1:])
out.mkdir(parents=True,exist_ok=True)
audit={"reviewOnly":True,"releaseApproved":False,"stages":{}}
def checkpoint(name,data):
    audit["stages"][name]=data
    (out/"audit.json").write_text(json.dumps(audit,indent=2))
def save(name):
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(name+".blend")))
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
# Shared scale estimated from bald head height. Hair/Assy use the same normalized image frame.
for g,vs in views.items():
    for n,v in vs.items():
        ref=views["bald"].get(n,views["bald"]["front"])
        x0,y0,x1,y1=ref["bbox"]
        rh,rw=ref["mask"].shape; h,w=v["mask"].shape
        scale=(y1-y0)/.24
        p,d=calibrate(n,[(x0+x1)/2,(y0+y1)/2],scale)
        p[0]*=w/rw;p[1]*=h/rh
        v.update(projection=p,direction=d)
# Interpolate measured silhouette support per height and angle, not invented photographs.
# Original masks are retained as the authoritative carving constraints.
def volume(vs, min_fraction=1.0, horizontal_only=False):
    known=sorted((angles[n],v) for n,v in vs.items() if n in angles)
    if len(known)<4: raise ValueError("Need four horizontal originals")
    z=np.linspace(-.20,.20,256)
    axis=np.linspace(-.20,.20,256)
    xx,yy=np.meshgrid(axis,axis,indexing="ij")
    supports=[]
    for a,v in known:
        p=v["projection"]; m=v["mask"]; lo=[];hi=[]
        for zz in z:
            row=int(round(p[1,2]*zz+p[1,3]))
            xs=np.flatnonzero(m[row]) if 0<=row<len(m) else []
            s=np.linalg.norm(p[0,:3])
            lo.append((xs[0]-p[0,3])/s if len(xs) else np.nan)
            hi.append((xs[-1]-p[0,3])/s if len(xs) else np.nan)
        supports.append((a,np.array(lo),np.array(hi)))
    votes=np.zeros((256,256,256),np.uint8)
    used=0
    for a in range(360):
        k=next((i for i,(b,_,_) in enumerate(supports) if b>a),0)
        b,l2,h2=supports[k];c,l1,h1=supports[k-1]
        t=((a-c)%360)/((b-c)%360)
        l=(1-t)*l1+t*l2;h=(1-t)*h1+t*h2
        r=xx*math.cos(math.radians(a))+yy*math.sin(math.radians(a))
        valid=np.isfinite(l)&np.isfinite(h)
        pass # interpolated supports are diagnostic only; original projections govern carving
    # Exact original masks preserve holes and constrain vertical views.
    for v in vs.values():
        if horizontal_only and v["name"] not in angles: continue
        used+=1
        p=v["projection"];m=v["mask"]
        for i in range(0,256,8):
            xyz=np.stack(np.meshgrid(axis[i:i+8],axis,z,indexing="ij"),-1)
            uv=np.rint(xyz@p[:,:3].T+p[:,3]).astype(int)
            x,y=uv[...,0],uv[...,1]
            valid=(x>=0)&(x<m.shape[1])&(y>=0)&(y<m.shape[0])
            hit=np.zeros(valid.shape,bool);hit[valid]=m[y[valid],x[valid]]>0
            votes[i:i+8]+=hit
    occ=votes>=math.ceil(used*min_fraction)
    if not occ.any():raise ValueError("Empty carved volume; check source alignment")
    return occ,[axis,axis,z]
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
headvol,axes=volume(views["bald"])
head=surface("UnifiedHead",headvol,axes)
save("01_head")
bpy.ops.object.select_all(action="DESELECT")
head.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(out/"head_only.glb"),export_format="GLB",use_selection=True)
checkpoint("head",{"vertices":len(head.data.vertices)})
# Hair-only silhouettes are preferred; Assy is used to bound the external volume.
hairvol,_=volume(views["hair"],.625,True)
from scipy.ndimage import label,binary_closing,binary_dilation,binary_erosion
# The assembled silhouette bounds the exterior; hair masks are evidence, not hard vetoes.
if "assy" not in views: raise ValueError("Assy references required")
outer,_=volume(views["assy"],.875,True)
# Preserve crown from assembled exterior; exclude deep head interior and unsupported lower regions.
z=axes[2][None,None,:]
head_top=axes[2][np.where(headvol)[2].max()]
upper=z>=head_top-.065
hairvol=outer & (binary_dilation(hairvol,iterations=2) | (upper & ~headvol))
hairvol &= ~binary_erosion(headvol,iterations=2)
checkpoint("hair_carving",{"method":"assy bounded multi-view voting","hair_votes_fraction":.625,"assy_votes_fraction":.875,"vertical_views_excluded_pending_calibration":True})
hairvol=binary_closing(hairvol,iterations=1)
labels,n=label(hairvol);counts=np.bincount(labels.ravel());counts[0]=0
hairvol=np.isin(labels,np.flatnonzero(counts>=max(64,counts.max()*.01)))
if not hairvol.any():raise ValueError("Empty independent hair")
hair=surface("UnifiedHair",hairvol,axes)
for obj,color in ((head,(.65,.42,.32,1)),(hair,(.42,.37,.32,1))):
    mat=bpy.data.materials.new(obj.name+" Review");mat.diffuse_color=color;mat.use_nodes=True
    mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value=color
    obj.data.materials.clear();obj.data.materials.append(mat)
    for poly in obj.data.polygons:poly.use_smooth=True
checkpoint("hair",{"voxels":int(hairvol.sum()),"vertices":len(hair.data.vertices)})
bpy.ops.object.select_all(action="DESELECT")
hair.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(out/"hair_only.glb"),export_format="GLB",use_selection=True)
head.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(out/"head_hair.glb"),export_format="GLB",use_selection=True)
save("head_hair")
checkpoint("outputs",{"qualityVerified":False,"geometryOnly":True})
