"""P527 single-volume hair reconstruction; no previous hair mesh or separately
generated ribbon. Exact P516 GLB is immutable. Registered cameras are estimates.
Hair-only alpha openings are visibility constraints, not through-cut masks."""
import json,math,gc,os,hashlib
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy import ndimage as ndi
from PIL import Image,ImageDraw
import cv2
cv2.setNumThreads(2)
O=Path("work/p527");O.mkdir(parents=True,exist_ok=True)
I=O/"intake"
manifest=json.loads((I/"candidate_manifest.json").read_text())
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
path=next(Path("work/p527-head").rglob(os.environ.get("HEAD_GLB_NAME","P516_head_assy.glb")))
bpy.ops.import_scene.gltf(filepath=str(path))
head=[o for o in bpy.context.scene.objects if o.type=="MESH"]
assert len(head)>=8
def mesh_arrays(obs):
    pp=[];ff=[];k=0
    for o in obs:
        v=np.array([tuple(o.matrix_world@x.co) for x in o.data.vertices],np.float32)
        pp.append(v);ff.extend(tuple(k+i for i in f.vertices) for f in o.data.polygons);k+=len(v)
    return np.concatenate(pp),ff
hp,hf=mesh_arrays(head)
def head_digest():
    pp,ff=mesh_arrays(head)
    h=hashlib.sha256(pp.tobytes())
    for f in ff:h.update(np.asarray(f,np.int32).tobytes())
    return h.hexdigest()
head_before=head_digest()
# The source reference is explicitly registered to this character.
# All target ratios below are derived from the approved full-head reference
# review, not from independent hair-only canvas dimensions.
cfg_path=Path("assets/face-jobs")/manifest["character"]/"three-sheet-v1/hair-source-v2/assembly_registration.json"
cfg=json.loads(cfg_path.read_text())
assert cfg["character"]==manifest["character"] and cfg["identity_sha256"]==manifest["identity_sha256"]
assert manifest["character"]==os.environ.get("CHARACTER",manifest["character"])
if os.environ.get("P529_PROFILE"):
    proof=json.loads(Path("work/p529/head_provenance.json").read_text())
    assert proof["character"]==manifest["character"] and proof["identity_sha256"]==manifest["identity_sha256"]
    assert proof["head_sha256"]==hashlib.sha256(path.read_bytes()).hexdigest()
elif manifest["character"]!="lucia":
    assert str(cfg.get("approved_head_run"))==os.environ.get("HEAD_RUN"),"head artifact is not bound to this character"
def part_center(tag):
    tag=cfg.get("head_part_tags",{}).get(tag,tag).lower()
    oo=[o for o in head if tag in o.name.lower()]
    assert oo,("required normalized head part missing",tag)
    q,_=mesh_arrays(oo);return (q.min(0)+q.max(0))*.5
eyeL=part_center("eyeball_l");eyeR=part_center("eyeball_r")
earL=part_center("ear_l");earR=part_center("ear_r")
mouth=part_center("lips")
nose_tag=cfg.get("head_part_tags",{}).get("nose","nose").lower()
nose_p,_=mesh_arrays([o for o in head if nose_tag in o.name.lower()])
nose=nose_p[np.argmin(nose_p[:,1])]
landmarks={"eye_L":eyeL,"eye_R":eyeR,"ear_L":earL,"ear_R":earR,"mouth":mouth,"nose":nose}
registration={}
ht=BVHTree.FromPolygons([Vector(v) for v in hp],hf,all_triangles=False)
skin=[o for o in head if not any(k in o.name.lower() for k in ("ear_","eyeball","oral"))]
assert skin
sp,sf=mesh_arrays(skin);st=BVHTree.FromPolygons([Vector(v) for v in sp],sf,all_triangles=False)
lo,hi=hp.min(0),hp.max(0);H=float(hi[2]-lo[2])
assert .8<H<1.2,(lo,hi)
print("P527_P516_BOUNDS",lo,hi,flush=True)
expected=["front","right_45","right","right_rear_45","back","left_rear_45","left","left_45","top","bottom"]
names=[n for n in expected if "hair/"+n in manifest["slots"]]
assert len(names)>=8 and "front" in names
import sys
sys.path.insert(0,str(Path(__file__).parent))
from p527_source_recognition import hair_regions
V={};raws={};measure={};texture_checks={};part_recognition={};part_tiles={}
clean_sheet=Image.open(I/"hair_sheet_original.png").convert("RGB")
def read(key):
    r=manifest["slots"][key];im=Image.open(I/r["path"]).convert("RGBA")
    a=np.asarray(im);return a,r
