"""P556 common Blender source-camera registration preflight. No geometry is exported before semantic and camera gates pass. Uses only current verified source images."""
import os,json,math,hashlib,gc
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy import ndimage as ndi
from PIL import Image,ImageDraw
C=os.environ["CHARACTER"];I=Path("work/p547");O=Path("work/p556");O.mkdir(parents=True,exist_ok=True)
def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n")
S=read(I/"summary.json");M=read(I/"measurements.json");N=read(I/"input/candidate_manifest.json")
assert S["character"]==M["character"]==N["character"]==C
assert S["source_manifest_verified"] and S["status"]=="MEASUREMENT_REVIEW_ONLY"
assert M["identity_reference_sha256"]==sha(Path("assets/face-jobs")/C/"source.webp")
Q=M["slots"]
status={"character":C,"status":"STOCK_STARTED","old_mesh_used":False,"manual_character_profile_used":False,"releaseApproved":False}
dump(O/"status.json",status)
# Same camera convention as P516: image right = positive projected u.
angles={"front":0,"back":math.pi,"left_profile":math.pi/2,"right_profile":-math.pi/2,"left_45":math.pi/4,"right_45":-math.pi/4}
required={"bald/"+k for k in (*angles,"top","bottom")}
assert required<=set(Q),sorted(required-set(Q))
for k in required:
    assert Q[k]["numeric_review_pass"] and Q[k]["silhouette"]["valid"],k
    assert Q[k]["input_png_sha256"]==N["slots"][k]["sha256"],k
    assert Q[k]["working_png_sha256"]==sha(I/"sr"/k/"working_rgba.png"),k
