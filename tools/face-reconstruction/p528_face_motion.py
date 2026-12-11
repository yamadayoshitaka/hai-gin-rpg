"""P528 independent lip surfaces, oral components, full blink cover and
reference-coordinate morphs. Inferred invisible anatomy remains review-only."""
import os,json,math,hashlib,struct,shutil,wave,sys
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image,ImageDraw
sys.path.insert(0,str(Path(__file__).parent))
from p528_head_pbr import finish_head_pbr
from p528_zone_finish import smooth_skin,seam_groups,synchronize_shapes
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d
from p528_source_recognition import measure_opening
from p528_lip_trace import traced_native,sample_band
from scipy.interpolate import PchipInterpolator
import cv2
O=Path("work/p528");character=os.environ["CHARACTER"]
I=O/"face_input/native"
manifest=json.loads((I/"candidate_manifest.json").read_text())
assert manifest["character"]==character
asset=Path("assets/face-jobs")/character/"three-sheet-v1"
cfg=json.loads((asset/"hair-source-v2/assembly_registration.json").read_text())
assert cfg["character"]==character and cfg["identity_sha256"]==manifest["identity_sha256"]
profile=json.loads(Path(os.environ["P529_PROFILE"]).read_text()) if os.environ.get("P529_PROFILE") else None
if profile:
    assert profile["character"]==character and profile["identity_sha256"]==manifest["identity_sha256"]
names0=["neutral","joy","anger","sad","surprise","blink","A","I","U","E","O"]
landmark_path=asset/"expression_landmarks.json"
# Existing landmark traces are optional seeds, not mandatory input.
slots={"neutral":"front","joy":"joy","anger":"anger","sad":"sad","surprise":"surprise","blink":"blink",**{k:"viseme_"+k for k in "AIUEO"}}
if landmark_path.exists():
    land=json.loads(landmark_path.read_text());assert land["character"]==character
    frames=land["frames"];assert set(names0)<=set(frames)