# Independent source images share a 519px tall hair-only reference canvas.
# Establish one isotropic scale from front crown width relative to approved
# head, then keep the same scale in other cameras; do not stretch each view.
a,_=read("hair/front");m=a[:,:,3]>=128;ys,xs=np.where(m)
y0,y1=ys.min(),ys.max();w0=a.shape[1]
upper=m.copy();upper[int(y0+.48*(y1-y0)):]=False
_,ux=np.where(upper)
crown=sp[(sp[:,2]>hi[2]-.40*H)&(sp[:,2]<hi[2]-.12*H)]
assert len(crown)>100
crownw=float(np.ptp(crown[:,0]))
# Clearance allowance estimates initial camera registration, not geometry.
native_scale=(crownw+.045*H)/max(1,np.ptp(ux))
common_scale=native_scale*a.shape[0]
crown_z=float(hi[2]+.035*H)
for n in names:
    k=expected.index(n)
    a,r0=read("hair/"+n);hh,ww=a.shape[:2]
    sc=4096/max(hh,ww);wh=(round(ww*sc),round(hh*sc))
    alpha=cv2.resize(a[:,:,3],wh,interpolation=cv2.INTER_LINEAR);mask=alpha>=128
    # Keep every contour and interior gap. Remove only isolated one-native-
    # pixel specks without any surviving main component contact.
    lab,num=ndi.label(mask);counts=np.bincount(lab.ravel())
    keep=counts>=max(8,int(sc*sc*.6));keep[0]=False;mask=keep[lab]
    del lab
    yy,xx=np.where(mask);assert len(xx)>100,n
    # Record every row's foreground runs, not only its left/right extremes.
    runs=[];outer=np.zeros_like(mask)
    for y in range(mask.shape[0]):
        changes=np.flatnonzero(np.diff(np.r_[False,mask[y],False].astype(np.int8)))
        runs.append(changes.tolist())
        if len(changes):outer[y,changes[0]:changes[-1]]=True
    contours,hier=cv2.findContours(mask.astype(np.uint8),cv2.RETR_TREE,cv2.CHAIN_APPROX_NONE)
    loops=[{"parent":int(hier[0,j,3]),"xy":c.reshape(-1,2).tolist()} for j,c in enumerate(contours) if len(c)>5]
    # Save exact 4K derived masks and every row dimension, retain holes.
    dst=O/"measure";dst.mkdir(exist_ok=True)
    Image.fromarray(mask.astype(np.uint8)*255).save(dst/(n+"_4k_mask.png"))
    (dst/(n+"_contours.json")).write_text(json.dumps({"size":wh,"row_runs":runs,"loops":loops},separators=(",",":")))
    # Register the source hair to the full-head reference BEFORE carving.
    # Solve positive isotropic similarity from its measured face landmarks
    # to actual P516 head-part projections. Hair-only alpha bbox is mapped
    # into the measured full-head hair bbox, with no independent axis stretch.
    if k<8:
        ang=-k*np.pi/4
        d=np.array([np.sin(ang),-np.cos(ang),0.]);r=np.array([np.cos(ang),np.sin(ang),0.]);u=np.array([0.,0.,1.])
    else:
        d=np.array([0.,0.,1. if n=="top" else -1.]);r=np.array([1.,0.,0.]);u=np.array([0.,1. if n=="top" else -1.,0.])
    srcbox=np.array([xx.min(),yy.min(),xx.max(),yy.max()],float)
    ref=cfg["views"][n]
    box=np.asarray(ref["hair_bbox_review_px"],float)
    anchor=ref.get("landmarks_review_px",{})
    if len(anchor)>=2:
        aa=np.asarray(list(anchor.values()),float)*[1,-1]
        bb=np.array([[landmarks[key]@r,landmarks[key]@u] for key in anchor])
        ac=aa-aa.mean(0);bc=bb-bb.mean(0)
        ref_scale=float((ac*bc).sum()/max((ac*ac).sum(),1e-9))
        assert ref_scale>0,("invalid source orientation",n,ref_scale)
        origin=bb.mean(0)-aa.mean(0)*ref_scale
        residual=float(np.sqrt(np.mean(np.sum((aa*ref_scale+origin-bb)**2,axis=1))))
        mode="assembly face landmarks similarity"
    else:
        # Rear/overhead views have no visible face landmarks. Their sizes
        # are tied to the front anatomical reference scale; centers are
        # anchored to the actual crown projection. No claim of exact pose.
        ref_scale=registration["front"]["reference_scale"]
        origin=None;residual=None;mode="assembly envelope with inherited front scale"
    # Hair-only and full assembly may have different extent below the
    # skull (ribbon hidden by face). Fit the head-covering width first;
    # height discrepancy is recorded, not stretched.
    source_width=max(1,srcbox[2]-srcbox[0]);source_height=max(1,srcbox[3]-srcbox[1])
    target_width=(box[2]-box[0])*ref_scale
    target_height=(box[3]-box[1])*ref_scale
    scale=target_width/source_width
    assert .00003<scale<.002,("registration scale unreasonable",n,scale)
    cx=(srcbox[0]+srcbox[2])*.5;cy=srcbox[1]
    if origin is not None:
        rc=(box[0]+box[2])*.5*ref_scale+origin[0]
        uc=-box[1]*ref_scale+origin[1]
    elif k<8:
        cr=crown@r;rc=float((cr.min()+cr.max())*.5)
        uc=float(registration["front"]["target_top"])
    else:
        cr=crown@r;cu=crown@u
        rc=float((cr.min()+cr.max())*.5)
        uc=float((cu.min()+cu.max())*.5+source_height*scale*.5)
    registration[n]={"method":mode,"reference_scale":ref_scale,"source_scale":scale,"landmark_rmse":residual,
        "source_bbox_4k":srcbox.tolist(),"assembly_bbox_review_px":box.tolist(),
        "target_width":float(target_width),"target_height_from_reference":float(target_height),
        "registered_hair_height":float(source_height*scale),"target_top":float(uc),"target_center_u":float(rc),
        "hair_width_to_head_height":float(target_width/H),"hair_height_to_head_height":float(source_height*scale/H),
        "height_difference":float(source_height*scale-target_height)}
    # For bounded memory, distance transform the 4K mask and store float32.
    # Native photo detail is not invented by interpolation.
    sdf=(ndi.distance_transform_edt(mask)-ndi.distance_transform_edt(~mask)).astype(np.float32)*scale
    out_sdf=(ndi.distance_transform_edt(outer)-ndi.distance_transform_edt(~outer)).astype(np.float32)*scale
    # Store only the bbox with margin and adjust projection pixel origin.
    x0=max(0,int(xx.min())-100);x1=min(wh[0],int(xx.max())+101)
    y0=max(0,int(yy.min())-100);y1=min(wh[1],int(yy.max())+101)
    rgb=cv2.resize(a[:,:,:3],wh,interpolation=cv2.INTER_CUBIC)[y0:y1,x0:x1].copy()
    mk=mask[y0:y1,x0:x1].copy();oo=outer[y0:y1,x0:x1].copy()
    # Texture pixels come ONLY from the immutable RGB PNG, not mask
    # annotations, dimension images or the comparison render.
    row,col=r0["sheet_cell"];SW,SH=clean_sheet.size
    cell=clean_sheet.crop((round(col*SW/5),round(row*SH/2),round((col+1)*SW/5),round((row+1)*SH/2)))
    raw=np.array(cell)
    assert raw.shape[:2]==a.shape[:2],("source cell shape mismatch",n)
    z=raw.astype(np.int16)
    green=z[:,:,1]-np.maximum(z[:,:,0],z[:,:,2])
    good=(a[:,:,3]>=220)&(green<=12)
    assert good.sum()>100,n
    # Remove green-screen contamination before resizing; exclude outer
    # transition pixels from color sampling while retaining their geometry.
    safe=ndi.binary_erosion(good,iterations=1)
    if safe.sum()<100:safe=good
    near=ndi.distance_transform_edt(~safe,return_distances=False,return_indices=True)
    raw=raw[near[0],near[1]];del near
    # Adaptive native-image material/detail candidates; no navy-specific
    # threshold. Retain the single rooted solid, labels only guide finish.
    ribbon,detail,part_recognition[n]=hair_regions(raw,good)
    tile=raw.copy()
    tile[detail]=(tile[detail].astype(float)*.55+np.array([245,180,45])*.45).astype(np.uint8)
    tile[ribbon]=(tile[ribbon].astype(float)*.40+np.array([40,170,245])*.60).astype(np.uint8)
    part_tiles[n]=Image.fromarray(tile)
    # Separate cloth color from silver hair so oblique projections cannot
    # duplicate the clasp or stamp ribbon onto the cheek/neck.
    hair_safe=safe&~ndi.binary_dilation(ribbon,iterations=2)
    if hair_safe.sum()<100:hair_safe=safe
    nearest=ndi.distance_transform_edt(~hair_safe,return_distances=False,return_indices=True)
    hair_native=raw[nearest[0],nearest[1]];del nearest
    rgb=cv2.resize(raw,wh,interpolation=cv2.INTER_CUBIC)[y0:y1,x0:x1].copy()
    hair_rgb=cv2.resize(hair_native,wh,interpolation=cv2.INTER_CUBIC)[y0:y1,x0:x1].copy()
    rb=cv2.resize(ribbon.astype(np.float32),wh,interpolation=cv2.INTER_LINEAR)[y0:y1,x0:x1].copy()
    detail_map=cv2.resize(detail.astype(np.uint8)*255,wh,interpolation=cv2.INTER_LINEAR)[y0:y1,x0:x1].copy()
    # Final despill for interpolation overshoot.
    for q in (rgb,hair_rgb):
        q[:,:,1]=np.minimum(q[:,:,1],np.minimum(255,np.maximum(q[:,:,0],q[:,:,2]).astype(np.int16)+10)).astype(np.uint8)
    texture_checks[n]={"source":"immutable original sheet RGB cell","source_cell":[row,col],"native_foreground_color_pixels":int(safe.sum()),"ribbon_color_pixels":int(ribbon.sum()),"green_spill_pixels_after":int(np.count_nonzero(rgb[:,:,1].astype(np.int16)-np.maximum(rgb[:,:,0],rgb[:,:,2]).astype(np.int16)>12))}

    V[n]={"d":d,"r":r,"u":u,"scale":scale,"cx":cx-x0,"cy":cy-y0,"rc":rc,"uc":uc,
          "mask":mk,"outer":oo,"sdf":sdf[y0:y1,x0:x1].copy(),"outer_sdf":out_sdf[y0:y1,x0:x1].copy(),"rgb":rgb,"hair_rgb":hair_rgb,"ribbon":rb,"detail":detail_map}
    measure[n]={"native_size":[ww,hh],"working_size":wh,"row_count":wh[1],"contour_loops":len(loops),"contour_points":sum(len(q["xy"]) for q in loops),"scale":scale,"cx":cx,"cy":cy,"rc":rc,"uc":uc,"registration_estimated":True}
    print("P527_MEASURE",n,measure[n],flush=True)
    del sdf,out_sdf,alpha,mask,outer,rgb,hair_rgb,rb,detail_map,runs,loops;gc.collect()