assert Q["bald/front"]["face"]["repeatability_pass"]
# P556: immutable original evidence remains verified above. Clean the
# derived mask only; do not interpret sheet divider strokes as head geometry.
# Use connected components after a small opening to split thin border lines.
from skimage.measure import find_contours
clean_dir=O/"cleaned";clean_dir.mkdir(exist_ok=True)
clean_meta={};clean_report={}
clean_board=Image.new("RGB",(4*320,8*344),(28,32,38));cd=ImageDraw.Draw(clean_board)
for j,n in enumerate((*angles,"top","bottom")):
    key="bald/"+n
    with Image.open(I/"sr"/key/"working_rgba.png") as im:
        a=np.asarray(im.convert("RGBA")).copy()
    mask=a[:,:,3]>=128
    h,w=mask.shape
    # Isolate the single head/neck object, separating thin sheet frame strokes.
    # Opening is only a component seed; restore connected observed foreground
    # up to its original boundary, not an eroded silhouette.
    radius=max(2,round(max(h,w)*.0015))
    seed=ndi.binary_opening(mask,structure=np.ones((2*radius+1,2*radius+1),bool))
    labels,count=ndi.label(seed);counts=np.bincount(labels.ravel());counts[0]=0
    assert counts.max()>mask.sum()*.35,(n,"dominant head not found")
    core=labels==np.argmax(counts)
    # Recover original edges near the main core, but not thin detached rails.
    near=ndi.distance_transform_edt(~core)<=radius*2.5
    fg=mask&near
    lab,cnt=ndi.label(fg);num=np.bincount(lab.ravel());num[0]=0
    fg=lab==np.argmax(num)
    # Internal alpha holes caused by black clothing/skin shading are not
    # holes through a solid head. Preserve all exterior concavities.
    filled=ndi.binary_fill_holes(fg)
    yy,xx=np.where(filled);assert len(xx)>10000
    box=[int(xx.min()),int(yy.min()),int(xx.max()),int(yy.max())]
    assert box[3]>box[1] and box[2]>box[0]
    a[:,:,3]=np.uint8(filled)*255
    dest=clean_dir/(n+".png");Image.fromarray(a).save(dest,compress_level=2)
    clean_meta[n]={"bbox":box,"size":[w,h],"path":dest,"sha256":sha(dest)}
    rec={"original_bbox":Q[key]["silhouette"]["bbox"],"clean_bbox":box,"original_foreground":int(mask.sum()),"retained_observed_foreground":int(fg.sum()),"removed_pixels":int((mask&~fg).sum()),"filled_internal_holes":int((filled&~fg).sum()),"opening_radius_px":radius,"source_hash":Q[key]["working_png_sha256"],"cleaned_hash":sha(dest),"semantic_approved":False}
    clean_report[n]=rec
    err=np.zeros((h,w,3),np.uint8)+30;err[mask&filled]=[88,190,125];err[mask&~filled]=[235,75,75];err[filled&~mask]=[70,155,235]
    for k,(pic,title) in enumerate(((Image.fromarray(a),"cleaned source"),(Image.fromarray(mask.astype(np.uint8)*255).convert("RGB"),"old alpha"),(Image.fromarray(filled.astype(np.uint8)*255).convert("RGB"),"clean alpha"),(Image.fromarray(err),"red removed / blue filled"))):
        pic.thumbnail((314,314));y=j*344
        if pic.mode=="RGBA":clean_board.paste(pic,(k*320+(320-pic.width)//2,y+24),pic)
        else:clean_board.paste(pic,(k*320+(320-pic.width)//2,y+24))
        cd.text((k*320+4,y+5),n+" | "+title,fill="white")
    print("P556_MASK_CLEAN",C,n,json.dumps(rec),flush=True)
    del a,mask,seed,labels,core,near,fg,lab,filled,err,yy,xx;gc.collect()
clean_board.save(O/"P556_mask_cleanup.jpg",quality=94)
dump(O/"mask_cleanup_audit.json",{"character":C,"views":clean_report,"originals_unchanged":True,"semantic_review_required":True})
def load_view(n):
    m=clean_meta[n]
    with Image.open(m["path"]) as im:a=np.asarray(im.convert("RGBA")).copy()
    b=m["bbox"];x0,y0,x1,y1=b
    return a,b,y1-y0,(x0+x1)/2

# Source coordinate convention: x=image right at front, y=posterior, z=up.
# A face pointing left on a side image has positive yaw. A face pointing
# right has negative yaw. The filename does not override measured direction.
from scipy.optimize import least_squares
V={};order=list(angles)+["top","bottom"]
for n in order:
    im,b,h,mid=load_view(n);x0,y0,x1,y1=b
    mask=im[:,:,3]>=128
    yy=np.arange(y0,y1+1);rows=mask[yy];valid=rows.any(axis=1)
    xxleft=np.argmax(rows,axis=1);xxright=mask.shape[1]-1-np.argmax(rows[:,::-1],axis=1)
    t=(yy-y0)/h;cent=(xxleft+xxright)*.5
    core=valid&(t>=.12)&(t<=.30)
    assert core.any(),n
    skull=float(np.median(cent[core]))
    lower=valid&(t>=.52)&(t<=.74)
    # The facial edge protrudes relative to the upper cranium in side views.
    # Do NOT infer direction from the neck, which is inconsistent across sheets.
    contour_cue=float(np.median(cent[lower])-skull)/h if lower.any() else 0.
    f=Q["bald/"+n]["face"]
    points=None
    if f.get("repeatability_pass"):
        points=np.asarray(f["points_normalized"],float)*np.array([mask.shape[1],mask.shape[0]])
    nose_cue=None if points is None else float(points[1,0]-skull)/h
    detected=None;reason="not a horizontal profile/oblique"
    if n in ("left_profile","right_profile","left_45","right_45"):
        if abs(contour_cue)>=.025:
            detected=-math.copysign(abs(angles[n]),contour_cue)
            reason="lower face contour relative to upper cranium"
            if nose_cue is not None and abs(nose_cue)>=.06:
                if math.copysign(1.,nose_cue)!=math.copysign(1.,contour_cue):
                    detected=None;reason="nose/contour direction conflict"
                else:reason+=" + detected nose agreement"
        elif nose_cue is not None and abs(nose_cue)>=.08:
            detected=-math.copysign(abs(angles[n]),nose_cue)
            reason="detected nose, weak contour cue"
        else:reason="direction unresolved"
    elif n in ("front","back"):detected=angles[n];reason="declared front/back; visual review pending"
    V[n]={"bbox":b,"H":float(h),"skull_x":skull,"top_y":float(y0),"points":points,"yaw":detected,"contour_cue":contour_cue,"nose_cue":nose_cue,"reason":reason,"size":clean_meta[n]["size"]}
    del im,mask,rows,valid,yy,xxleft,xxright,cent,core,lower;gc.collect()
# Front anchored in actual source pixels; preserve 4K measurements.
# The IDs are standard detector topology, not fixed character coordinates.
# Central landmarks plus visible eye corners are used; no cheek point is
# relabelled as an ear. MediaPipe depth is NOT treated as measured 3D.
mid_ids=[168,6,197,195,5,4,1,2,0,13,14,17,152]
eye_ids=[33,133,362,263,70,107,336,300]
ids=mid_ids+eye_ids
F=V["front"];H=F["H"]
assert F["points"] is not None
front=(F["points"][ids]-np.array([F["skull_x"],F["top_y"]]))/H
xyz=np.column_stack([front[:,0],np.zeros(len(ids)),-front[:,1]])
fit_names=[n for n in ("left_profile","right_profile","left_45","right_45") if V[n]["yaw"] is not None and V[n]["points"] is not None]
# Normalize initial transforms by crown-to-neck height; jointly adjust
# scale, translation and oblique yaw against shared landmark correspondences.
# Use a bounded weak-perspective model. Unobserved ear/back/top/bottom
# registration is deliberately not guessed from facial points.
obs={};visible={}
for n in fit_names:
    v=V[n];obs[n]=(v["points"][ids]-np.array([v["skull_x"],v["top_y"]]))/v["H"]
    visible[n]=np.arange(len(mid_ids)) if abs(v["yaw"])>1.1 else np.arange(len(ids))
    # robust vertical registration: align observed midline rows first.
    z=front[:len(mid_ids),1];q=obs[n][:len(mid_ids),1]
    A=np.column_stack([z,np.ones(len(z))])
    scale,dy=np.linalg.lstsq(A,q,rcond=None)[0]
    v["initial_scale"]=float(np.clip(scale,.8,1.25));v["initial_dy"]=float(np.clip(dy,-.15,.15))
depth0=np.zeros(len(ids))
for j in range(len(ids)):
    evidence=[]
    for n in fit_names:
        if j not in visible[n]:continue
        a=V[n]["yaw"];sc=V[n]["initial_scale"]
        if abs(math.sin(a))>.3:evidence.append((obs[n][j,0]/sc-xyz[j,0]*math.cos(a))/math.sin(a))
    if evidence:depth0[j]=np.clip(np.median(evidence),-.65,.65)
xyz[:,1]=depth0
# Use skull-center priors to fix translation/depth gauge; the residual is
# a fit diagnostic, not independent validation of an accurate 3D head.
x0=np.r_[depth0,np.concatenate([np.array([V[n]["initial_scale"],0.,V[n]["initial_dy"],0.]) for n in fit_names]) if fit_names else np.zeros(0)]
lo=np.r_[np.full(len(ids),-.75),np.tile([.70,-.10,-.18,-math.radians(15)],len(fit_names))]
hi=np.r_[np.full(len(ids), .75),np.tile([1.40, .10, .18, math.radians(15)],len(fit_names))]
def unpack(q):
    p=xyz.copy();p[:,1]=q[:len(ids)]
    cameras={}
    for k,n in enumerate(fit_names):
        sc,tx,ty,da=q[len(ids)+4*k:len(ids)+4*k+4]
        cameras[n]=(sc,tx,ty,V[n]["yaw"]+da)
    return p,cameras
def predict(p,cam):
    sc,tx,ty,a=cam
    return np.column_stack((sc*(p[:,0]*math.cos(a)+p[:,1]*math.sin(a))+tx,-sc*p[:,2]+ty))
def residual(q):
    p,cams=unpack(q);err=[]
    for n,cam in cams.items():
        ix=visible[n];d=predict(p,cam)[ix]-obs[n][ix]
        err.extend(d.ravel())
        sc,tx,ty,a=cam
        # Conservative priors keep nominal profile angle and skull center.
        err.extend([.08*tx,.04*ty,.04*(sc-1),.035*(a-V[n]["yaw"])])
    err.extend(.008*(p[:,1]-depth0))
    return np.asarray(err)
if fit_names:
    fit=least_squares(residual,np.clip(x0,lo+1e-8,hi-1e-8),bounds=(lo,hi),loss="soft_l1",f_scale=.008,max_nfev=300)
    points3,cams=unpack(fit.x);fit_ok=bool(fit.success)
else:
    points3=xyz;cams={};fit_ok=False
cams["front"]=(1.,0.,0.,0.)
report={};blocked=[];all_res=[]
# Compare positions using fixed named detector correspondences.
# 2% H RMS is a provisional registration review threshold, not final
# anatomical accuracy. Store 4K residuals and raw/proposed coordinates.
for n in order:
    v=V[n];a=v["yaw"]
    rec={"source_sha256":Q["bald/"+n]["working_png_sha256"],"cleaned_sha256":clean_meta[n]["sha256"],"nominal_slot":n,"observed_yaw_degrees":None if a is None else math.degrees(a),"orientation_method":v["reason"],"contour_cue_H":v["contour_cue"],"nose_cue_H":v["nose_cue"],"detector_repeatability_pass":v["points"] is not None,"original_bbox":v["bbox"],"source_size":v["size"],"fit_status":"UNREGISTERED","ear_correspondence_verified":False}
    if n in cams:
        sc,tx,ty,yaw=cams[n]
        predicted=predict(points3,cams[n]);observed=(v["points"][ids]-np.array([v["skull_x"],v["top_y"]]))/v["H"]
        ix=np.arange(len(ids)) if n=="front" else visible[n]
        err=np.linalg.norm(predicted[ix]-observed[ix],axis=1)
        rms=float(np.sqrt(np.mean(err**2)))
        # Camera model px = scale_px*[x cos+y sin,-z]+origin_px.
        origin=np.array([v["skull_x"]+tx*v["H"],v["top_y"]+ty*v["H"]])
        rec.update(fit_status="FITTED_REVIEW_ONLY",scale_px_per_front_H=float(sc*v["H"]),origin_px=origin.tolist(),yaw_degrees=math.degrees(yaw),rms_H=rms,rms_px=float(rms*v["H"]),max_H=float(err.max()),landmark_count=len(ix),landmark_indices=[ids[j] for j in ix],observed_px=v["points"][[ids[j] for j in ix]].tolist(),predicted_px=(predicted[ix]*v["H"]+np.array([v["skull_x"],v["top_y"]])).tolist())
        if n!="front":
            all_res.extend(err.tolist())
            if rms>.02 or float(err.max())>.045:blocked.append(n+": landmark reprojection residual exceeds threshold")
    else:blocked.append(n+": common landmark camera not registered")
    if n in ("left_profile","right_profile","left_45","right_45") and a is None:blocked.append(n+": orientation unresolved")
    report[n]=rec
# Both signs of actual source directions must exist. Never mirror a duplicate
# or assume a filename is proof of the opposite side.
direction_groups={}
for n in angles:
    a=V[n]["yaw"]
    if a is not None:direction_groups.setdefault(str(round(math.degrees(a))),[]).append(n)
duplicates={k:v for k,v in direction_groups.items() if len(v)>1}
missing=sorted(set([-90,-45,0,45,90,180])-set(map(int,direction_groups)))
if duplicates:blocked.append("duplicate actual horizontal direction: "+json.dumps(duplicates))
if missing:blocked.append("missing actual horizontal directions: "+str(missing))
if not fit_ok:blocked.append("joint registration optimizer not converged")
# Ears, back and vertical views have no validated corresponding 2D anchors
# in this measurement schema. This is a real prerequisite, not a relaxed
# gate based on silhouette IoU.
if not all(report[n]["ear_correspondence_verified"] for n in ("front","left_profile","right_profile")):
    blocked.append("independent ear correspondence not yet measured")
audit={"character":C,"revision":"P556","status":"REGISTRATION_BLOCKED" if blocked else "REGISTRATION_REVIEW_REQUIRED","geometry_started":False,"releaseApproved":False,"source_scope":S["source_scope"],"camera_model":"bounded weak perspective, front anchored, shared anatomical detector indices","fit_converged":fit_ok,"fit_views":fit_names,"direction_groups":direction_groups,"duplicate_directions":duplicates,"missing_directions_degrees":missing,"reprojection_rms_H":float(np.sqrt(np.mean(np.square(all_res)))) if all_res else None,"thresholds":{"view_rms_H":.02,"point_max_H":.045},"views":report,"landmark_ids":ids,"fitted_points_xyz":points3.tolist(),"blockers":blocked,"registration_gate_pass":False,"semantic_review_required":True,"actual_3D_shape_verified":False}
dump(O/"registration_audit.json",audit)
# Large, annotated source comparison with original observations and fitted
# positions. Cyan predicted, yellow observed, red connecting residual.
W=420;HH=470
board=Image.new("RGB",(2*W,4*HH),(25,30,38));d=ImageDraw.Draw(board)
for j,n in enumerate(order):
    im,b,h,mid=load_view(n);rec=report[n];ox=(j%2)*W;oy=(j//2)*HH
    pic=Image.fromarray(im);pic.thumbnail((W-14,HH-57))
    px=ox+(W-pic.width)//2;py=oy+32
    board.paste(pic,(px,py),pic)
    d.text((ox+6,oy+5),n+" / "+str(rec["observed_yaw_degrees"])+" deg",fill="white")
    sx=pic.width/im.shape[1];sy=pic.height/im.shape[0]
    if "observed_px" in rec:
        for aa,bb in zip(rec["observed_px"],rec["predicted_px"]):
            x,y=px+aa[0]*sx,py+aa[1]*sy;u,w=px+bb[0]*sx,py+bb[1]*sy
            d.line((x,y,u,w),fill=(250,85,85),width=1)
            d.ellipse((x-2,y-2,x+2,y+2),fill=(255,216,70))
            d.ellipse((u-2,w-2,u+2,w+2),outline=(50,220,255),width=1)
        msg="RMS %.2f%% H | fitted, not approved"%(rec["rms_H"]*100)
    else:msg="UNREGISTERED: no shared detected landmarks"
    d.text((ox+6,oy+HH-19),msg,fill=(255,190,95))
    del im
board.save(O/"P556_registration_comparison.jpg",quality=95)
dump(O/"status.json",{"character":C,"revision":"P556","status":audit["status"],"registration_gate_pass":False,"geometry_started":False,"blockers":blocked,"releaseApproved":False})
print("P556_REGISTRATION",json.dumps({"character":C,"fit_views":fit_names,"direction_groups":direction_groups,"missing_directions":missing,"rms_H":audit["reprojection_rms_H"],"blockers":blocked,"geometry_started":False}),flush=True)