else:
    land={"annotation":"automatic approximate landmarks from source PNG, unapproved"}
    frames={}
    detector=cv2.CascadeClassifier(cv2.data.haarcascades+"haarcascade_frontalface_default.xml")
    for name in names0:
        slot="assy/"+slots[name];r=manifest["slots"][slot];a=np.asarray(Image.open(I/r["path"]).convert("RGBA"));h,w=a.shape[:2]
        g=cv2.cvtColor(a[:,:,:3],cv2.COLOR_RGB2GRAY)
        boxes=detector.detectMultiScale(g,1.08,4,minSize=(max(20,w//9),max(20,h//9))) if not detector.empty() else []
        if len(boxes):
            x,y,fw,fh=max(boxes,key=lambda q:q[2]*q[3]);mode="face cascade seed"
        else:
            yy,xx=np.where(a[:,:,3]>127);assert len(xx)>100
            bw=np.ptp(xx);bh=np.ptp(yy);fw=bw*.61;fh=bh*.55;x=(xx.min()+xx.max()-fw)*.5;y=yy.min()+.17*bh;mode="foreground estimate seed"
        cx=x+fw*.5;ey=y+fh*.40;my=y+fh*.76;mw=fw*.21
        gap=fh*(.08 if name in ("A","O","surprise") else .035 if name in ("I","U","E","joy") else 0)
        frames[name]={"slot":slot,"source_sha256":r["sha256"],"eyes":[[cx-fw*.19,ey],[cx+fw*.19,ey]],"mouth":[[cx-mw,my],[cx+mw,my],[cx,my-gap*.5-fh*.025],[cx,my+gap*.5+fh*.025],[cx,my-gap*.5],[cx,my+gap*.5]],"brows":[[cx-fw*.32,ey-fh*.10],[cx-fw*.19,ey-fh*.13],[cx-fw*.06,ey-fh*.10],[cx+fw*.06,ey-fh*.10],[cx+fw*.19,ey-fh*.13],[cx+fw*.32,ey-fh*.10]],"visible_teeth_fraction_estimate":0.,"visible_tongue_fraction_estimate":0.,"native_coordinates":True,"seed_mode":mode}
# Move stored contact-sheet seeds back to exact native PNG pixels; then
# remeasure visible aperture in the original (not rendered thumbnail).
opening_measurements={}
for j,name in enumerate(names0):
    fr=frames[name];r=manifest["slots"][fr["slot"]];path=I/r["path"]
    assert hashlib.sha256(path.read_bytes()).hexdigest()==fr["source_sha256"]
    im=Image.open(path).convert("RGB");W,H0=im.size
    if not fr.get("native_coordinates"):
        thumb=im.copy();thumb.thumbnail((240,260));tw,th=thumb.size
        ox=j%5*250+(250-tw)//2;oy=j//5*290+25
        for key in ("eyes","mouth","brows"):
            ar=np.asarray(fr[key],float);ar=(ar-[ox,oy])*[W/tw,H0/th];fr[key]=ar.tolist()
        fr["native_coordinates"]=True
    before=np.asarray(fr["mouth"],float)
    res=measure_opening(np.asarray(im),before) if name not in ("neutral","blink","anger","sad") else None
    if res is not None:
        candidate,report=res
        # Reject a detected line much smaller than the seeded mouth or
        # a dark feature far from the actual aperture.
        seeded_gap=max(1,before[5,1]-before[4,1])
        gap=candidate[5,1]-candidate[4,1]
        if .45*seeded_gap<=gap<=2.5*seeded_gap:
            fr["mouth"]=candidate.tolist();report["accepted_candidate"]=True
        else:report["accepted_candidate"]=False
    else:report={"accepted_candidate":False,"reason":"closed pose or low contrast"}
    report["source_sha256"]=r["sha256"];report["native_mouth_coordinates"]=fr["mouth"];opening_measurements[name]=report
    if name in ("A","I","U","E","O"):
        if profile:
            tr=profile["vowel_traces"][name]
            assert tr["source_sha256"]==r["sha256"]
            report["manual_contour_native"]=tr
        else:
            report["manual_contour_native"]=traced_native(name,fr["mouth"])
(O/"P528_source_opening_audit.json").write_text(json.dumps(opening_measurements,indent=2))
def normalized(frame,key):
    e=np.array(frame["eyes"],float);d=e[1]-e[0];length=np.linalg.norm(d)
    assert length>5
    r=d/length;down=np.array([-r[1],r[0]])
    p=np.asarray(frame[key],float)-e.mean(0)
    return np.column_stack((p@r/length,-p@down/length))
metrics={}
sheet=Image.new("RGB",(5*250,3*290),(28,33,39));dd=ImageDraw.Draw(sheet)
for j,name in enumerate(names0):
    f=frames[name];r=manifest["slots"][f["slot"]];path=I/r["path"]
    assert hashlib.sha256(path.read_bytes()).hexdigest()==f["source_sha256"]==r["sha256"],("source changed",name)
    for key,count in [("eyes",2),("mouth",6),("brows",6)]:
        a=np.asarray(f[key]);assert a.shape==(count,2) and np.isfinite(a).all()
    m=normalized(f,"mouth");b=normalized(f,"brows")
    assert m[1,0]>m[0,0] and m[2,1]>=m[3,1] and m[4,1]>=m[5,1]
    metrics[name]={"source_sha256":r["sha256"],"mouth_eye_normalized":m.tolist(),"brows_eye_normalized":b.tolist(),"teeth_visibility_estimate":f["visible_teeth_fraction_estimate"],"tongue_visibility_estimate":f["visible_tongue_fraction_estimate"]}
    im=Image.open(path).convert("RGB");im.thumbnail((240,260));x=j%5*250;y=j//5*290
    sheet.paste(im,(x+(250-im.width)//2,y+25));dd.text((x+5,y+4),name+" | coordinate trace",fill="white")
    # Data points are in the original review contact-sheet coordinate system.
    for key,color in [("eyes",(100,200,255)),("mouth",(255,130,60)),("brows",(180,240,90))]:
        for px,py in f[key]:
            orig=Image.open(path).size
            px=x+(250-im.width)//2+px*im.width/orig[0];py=y+25+py*im.height/orig[1]
            dd.ellipse((px-2,py-2,px+2,py+2),fill=color)
sheet.save(O/"P528_expression_source_review.jpg",quality=94)
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(next(Path("work/p528-head").rglob(os.environ.get("HEAD_GLB_NAME","P516_head_assy.glb")))))
def find(tag):
    tag=cfg.get("head_part_tags",{}).get(tag,tag).lower()
    q=[o for o in bpy.context.scene.objects if o.type=="MESH" and (o.name.lower().endswith("_"+tag) or o.name.lower()==tag)]
    assert len(q)==1,(tag,[o.name for o in q]);return q[0]
skin,nose,lips,lidL,lidR,eyeL,eyeR,oral=[find(t) for t in ("skin","nose","lips","lid_l","lid_r","eyeball_l","eyeball_r","oral_cavity")]
def coords(o):
    return np.array([tuple(o.matrix_world@v.co) for v in o.data.vertices],np.float32)
def bounds(o):
    p=coords(o);return p.min(0),p.max(0)
def center(o):
    a,b=bounds(o);return (a+b)*.5
lo,hi=bounds(skin);H=float(hi[2]-lo[2]);assert .7<H<1.3
ml,mh=bounds(lips);mc=(ml+mh)*.5;mw=max(float((mh[0]-ml[0])*.5),.01);mz=float(mc[2]);my=float(mc[1])
eyes=sorted([center(eyeL),center(eyeR)],key=lambda a:a[0]);ec=np.mean(eyes,axis=0);eye_span=float(eyes[1][0]-eyes[0][0])
nm=normalized(frames["neutral"],"mouth");nb=normalized(frames["neutral"],"brows")
# Calibrate source dimensions by the actual 3D interocular distance.
# Keep neutral lip position and match the source ratios in every pose.
scale=eye_span
# Trace the closed lip seam into two genuinely independent Blender meshes.
def split_lip(o,upper):
    m=o.data.copy();m.name="upper_lip" if upper else "lower_lip";bm=bmesh.new();bm.from_mesh(m)
    local=o.matrix_world.inverted()@Vector(mc)
    normal=(o.matrix_world.to_3x3().transposed()@Vector((0,0,1))).normalized()
    bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),dist=.00001,plane_co=local,plane_no=normal,clear_inner=upper,clear_outer=not upper)
    bm.to_mesh(m);bm.free();m.update()
    q=bpy.data.objects.new("upper_lip" if upper else "lower_lip",m);bpy.context.collection.objects.link(q);q.matrix_world=o.matrix_world.copy()
    assert len(m.polygons)>20
    return q
upper=split_lip(lips,True);lower=split_lip(lips,False)
bpy.data.objects.remove(lips,do_unlink=True)
lp0=coords(upper);lp1=coords(lower)
# Neutral 3D anchors use actual lip mesh bounds, not preset character size.
base_m=np.array([[ml[0],mz],[mh[0],mz],[mc[0],mh[2]],[mc[0],ml[2]],[mc[0],mz],[mc[0],mz]],float)
# Brows are currently painted on the skin. Extract independent surface
# patches with preserved UVs, rather than layer an invented second eyebrow.
base_b=np.column_stack((ec[0]+nb[:,0]*eye_span,ec[2]+nb[:,1]*eye_span))
def split_brow_patches(obj,anchors):
    p=coords(obj);m=obj.data;polys=m.polygons
    labels=np.zeros(len(polys),np.int8)
    centers=np.array([tuple(obj.matrix_world@q.center) for q in polys])
    # Skin is front-facing in -Y. The eyebrow strip follows three measured
    # source points and keeps an extra skin margin for smooth deformation.
    for idx in (0,1):
        a=anchors[idx*3:idx*3+3];order=np.argsort(a[:,0]);a=a[order]
        x=centers[:,0];z=np.interp(x,a[:,0],a[:,1])
        hit=(x>=a[0,0]-.007*H)&(x<=a[-1,0]+.007*H)&(np.abs(centers[:,2]-z)<.022*H)&(centers[:,1]<ec[1]+.01*H)
        labels[hit]=idx+1
    if any(np.count_nonzero(labels==k)<10 for k in (1,2)):return [obj],{"split":False,"reason":"not enough source-supported brow faces"}
    out=[]
    for k,name in enumerate(("skin","brow_L","brow_R")):
        data=m.copy();data.name=name;bm=bmesh.new();bm.from_mesh(data);bm.faces.ensure_lookup_table();bm.faces.index_update()
        remove=[q for q in bm.faces if labels[q.index]!=k]
        bmesh.ops.delete(bm,geom=remove,context="FACES");bm.to_mesh(data);bm.free();data.update()
        q=bpy.data.objects.new(name,data);bpy.context.collection.objects.link(q);q.matrix_world=obj.matrix_world.copy();out.append(q)
    bpy.data.objects.remove(obj,do_unlink=True)
    return out,{"split":True,"faces":[len(q.data.polygons) for q in out]}
# Smooth the base skin BEFORE splitting eyebrow patches and morphs. The
# approved facial feature geometries and exact seam loops stay locked.
protected=np.concatenate([coords(q) for q in (nose,upper,lower,lidL,lidR,eyeL,eyeR)])
skin_finish=smooth_skin(skin,protected,H)
(O/"P528_skin_zone_audit.json").write_text(json.dumps(skin_finish,indent=2))
skinparts,brow_audit=split_brow_patches(skin,base_b)
# Shared compact RBF field for the mouth perimeter and six eyebrow
# points. Boundary vertices of all split skin pieces receive the same field.
def solve_field(anchors,delta,radius):
    d=np.linalg.norm(anchors[:,None,:]-anchors[None,:,:],axis=2)/radius
    K=np.maximum(1-d,0)**4*(4*d+1)
    return np.linalg.solve(K+np.eye(len(K))*1e-7,delta)
def eval_field(points,anchors,weights,radius):
    d=np.linalg.norm(points[:,None,:]-anchors[None,:,:],axis=2)/radius
    k=np.maximum(1-d,0)**4*(4*d+1)
    return k@weights
def target_delta(name,key):
    neutral=nm if key=="mouth" else nb
    return (normalized(frames[name],key)-neutral)*scale
specs={}
for name in names0:
    md=target_delta(name,"mouth");bd=target_delta(name,"brows")
    raw=normalized(frames[name],"mouth")
    # Width and aperture HEIGHT are absolute source measurements, not
    # merely differences of the old thumbnail coordinates.
    target_width=float((raw[1,0]-raw[0,0])*scale)
    target_gap=float(max(0,raw[4,1]-raw[5,1])*scale)
    tr=opening_measurements[name].get("manual_contour_native")
    if tr:
        e=np.asarray(frames[name]["eyes"],float);px=scale/np.linalg.norm(e[1]-e[0])
        rows=np.asarray(tr["rows"])
        target_width=(tr["x"][-1]-tr["x"][0])*px
        target_gap=max(0.,float(rows[2,4]-rows[1,4]))*px
    if name in ("neutral","blink","anger","sad"):target_gap=0.
    if name not in ("neutral","blink"):
        mx=(md[0,0]+md[1,0])*.5
        md[0,0]=mx-(target_width-2*mw)*.5;md[1,0]=mx+(target_width-2*mw)*.5
        cz=(md[4,1]+md[5,1])*.5
        md[4,1]=cz+target_gap*.5;md[5,1]=cz-target_gap*.5
    # Source portraits have slightly inconsistent yaw/crop. Clamp large
    # cross-person shifts, report the residual and do not claim exact 3D.
    md[:,0]=np.clip(md[:,0],-.065*H,.065*H);md[:,1]=np.clip(md[:,1],-.095*H,.095*H)
    bd=np.clip(bd,-.035*H,.035*H)
    if name=="blink":md[:]=0
    if name in "AIUEO" and len(name)==1:bd[:]=0
    # Closed seam basis is retained exactly, and negative openings rejected.
    if md[4,1]<md[5,1]:md[4,1]=md[5,1]=(md[4,1]+md[5,1])*.5
    anchors=np.vstack((base_m[:4],base_b))
    desired=np.vstack((md[:4],bd))
    radius=.13*H
    weights=solve_field(anchors,desired,radius)
    outer_fit=eval_field(anchors,anchors,weights,radius)
    specs[name]={"mouth_delta_xz":md,"brow_delta_xz":bd,"anchors":anchors,"coefficients":weights,"radius":radius,"control_residual":float(np.max(np.linalg.norm(outer_fit-desired,axis=1))),"opening":float(max(0,md[4,1]-md[5,1])),"source_width":target_width,"source_aperture_height":target_gap}
names=["A","I","U","E","O","M","joy","anger","sad","surprise","fun","blink"]
def key_delta(o,name,world_delta):
    if o.data.shape_keys is None:o.shape_key_add(name="Basis")
    k=o.shape_key_add(name=name,from_mix=False);k.value=0
    p=np.array([tuple(v.co) for v in o.data.vertices],np.float32)
    inv=np.array(o.matrix_world.inverted().to_3x3(),np.float32)
    k.data.foreach_set("co",(p+world_delta@inv.T).astype(np.float32).ravel())
def lip_envelope(p,upper):
    x=p[:,0];z=p[:,2];bins=np.linspace(ml[0],mh[0],65)
    ids=np.clip(np.searchsorted(bins,x)-1,0,len(bins)-2)
    vals=np.full(len(bins)-1,-np.inf if upper else np.inf)
    if upper:np.maximum.at(vals,ids,z)
    else:np.minimum.at(vals,ids,z)
    good=np.isfinite(vals)
    return np.interp(x,(bins[:-1]+bins[1:])*.5,np.interp(np.arange(len(vals)),np.flatnonzero(good),vals[good]))
surface=skinparts+[nose,upper,lower,lidL,lidR]
for obj in surface:
    p=coords(obj);xz=p[:,[0,2]]
    front=np.clip((my+.16*H-p[:,1])/(.075*H),0,1)
    islip=obj in (upper,lower)
    if islip:
        edge=lip_envelope(p,obj==upper);den=np.maximum(np.abs(edge-mz),.001)
        seamweight=np.clip(1-np.abs(p[:,2]-mz)/den,0,1)**1.7
        seamweight*=np.clip(1-((p[:,0]-mc[0])/mw)**2,0,1)
    for name in names:
        q=np.zeros_like(p)
        if name not in ("M","blink"):
            sp=specs["joy" if name=="fun" else name]
            dxz=eval_field(xz,sp["anchors"],sp["coefficients"],sp["radius"])*front[:,None]
            q[:,0]=dxz[:,0];q[:,2]=dxz[:,1]
            if islip:
                ii=4 if obj==upper else 5
                base=eval_field(base_m[ii:ii+1],sp["anchors"],sp["coefficients"],sp["radius"])[0]
                residual=sp["mouth_delta_xz"][ii]-base
                q[:,0]+=seamweight*residual[0];q[:,2]+=seamweight*residual[1]
            # Lower jaw and surrounding cheek follow the measured lower
            # lip displacement, tapering beyond chin and mouth.
            if obj in skinparts or islip:
                jaw=np.exp(-((p[:,0]-mc[0])/(.19*H))**2-((p[:,2]-(mz-.12*H))/(.10*H))**2)*front
                q[:,2]+=min(0,sp["mouth_delta_xz"][3,1])*.16*jaw
            if name in ("U","O"):
                q[:,1]-=.008*H*np.exp(-((p[:,0]-mc[0])/(mw*1.2))**2-((p[:,2]-mz)/(.065*H))**2)*front
        key_delta(obj,name,q)
# Shared perimeter morphs must remain identical. Exclude only the actual
# upper/lower inner cut seam from synchronization so it can open.
def inner_seam(o,p):
    return (np.abs(p[:,2]-mz)<.0001*H)&(np.abs(p[:,0]-mc[0])<.93*mw) if o in (upper,lower) else np.zeros(len(p),bool)
groups=seam_groups(surface,.00008*H,inner_seam)
# Direct dimensional feedback on actual upper/lower lip seam vertices.
# Correct a smooth local field on the lip, then synchronize shared skin
# boundaries. Iterate; no synthetic claim of source pixel agreement.
# Fit the complete inner seam profile, rather than only its midpoint.
# Vowels use the symmetric mean of the two halves of the source profile.
# Emotional asymmetry is not forcibly removed.
grid=np.linspace(-1,1,81)
nose_bottom=float(bounds(nose)[0][2])
def reference_profile(name):
    mode="joy" if name=="fun" else name
    sp=specs[mode];fr=frames[mode];raw=normalized(fr,"mouth")
    width=float(sp["source_width"]);height=float(sp["source_aperture_height"])
    report=opening_measurements[mode];rows=report.get("aperture_profile_native")
    tr=report.get("manual_contour_native")
    if tr:
        e=np.asarray(fr["eyes"],float);px=scale/np.linalg.norm(e[1]-e[0])
        t=np.linspace(-1,1,9);a=np.array(tr["rows"],float)
        seam_y=(a[1,4]+a[2,4])*.5
        seam_z=float(nose_bottom-(seam_y-tr["nose_y"])*px)
        ou,tu,tl,ol=[seam_z-(PchipInterpolator(t,v)(grid)-seam_y)*px for v in a]
        return float(width),tu,tl,ou,ol
    # Register independent source crops to the model neutral mouth.
    shift=float(np.clip(((raw[4:6,1].mean()-nm[4:6,1].mean())*scale),-.025*H,.025*H))
    mid=mz+shift
    corner=mid+float(np.clip((raw[:2,1].mean()-raw[4:6,1].mean())*scale,-.015*H,.025*H))
    if report.get("accepted_candidate") and rows:
        r=np.array(rows,float);u=np.interp(grid,r[:,0],r[:,1]);l=np.interp(grid,r[:,0],r[:,2])
        gap=np.maximum(0,l-u);valid=np.interp(grid,r[:,0],r[:,3])>.5;gap[~valid]=0
        gap=gaussian_filter1d(gap,1.3);gap*=height/max(float(gap[len(grid)//2]),float(gap.max())*.60,1e-6)
        gap=np.minimum(gap,height*1.35)
    else:
        gap=height*np.maximum(0,1-grid**2)**.65
    if mode in ("A","I","U","E","O"):gap=(gap+gap[::-1])*.5
    taper=np.clip((1-np.abs(grid))/.12,0,1);gap*=taper
    center=mid+(corner-mid)*grid**2
    upper_center=mid+(raw[2,1]-raw[4:6,1].mean())*scale
    lower_center=mid+(raw[3,1]-raw[4:6,1].mean())*scale
    tu=center+gap*.5;tl=center-gap*.5
    taper2=np.maximum(0,1-grid**2)**.65
    ou=center+(upper_center-mid)*taper2;ol=center+(lower_center-mid)*taper2
    op=report.get("outer_lip_profile_native")
    if report.get("accepted_candidate") and op:
        r=np.asarray(op,float);valid=r[:,3]>.5
        if valid.sum()>=9:
            eye=np.asarray(fr["eyes"],float);span=np.linalg.norm(eye[1]-eye[0]);em=eye.mean(0)
            u=-(r[valid,1]-em[1])/span;l=-(r[valid,2]-em[1])/span
            ou=mid+(np.interp(grid,r[valid,0],u)-raw[4:6,1].mean())*scale
            ol=mid+(np.interp(grid,r[valid,0],l)-raw[4:6,1].mean())*scale
            if mode in "AIUEO" and len(mode)==1:ou=(ou+ou[::-1])*.5;ol=(ol+ol[::-1])*.5
            ou=gaussian_filter1d(ou,1.5);ol=gaussian_filter1d(ol,1.5)
    # Source-review-informed thickness floor: avoid paper-thin vermilion.
    min_u={"A":.012,"I":.009,"U":.013,"E":.010,"O":.014}.get(mode,.010)*H
    min_l={"A":.019,"I":.012,"U":.016,"E":.014,"O":.017}.get(mode,.013)*H
    u_th=gaussian_filter1d(np.clip(ou-tu,min_u*taper2,.032*H),2)
    l_th=gaussian_filter1d(np.clip(tl-ol,min_l*taper2,.035*H),2)
    ou=tu+u_th*taper
    ol=tl-l_th*taper
    return width,tu,tl,ou,ol
def shape_world(o,name):
    k=o.data.shape_keys.key_blocks[name]
    return np.array([tuple(o.matrix_world@v.co) for v in k.data],np.float32)
def put_world(o,name,q):
    inv=o.matrix_world.inverted()
    k=o.data.shape_keys.key_blocks[name]
    m=np.array(inv.to_3x3(),np.float32);t=np.array(inv.translation,np.float32)
    k.data.foreach_set("co",(q@m.T+t).astype(np.float32).ravel())
def seam_ids(o):
    p=coords(o)
    return np.flatnonzero(np.abs(p[:,2]-mz)<.00015*H)
def profile_actual(o,name):
    p=coords(o);q=shape_world(o,name);ids=seam_ids(o)
    assert len(ids)>4
    t=np.clip((p[ids,0]-mc[0])/mw,-1,1);order=np.argsort(t);t=t[order];v=q[ids][order]
    # Prefer frontmost cut vertices, not the rear of the lip patch.
    bins=np.rint(t*400).astype(np.int32)
    keep=[]
    for key in np.unique(bins):
        ii=np.flatnonzero(bins==key);keep.append(ii[np.argmin(v[ii,1])])
    return np.column_stack([np.interp(grid,t[keep],v[keep,c]) for c in range(3)])
def actual_width(name):
    p=np.concatenate([shape_world(o,name) for o in (upper,lower)])
    return float(np.ptp(p[:,0]))
def transfer_lip_boundary(name,old,new):
    # Transfer the lip's outer perimeter displacement to nearby skin
    # vertices with smooth distance taper. Avoid separate jaw offsets at
    # patch joins and keep distant cheeks/neck fixed.
    pp=np.concatenate([coords(o) for o in (upper,lower)])
    dd=np.concatenate([new[i]-old[i] for i in range(2)])
    use=np.abs(pp[:,2]-mz)>.0004*H
    if use.sum()<5:return
    tree=cKDTree(pp[use]);dd=dd[use]
    for ob in skinparts:
        p=coords(ob);q=shape_world(ob,name)
        dist,idx=tree.query(p,k=min(4,len(dd)),workers=2)
        if dist.ndim==1:dist=dist[:,None];idx=idx[:,None]
        w=1/np.maximum(dist,.0001*H)**2
        delta=(dd[idx]*w[:,:,None]).sum(1)/w.sum(1)[:,None]
        gate=np.clip(1-dist[:,0]/(.035*H),0,1);gate=gate*gate*(3-2*gate)
        q+=delta*gate[:,None];put_world(ob,name,q)
# Raster feedback from actual triangles against the registered source trace.
def raster_lip(p,f,origin,span):
    uv=np.rint(np.column_stack(((p[:,0]-origin[0])/span+.5,.5-(p[:,2]-origin[1])/span))*1023).astype(np.int32)
    mask=np.zeros((1024,1024),np.uint8)
    for tri in f:cv2.fillConvexPoly(mask,uv[tri],1)
    return mask
def target_lip(x,inner,outer,origin,span):
    p=np.column_stack((np.r_[x,x[::-1]],np.r_[outer,inner[::-1]]))
    uv=np.rint(np.column_stack(((p[:,0]-origin[0])/span+.5,.5-(p[:,1]-origin[1])/span))*1023).astype(np.int32)
    mask=np.zeros((1024,1024),np.uint8);cv2.fillPoly(mask,[uv],1);return mask
def mask_iou(a,b):
    return float(np.count_nonzero(a&b)/max(1,np.count_nonzero(a|b)))
def fit_overlay(q,f,t,frac,xx,inner,outer,upper,origin,span):
    target=target_lip(xx,inner,outer,origin,span)
    best=q.copy();score=mask_iou(raster_lip(best,f,origin,span),target);initial=score
    for iteration in range(8):
        mask=raster_lip(best,f,origin,span)
        cols=np.clip(np.rint(((xx-origin[0])/span+.5)*1023).astype(int),0,1023)
        hi=[];lo=[]
        for c in cols:
            ys=np.flatnonzero(mask[:,c])
            hi.append(ys.min() if len(ys) else np.nan);lo.append(ys.max() if len(ys) else np.nan)
        out=[]
        for a in (hi,lo):
            a=np.asarray(a);ok=np.isfinite(a)
            if ok.sum()<5:break
            a=np.interp(np.arange(len(a)),np.flatnonzero(ok),a[ok])
            out.append(origin[1]+(.5-a/1023)*span)
        if len(out)!=2:break
        h,l=out;ai,ao=(l,h) if upper else (h,l)
        di=gaussian_filter1d(inner-ai,1.5);do=gaussian_filter1d(outer-ao,1.5)
        delta=np.interp(t,grid,di)*(1-frac)+np.interp(t,grid,do)*frac
        delta=np.clip(delta,-.012*H,.012*H)*np.clip((1-np.abs(t))/.08,0,1)
        improved=False
        for gain in (.75,.35,.15):
            trial=best.copy();trial[:,2]+=delta*gain
            r=mask_iou(raster_lip(trial,f,origin,span),target)
            if r>score+1e-5:best=trial;score=r;improved=True;break
        if not improved:break
    return best,{"initial_iou":initial,"optimized_iou":score,"iterations_attempted":iteration+1}
dimension_audit={}
projection_audit={}
for name in names:
    if name in ("M","blink"):continue
    sp=specs["joy" if name=="fun" else name];width,tu,tl,ou,ol=reference_profile(name)
    # Both lip meshes use identical horizontal parameterization and
    # mirrored target positions about the neutral mouth center.
    old=[shape_world(o,name) for o in (upper,lower)]
    before_u=profile_actual(upper,name);before_l=profile_actual(lower,name)
    start_width=actual_width(name)
    start_gap=float(before_u[40,2]-before_l[40,2])
    # Parameterize each lip on its neutral contour; preserve its depth
    # relief. The same fit is propagated to the surrounding skin once.
    for ob,target,outer_target in ((upper,tu,ou),(lower,tl,ol)):
        p=coords(ob);q=shape_world(ob,name)
        t=np.clip((p[:,0]-mc[0])/mw,-1,1)
        outer=lip_envelope(p,ob==upper);thick=np.maximum(np.abs(outer-mz),.001*H)
        fraction=np.clip(np.abs(p[:,2]-mz)/thick,0,1)
        q[:,2]=np.interp(t,grid,target)*(1-fraction)+np.interp(t,grid,outer_target)*fraction
        q[:,0]=mc[0]+t*width*.5
        # Preserve natural lip convexity from the neutral mesh. Pucker
        # smoothly, not with an abrupt planar patch.
        q[:,1]=p[:,1]-(.006*H if name in ("U","O") else .002*H)*np.maximum(0,1-t*t)
        q[:,1]-=.007*H*np.sin(np.pi*fraction)*np.maximum(0,1-t*t)
        if name in ("A","I","U","E","O"):
            ob.data.calc_loop_triangles()
            ff=np.array([tuple(tri.vertices) for tri in ob.data.loop_triangles],np.int32)
            xx=mc[0]+grid*width*.5
            q,qa=fit_overlay(q,ff,t,fraction,xx,target,outer_target,ob==upper,(float(mc[0]),mz),.36*H)
            projection_audit.setdefault(name,{})[ob.name]=qa
        put_world(ob,name,q)
    # Match external skin boundary to the lip, with a broad continuous
    # displacement field and exact coincident seam anchoring.
    pp=np.concatenate([coords(o) for o in (upper,lower)])
    displacement=np.concatenate([shape_world(o,name)-coords(o) for o in (upper,lower)])
    use=np.abs(pp[:,2]-mz)>.0004*H
    if use.sum()>10:
        tree=cKDTree(pp[use]);dd=displacement[use]
        for ob in skinparts:
            p=coords(ob);q=shape_world(ob,name);dist,idx=tree.query(p,k=6,workers=2)
            w=1/np.maximum(dist,.0002*H)**2
            d=(dd[idx]*w[:,:,None]).sum(1)/w.sum(1)[:,None]
            t0=np.clip(1-dist[:,0]/(.085*H),0,1);g=t0*t0*(3-2*t0)
            g*=np.clip((my+.08*H-p[:,1])/(.05*H),0,1)
            q=q*(1-g[:,None])+(p+d)*g[:,None]
            put_world(ob,name,q)
    # Fit the independently observed mouth-to-chin distance.
    tr=opening_measurements["joy" if name=="fun" else name].get("manual_contour_native")
    if tr and tr["chin_y"] is not None:
        e=np.asarray(frames[name]["eyes"],float);px=scale/np.linalg.norm(e[1]-e[0])
        chin_target=float(tl[40]-(tr["chin_y"]-tr["rows"][2][4])*px)
        p0=np.concatenate([coords(o) for o in skinparts])
        zs=np.linspace(mz-.21*H,mz-.05*H,90);front=[]
        for z in zs:
            hit=p0[(np.abs(p0[:,2]-z)<.006*H)&(np.abs(p0[:,0]-mc[0])<.05*H)]
            front.append(float(np.percentile(hit[:,1],3)) if len(hit)>5 else np.nan)
        front=np.array(front);ok=np.isfinite(front)
        if ok.sum()>12:
            front=gaussian_filter1d(np.interp(zs,zs[ok],front[ok]),2)
            chin0=float(zs[np.argmin(np.gradient(front,zs))])
            delta=float(np.clip(chin_target-chin0,-.045*H,.045*H))
            for ob in skinparts:
                p=coords(ob);q=shape_world(ob,name)
                g=np.exp(-((p[:,0]-mc[0])/(.18*H))**4-((p[:,2]-chin0)/(.075*H))**2)
                g*=np.clip((mz-.018*H-p[:,2])/(.05*H),0,1)*np.clip((my+.10*H-p[:,1])/(.08*H),0,1)
                q[:,2]+=g*(delta-(q[:,2]-p[:,2]))
                put_world(ob,name,q)
            opening_measurements[name]["chin_fit"]={"source_target_z":chin_target,"base_chin_z_estimate":chin0,"applied_delta":delta}
    # Constrain non-coincident anatomical mouth-hole border vertices.
    from p528_zone_finish import triangles
    lp=np.concatenate([coords(o) for o in (upper,lower)])
    lq=np.concatenate([shape_world(o,name) for o in (upper,lower)])
    outside=np.abs(lp[:,2]-mz)>.001*H
    tree=cKDTree(lp[outside]);newlip=lq[outside]
    for ob in skinparts:
        p=coords(ob);q=shape_world(ob,name);f=triangles(ob)
        edges=np.sort(np.concatenate((f[:,[0,1]],f[:,[1,2]],f[:,[2,0]])),axis=1)
        ee,cc=np.unique(edges,axis=0,return_counts=True)
        bd=np.unique(ee[cc==1])
        if not len(bd):continue
        d,idx=tree.query(p[bd],workers=2)
        hit=(d<.0045*H)&(np.abs(p[bd,0]-mc[0])<1.08*mw)&(np.abs(p[bd,2]-mz)<.055*H)&(p[bd,1]<my+.025*H)
        ids=bd[hit]
        if len(ids):
            delta=newlip[idx[hit]]-q[ids]
            near,j=cKDTree(p[ids]).query(p,k=min(4,len(ids)),workers=2)
            if near.ndim==1:near=near[:,None];j=j[:,None]
            w=1/np.maximum(near,.0001*H)**2
            d=(delta[j]*w[:,:,None]).sum(1)/w.sum(1)[:,None]
            g=np.clip(1-near[:,0]/(.032*H),0,1);g=g*g*(3-2*g)
            q+=d*g[:,None];q[ids]=newlip[idx[hit]]
            put_world(ob,name,q)
    # Lip coordinates are authority for shared skin boundaries.
    for group in groups:
        anchors=[(i,j) for i,j in group if surface[i] in (upper,lower)]
        if not anchors:continue
        vals=[surface[i].matrix_world@surface[i].data.shape_keys.key_blocks[name].data[j].co for i,j in anchors]
        avg=sum(vals[1:],vals[0].copy())/len(vals)
        for i,j in group:surface[i].data.shape_keys.key_blocks[name].data[j].co=surface[i].matrix_world.inverted()@avg
    au=profile_actual(upper,name);al=profile_actual(lower,name)
    gap=au[:,2]-al[:,2];target=tu-tl
    err=float(np.max(np.abs(gap-target))/H)
    sym=float(np.max(np.abs(gap-gap[::-1]))/H)
    dimension_audit[name]={"target_width_H":width/H,"target_opening_H":float(target[40]/H),"width_before_H":start_width/H,"opening_before_H":start_gap/H,"width_after_H":actual_width(name)/H,"opening_after_H":float(gap[40]/H),"opening_error_H":float(abs(gap[40]-target[40])/H),"width_error_H":abs(actual_width(name)-width)/H,"profile_max_error_H":err,"symmetry_error_H":sym,"profile_target_x":grid.tolist(),"profile_target_gap_H":(target/H).tolist(),"profile_actual_gap_H":(gap/H).tolist(),"source_profile_detected":bool(opening_measurements["joy" if name=="fun" else name].get("accepted_candidate")),"outer_upper_target_H":(ou/H).tolist(),"outer_lower_target_H":(ol/H).tolist(),"iterations":1,"fit_method":"absolute eye-coordinate profile with single continuous skin displacement"}
# Anchor nasal patch boundary to nose geometry in every pose.
from p528_zone_finish import triangles
def boundary_ids(ob):
    f=triangles(ob)
    ee=np.sort(np.concatenate((f[:,[0,1]],f[:,[1,2]],f[:,[2,0]])),axis=1)
    e,c=np.unique(ee,axis=0,return_counts=True)
    return np.unique(e[c==1])
np0=coords(nose);ni=boundary_ids(nose)
nasal_audit={}
if len(ni):
    tree=cKDTree(np0[ni])
    for name in names:
        nq=shape_world(nose,name);maxgap=0.;nfix=0
        for ob in skinparts:
            p=coords(ob);q=shape_world(ob,name);bd=boundary_ids(ob)
            if not len(bd):continue
            d,j=tree.query(p[bd],workers=2)
            hit=(d<.009*H)&(p[bd,2]>nose_bottom-.009*H)
            ids=bd[hit]
            if not len(ids):continue
            dest=nq[ni[j[hit]]];delta=dest-q[ids]
            maxgap=max(maxgap,float(np.max(np.linalg.norm(delta,axis=1))))
            near,k=cKDTree(p[ids]).query(p,k=min(4,len(ids)),workers=2)
            if near.ndim==1:near=near[:,None];k=k[:,None]
            w=1/np.maximum(near,.0001*H)**2
            g=np.clip(1-near[:,0]/(.035*H),0,1);g=g*g*(3-2*g)
            q+=(delta[k]*w[:,:,None]).sum(1)/w.sum(1)[:,None]*g[:,None]
            q[ids]=dest;put_world(ob,name,q);nfix+=len(ids)
        nasal_audit[name]={"corrected_border_vertices":nfix,"max_correction_H":maxgap/H}
(O/"P528_nasal_seam_audit.json").write_text(json.dumps(nasal_audit,indent=2))
(O/"P528_source_opening_audit.json").write_text(json.dumps(opening_measurements,indent=2))
# Finish each posed cheek surface, retaining X/Z and locked seams.
from p528_zone_finish import triangles,adj,average,roughness
pose_finish={}
for name in names:
    if name in ("M","blink"):continue
    audits=[]
    for ob in skinparts:
        p=coords(ob);q=shape_world(ob,name);f=triangles(ob)
        if len(f)<10:continue
        a,b,degree=adj(f,len(p))
        edges=np.sort(np.concatenate((f[:,[0,1]],f[:,[1,2]],f[:,[2,0]])),axis=1)
        ee,cc=np.unique(edges,axis=0,return_counts=True);bd=np.unique(ee[cc==1])
        gate=np.exp(-((p[:,0]-mc[0])/(.24*H))**4-((p[:,2]-mz)/(.18*H))**4)*np.clip((my+.11*H-p[:,1])/(.08*H),0,1)
        if len(bd):
            d,_=cKDTree(p[bd]).query(p,workers=2);gate*=np.clip(d/(.012*H),0,1)
        before=roughness(q,f,gate);base=q.copy()
        for it in range(36):
            av=average(q,a,b,degree)
            q[:,1]+=(av[:,1]-q[:,1])*gate*(.52 if it%2==0 else -.18)
            q[:,1]=np.clip(q[:,1],base[:,1]-.012*H,base[:,1]+.012*H)
        put_world(ob,name,q);audits.append({"object":ob.name,"before":before,"after":roughness(q,f,gate),"max_depth_change_H":float(np.max(np.abs(q[:,1]-base[:,1]))/H)})
    pose_finish[name]=audits
(O/"P528_pose_surface_audit.json").write_text(json.dumps(pose_finish,indent=2))
seam_audit=synchronize_shapes(surface,names,groups)
# Re-rasterize after the skin/seam finishing stage, overlay on the
# registered original RGB source, and record separate aperture/lip IoU.
sheet=Image.new("RGB",(5*512,550),(25,30,35));draw=ImageDraw.Draw(sheet)
origin=(float(mc[0]),mz);span=.36*H
for j,name in enumerate("AIUEO"):
    width,tu,tl,ou,ol=reference_profile(name);xx=mc[0]+grid*width*.5
    target=np.zeros((1024,1024),np.uint8);actual=target.copy()
    for ob,inn,out in ((upper,tu,ou),(lower,tl,ol)):
        ob.data.calc_loop_triangles()
        f=np.array([tuple(t.vertices) for t in ob.data.loop_triangles],np.int32)
        tm=target_lip(xx,inn,out,origin,span);am=raster_lip(shape_world(ob,name),f,origin,span)
        target|=tm;actual|=am
        projection_audit[name][ob.name]["final_after_seams_iou"]=mask_iou(am,tm)
    fr=frames[name];tr=opening_measurements[name]["manual_contour_native"]
    e=np.asarray(fr["eyes"],float);px=scale/np.linalg.norm(e[1]-e[0])
    rgb=np.asarray(Image.open(I/manifest["slots"][fr["slot"]]["path"]).convert("RGB"))
    x=np.linspace(origin[0]-span*.5,origin[0]+span*.5,1024);z=np.linspace(origin[1]+span*.5,origin[1]-span*.5,1024)
    X,Y=np.meshgrid((tr["x"][0]+tr["x"][-1])*.5+(x-mc[0])/px,tr["nose_y"]+(nose_bottom-z)/px)
    img=cv2.remap(rgb,X.astype(np.float32),Y.astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    for m,c in (((target>0)&(actual==0),(255,50,50)),((actual>0)&(target==0),(45,145,255)),((actual>0)&(target>0),(70,220,110))):
        img[m]=.53*img[m]+.47*np.asarray(c)
    projection_audit[name]["combined_lip_iou"]=mask_iou(actual,target)
    sheet.paste(Image.fromarray(img.astype(np.uint8)).resize((512,512)),(j*512,38))
    draw.text((j*512+8,8),f"{name} | red missing, blue excess, green overlap | IoU {mask_iou(actual,target):.3f}",fill="white")
sheet.save(O/"P528_registered_lip_overlay.jpg",quality=95)
(O/"P528_lip_projection_audit.json").write_text(json.dumps({"projection":"frontal actual triangle silhouette, approximate traced source","frames":projection_audit,"threshold_95_percent":all(v["combined_lip_iou"]>=.95 for v in projection_audit.values()),"depth_verified":False},indent=2))
(O/"P528_mouth_dimension_audit.json").write_text(json.dumps(dimension_audit,indent=2))
(O/"P528_face_seam_audit.json").write_text(json.dumps(seam_audit,indent=2))
# Materials are real PBR, not emission. Source color estimates are sampled
# from the registered neutral face. Closed eyelid material uses nearby skin.
source=Image.open(I/manifest["slots"]["assy/front"]["path"]).convert("RGB")
arr=np.asarray(source).astype(float)/255.
# Sample a robust skin chroma from the neutral image, without background.
r,g,b=arr[:,:,0],arr[:,:,1],arr[:,:,2]
mask=(r>g+.025)&(g>b+.005)&(r>.40)&(g>.28)&(r<.98)
rgb=np.median(arr[mask],axis=0) if mask.sum()>100 else np.array([.78,.61,.56])
lin=np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
def mat(name,c,roughness):
    m=bpy.data.materials.new(name);m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF");p.inputs["Base Color"].default_value=(*c,1);p.inputs["Roughness"].default_value=roughness;p.inputs["Specular IOR Level"].default_value=.22
    return m
# Local source vermilion color instead of the old skin-like lip patch.
fr=frames["neutral"];lm=np.asarray(fr["mouth"],float)
x0=max(0,int(lm[0,0]));x1=min(arr.shape[1],int(lm[1,0])+1)
y0=max(0,int(lm[2,1]));y1=min(arr.shape[0],int(lm[3,1])+1)
roi=arr[y0:y1,x0:x1];ch=roi[:,:,0]-(roi[:,:,1]+roi[:,:,2])*.5
valid=(ch>np.percentile(ch,60))&(roi[:,:,0]>.32)&(roi[:,:,0]<.95)
lip_rgb=np.median(roi[valid],axis=0) if valid.sum()>8 else np.array([.66,.35,.36])
lip_lin=np.where(lip_rgb<=.04045,lip_rgb/12.92,((lip_rgb+.055)/1.055)**2.4)
lipmat=mat("source_vermilion_PBR",lip_lin,.48)
# Real source RGB atlas, parameterized along inner and outer contours.
texture_source=manifest["slots"][frames["A"]["slot"]]
source_rgb=np.asarray(Image.open(I/texture_source["path"]).convert("RGB"))
tr=opening_measurements["A"]["manual_contour_native"]
texture_audit={}
for ob in (upper,lower):
    isupper=ob==upper
    tex=sample_band(source_rgb,tr,isupper)
    path=O/("P528_"+ob.name+"_source_texture.png")
    Image.fromarray(tex).save(path)
    im=bpy.data.images.load(str(path.resolve()),check_existing=False);im.pack()
    material=mat("source_texture_"+ob.name,lip_lin,.43)
    nt=material.node_tree;bs=nt.nodes.get("Principled BSDF")
    uvnode=nt.nodes.new("ShaderNodeUVMap");uvnode.uv_map="LipSourceUV"
    tn=nt.nodes.new("ShaderNodeTexImage");tn.image=im;tn.extension="EXTEND";tn.interpolation="Linear"
    nt.links.new(uvnode.outputs["UV"],tn.inputs["Vector"]);nt.links.new(tn.outputs["Color"],bs.inputs["Base Color"])
    uv=ob.data.uv_layers.new(name="LipSourceUV");ob.data.uv_layers.active=uv;uv.active_render=True
    p=coords(ob);t=np.clip((p[:,0]-mc[0])/mw,-1,1)
    edge=lip_envelope(p,isupper);fraction=np.clip(np.abs(p[:,2]-mz)/np.maximum(np.abs(edge-mz),.001*H),0,1)
    vv=np.column_stack(((t+1)*.5,1-fraction)).astype(np.float32)
    for loop in ob.data.loops:uv.data[loop.index].uv=vv[loop.vertex_index]
    ob.data.materials.clear();ob.data.materials.append(material)
    for poly in ob.data.polygons:poly.material_index=0;poly.use_smooth=True
    texture_audit[ob.name]={"source_sha256":texture_source["sha256"],"native_source_size":list(source_rgb.shape[:2][::-1]),"atlas_size":[2048,512],"packed":True,"method":"contour parameterized native RGB projection, interpolated; source lighting retained"}
(O/"P528_lip_texture_audit.json").write_text(json.dumps(texture_audit,indent=2))
lidmat=mat("eyelid_skin_source_estimate",lin,.75)
enamel=mat("teeth_enamel",(.72,.64,.49),.38)
tonguemat=mat("tongue_mucosa",(.30,.065,.065),.65)
oralm=mat("oral_interior",(.032,.006,.008),.86)
def mesh(name,verts,faces,material):
    me=bpy.data.meshes.new(name);me.from_pydata(np.asarray(verts).tolist(),[],faces);me.update()
    ob=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(ob);me.materials.append(material)
    for f in me.polygons:f.use_smooth=True
    return ob
def ellipsoid(name,c,r,material,segments=24,rings=12):
    vertices=[(c[0],c[1],c[2]+r[2])]
    for j in range(1,rings):
        ph=np.pi*j/rings
        for k in range(segments):
            t=2*np.pi*k/segments
            vertices.append((c[0]+r[0]*np.sin(ph)*np.cos(t),c[1]+r[1]*np.sin(ph)*np.sin(t),c[2]+r[2]*np.cos(ph)))
    vertices.append((c[0],c[1],c[2]-r[2]))
    faces=[]
    for k in range(segments):faces.append((0,1+k,1+(k+1)%segments))
    for j in range(rings-2):
        a=1+j*segments;b=a+segments
        for k in range(segments):faces.append((a+k,b+k,b+(k+1)%segments,a+(k+1)%segments))
    for k in range(segments):faces.append((len(vertices)-1,1+(rings-2)*segments+(k+1)%segments,1+(rings-2)*segments+k))
    q=mesh(name,vertices,faces,material);bm=bmesh.new();bm.from_mesh(q.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(q.data);bm.free();return q
# Replace the tiny oral sphere with a cavity backing and discrete upper/lower
# tooth rows and tongue. Interior depth and individual tooth shape inferred.
# Physical occlusion by the lip surfaces determines visibility.
bpy.data.objects.remove(oral,do_unlink=True)
# Original ellipsoid could cross the sloping cheek/jaw surface. A
# cavity lining is generated from the ACTUAL upper/lower lip cut below.
oral=ellipsoid("oral_cavity",(mc[0],my+.125*H,mz),(.69*mw,.019*H,.036*H),oralm,40,20)
# Rounded rectangular crowns with almost straight incisal edges.
# The prior ellipsoids produced a sawtooth outline.
def crown(name,c,r,material):
    verts=[];faces=[];segments=24;rows=13
    for j in range(rows):
        phi=np.pi*j/(rows-1)
        for k in range(segments):
            a=2*np.pi*k/segments
            signed=lambda x,e:np.sign(x)*abs(x)**e
            verts.append((c[0]+r[0]*signed(np.sin(phi),.28)*signed(np.cos(a),.35),c[1]+r[1]*signed(np.sin(phi),.55)*signed(np.sin(a),.55),c[2]+r[2]*signed(np.cos(phi),.25)))
    for j in range(rows-1):
        for k in range(segments):
            a=j*segments+k;b=j*segments+(k+1)%segments;faces.append((a,b,b+segments,a+segments))
    ob=mesh(name,verts,faces,material)
    bm=bmesh.new();bm.from_mesh(ob.data);bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.000001*H);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(ob.data);bm.free()
    return ob
teeth=[]
for row in ("upper","lower"):
    for i in range(10):
        t=(i-4.5)/4.5
        # Teeth are behind the lip line; only visible through the aperture.
        x=mc[0]+t*mw*.70;y=my+.023*H+.012*H*t*t
        z=mz+(.016 if row=="upper" else -.017)*H
        ob=crown("tooth_"+row+"_%02d"%i,(x,y,z),(mw*.70/9.1,.0055*H,.009*H),enamel);teeth.append((ob,row))
tongue=ellipsoid("tongue",(mc[0],my+.044*H,mz-.024*H),(.57*mw,.021*H,.011*H),tonguemat,32,16)
for ob,role in teeth+[(tongue,"tongue"),(oral,"cavity")]:
    p=coords(ob)
    for name in names:
        q=np.zeros_like(p)
        if name not in ("M","blink"):
            mode="joy" if name=="fun" else name
            sp=specs[mode];md=sp["mouth_delta_xz"];f=frames[mode]
            aperture=sp["opening"];vis=float(f["visible_teeth_fraction_estimate"])
            if role=="upper":
                q[:,2]=float(np.median(profile_actual(upper,name)[32:49,2]))-mz-(.006*H if name in ("A","I","E") else 0.)
            elif role=="lower":
                q[:,2]=float(np.median(profile_actual(lower,name)[32:49,2]))-mz+(.006*H if name=="I" else 0.)
            elif role=="tongue":
                q[:,2]=float(np.median(profile_actual(lower,name)[32:49,2]))-mz+.018*H*float(f["visible_tongue_fraction_estimate"]);q[:,1]=-.008*H*float(f["visible_tongue_fraction_estimate"])
            else:
                q[:,2]=(md[4,1]+md[5,1])*.5+(p[:,2]-mz)*min(.45,aperture/max(.06*H,.001))
        key_delta(ob,name,q)
# Build a closed posterior liner whose front boundary follows the actual
# cut seam vertices of each lip in every morph. This is not a dark mask
# covering the cheek. It is recessed and attached to the aperture itself.
def seam_samples(obj):
    p=coords(obj);ids=np.flatnonzero(np.abs(p[:,2]-mz)<.00015*H)
    assert len(ids)>4,("missing actual lip cut",obj.name)
    # Preserve real seam geometry by taking frontmost vertex per x bin.
    ids=ids[np.argsort(p[ids,0])]
    bins=np.rint(p[ids,0]/(.0002*H)).astype(np.int64)
    out=[]
    for k in np.unique(bins):
        v=ids[bins==k];out.append(int(v[np.argmin(p[v,1])]))
    return np.array(out)
u_ids=seam_samples(upper);l_ids=seam_samples(lower)
N=81
def seam_curve(obj,ids,name):
    key=obj.data.shape_keys.key_blocks[name]
    p=np.array([tuple(obj.matrix_world@key.data[int(i)].co) for i in ids],np.float32)
    # neutral parameterization reused in every frame, so no sliding
    # correspondence occurs when the mouth narrows.
    src=coords(obj)[ids,0]
    x=np.linspace(max(coords(upper)[u_ids,0].min(),coords(lower)[l_ids,0].min()),min(coords(upper)[u_ids,0].max(),coords(lower)[l_ids,0].max()),N)
    return np.column_stack([np.interp(x,src,p[:,c]) for c in range(3)])
def liner_pose(name):
    u=seam_curve(upper,u_ids,name);l=seam_curve(lower,l_ids,name)
    # Posterior tunnel, confined within lip width and behind the cut.
    rows=[]
    for q in (u,l):
        near=q.copy();near[:,1]+=.0003*H
        far=q.copy();far[:,1]+=.105*H;far[:,0]=mc[0]+(far[:,0]-mc[0])*.77
        rows.extend((near,far))
    return np.concatenate(rows)
v=liner_pose("Basis");ff=[]
for r in (0,2):
    for i in range(N-1):
        a=r*N+i;b=a+N;ff.append((a,a+1,b+1,b))
for i in range(N-1):ff.append((N+i,N+i+1,3*N+i+1,3*N+i))
for i in (0,N-1):ff.append((i,N+i,3*N+i,2*N+i))
liner=mesh("oral_seam_liner",v,ff,oralm);oralm.use_backface_culling=False
for name in names:key_delta(liner,name,liner_pose(name)-v)
# Constrain the actual internal parts behind the exterior at each pose.
# At the intentional opening, the exterior ray misses; there is no
# artificial cap in front of teeth. Outside it, recess any protrusion.
def evaluated_points(o,name):
    key=o.data.shape_keys.key_blocks.get(name) if o.data.shape_keys else None
    return np.array([tuple(o.matrix_world@v.co) for v in (key.data if key else o.data.vertices)],np.float32)
def shell_bvh(name):
    pts=[];faces=[];off=0
    for o in surface:
        p=evaluated_points(o,name);pts.extend(Vector(v) for v in p)
        faces.extend(tuple(off+i for i in f.vertices) for f in o.data.polygons);off+=len(p)
    return BVHTree.FromPolygons(pts,faces,all_triangles=False)
oral_recess={}
for name in ["Basis"]+names:
    tree=shell_bvh(name);moved=0;max_move=0.
    for ob,role in teeth+[(tongue,"tongue"),(oral,"cavity")]:
        key=ob.data.shape_keys.key_blocks[name]
        p=evaluated_points(ob,name)
        # Move individual internal vertices only where the exterior
        # actually exists in front projection. Clip to behind that surface.
        for i,q in enumerate(p):
            hit,_,_,_=tree.ray_cast(Vector((float(q[0]),-2.,float(q[2]))),Vector((0.,1.,0.)),4.)
            if hit is not None and hit.y<my+.055*H and q[1]<hit.y+.002*H:
                delta=float(hit.y+.002*H-q[1]);q[1]+=delta
                key.data[i].co=ob.matrix_world.inverted()@Vector(q);moved+=1;max_move=max(max_move,delta)
        if name=="Basis":ob.data.update()
    oral_recess[name]={"corrected_vertices":moved,"max_depth_correction_H":max_move/H}
(O/"P528_oral_recess_audit.json").write_text(json.dumps(oral_recess,indent=2))
# Actual lid cover geometry uses the eyeball's frontal aperture and depth.
# The iris and globe are NOT flattened when blinking.
covers=[];eye_reports=[]
for eye,label in [(eyeL,"L"),(eyeR,"R")]:
    p=coords(eye);el,eh=p.min(0),p.max(0);ex=(el+eh)*.5
    tree=BVHTree.FromPolygons([Vector(v) for v in p],[tuple(f.vertices) for f in eye.data.polygons],all_triangles=False)
    # Fit the upper/lower aperture bounds at each horizontal sample.
    nx=65;nr=18;xs=np.linspace(el[0]-.004*H,eh[0]+.004*H,nx)
    gx=p[:,0];gz=p[:,2];tops=[];bottoms=[];fronts=[]
    for x in xs:
        near=np.abs(gx-x)<(eh[0]-el[0])/25
        if near.sum()<3:near=np.abs(gx-x)<=np.partition(np.abs(gx-x),min(12,len(gx)-1))[min(12,len(gx)-1)]
        tops.append(float(gz[near].max()+.004*H));bottoms.append(float(gz[near].min()-.004*H));fronts.append(float(p[near,1].min()-.002*H))
    tops=np.array(tops);bottoms=np.array(bottoms);fronts=np.array(fronts)
    seam=bottoms+.32*(tops-bottoms)
    # Follow the actual front surface; use a slightly forward cover at
    # aperture extremes where the ray misses the globe.
    def surface_y(x,z,j):
        q,no,ix,d=tree.ray_cast(Vector((float(x),-2.,float(z))),Vector((0.,1.,0.)),4.)
        return min(float(q.y)-.004*H,fronts[j]-.002*H) if q is not None else float(fronts[j]-.002*H)
    for upper_lid in (True,False):
        outer=tops if upper_lid else bottoms
        v0=[];v1=[];faces=[]
        for j,x in enumerate(xs):
            for k in range(nr+1):
                t=k/nr
                z0=outer[j]+(-1 if upper_lid else 1)*.00035*H*t
                z1=(1-t)*outer[j]+t*(seam[j]+(-.0015 if upper_lid else .0015)*H)
                v0.append((x,surface_y(x,z0,j)+.0007*H,z0));v1.append((x,surface_y(x,z1,j),z1))
        for j in range(nx-1):
            for k in range(nr):
                a=j*(nr+1)+k;b=a+nr+1;f=(a,b,b+1,a+1);faces.append(f if upper_lid else f[::-1])
        ob=mesh(("upper" if upper_lid else "lower")+"_lid_cover_"+label,v0,faces,lidmat)
        solid=ob.modifiers.new("lid thickness","SOLIDIFY");solid.thickness=.0006*H
        # Apply before shape key construction would duplicate coordinates;
        # leave the thin double-sided surface for glTF morph compatibility.
        ob.modifiers.remove(solid)
        lidmat.use_backface_culling=False
        delta=np.asarray(v1,np.float32)-np.asarray(v0,np.float32)
        key_delta(ob,"blink",delta);covers.append(ob)
        # The neutral cover is collapsed at the lid rim, not floating in the eye.
    eye_reports.append({"eye":label,"horizontal_samples":nx,"seam_gap_H":0.,"eyeball_geometry_modified":False,"cover_margin_H":.0025,"visual_closure_verified":False})
# Blend per-object common normal at actual identical neutral borders.
report_normals=finish_head_pbr([o for o in bpy.context.scene.objects if o.type=="MESH"])
(O/"P528_final_head_pbr_audit.json").write_text(json.dumps(report_normals,indent=2))
# Test actual morph positions. The reported error is projected control
# residual, not pixel-level full-face correspondence or invisible anatomy.
frame_report={}
for name in names0:
    sp=specs[name]
    entry={"reference_control_fit_residual_H":sp["control_residual"]/H,"opening_target_H":sp["opening"]/H}
    if name not in ("neutral","blink"):
        for ob,k in [(upper,4),(lower,5)]:
            p=coords(ob);idx=int(np.argmin((p[:,0]-mc[0])**2+(p[:,2]-mz)**2))
            base=ob.data.shape_keys.key_blocks["Basis"].data[idx].co
            v=ob.data.shape_keys.key_blocks[name].data[idx].co
            target=sp["mouth_delta_xz"][k]
            d=np.array(tuple(ob.matrix_world.to_3x3()@(v-base)))[[0,2]]
            entry[ob.name+"_seam_control_residual_H"]=float(np.linalg.norm(d-target)/H)
    frame_report[name]=entry
# Existing WAV and exact seconds from the audio clock. When a matching
# timed phoneme JSON is supplied use its vowel/mora timings. Otherwise
# only amplitude-based opening is claimed, not phoneme recognition.
voice_cfg=cfg.get("speech_review",{})
audio=Path(voice_cfg["audio"] if profile else voice_cfg.get("audio","audio/voicevox/clips/b0a6b63deffd0ce9.wav"))
assert audio.is_file() and audio.suffix.lower()==".wav"
audio_sha=hashlib.sha256(audio.read_bytes()).hexdigest()
with wave.open(str(audio),"rb") as g:
    rate=g.getframerate();channels=g.getnchannels();width=g.getsampwidth();frames=g.getnframes();raw=g.readframes(frames)
assert width==2,"review requires PCM16 WAV"
samples=np.frombuffer(raw,dtype="<i2").astype(np.float32).reshape(-1,channels).mean(1)/32768.
duration=len(samples)/rate;fps=60
timings=[];timing_path=voice_cfg.get("phoneme_timing_json")
if timing_path:
    t=json.loads(Path(timing_path).read_text());assert t["audio_sha256"]==audio_sha
    for e in t["phonemes"]:
        assert 0<=e["start"]<e["end"]<=duration+.03
        timings.append(e)
energy=[]
for i in range(math.ceil(duration*fps)+1):
    t=i/fps;a=max(0,int((t-.012)*rate));b=min(len(samples),int((t+.012)*rate))
    energy.append(float(np.sqrt(np.mean(samples[a:b]**2))) if b>a else 0.)
peak=max(float(np.percentile(energy,90)),.005);out=[]
for i,r in enumerate(energy):
    t=min(i/fps,duration);level=float(np.clip((r/peak-.075)/.85,0,1));weights={k:0. for k in "AIUEOM"}
    if timings:
        for e in timings:
            if e["start"]<=t<e["end"]:
                v=e["phoneme"].upper()
                if v in "AIUEO" and len(v)==1:weights[v]=level
    else:weights["A"]=level
    weights["M"]=1-sum(weights[k] for k in "AIUEO")
    if i==0 or i==len(energy)-1:weights={k:float(k=="M") for k in "AIUEOM"}
    out.append({"t":t,"weights":weights})
shutil.copyfile(audio,O/"P528_speech_review.wav")
(O/"P528_speech_timeline.json").write_text(json.dumps({"audio":"P528_speech_review.wav","audio_sha256":audio_sha,"duration_seconds":duration,"fps":fps,"mode":"provided phoneme timing" if timings else "amplitude preview only","frames":out},indent=2))

# Export exactly the neutral basis with independent lip/teeth/tongue and
# lid-cover morphs. Animation clips of the hair armature remain.
bpy.context.scene.frame_set(1)
for ob in bpy.context.scene.objects:
    if ob.type=="MESH" and ob.data.shape_keys:
        for k in ob.data.shape_keys.key_blocks:k.value=0
bpy.ops.object.select_all(action="SELECT")
bpy.ops.export_scene.gltf(filepath=str(O/"P528_full_face_motion.glb"),export_format="GLB",use_selection=True,export_animations=True,export_skins=True,export_morph=True,export_morph_normal=True)
with (O/"P528_full_face_motion.glb").open("rb") as g:
    magic,ver,length=struct.unpack("<4sII",g.read(12));assert magic==b"glTF" and ver==2
    n,tag=struct.unpack("<I4s",g.read(8));j=json.loads(g.read(n))
morphs=sorted({x for m in j.get("meshes",[]) for x in m.get("extras",{}).get("targetNames",[])})
assert set(names)<=set(morphs),(names,morphs)
mesh_names=[m.get("name","") for m in j.get("meshes",[])]
assert any("upper_lip" in x for x in mesh_names) and any("lower_lip" in x for x in mesh_names) and any("tongue" in x for x in mesh_names)
report={"character":character,"source_annotation":land["annotation"],"source_measurements":metrics,"frame_control_residuals":frame_report,"exported_morphs":morphs,"lip_meshes":["upper_lip","lower_lip"],"teeth_count":len(teeth),"oral_interior_inferred":True,"brow_patches":brow_audit,"face_seam":seam_audit,"skin_zone_finish":skin_finish,"oral_recess":oral_recess,"eyelid_cover_geometry":eye_reports,"mouth_seal_verified":False,"phoneme_alignment_verified":False,"speech_mode":"timed phonemes" if timings else "amplitude only","duration":duration,"audio_sha256":audio_sha,"skins":len(j.get("skins",[])),"animation_clips":len(j.get("animations",[])),"review_only":True,"releaseApproved":False}
(O/"P528_expression_audit.json").write_text(json.dumps(report,indent=2))
print("P528_FACE_MOTION_COMPLETE",morphs,report["speech_mode"],flush=True)