part_sheet=Image.new("RGB",(5*280,2*310),(28,33,39));pd=ImageDraw.Draw(part_sheet)
for n,im in part_tiles.items():
    k=expected.index(n);x=k%5*280;y=k//5*310;im.thumbnail((270,278))
    part_sheet.paste(im,(x+(280-im.width)//2,y+25));pd.text((x+4,y+5),n+" | blue=material amber=detail",fill="white")
part_sheet.save(O/"P527_auto_part_recognition.jpg",quality=94)
(O/"P527_auto_part_recognition.json").write_text(json.dumps(part_recognition,indent=2))
del part_tiles;gc.collect()
(O/"P527_measurements.json").write_text(json.dumps(measure,indent=2))
(O/"P527_registration.json").write_text(json.dumps({"character":manifest["character"],"head_bounds":[lo.tolist(),hi.tolist()],"head_height":H,"head_sha256_geometry":head_before,"views":registration,"review_landmarks":cfg,"strict_registration_approved":False},indent=2))
# Save source/contour inspection before lengthy 3D work.
sheet=Image.new("RGB",(5*280,4*306),(28,33,39));dr=ImageDraw.Draw(sheet)
for k,n in enumerate(names):
    v=V[n];im=Image.fromarray(np.where(v["mask"][:,:,None],v["rgb"],35).astype(np.uint8))
    im.thumbnail((270,276));x=k%5*280;y=(k//5)*612
    dr.text((x+5,y+5),n+" source",fill="white");sheet.paste(im,(x+(280-im.width)//2,y+25))
    mask=Image.fromarray(v["mask"].astype(np.uint8)*255);mask.thumbnail((270,276))
    dr.text((x+5,y+311),"4K measured mask",fill="white");sheet.paste(mask.convert("RGB"),(x+(280-mask.width)//2,y+331))
sheet.save(O/"P527_source_contours.jpg",quality=92)
# Exact color input review, separate from silhouette and dimension views.
texsheet=Image.new("RGB",(5*280,2*310),(30,33,39));td=ImageDraw.Draw(texsheet)
for n,v in V.items():
    j=expected.index(n);x=j%5*280;y=j//5*310
    im=Image.fromarray(np.where(v["mask"][:,:,None],v["rgb"],35).astype(np.uint8));im.thumbnail((270,275))
    td.text((x+5,y+4),n+" | clean RGB",fill="white");texsheet.paste(im,(x+(280-im.width)//2,y+25))
texsheet.save(O/"P527_hair_clean_texture_check.jpg",quality=95)
(O/"P527_texture_source_audit.json").write_text(json.dumps(texture_checks,indent=2))
del clean_sheet;gc.collect()
# Avoid repeated BLAS allocations in fine-grid slabs.
def dot3(p,v):
    return p[:,0]*v[0]+p[:,1]*v[1]+p[:,2]*v[2]
def project(v,p):
    return np.column_stack(((dot3(p,v["r"])-v["rc"])/v["scale"]+v["cx"],v["cy"]+(v["uc"]-dot3(p,v["u"]))/v["scale"]))
def sample(v,key,p):
    uv=project(v,p)
    return ndi.map_coordinates(v[key],[uv[:,1],uv[:,0]],order=1,mode="constant",cval=-.12,prefilter=False)
# Head frontmost depth maps in each view, built from actual P516 geometry.
# Empty hair-only pixels lying BEHIND the head do not cut rear hair.
DS=560;dlo=-1.15;dhi=1.15;ds=(dhi-dlo)/(DS-1)
dgrid=np.linspace(dlo,dhi,DS)
for n,v in V.items():
    depth=np.full((DS,DS),-2,np.float32)
    d,r,u=v["d"],v["r"],v["u"]
    for j,b in enumerate(dgrid):
        for i,c in enumerate(dgrid):
            q,no,idx,dist=ht.ray_cast(Vector(r*c+u*b+d*2),Vector(-d),4)
            if q is not None:depth[j,i]=np.dot(q,d)
    v["depth"]=depth
    print("P527_HEAD_DEPTH",n,flush=True)
def depths(v,p):
    return ndi.map_coordinates(v["depth"],[(dot3(p,v["u"])-dlo)/ds,(dot3(p,v["r"])-dlo)/ds],order=0,mode="constant",cval=-2,prefilter=False)
# Pre-cut dimension/registration review: overlay the ACTUAL head's
# visible silhouette with registered source alpha in the same camera.
from PIL import ImageFont
P=320;sheet=Image.new("RGB",(5*P,2*(P+64)),(28,33,39));dr=ImageDraw.Draw(sheet)
contact_rows={}
for n,v in V.items():
    k=expected.index(n);x=k%5*P;y=k//5*(P+64)
    grid=np.linspace(-.75,.75,P);U,Z=np.meshgrid(grid,grid[::-1])
    world=(v["r"][None,None,:]*U[:,:,None]+v["u"][None,None,:]*(Z[:,:,None] + (-.48 if k<8 else 0))).reshape(-1,3)
    head_depth=depths(v,world).reshape(P,P)
    src=sample(v,"sdf",world).reshape(P,P)>0
    body=head_depth>-1.5;edge=body&~ndi.binary_erosion(body)
    color=np.zeros((P,P,3),np.uint8)+32
    color[body]=[153,125,112];color[src]=[196,184,159];color[body&src]=[145,178,136];color[edge]=[80,180,255]
    sheet.paste(Image.fromarray(color),(x,y+40))
    rr=registration[n];dr.text((x+5,y+3),n+" | hair/head overlay",fill="white")
    dr.text((x+5,y+19),"width/H %.3f height/H %.3f"%(rr["hair_width_to_head_height"],rr["hair_height_to_head_height"]),fill="white")
    dr.text((x+5,y+P+44),"blue=head edge; green=overlap",fill="white")
    contact_rows[n]={"projection_head_pixels":int(body.sum()),"projected_hair_pixels":int(src.sum()),"overlap_pixels":int((src&body).sum())}
sheet.save(O/"P527_precarve_alignment.jpg",quality=94)
(O/"P527_contact_projection.json").write_text(json.dumps(contact_rows,indent=2))
# Choose the common rectangular workpiece. Fine pitch is half the P516
# 0.004 spacing; all masks were measured at 4K.
step=.002
ax=[np.arange(-.43,.431,step,dtype=np.float32),np.arange(-.55,.551,step,dtype=np.float32),np.arange(-1.075,.105,step,dtype=np.float32)]
# CPU/RAM budget: slice and mesh in blocks; no 10-view full 3D volumes.
def carve_axes(axes,tol,relax,block=4):
    shape=tuple(len(a) for a in axes);field=np.empty(shape,np.float32)
    xx,yy=np.meshgrid(axes[0],axes[1],indexing="ij")
    for k in range(0,shape[2],block):
        zz=axes[2][k:k+block];sh=xx.shape+(len(zz),)
        p=np.column_stack((np.broadcast_to(xx[:,:,None],sh).ravel(),np.broadcast_to(yy[:,:,None],sh).ravel(),np.broadcast_to(zz,sh).ravel()))
        first=np.full(len(p),1.,np.float32);second=first.copy();third=first.copy()
        rear_low=np.clip((hi[2]-.62*H-p[:,2])/(.16*H),0,1)*np.clip((p[:,1]-(lo[1]+hi[1])*.5)/(.10*H),0,1)
        rear_low=rear_low*rear_low*(3-2*rear_low)
        lateral_support=np.zeros(len(p),np.uint8)
        # Outer contour is common stock; inconsistent camera projections
        # get a bounded allowance, not unlimited majority-vote expansion.
        for n,v in V.items():
            q=sample(v,"outer_sdf",p).astype(np.float32)
            if n in ("top","bottom"):q+=.015+rear_low*.18
            elif n!="front":lateral_support+=(sample(v,"sdf",p)>0).astype(np.uint8)
            third=np.minimum(third,np.maximum(second,q))
            second=np.minimum(second,np.maximum(first,q));first=np.minimum(first,q)
        outer=np.minimum(second+tol,first+relax)
        scalp=np.full(len(p),-1.,np.float32)
        support=np.zeros(len(p),np.uint8)
        # Visible internal cuts: use exact mask only in front of actual head.
        # A hole in a front picture cannot remove the hair behind the head.
        for n,v in V.items():
            if n=="bottom":continue # bottom cavity handled by head subtraction
            hit=depths(v,p);front=(dot3(p,v["d"])>=hit-.003)
            q=sample(v,"sdf",p).astype(np.float32)
            # Only cut from the direction facing the voxel's radial position.
            direction=dot3(p,v["d"])
            radial=direction-(np.array([0.,(lo[1]+hi[1])*.5,-.32])@v["d"])
            w=front&(radial>-.015)
            # A missing pixel in one inconsistent view is not a global
            # machining instruction. Internal openings constrain visible
            # rays only; use local support for the scalp contact band.
            # A hard visibility switch creates horizontal terracing at
            # head depth rows. Soften constraints continuously in world units.
            fade=np.clip((direction-hit+.003)/.018,0,1)
            fade*=np.clip((radial+.015)/.035,0,1)
            fade*=fade*(3-2*fade)
            if n=="top":fade*=1-rear_low
            fade*=np.where((hit<-1.5)&(lateral_support>=2),1-rear_low,1)
            penalty=(1-fade)*.13
            outer=np.minimum(outer,np.where(fade>0,q+relax+penalty,1.))
            gap=direction-hit
            on_head=(hit>-1.5)&(gap>=-.001)&(gap<=.022)&(radial>.01)
            # The face must stay exposed wherever the FRONT source says
            # so. Back/crown are kept only if actual hair source supports
            # coverage in that outward-facing direction.
            eligible=on_head&(q>.002)
            support+=eligible.astype(np.uint8)
            scalp=np.maximum(scalp,np.where(eligible,np.minimum(q-.002,.022-gap),-1.))
        # Do not carve away source-supported scalp contact due to another
        # camera's occluded or inconsistent opening. Limit restoration to
        # the measured outer envelope and front visible opening.
        vf=V["front"];fq=sample(vf,"sdf",p);fd=depths(vf,p);fg=dot3(p,vf["d"])-fd
        protected_face=(fd>-1.5)&(fg>=-.002)&(p[:,2]<-.19)&(fq<-.003)
        scalp=np.where(protected_face,-1.,scalp)
        scalp=np.minimum(scalp,second+tol)
        outer=np.maximum(outer,np.where(support>0,scalp,-1.))
        field[:,:,k:k+len(zz)]=outer.reshape(sh)
        if k%64==0:print("P527_CARVE",shape,k,flush=True)
    return field
# The head cavity is obtained by ray cutting actual P516 triangles. Core
# skin and detached ears are cut separately to avoid bridging their gaps.
def cavity_axes(axes):
    nx,ny,nz=map(len,axes);occ=np.zeros((nx,ny,nz),np.bool_)
    trees=[st]
    for o in head:
        if any(k in o.name.lower() for k in ("ear_","eyeball","oral")):
            vp,fp=mesh_arrays([o]);trees.append(BVHTree.FromPolygons([Vector(v) for v in vp],fp,all_triangles=False))
    records=[]
    for j,y in enumerate(axes[1]):
        for k,z in enumerate(axes[2]):
            for tr in trees:
                l,_,_,_=tr.ray_cast(Vector((-2.,float(y),float(z))),Vector((1.,0.,0.)),4.)
                if l is None:continue
                r,_,_,_=tr.ray_cast(Vector((2.,float(y),float(z))),Vector((-1.,0.,0.)),4.)
                if r is None or r.x<l.x:continue
                i0=np.searchsorted(axes[0],l.x-.001,side="left");i1=np.searchsorted(axes[0],r.x+.001,side="right")
                occ[i0:i1,j,k]=True
                if len(axes[0])==len(ax[0]) and j%5==0 and k%5==0:
                    records.append([float(y),float(z),float(l.x),float(r.x),float(r.x-l.x)])
        if j%100==0:print("P527_CAVITY",j,ny,flush=True)
    if records:
        (O/"P527_head_cavity_dimensions.json").write_text(json.dumps({"units":"normalized head coordinate","sample_pitch":float(step*5),"cut_intervals_y_z_xleft_xright_width":records,"clearance":.001,"head_modified":False},separators=(",",":")))
    return occ
# Coarse regression of tolerance against the projected visible mask.
# Projection uses occupied voxel points in front of the head; all ten
# sources receive scores, while top/bottom are separately reported.
ca=[a[::5] for a in ax];cav=cavity_axes(ca)
def point_score(field,axes,cavity):
    ii=np.argwhere((field>0)&~cavity)
    if len(ii)<100:return 0.,{}
    pp=np.column_stack([axes[j][ii[:,j]] for j in range(3)])
    out={}
    for n,v in V.items():
        uv=project(v,pp);vis=(dot3(pp,v["d"])>=depths(v,pp)-.005)
        uv=uv[vis];mk=v["mask"];factor=256/max(mk.shape)
        sz=(max(1,round(mk.shape[1]*factor)),max(1,round(mk.shape[0]*factor)))
        pred=np.zeros((sz[1],sz[0]),np.uint8);xy=np.rint(uv*factor).astype(int)
        good=(xy[:,0]>=0)&(xy[:,0]<sz[0])&(xy[:,1]>=0)&(xy[:,1]<sz[1])
        pred[xy[good,1],xy[good,0]]=1
        rad=max(1,int(round(.010/v["scale"]*factor/2)))
        pred=ndi.binary_dilation(pred,iterations=rad)
        ref=cv2.resize(mk.astype(np.uint8),sz,interpolation=cv2.INTER_NEAREST)>0
        out[n]=float((pred&ref).sum()/max(1,(pred|ref).sum()))
    return float(np.mean(list(out.values()))),out
trials=[]
for tol,relax in [(0.,.012),(.004,.022),(.009,.034),(.014,.048)]:
    f=carve_axes(ca,tol,relax,12);q,sc=point_score(f,ca,cav);trials.append({"tol":tol,"relax":relax,"mean":q,"views":sc});del f
    print("P527_REGRESSION",trials[-1],flush=True)
best=max(trials,key=lambda x:x["mean"]);del cav;gc.collect()
field=carve_axes(ax,best["tol"],best["relax"])
occ=cavity_axes(ax)
# Smooth outer tool marks before subtracting head; preserve thin details.
# Round the cutter envelope before head subtraction. Bound the shift to
# 1.5 fine cells; thin strands and the silhouette are not globally shrunk.
rounded=ndi.gaussian_filter(field,2.5)
for k in range(0,len(ax[2]),12):
    sl=slice(k,min(k+12,len(ax[2])))
    field[:,:,sl]+=np.clip(rounded[:,:,sl]-field[:,:,sl],-step*2.5,step*2.5)
del rounded;gc.collect()
# Broad curvature correction on the scalp-facing rear/crown only.
# The existing measured outer field is the constraint: never replace it by
# a generic sphere, and keep the nape and free ends outside the broad filter.
def rear_round(field,axes,head_lo,head_hi,pitch):
    broad=ndi.gaussian_filter(field,(5.0,5.0,5.0))
    y=axes[1];z=axes[2];H=float(head_hi[2]-head_lo[2]);cy=(head_lo[1]+head_hi[1])*.5
    def smooth(t):
        t=np.clip(t,0,1);return t*t*(3-2*t)
    rear=smooth((y-cy+.03*H)/(.17*H))
    crown=smooth((z-(head_hi[2]-.69*H))/(.18*H))
    taper=rear[:,None]*crown[None,:]
    moved=0;max_delta=0.
    for k in range(0,len(z),12):
        sl=slice(k,min(k+12,len(z)))
        delta=np.clip(broad[:,:,sl]-field[:,:,sl],-5*pitch,5*pitch)*taper[None,:,sl]
        moved+=int(np.count_nonzero(np.abs(delta)>pitch*.25))
        max_delta=max(max_delta,float(np.max(np.abs(delta))))
        field[:,:,sl]+=delta
    return {"kernel_sigma_voxels":5.,"changed_samples":moved,"max_field_delta":max_delta,"rear_only":True,"preserves_measured_envelope_within_cells":5}
rear_audit=rear_round(field,ax,lo,hi,step)
# Round the actual measured horizontal radial profiles before the head
# cavity is cut. This addresses the polygonal rear outline seen from above.
def round_horizontal(stock,axes,head_lo,head_hi,pitch,views):
    H=float(head_hi[2]-head_lo[2]);cx=float((head_lo[0]+head_hi[0])*.5);cy=float((head_lo[1]+head_hi[1])*.5)
    xx,yy=np.meshgrid(axes[0],axes[1],indexing="ij")
    angles=np.linspace(-np.pi,np.pi,180,endpoint=False);radius=np.arange(0,.65,pitch*2)
    sx=cx+np.cos(angles)[:,None]*radius;sy=cy+np.sin(angles)[:,None]*radius
    ix=(sx-axes[0][0])/pitch;iy=(sy-axes[1][0])/pitch
    theta=np.arctan2(yy-cy,xx-cx);rr=np.hypot(xx-cx,yy-cy)
    anggate=np.clip((yy-cy+.07*H)/(.16*H),0,1);anggate=anggate*anggate*(3-2*anggate)
    top=views["top"]
    pts=np.column_stack((xx.ravel(),yy.ravel(),np.zeros(xx.size)))
    top_sdf=sample(top,"outer_sdf",pts).reshape(xx.shape)
    diffs=[];count=0
    for k,z in enumerate(axes[2]):
        zgate=np.clip((z-(head_hi[2]-.64*H))/(.16*H),0,1)
        if zgate<=0:continue
        slab=stock[:,:,k].copy()
        vals=ndi.map_coordinates(slab,[ix,iy],order=1,mode="constant",cval=-1,prefilter=False)
        hit=vals>0
        if np.count_nonzero(hit.any(1))<160:continue
        ext=np.max(np.where(hit,radius[None,:],0),axis=1)
        ext2=ndi.gaussian_filter1d(ext,5.5,mode="wrap")
        dr=np.clip(ext2-ext,-.021*H,.021*H)
        delta=np.interp(theta,angles,dr,period=2*np.pi)*anggate*zgate*.82
        # Never expand beyond the independently measured top outline.
        delta=np.where((delta>0)&(top_sdf<-.003*H),0,delta)
        ring=np.interp(theta,angles,ext,period=2*np.pi)
        narrow=np.exp(-((rr-ring)/(.045*H))**2)
        stock[:,:,k]+=delta*narrow
        diffs.append([float(np.mean(np.abs(np.diff(ext,n=2)))),float(np.mean(np.abs(np.diff(ext+.82*dr,n=2))))])
        count+=1
    return {"slices":count,"angular_samples":180,"max_radial_change_H":.021,"radial_second_difference_before_after":np.mean(diffs,axis=0).tolist() if diffs else None,"top_source_bound":True}
radial_audit=round_horizontal(field,ax,lo,hi,step,V)
rear_audit["horizontal_radial"]=radial_audit
print("P527_REAR_ROUND",rear_audit,flush=True);gc.collect()
# Cut inner cavity in slabs to avoid a full double-precision 3D distance map.
for k in range(0,len(ax[2]),12):
    sl=slice(k,min(k+12,len(ax[2])))
    # binary interior cut with sub-voxel boundary distance approximation
    # Anti-alias the binary tool boundary locally, without allowing any
    # newly occupied cavity voxel to become hair.
    a0=max(0,k-5);b0=min(len(ax[2]),k+12+5)
    block=ndi.gaussian_filter(occ[:,:,a0:b0].astype(np.float32),1.5)
    tool=(.5-block[:,:,k-a0:min(k+12,len(ax[2]))-a0])*step*4
    tool=np.where(occ[:,:,sl],np.minimum(tool,-step*.45),np.maximum(tool,step*.35))
    field[:,:,sl]=np.minimum(field[:,:,sl],tool)
# Re-apply source-visible forehead/eye/face protection AFTER smoothing,
# which otherwise can bridge the original hairline openings.
def protect_source_face(stock,axes,views,eye_centers,head_height,pitch):
    vf=views["front"];xx,yy=np.meshgrid(axes[0],axes[1],indexing="ij")
    count=0;examined=0
    eyez=float(np.mean([q[2] for q in eye_centers]))
    for k in range(0,len(axes[2]),8):
        zz=axes[2][k:k+8];sh=xx.shape+(len(zz),)
        points=np.column_stack((np.broadcast_to(xx[:,:,None],sh).ravel(),np.broadcast_to(yy[:,:,None],sh).ravel(),np.broadcast_to(zz,sh).ravel()))
        slab=stock[:,:,k:k+len(zz)].copy().reshape(-1)
        ids=np.flatnonzero(slab>0)
        if not len(ids):continue
        pp=points[ids];sd=sample(vf,"sdf",pp);hit=depths(vf,pp);gap=dot3(pp,vf["d"])-hit
        # Negative exact hair mask plus an actual head surface behind the
        # candidate: protect facial opening without deleting real front locks.
        # Do not trust the discontinuous depth lookup alone near an eye
        # aperture or nose bridge. The source hole is authoritative for
        # the front-most anatomical zone even when the head ray missed.
        ec=np.mean(eye_centers,axis=0);eye_span=abs(float(eye_centers[1][0]-eye_centers[0][0]))
        central=(np.abs(pp[:,0]-ec[0])<eye_span*.74)&(pp[:,2]>eyez-.13*head_height)&(pp[:,2]<eyez+.36*head_height)
        front_band=pp[:,1]<ec[1]+.025*head_height
        visible=((hit>-1.5)&(gap>-.0025))|(central&front_band)
        face=visible&(pp[:,2]<eyez+.36*head_height)&(sd<-max(pitch*.6,.0012*head_height))
        examined+=int(len(ids));count+=int(face.sum())
        slab[ids[face]]=-pitch
        stock[:,:,k:k+len(zz)]=slab.reshape(sh)
    return {"examined_hair_voxels":examined,"removed_source_unsupported_front_voxels":count,"source":"front exact mask plus head ray depth"}
# Round the lower posterior cutting end only where supported by source.
def nape_finish(stock,axes,cavity,views,H,pitch):
    y=axes[1];z=axes[2];cy=float((lo[1]+hi[1])*.5)
    iy=np.flatnonzero(y>cy-.025*H);iz=np.flatnonzero(z<hi[2]-.58*H)
    if not len(iy) or not len(iz):return {"changed":0}
    ys=slice(max(0,iy[0]-8),len(y));zs=slice(0,min(len(z),iz[-1]+9))
    part=stock[:,ys,zs];old=part.copy()
    xx,yy=np.meshgrid(axes[0],y[ys],indexing="ij")
    blur=ndi.gaussian_filter(old,(2.5,2.5,3.5))
    changed=0;added=0
    for k in range(0,part.shape[2],6):
        zz=z[zs][k:k+6];sh=xx.shape+(len(zz),)
        pts=np.column_stack((np.broadcast_to(xx[:,:,None],sh).ravel(),np.broadcast_to(yy[:,:,None],sh).ravel(),np.broadcast_to(zz,sh).ravel()))
        a=old[:,:,k:k+len(zz)].reshape(-1)
        near=np.flatnonzero(np.abs(a)<pitch*6)
        if not len(near):continue
        pp=pts[near];support=np.zeros(len(near),np.uint8);rear_support=np.zeros(len(near),np.uint8)
        for name,v in views.items():
            if name in ("top","bottom","front"):continue
            sd=sample(v,"sdf",pp)
            support+=(sd>0).astype(np.uint8)
            if "rear" in name or name=="back":rear_support+=(sd>0).astype(np.uint8)
        w=np.clip((pp[:,1]-cy)/(.09*H),0,1)*np.clip((hi[2]-.58*H-pp[:,2])/(.13*H),0,1)
        w=w*w*(3-2*w)
        delta=np.clip(blur[:,:,k:k+len(zz)].reshape(-1)[near]-a[near],-3*pitch,3*pitch)*w
        can_add=(support>=2)&(rear_support>=1)&~cavity[:,ys,zs][:,:,k:k+len(zz)].reshape(-1)[near]
        q=a.copy();q[near]+=np.where((a[near]<=0)&~can_add,np.minimum(delta,0),delta)
        changed+=int(np.count_nonzero(np.abs(q-a)>pitch*.1));added+=int(np.count_nonzero((q>0)&(a<=0)))
        part[:,:,k:k+len(zz)]=q.reshape(sh)
    return {"changed":changed,"source_supported_added_voxels":added,"max_field_change":3*pitch,"root_connectivity_required":True,"length_extension_requested":False}
nape_audit=nape_finish(field,ax,occ,V,H,step)
(O/"P527_nape_audit.json").write_text(json.dumps(nape_audit,indent=2))
face_guard=protect_source_face(field,ax,V,[eyeL,eyeR],H,step)
field[[0,-1],:,:]=-1;field[:,[0,-1],:]=-1;field[:,:,[0,-1]]=-1
# Remove only sub-resolution floating voxel clusters, retain all ribbons,
# free locks, and connected components with measurable projected support.
def rooted_components(stock,cavity,axes,views,pitch,eyes,H):
    # Connected solid only: a component must touch the source-confirmed
    # hairline/scalp baseline. A detached ribbon, however large, cannot
    # pass by visual support alone; a connected ribbon needs no exception.
    lab,n=ndi.label(stock>0);counts=np.bincount(lab.ravel())
    near=ndi.maximum_filter(cavity,size=9)
    roots=np.zeros(len(counts),np.int64)
    ec=np.mean(eyes,axis=0);span=abs(float(eyes[1][0]-eyes[0][0]))
    xx,yy=np.meshgrid(axes[0],axes[1],indexing="ij")
    for k in range(0,len(axes[2]),8):
        zz=axes[2][k:k+8];labels=lab[:,:,k:k+len(zz)]
        ids=np.argwhere((labels>0)&near[:,:,k:k+len(zz)])
        if not len(ids):continue
        pp=np.column_stack((axes[0][ids[:,0]],axes[1][ids[:,1]],zz[ids[:,2]]))
        component=labels[tuple(ids.T)]
        # A nose, brow or neck contact is not a hair root. Require upper
        # scalp or temple/rear above the lower hairline, in a visible
        # original mask with a surface of the approved head behind it.
        frontal=(pp[:,1]<ec[1]+.035*H)&(np.abs(pp[:,0]-ec[0])<span*.76)
        valid=np.where(frontal,pp[:,2]>ec[2]+.12*H,pp[:,2]>ec[2]-.17*H)
        supported=np.zeros(len(pp),bool)
        for name,v in views.items():
            if name=="bottom":continue
            d=depths(v,pp);gap=dot3(pp,v["d"])-d
            supported|=(sample(v,"sdf",pp)>pitch)&(d>-1.5)&(gap>=-.004)&(gap<=.018)
        ok=valid&supported
        roots+=np.bincount(component[ok],minlength=len(counts))
    del near
    keep=(roots>=8)&(counts>=80);keep[0]=False
    if not keep.any():raise RuntimeError("No continuous hair solid reaches source-supported scalp baseline")
    removed=int(counts[~keep].sum()-counts[0])
    records=[{"component":i,"voxels":int(counts[i]),"source_confirmed_root_voxels":int(roots[i]),"kept":bool(keep[i])} for i in range(1,len(counts))]
    reject=~keep[lab];stock[reject]=np.minimum(stock[reject],-pitch*.2)
    return int(keep.sum()),{"criterion":"6-connected solid reaches source-confirmed scalp baseline; no detached ornament exception","components_before":int(n),"components_after":int(keep.sum()),"removed_voxels":removed,"components":records}
components,root_audit=rooted_components(field,occ,ax,V,step,[eyeL,eyeR],H)
(O/"P527_root_source_audit.json").write_text(json.dumps({"root":root_audit,"face":face_guard,"rear":rear_audit},indent=2))
gc.collect()
print("P527_VOLUMES",components,int((field>0).sum()),flush=True)
# Surface nets: one vertex per crossing cell, averaged exact edge intersections.
corners=np.array([[0,0,0],[1,0,0],[0,1,0],[1,1,0],[0,0,1],[1,0,1],[0,1,1],[1,1,1]],np.int32)
edges=[(i,j) for i in range(8) for j in range(i+1,8) if np.abs(corners[i]-corners[j]).sum()==1]
def net(f):
    sz=np.array(f.shape)-1
    sl=lambda c:tuple(slice(int(v),int(v+n)) for v,n in zip(c,sz))
    mask=np.zeros(tuple(sz),np.uint8)
    for i,c in enumerate(corners):mask|=((f[sl(c)]>0).astype(np.uint8)<<i)
    cells=np.argwhere((mask!=0)&(mask!=255));del mask
    if len(cells)<10:return None,None
    vals=np.stack([f[tuple((cells+c).T)] for c in corners],axis=1)
    p=np.zeros((len(cells),3),np.float32);cnt=np.zeros(len(cells),np.float32)
    for i,j in edges:
        a,b=vals[:,i],vals[:,j];ok=(a>0)!=(b>0)
        t=a[ok]/(a[ok]-b[ok]);p[ok]+=corners[i]+t[:,None]*(corners[j]-corners[i]);cnt[ok]+=1
    p=p/np.maximum(cnt[:,None],1)+cells
    p=p*step+np.array([a[0] for a in ax])
    ids=np.full(tuple(sz),-1,np.int32);ids[tuple(cells.T)]=np.arange(len(cells),dtype=np.int32)
    faces=[]
    for k in range(3):
        m=np.moveaxis(f,k,0);cross=(m[:-1,1:-1,1:-1]>0)!=(m[1:,1:-1,1:-1]>0)
        idx=np.argwhere(cross);idx[:,1:]+=1
        # Four incident cells around each crossing grid edge.
        i0=idx.copy();i0[:,1:]-=1
        i1=i0.copy();i1[:,1]+=1
        i2=i1.copy();i2[:,2]+=1
        i3=i0.copy();i3[:,2]+=1
        lut=np.moveaxis(ids,k,0)
        q=np.stack([lut[tuple(i.T)] for i in (i0,i1,i2,i3)],axis=1)
        valid=(q>=0).all(axis=1)
        q=q[valid];sgn=m[tuple(idx[valid].T)]>0
        # cyclic axis permutation reverses handedness for Y.
        flip=sgn if k==1 else ~sgn
        q[flip]=q[flip][:,::-1]
        faces.append(q)
    return p,np.concatenate(faces)


p,f=net(field);assert p is not None and len(f)>200
# Hair-only constrained Taubin relaxation. No head vertex is touched.
# Limit all cumulative displacement to 2 fine cells; reject candidates
# which newly enter the cut cavity. Alternating passes reduce shrinkage.
def round_hair(vertices,faces,cavity,grid_origin,pitch):
    p=vertices.astype(np.float32)
    p0=p.copy();nvert=len(p)
    aa=faces.ravel();bb=np.roll(faces,-1,axis=1).ravel()
    degree=np.maximum(np.bincount(aa,minlength=nvert)+np.bincount(bb,minlength=nvert),1)
    def neighbor_average(q):
        return np.column_stack([(np.bincount(aa,weights=q[bb,c],minlength=nvert)+np.bincount(bb,weights=q[aa,c],minlength=nvert))/degree for c in range(3)]).astype(np.float32)
    def in_tool(q):
        ij=np.clip(np.rint((q-grid_origin)/pitch).astype(np.int32),0,np.array(cavity.shape)-1)
        return cavity[tuple(ij.T)]
    old_inside=in_tool(p0)
    rough0=float(np.mean(np.linalg.norm(neighbor_average(p)-p,axis=1)))
    for gain in (.48,-.49,.48,-.49,.48,-.49,.42,-.43,.36,-.37,.28,-.26,.42,-.40,.35,-.33):
        q=p+gain*(neighbor_average(p)-p)
        delta=q-p0;length=np.linalg.norm(delta,axis=1)
        q=p0+delta*np.minimum(1.,3*pitch/np.maximum(length,1e-12))[:,None]
        bad=in_tool(q)&~old_inside
        q[bad]=p[bad];p=q.astype(np.float32)
    rough1=float(np.mean(np.linalg.norm(neighbor_average(p)-p,axis=1)))
    audit={"mean_laplacian_before":rough0,"mean_laplacian_after":rough1,"max_displacement":float(np.linalg.norm(p-p0,axis=1).max()),"new_cavity_vertices":int(np.count_nonzero(in_tool(p)&~old_inside)),"passes":16}
    assert audit["new_cavity_vertices"]==0
    return p,audit
p,smooth_audit=round_hair(p,f,occ,np.array([x[0] for x in ax]),step)
print("P527_HAIR_ROUNDING",smooth_audit,flush=True)
gc.collect()
# Contact refinement uses the actual immutable head BVH, not a silhouette
# row or a guessed shell. Only vertices near the machining cavity can move.
# Protect free strands; limit local correction to 4 grid cells.
def refine_contact(vertices,cavity,axes,pitch,tree):
    out=vertices.copy();origin=np.array([x[0] for x in axes]);shape=np.array(cavity.shape)
    near=ndi.maximum_filter(cavity,size=7)
    ix=np.clip(np.rint((out-origin)/pitch).astype(np.int32),0,shape-1)
    ids=np.flatnonzero(near[tuple(ix.T)]);del near,ix
    moved=0;remaining=0;before=0;max_move=0.
    for i in ids:
        q=Vector(out[i]);hit,no,_,dist=tree.find_nearest(q)
        if hit is None or no is None or dist>.012:continue
        signed=float((q-hit).dot(no))
        before+=int(signed<-.001)
        # Correct penetrating points and maintain a small continuous seam
        # clearance; no global scalp inflation or alteration of head.
        if signed<.0012:
            delta=min(.008,.0012-signed);dest=q+no*delta
            h2,n2,_,d2=tree.find_nearest(dest)
            if h2 is not None and (dest-h2).dot(n2)>signed:
                out[i]=dest;moved+=1;max_move=max(max_move,delta);signed=float((dest-h2).dot(n2))
        remaining+=int(signed<-.001)
    return out,{"near_contact_vertices":int(len(ids)),"corrected_vertices":moved,"penetration_before":before,"penetration_after":remaining,"max_move":max_move,"clearance_target":.0012}
p_before_contact=p.copy()
p,contact_audit=refine_contact(p,occ,ax,step,ht)
# Contact moves must not reintroduce a fragment into the frontal opening.
def front_violation(points,view,eyes,H):
    ec=np.mean(eyes,axis=0);span=abs(float(eyes[1][0]-eyes[0][0]))
    sd=sample(view,"sdf",points);hd=depths(view,points);gap=dot3(points,view["d"])-hd
    central=(np.abs(points[:,0]-ec[0])<span*.74)&(points[:,2]>ec[2]-.13*H)&(points[:,2]<ec[2]+.36*H)&(points[:,1]<ec[1]+.025*H)
    return (sd<-.0012*H)&(points[:,2]<ec[2]+.36*H)&(central|((hd>-1.5)&(gap>-.0025)))
bad=front_violation(p,V["front"],[eyeL,eyeR],H)&~front_violation(p_before_contact,V["front"],[eyeL,eyeR],H)
p[bad]=p_before_contact[bad];contact_audit["source_guard_reverted_vertices"]=int(bad.sum())
del p_before_contact,bad;gc.collect()
(O/"P527_contact_audit.json").write_text(json.dumps(contact_audit,indent=2))
print("P527_CONTACT",contact_audit,flush=True)
gc.collect()
# Audit collision against cavity occupancy (excluding cut boundary tolerance).
i=np.clip(np.rint((p-np.array([a[0] for a in ax]))/step).astype(int),0,np.array(field.shape)-1)
inside=occ[tuple(i.T)]
# Signed distance on approved geometry sampled at every 20th vertex.
pen=[]
for q in p[::20]:
    hit,no,ix,d=ht.find_nearest(Vector(q))
    if hit is not None:pen.append(float((Vector(q)-hit).dot(no)))
pen=np.asarray(pen);deep=float(np.mean(pen<-2*step)) if len(pen) else 1.
del field,occ;gc.collect()
me=bpy.data.meshes.new("P527_single_carved_hair");me.from_pydata(p.tolist(),[],f.tolist());me.update()
bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free();me.update()
ob=bpy.data.objects.new("P527_hair_ribbon_integrated",me);bpy.context.collection.objects.link(ob)
p=np.array([tuple(x.co) for x in me.vertices],np.float32);f=np.array([tuple(x.vertices) for x in me.polygons],np.int32)
norm=np.array([tuple(x.normal) for x in me.polygons],np.float32);cent=p[f].mean(1)
# Continuous per-vertex color projection replaces discontinuous per-quad
# camera selection. The GLB carries COLOR_0 (linear RGB), not the old
# disconnected UV tiles. No measurement image is used as color input.
for polygon in me.polygons:polygon.use_smooth=True
me.update();bpy.context.view_layer.update()
vn=np.empty(len(p)*3,np.float32);me.vertices.foreach_get("normal",vn);vn=vn.reshape(-1,3)
vn/=np.maximum(np.linalg.norm(vn,axis=1)[:,None],1e-8)
# Average projection normals over adjacent vertices; keep actual mesh normals
# for rendering. This removes view-weight stripes from tiny machining facets.
def relax_attribute(values,faces,passes,amount):
    a=faces.ravel();b=np.roll(faces,-1,axis=1).ravel();n=len(values)
    deg=np.maximum(np.bincount(a,minlength=n)+np.bincount(b,minlength=n),1)
    q=values.copy()
    for _ in range(passes):
        avg=np.column_stack([(np.bincount(a,weights=q[b,c],minlength=n)+np.bincount(b,weights=q[a,c],minlength=n))/deg for c in range(q.shape[1])]).astype(np.float32)
        q=q+amount*(avg-q)
    return q
# Export the corrected lighting normals, not just use them for projection.
# Keep real topology and smooth shading. Avoid angle-based hard normal
# splits on curved hair; hard edges would reintroduce the reported bands.
original_vn=vn.copy()
vn=relax_attribute(vn,f,8,.52)
vn/=np.maximum(np.linalg.norm(vn,axis=1)[:,None],1e-8)
normal_dot=np.clip(np.sum(original_vn*vn,axis=1),-1,1)
normal_audit={"method":"topology averaged custom vertex normals","p95_change_deg":float(np.percentile(np.degrees(np.arccos(normal_dot)),95)),"vertex_count":len(vn)}
# Blender custom normals are exported to glTF NORMAL attributes.
me.normals_split_custom_set_from_vertices(vn.tolist())
me.update()
(O/"P527_normal_audit.json").write_text(json.dumps(normal_audit,indent=2))
del original_vn,normal_dot;gc.collect()
vn/=np.maximum(np.linalg.norm(vn,axis=1)[:,None],1e-8)
# Build an approximate visibility depth map from dense hair vertices.
# Do not sample textures from the far side of the shell or inside walls.
def projection_weights(v,pp,nn,uv0,zbuf):
    u=uv0[:,0];y=uv0[:,1];h,w=v["mask"].shape
    factor=960/max(h,w);ww,hh=zbuf.shape[1],zbuf.shape[0]
    facing=np.clip(dot3(nn,v["d"]),0,1)
    zz=dot3(pp,v["d"])
    zzmax=ndi.map_coordinates(zbuf,[y*factor,u*factor],order=1,mode="constant",cval=10,prefilter=False)
    d=np.maximum(zzmax-zz,0)
    sdf0=ndi.map_coordinates(v["sdf"],[y,u],order=1,mode="constant",cval=-.1,prefilter=False)
    # Never stretch color from a tangent view or from a nearest filled
    # background pixel. Smoothly downweight grazing projections.
    fw=np.clip((facing-.22)/.78,0,1)
    return fw**2*np.exp(-np.minimum(d/.018,15)**2)*np.clip(sdf0/.009,0,1)
def make_zbuf(v):
    h,w=v["mask"].shape;factor=960/max(h,w);ww,hh=max(1,math.ceil(w*factor)+1),max(1,math.ceil(h*factor)+1)
    zbuf=np.full((hh,ww),-10,np.float32)
    uv0=project(v,p);xy=np.rint(uv0*factor).astype(np.int32)
    ok=(xy[:,0]>=0)&(xy[:,0]<ww)&(xy[:,1]>=0)&(xy[:,1]<hh)
    np.maximum.at(zbuf,(xy[ok,1],xy[ok,0]),dot3(p[ok],v["d"]))
    zbuf=ndi.maximum_filter(zbuf,size=3)
    # Fill only unsupported sample bins for continuous visibility weighting.
    missing=zbuf<-5
    if missing.any() and not missing.all():
        ii=ndi.distance_transform_edt(missing,return_distances=False,return_indices=True)
        zbuf[missing]=zbuf[tuple(ii[:,missing])]
    return zbuf
def pix(v,key,uv0):
    return np.column_stack([ndi.map_coordinates(v[key][:,:,c],[uv0[:,1],uv0[:,0]],order=1,mode="nearest",prefilter=False) for c in range(3)]).astype(np.float32)
rgb_sum=np.zeros((len(p),3),np.float32);weight_sum=np.zeros(len(p),np.float32)
detail_sum=np.zeros(len(p),np.float32);material_sum=np.zeros(len(p),np.float32)
back=V["back"];back_z=None
for n,v in V.items():
    zbuf=make_zbuf(v)
    if n=="back":back_z=zbuf
    for start in range(0,len(p),100000):
        sl=slice(start,min(start+100000,len(p)));pp=p[sl];nn=vn[sl];uv0=project(v,pp)
        weight=projection_weights(v,pp,nn,uv0,zbuf)
        rgb_sum[sl]+=pix(v,"hair_rgb",uv0)*weight[:,None]
        detail_sum[sl]+=ndi.map_coordinates(v["detail"],[uv0[:,1],uv0[:,0]],order=1,mode="constant",cval=0,prefilter=False).astype(np.float32)/255*weight
        material_sum[sl]+=ndi.map_coordinates(v["ribbon"],[uv0[:,1],uv0[:,0]],order=1,mode="constant",cval=0,prefilter=False)*weight
        weight_sum[sl]+=weight
    print("P527_BLEND",n,flush=True)
# Unknown internal hair faces get a neutral source-derived silver color,
# not arbitrary nearest rim color or a repeated ornament.
fallback=np.median(V["front"]["hair_rgb"][V["front"]["mask"]][::31],axis=0).astype(np.float32)*.72
confidence=np.clip(weight_sum/.06,0,1)
colors=rgb_sum/np.maximum(weight_sum[:,None],1e-8)
# Propagate supported colors on the actual surface to low-confidence
# vertices rather than extending the nearest 2D pixel along a row.
known=weight_sum>.022
from scipy.spatial import cKDTree
if np.count_nonzero(known)>100:
    near=cKDTree(p[known]);_,idx=near.query(p[~known],k=1,workers=2)
    colors[~known]=colors[known][idx]
    del near,idx
else:colors[~known]=fallback

# Relax only uncertain projected colors, using topology rather than image
# rows so genuine hair flow and braid contrast are retained.
blended=relax_attribute(colors,f,3,.50)
blend=(.12+.65*(1-confidence))[:,None]
colors=colors*(1-blend)+blended*blend
del blended,blend
ribbon_weight=np.zeros(len(p),np.float32)
# One authoritative rear source for the ribbon and clasp. Keep the same
# three-dimensional stock; only its material/color is classified here.
assert back_z is not None
for start in range(0,len(p),100000):
    sl=slice(start,min(start+100000,len(p)));pp=p[sl];nn=vn[sl];uv0=project(back,pp)
    region=ndi.map_coordinates(back["ribbon"],[uv0[:,1],uv0[:,0]],order=1,mode="constant",cval=0,prefilter=False)
    # A rear-visible point can receive ribbon; cavity or face cannot.
    w0=projection_weights(back,pp,nn,uv0,back_z)
    ww=np.clip(w0/.12,0,1)*region
    ribbon_weight[sl]=ww
    colors[sl]=colors[sl]*(1-ww[:,None])+pix(back,"rgb",uv0)*ww[:,None]
colors=np.clip(colors,0,255).astype(np.float32)
colors[:,1]=np.minimum(colors[:,1],np.maximum(colors[:,0],colors[:,2])+10)
# Use a continuous shared vertex attribute, no hard UV chart switches.
rgba=np.ones((len(p),4),np.float32);srgb=colors/255.
rgba[:,:3]=np.where(srgb<=.04045,srgb/12.92,((srgb+.055)/1.055)**2.4)
attr=me.color_attributes.new(name="Color",type="BYTE_COLOR",domain="POINT")
attr.data.foreach_set("color",rgba.ravel());me.color_attributes.active_color=attr
def mat_color(name,roughness):
    m=bpy.data.materials.new(name);m.use_nodes=True
    v=m.node_tree.nodes.new("ShaderNodeVertexColor");v.layer_name="Color"
    bs=m.node_tree.nodes.get("Principled BSDF");bs.inputs["Roughness"].default_value=roughness;bs.inputs["Specular IOR Level"].default_value=.25
    m.node_tree.links.new(v.outputs["Color"],bs.inputs["Base Color"]);return m
me.materials.append(mat_color("P527_hair_continuous_source_color",.72))
me.materials.append(mat_color("P527_ribbon_source_color",.67))
detail_conf=detail_sum/np.maximum(weight_sum,1e-8)
material_conf=material_sum/np.maximum(weight_sum,1e-8)
# Same actual PBR shader, separate label for geometry protection only.
me.materials.append(mat_color("P527_detail_preserve_candidate",.72))
ribface=(ribbon_weight[f].mean(1)>.52).astype(np.int32)
mat_indices=ribface.copy()
mat_indices[(mat_indices==0)&(detail_conf[f].mean(1)>.56)&(weight_sum[f].mean(1)>.035)]=2
me.polygons.foreach_set("material_index",mat_indices)
(O/"P527_projected_part_audit.json").write_text(json.dumps({"detail_faces":int((mat_indices==2).sum()),"material_candidate_faces_multiview":int((material_conf[f].mean(1)>.55).sum()),"ribbon_faces":int(ribface.sum()),"source_masks_projected":True,"semantic_certified":False},indent=2))
del detail_sum,material_sum,detail_conf,material_conf,mat_indices;gc.collect()
face_rgb=colors[f].mean(1).astype(np.float32)
tex_audit={"method":"continuous vertex color, smoothed projection normals/depth and confidence-weighted topology relaxation","clean_png_only":True,"ribbon_authority":"back","ribbon_faces":int(ribface.sum()),"unknown_color_vertex_fraction":float(np.mean(weight_sum<.01)),"green_excess_vertices":int(np.count_nonzero(colors[:,1]-np.maximum(colors[:,0],colors[:,2])>12)),"source_checks":texture_checks,"uv_texture_bake":False,"line_noise_visual_approval":False}
(O/"P527_texture_audit.json").write_text(json.dumps(tex_audit,indent=2))
print("P527_TEXTURE",tex_audit["ribbon_faces"],tex_audit["unknown_color_vertex_fraction"],flush=True)
del rgb_sum,weight_sum,vn,rgba,srgb,ribbon_weight,ribface,colors;gc.collect()
me.update();bpy.context.view_layer.update()
def export(obs,name):
    bpy.ops.object.select_all(action="DESELECT")
    for q in obs:q.select_set(True)
    bpy.context.view_layer.objects.active=obs[-1]
    bpy.ops.export_scene.gltf(filepath=str(O/name),export_format="GLB",use_selection=True,export_animations=False)
import sys
sys.path.insert(0,str(Path(__file__).parent))
from p527_head_pbr import finish_head_pbr
head_lighting=finish_head_pbr(head)
(O/"P527_head_static_pbr_audit.json").write_text(json.dumps(head_lighting,indent=2))
head_after=head_digest()
assert head_after==head_before,"approved head geometry changed; abort"
export([ob],"P527_hair_only.glb");export(head+[ob],"P527_head_hair_assy.glb")
# Actual Blender BVH geometry inspection. Hair-only and assembled views use
# the identical camera. Source alpha is compared to visible assembled hair.
tree=BVHTree.FromPolygons([Vector(q) for q in p],f.tolist(),all_triangles=False)
def render(v,W=320):
    # Fixed physical frame for each reference; preserve source scale.
    h,w=v["mask"].shape;factor=W/max(h,w)
    rw,rh=max(1,round(w*factor)),max(1,round(h*factor))
    src=Image.fromarray(np.where(v["mask"][:,:,None],v["rgb"],35).astype(np.uint8)).resize((rw,rh),Image.Resampling.LANCZOS)
    hair=np.zeros((rh,rw,3),np.uint8)+35;assy=hair.copy();visible=np.zeros((rh,rw),bool);alone=visible.copy()
    d,r,u=v["d"],v["r"],v["u"];dv=Vector(-d)
    for y in range(rh):
        vv=v["uc"]-(y/factor-v["cy"])*v["scale"]
        for x in range(rw):
            uu=v["rc"]+(x/factor-v["cx"])*v["scale"];origin=Vector(r*uu+u*vv+d*2)
            q,no,idx,dist=tree.ray_cast(origin,dv,4)
            hq,hn,hi,hd=ht.ray_cast(origin,dv,4)
            if q is not None:
                alone[y,x]=True
                co=np.clip(face_rgb[idx]*(.72+.28*abs(no.dot(dv))),0,255).astype(np.uint8);hair[y,x]=co
                if hq is None or dist<hd:assy[y,x]=co;visible[y,x]=True
                else:assy[y,x]=np.array([205,172,157])*(.65+.35*abs(hn.dot(dv)))
            elif hq is not None:assy[y,x]=np.array([205,172,157])*(.65+.35*abs(hn.dot(dv)))
    ref=cv2.resize(v["mask"].astype(np.uint8),(rw,rh),interpolation=cv2.INTER_NEAREST)>0
    score=float((visible&ref).sum()/max(1,(visible|ref).sum()))
    delta=np.zeros((rh,rw,3),np.uint8)+35;delta[visible&ref]=[95,170,125];delta[ref&~visible]=[240,80,80];delta[visible&~ref]=[80,140,245]
    return src,Image.fromarray(hair),Image.fromarray(assy),Image.fromarray(delta),score
W=320;panel=Image.new("RGB",(4*W,10*(W+28)),(28,33,39));dr=ImageDraw.Draw(panel);scores={}
for j,n in enumerate(names):
    src,alone,assy,diff,score=render(V[n],W);scores[n]=score
    for k,(im,label) in enumerate([(src,n+" | source"),(alone,"single carved hair"),(assy,"approved head assembly"),(diff,"visible IoU %.1f%%"%(100*score))]):
        x=k*W;y=j*(W+28);dr.text((x+4,y+6),label,fill="white");panel.paste(im,(x+(W-im.width)//2,y+28+(W-im.height)//2))
panel.save(O/"P527_hair_comparison.jpg",quality=94)
# Clay render uses geometry normals only; isolate machining stripes from color.
clay=Image.new("RGB",(5*240,2*264),(28,33,39));cd=ImageDraw.Draw(clay)
for n,v in V.items():
    k=expected.index(n);N=240;img=np.full((N,N,3),35,np.uint8);grid=np.linspace(-.65,.65,N);d,r,u=v["d"],v["r"],v["u"];dv=Vector(-d)
    center=np.array([0.,0.,-.48])
    light=Vector(d+.55*r+.8*u).normalized()
    for j,y in enumerate(grid[::-1]):
        for i,x in enumerate(grid):
            q,no,idx,dist=tree.ray_cast(Vector(center+r*x+u*y+d*2),dv,4)
            if q is not None:img[j,i]=np.clip(105+110*max(0.,no.dot(light)),0,255)
    x=k%5*N;y=k//5*(N+24);clay.paste(Image.fromarray(img),(x,y+24));cd.text((x+5,y+5),n+" | untextured geometry",fill="white")
clay.save(O/"P527_hair_clay_review.jpg",quality=94)
# Angular inspection at 1 degree; compact silhouette contact sheets at 15 degrees.
checks={}
for axis in ("horizontal","vertical"):
    sheet=Image.new("RGB",(6*160,4*178),(28,33,39));dd=ImageDraw.Draw(sheet);rows=[]
    for deg in range(360):
        a,e=np.radians([deg,0] if axis=="horizontal" else [0,deg]);d=np.array([np.sin(a)*np.cos(e),-np.cos(a)*np.cos(e),np.sin(e)])
        r=np.array([np.cos(a),np.sin(a),0.]);u=np.cross(d,r);dv=Vector(-d);N=48;mask=np.zeros((N,N),bool)
        for y,b in enumerate(np.linspace(.65,-.65,N)):
            for x,c in enumerate(np.linspace(-.65,.65,N)):
                q,_,_,_=tree.ray_cast(Vector(np.array([0,0,-.48])+r*c+u*b+d*2),dv,4);mask[y,x]=q is not None
        rows.append({"degree":deg,"foreground_pixels":int(mask.sum())})
        if deg%15==0:
            k=deg//15;xx=k%6*160;yy=k//6*178;im=Image.fromarray(np.uint8(mask)*220).resize((160,160),Image.Resampling.NEAREST);sheet.paste(im,(xx,yy+18));dd.text((xx+4,yy+3),str(deg)+" deg",fill="white")
    sheet.save(O/("P527_"+axis+"_360_review.jpg"),quality=92);checks[axis]=rows
mean=float(np.mean(list(scores.values())))
quality=bool(cfg.get("semantic_approved",False) and manifest["source_report"]["strict_input_pass"] and len(scores)==10 and min(scores.values())>=.95 and deep==0 and smooth_audit["new_cavity_vertices"]==0 and tex_audit["line_noise_visual_approval"])
# Do not segment a failed outer envelope. Dynamic runtime spring behavior
# requires an engine-side implementation; a static GLB cannot supply gravity.
audit={"revision":"P527","head_artifact_run":int(os.environ.get("HEAD_RUN","48489153856")),"head_mesh_unchanged":head_before==head_after,"head_geometry_sha256_before":head_before,"head_geometry_sha256_after":head_after,"precarve_registration":registration,"registration_approved":False,"scalp_support_band":.022,"hair_source":"P527 registered candidate PNG","source_registration":manifest["source_report"],"working_long_edge":4096,"grid_pitch":step,"directions":names,"camera_registration_estimated":True,"source_resolution":measure,"coarse_regression":trials,"selected":best,"visible_hair_iou":scores,"mean_iou":mean,"components":components,"hair_vertices":len(p),"hair_faces":len(f),"inside_nearest_voxel_fraction":float(inside.mean()),"sample_deep_collision_fraction":deep,"inspection":checks,"ribbon_in_same_carved_volume":True,"ribbon_shape_separately_verified":False,"quality_pass":quality,"hair_rounding":smooth_audit,"contact_refinement":contact_audit,"root_source_audit":root_audit,"front_source_guard":face_guard,"rear_rounding":rear_audit,"lighting_normals":normal_audit,"texture_audit":tex_audit,"parts_split":False,"rig_stage":"separate P527 rig review from completed static mesh","gravity_implemented":False,"releaseApproved":False}
(O/"audit.json").write_text(json.dumps(audit,indent=2))
print("P527_COMPLETE",mean,scores,deep,quality,flush=True)
