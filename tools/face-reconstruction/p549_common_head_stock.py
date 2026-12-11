"""P555 common image-driven initial head stock, running inside Blender.
P555 divider removal, multi-interval measurement and estimated vertical carving. No fixed Lucia anatomy, no donor GLB,
no character-specific profile. Independent face surface patches are preliminary,
not complete eye/ear/oral anatomy. Orthographic calibration is estimated.
"""
import os,json,math,hashlib,gc
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy import ndimage as ndi
from PIL import Image,ImageDraw
C=os.environ["CHARACTER"];I=Path("work/p547");O=Path("work/p550");O.mkdir(parents=True,exist_ok=True)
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
# P555: immutable original evidence remains verified above. Clean the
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
    print("P555_MASK_CLEAN",C,n,json.dumps(rec),flush=True)
    del a,mask,seed,labels,core,near,fg,lab,filled,err,yy,xx;gc.collect()
clean_board.save(O/"P555_mask_cleanup.jpg",quality=94)
dump(O/"mask_cleanup_audit.json",{"character":C,"views":clean_report,"originals_unchanged":True,"semantic_review_required":True})
def load_view(n):
    m=clean_meta[n]
    with Image.open(m["path"]) as im:a=np.asarray(im.convert("RGBA")).copy()
    b=m["bbox"];x0,y0,x1,y1=b
    return a,b,y1-y0,(x0+x1)/2
# Determine actual facing side from face landmarks relative to the cranium;
# if the face detector is absent, use the neck/skull center displacement as
# a weak profile cue. Never mirror a duplicated view and call it evidence.
orientation={}
for n in ("left_profile","right_profile","left_45","right_45"):
    im,b,h,mid=load_view(n);x0,y0,x1,y1=b;mask=im[:,:,3]>=128
    ys=np.arange(int(y0+.12*h),int(y0+.30*h)+1)
    q=mask[ys];l=np.argmax(q,axis=1);rr=mask.shape[1]-1-np.argmax(q[:,::-1],axis=1)
    skull=float(np.median((l+rr)/2));f=Q["bald/"+n]["face"];nose=None
    if f.get("repeatability_pass"):
        nose=float(f["features_normalized"]["nose_tip"][0][0])*mask.shape[1]
        delta=(nose-skull)/h;method="nose relative to skull"
    else:
        ys=np.arange(int(y0+.72*h),int(y0+.82*h)+1)
        q=mask[ys];l=np.argmax(q,axis=1);rr=mask.shape[1]-1-np.argmax(q[:,::-1],axis=1)
        delta=(skull-float(np.median((l+rr)/2)))/h
        # Neck tends to lie posterior to the face; weaker cue than nose.
        method="skull relative to neck (weak)"
    nominal=angles[n]
    if abs(delta)>.018:
        angles[n]=-math.copysign(abs(nominal),delta)
    orientation[n]={"nominal_degrees":math.degrees(nominal),"estimated_degrees":math.degrees(angles[n]),"method":method,"signed_displacement_H":delta,"confidence":"estimated" if abs(delta)>.018 else "unresolved_nominal"}
    del im,mask,q
dump(O/"orientation_audit.json",{"character":C,"views":orientation,"distinct_horizontal_angles":len(set(angles.values())),"duplicate_direction_not_mirrored":True,"camera_calibration_verified":False})
print("P555_ORIENTATION",json.dumps(orientation),flush=True)
# P555 dense measurement: one hundred times the original 2560 intervals. Preserve
# subpixel coordinates; do not round repeated samples back to integer rows.
# The 4K pixel mask remains the observation, extra samples are interpolation.
# Preserve EVERY foreground interval, rather than filling from first to
# last foreground pixel. RLE is exact at observed 4K pixel rows; vector
# contour paths retain closed exterior and interior loops independently.
DENSE_N=256001
dense_report={};dense_row_files={}
review=Image.new("RGB",(3*320,8*344),(28,32,38));draw=ImageDraw.Draw(review)
for j,n in enumerate((*angles,"top","bottom")):
    im,b,h,mid=load_view(n);mask=im[:,:,3]>=128
    rows=[];reconstructed=np.zeros_like(mask)
    for y in range(mask.shape[0]):
        m=np.pad(mask[y].astype(np.int8),(1,1))
        changes=np.flatnonzero(np.diff(m))
        assert len(changes)%2==0
        runs=changes.reshape(-1,2).tolist()
        if runs:rows.append([y,runs])
    # Independently decode stored intervals, including disjoint segments.
    row_path=O/("dense_measurement_rows_"+n+".json")
    with row_path.open("w",encoding="utf-8") as fo:
        json.dump({"coordinate_system":"4K integer rows, half-open foreground runs","rows":rows,"cleaned_hash":clean_meta[n]["sha256"]},fo,separators=(",",":"))
    decoded=read(row_path)
    for y,runs in decoded["rows"]:
        for l,r in runs:reconstructed[y,l:r]=True
    # Densify full closed contours by arc length, rather than interpolating
    # between disconnected objects. This adds samples, not optical detail.
    paths=find_contours(np.pad(mask,1),.5)
    paths=[p-1 for p in paths if len(p)>=4]
    lengths=[float(np.linalg.norm(np.diff(p,axis=0),axis=1).sum()) for p in paths]
    total=sum(lengths);assert total>0
    contour_file=O/("dense_contours_"+n+".json")
    contour_records=[];sample_total=0
    for p,L in zip(paths,lengths):
        arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
        count=max(4,round(DENSE_N*L/total))
        t=np.linspace(0,arc[-1],count)
        contour_records.append(np.round(np.column_stack((np.interp(t,arc,p[:,1]),np.interp(t,arc,p[:,0]))),6).tolist());sample_total+=count
    with contour_file.open("w",encoding="utf-8") as fo:json.dump({"coordinate_system":"4K subpixel x,y","closed_contours":contour_records},fo,separators=(",",":"))
    inter=int((mask&reconstructed).sum());union=int((mask|reconstructed).sum())
    dense_report[n]={"sample_count":sample_total,"nominal_samples":DENSE_N,"observed_pixel_rows":len(rows),"interval_count":sum(len(v[1]) for v in rows),"contour_count":len(paths),"measurement_redraw_iou_4k":inter/max(1,union),"missing_pixels":int((mask&~reconstructed).sum()),"extra_pixels":int((reconstructed&~mask).sum()),"semantic_mask_accuracy_verified":False}
    dense_row_files[n]={"file":row_path.name,"sha256":sha(row_path),"contour_file":contour_file.name,"contour_sha256":sha(contour_file)}
    assert inter/max(1,union)>=.99
    error=np.zeros((*mask.shape,3),np.uint8)+30;error[mask&reconstructed]=[88,190,125];error[mask&~reconstructed]=[235,75,75];error[reconstructed&~mask]=[70,155,235]
    for k,(pic,label) in enumerate(((Image.fromarray(im),"clean source"),(Image.fromarray(reconstructed.astype(np.uint8)*255).convert("RGB"),"all-run redraw"),(Image.fromarray(error),"IoU %.2f%%"%(100*inter/max(1,union))))):
        pic.thumbnail((314,314));y=j*344
        if pic.mode=="RGBA":review.paste(pic,(k*320+(320-pic.width)//2,y+24),pic)
        else:review.paste(pic,(k*320+(320-pic.width)//2,y+24))
        draw.text((k*320+4,y+5),n+" | "+label,fill="white")
    print("P555_DENSE_MEASURE",C,n,json.dumps(dense_report[n]),flush=True)
    del im,mask,reconstructed,rows,decoded,paths,contour_records,error;gc.collect()
dump(O/"dense_measurement_audit.json",{"character":C,"views":dense_report,"meaning":"exact run encoding roundtrip of cleaned mask, NOT independent semantic accuracy","source_resolution":"4K","nominal_contour_samples":DENSE_N})
dump(O/"dense_measurement_rows.json",{"character":C,"views":dense_row_files})
review.save(O/"P555_dense_measurement_comparison.jpg",quality=94)
# Normalize by measured crown-to-neck height, preserve each original aspect.
# Estimate centering from opposing silhouettes. No person-specific offsets.
# Relative view scale and orientation remain diagnostic, not calibrated fact.
V={}
for n,a in angles.items():
    q=clean_meta[n];x0,y0,x1,y1=q["bbox"]
    V[n]={"angle":a,"bbox":q["bbox"],"size":q["size"],"height":y1-y0,"mid":(x0+x1)/2,"width_norm":(x1-x0)/(y1-y0),"offset":0.0}
half=max(v["width_norm"] for v in V.values())*.5+.04
assert .18<half<1.0,half
# Shared sampling pitch in normalized units; no fixed face dimensions.
step=.006
ax=[np.arange(-half,half+step,step,dtype=np.float32),np.arange(-half,half+step,step,dtype=np.float32),np.arange(-1.035,.036,step,dtype=np.float32)]
X,Y,Z=np.ix_(*ax);shape=tuple(map(len,ax))
assert np.prod(shape)<36_000_000,shape
# P555: preserve the original fixed camera/source masks. Compare candidate
# solids against ALL six independent source silhouettes at common scale.
# Unlike simply relaxing the final quality gate, optimize the actual stock.
# Negative signed-distance slack lets inconsistent projections negotiate a
# small boundary correction. No source resizing or per-character thresholds.
K=list(angles)
# Source SDFs are evaluated on the 4K source at every voxel projection once.
# Keep them in a bounded float16 stack; accumulate in float32.
constraints=np.empty((len(K),*shape),np.float16)
for i,(n,a) in enumerate(angles.items()):
    im,b,h,mid=load_view(n);x0,y0,x1,y1=b
    mask=np.pad(im[y0:y1+1,x0:x1+1,3]>=128,4,constant_values=False)
    sdf=(ndi.distance_transform_edt(mask)-ndi.distance_transform_edt(~mask)).astype(np.float32)/h
    u=X*math.cos(a)+Y*math.sin(a)
    xx=u*h+(x1-x0)/2+4
    for k in range(0,shape[2],20):
        sl=slice(k,min(k+20,shape[2]));yy=-Z[:,:,sl]*h+4
        px,py=np.broadcast_arrays(xx,yy)
        q=ndi.map_coordinates(sdf,[py,px],order=1,mode="constant",cval=-.10,prefilter=False)
        constraints[i,:,:,sl]=np.clip(q,-.10,.10).astype(np.float16)
    print("P555_CONSTRAINT",C,n,flush=True)
    del im,mask,sdf,q;gc.collect()
# Low-resolution search uses the same coordinate system and fixed 4K masks.
# Native 4K evidence is retained; candidate search uses a coarse voxel grid.
stride=2
cs=constraints[:,::stride,::stride,::stride].astype(np.float32)
cx,cy,cz=[v[::stride] for v in ax]
# Projection raster matches world grid. For the final mesh, actual BVH
# projections at 320px independently verify the candidate.
def projector(gridaxes):
    gx,gy,gz=gridaxes
    xx,yy=np.meshgrid(gx,gy,indexing="ij")
    n=int(math.ceil(2*half/(gridaxes[0][1]-gridaxes[0][0])))+5
    uu=np.linspace(-half-.012,half+.012,n)
    du=float(uu[1]-uu[0])
    records={}
    for name,a in angles.items():
        im,b,h,mid=load_view(name);x0,y0,x1,y1=b
        ix=np.rint((xx*math.cos(a)+yy*math.sin(a)-uu[0])/du).astype(np.int32)
        valid=(ix>=0)&(ix<n)
        ij=np.flatnonzero(valid.ravel());idx=ix.ravel()[ij]
        pu,pz=np.meshgrid(uu,gz,indexing="ij")
        ref=ndi.map_coordinates(im[:,:,3],[y0-pz*h,pu*h+mid],order=0,mode="constant",cval=0,prefilter=False)>=128
        records[name]=(ij,idx,ref)
        del im
    return n,records
P=projector((cx,cy,cz))
def evaluate(solid,proj):
    n,records=proj
    nz=solid.shape[2];flat=solid.reshape(-1,nz)
    values={}
    for name,(ij,idx,ref) in records.items():
        pred=np.zeros((n,nz),bool)
        np.logical_or.at(pred,idx,flat[ij])
        inter=int(np.count_nonzero(pred&ref));union=int(np.count_nonzero(pred|ref))
        values[name]=inter/max(1,union)
    return values
def score(v):return float(.70*np.mean(list(v.values()))+.30*min(v.values()))
def coarse_field(slack):
    f=np.full(cs.shape[1:],1.,np.float32)
    for i,t in enumerate(slack):np.minimum(f,cs[i]+t,out=f)
    return f
def clean(f,sigma=.85):
    f=ndi.gaussian_filter(f,sigma)
    solid=f>0
    lab,n=ndi.label(solid)
    counts=np.bincount(lab.ravel());counts[0]=0
    largest=int(np.argmax(counts))
    removed=int(solid.sum()-counts[largest])
    if counts[largest]<=1000:raise ValueError("empty stock candidate")
    f[(lab!=largest)&solid]=-step
    f[[0,-1],:,:]=-1;f[:,[0,-1],:]=-1;f[:,:,[0,-1]]=-1
    return f,removed
base_coarse,_=clean(coarse_field(np.zeros(6)),.425)
base_scores=evaluate(base_coarse>0,P)
best={"slack":[0.]*6,"scores":base_scores,"objective":score(base_scores)}
history=[{"iteration":0,**best}]
evaluations=0
def objective(slack):
    global evaluations,best
    evaluations+=1
    f=coarse_field(slack)
    try:f,_=clean(f,.425)
    except ValueError:return 2.
    v=evaluate(f>0,P)
    # Minimal correction is preferred among similarly good candidates.
    obj=score(v)-.025*float(np.mean(np.abs(slack)))/.08
    if obj>best["objective"]+1e-7:
        best={"slack":list(map(float,slack)),"scores":v,"objective":obj}
        history.append({"iteration":evaluations,**best})
        print("P555_REGRESSION",C,evaluations,json.dumps(best),flush=True)
    return -obj
# Start with uniform offsets, then bounded deterministic coordinate descent.
# Common algorithm, not a hard-coded set of offsets for a named person.
for t in (.003,.006,.010,.015,.020,.030,.045,.060,.075):
    objective(np.full(6,t))
for delta in (.025,.012,.006,.003):
    for repeat in range(2):
        before=best["objective"]
        for i in range(6):
            anchor=np.array(best["slack"])
            for sign in (-1,1):
                q=anchor.copy();q[i]=np.clip(q[i]+sign*delta,-.02,.08);objective(q)
        if best["objective"]<=before+1e-7:break
del cs,base_coarse,P;gc.collect()
# Validate full-resolution candidates against the same camera coordinates.
P=projector(ax)
def full_candidate(slack):
    f=np.full(shape,1.,np.float32)
    for i,t in enumerate(slack):
        np.minimum(f,constraints[i].astype(np.float32)+t,out=f)
    raw=int((f>0).sum())
    f,removed=clean(f)
    return f,raw,removed,evaluate(f>0,P)
baseline,raw_count,removed,before=full_candidate(np.zeros(6))
baseline_solid=baseline>0
# Select at full resolution, not just from the cheap optimizer.
field=baseline
selected={"slack":[0.]*6,"scores":before,"objective":score(before)}
full_trials=[]
for gain in (.5,.75,1.,1.25):
    slack=np.clip(np.asarray(best["slack"])*gain,-.02,.08)
    candidate,raw,rm,v=full_candidate(slack)
    obj=score(v)
    full_trials.append({"gain":gain,"slack":slack.tolist(),"scores":v,"objective":obj})
    if obj>selected["objective"]+1e-7 and min(v.values())>=min(before.values())-.002:
        field=candidate;raw_count=raw;removed=rm
        selected={"slack":slack.tolist(),"scores":v,"objective":obj}
    del candidate
regression={"character":C,"method":"fixed-camera source SDF boundary regression; full-resolution voxel projection validation","source_masks_unchanged":True,"coarse_evaluations":evaluations,"baseline":before,"baseline_mean":float(np.mean(list(before.values()))),"selected":selected,"selected_mean":float(np.mean(list(selected["scores"].values()))),"baseline_min":min(before.values()),"selected_min":min(selected["scores"].values()),"full_resolution_trials":full_trials,"coarse_history":history,"quality_target_each_direction":.95,"target_reached_voxel":min(selected["scores"].values())>=.95,"added_voxels":int(np.count_nonzero((field>0)&~baseline_solid)),"removed_voxels":int(np.count_nonzero((field<=0)&baseline_solid)),"grid_pitch":step,"releaseApproved":False}
dump(O/"regression_audit.json",regression)
print("P555_SELECTED",json.dumps({k:regression[k] for k in ("character","baseline_mean","selected_mean","baseline_min","selected_min","coarse_evaluations","selected")}),flush=True)

# Top/bottom are independently drawn perspective-like images, so estimate
# scale from the horizontal stock and treat them as bounded soft constraints.
# No claim of calibrated 8-view accuracy. Both masks are tested as cutting
# constraints, with strict comparison of all six horizontal projections.
vertical_cal={};vertical_fields={};vertical_refs={}
xx,yy=np.meshgrid(ax[0],ax[1],indexing="ij")
support=(field>0).any(axis=2);ij=np.argwhere(support)
xspan=float(ax[0][ij[:,0]].max()-ax[0][ij[:,0]].min())
yspan=float(ax[1][ij[:,1]].max()-ax[1][ij[:,1]].min())
assert min(xspan,yspan)>.05
for n,sign in (("top",1),("bottom",-1)):
    im,b,h,mid=load_view(n);x0,y0,x1,y1=b
    # One isotropic scale, preserves aspect ratio. Use geometric mean of
    # measured horizontal stock width/depth ratios, record residual mismatch.
    scale=float(math.sqrt((x1-x0)/xspan*(y1-y0)/yspan))
    cy0=(y0+y1)*.5
    px=xx*scale+mid;py=cy0-sign*yy*scale
    mask=im[:,:,3]>=128
    sdf=(ndi.distance_transform_edt(mask)-ndi.distance_transform_edt(~mask)).astype(np.float32)/scale
    q=ndi.map_coordinates(sdf,[py,px],order=1,mode="constant",cval=-.10,prefilter=False)
    vertical_fields[n]=q
    vertical_refs[n]=q>0
    vertical_cal[n]={"scale_px_per_H":scale,"center_px":[mid,cy0],"up_sign":sign,"isotropic":True,"approximate":True}
    del im,mask,sdf,q
def vertical_score(f):
    mask=(f>0).any(axis=2)
    return {n:float((mask&ref).sum()/max(1,(mask|ref).sum())) for n,ref in vertical_refs.items()}
hb=evaluate(field>0,P);vb=vertical_score(field)
v_trials=[];best_v=None;best_v_obj=-np.inf;best_field=None
for slack in (.0,.015,.03,.05,.08,.12):
    cut=field.copy()
    for n,q in vertical_fields.items():np.minimum(cut,q[:,:,None]+slack,out=cut)
    try:cut,rm=clean(cut,.35)
    except ValueError:continue
    hval=evaluate(cut>0,P);vval=vertical_score(cut)
    changed=int(((cut>0)!=(field>0)).sum())
    obj=.8*score(hval)+.2*score(vval)
    tr={"slack_H":slack,"horizontal":hval,"vertical":vval,"changed_voxels":changed,"objective":obj}
    v_trials.append(tr)
    # Do not discard a good horizontal silhouette for an incompatible
    # bottom/top illustration. Require a measured improvement and bounded loss.
    if changed and obj>.8*score(hb)+.2*score(vb)+1e-7 and min(hval.values())>=min(hb.values())-.02 and score(hval)>=score(hb)-.012 and obj>best_v_obj:
        best_v=tr;best_v_obj=obj;best_field=cut
    del cut
if best_v is not None:field=best_field;raw_count=int((field>0).sum())
vertical_audit={"calibration":vertical_cal,"before_horizontal":hb,"before_vertical":vb,"trials":v_trials,"selected":best_v,"vertical_constraints_evaluated":True,"vertical_constraints_applied":best_v is not None,"camera_calibration_verified":False}
dump(O/"vertical_regression_audit.json",vertical_audit)
print("P555_VERTICAL",json.dumps(vertical_audit),flush=True)
del vertical_fields,vertical_refs,best_field;gc.collect()

del constraints,P,baseline,baseline_solid;gc.collect()
# P555: topology recovery at the isosurface, preserving the measured field.
# Near grid vertices even a valid marching-cubes triangle can have microscopic
# area. Try the smallest signed-field level adjustment first; never accept
# a degenerate face or nonmanifold topology. The source data stay unchanged.
from skimage.measure import marching_cubes
assert np.isfinite(field).all()
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
levels=[0.,1e-6,-1e-6,5e-6,-5e-6,2e-5,-2e-5,5e-5,-5e-5,1e-4,-1e-4,2e-4,-2e-4]
trials=[];chosen=None
for level in levels:
    # Avoid numerically exact zero crossings without changing the source masks.
    ff=field-level
    ff[ff==0]=-1e-8
    p,faces,_,_=marching_cubes(ff,level=0.,spacing=(step,step,step),method="lewiner",allow_degenerate=False,gradient_direction="descent")
    del ff
    p=p+np.array([a[0] for a in ax],np.float32)
    faces=np.asarray(faces,np.int32)
    assert np.isfinite(p).all() and len(faces)>1000
    me=bpy.data.meshes.new("Common_head_stock");me.from_pydata(p.tolist(),[],faces.tolist());me.update()
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    boundary=sum(not e.is_manifold for e in bm.edges)
    bad_vertices=sum(not v.is_manifold for v in bm.verts)
    degenerate=sum(f.calc_area()<=1e-14 for f in bm.faces)
    volume=float(bm.calc_volume(signed=True))
    if volume<0:
        bmesh.ops.reverse_faces(bm,faces=list(bm.faces));volume=-volume
    trial={"iso_level":level,"nonmanifold_edges":boundary,"nonmanifold_vertices":bad_vertices,"degenerate_faces":degenerate,"signed_volume":volume,"vertices":len(bm.verts),"faces":len(bm.faces)}
    trials.append(trial)
    print("P555_TOPOLOGY_TRIAL",C,json.dumps(trial),flush=True)
    if not (boundary or bad_vertices or degenerate) and volume>0:
        chosen=trial
        bm.to_mesh(me);bm.free();me.update()
        field-=level;field[field==0]=-1e-8
        break
    bm.free();bpy.data.meshes.remove(me)
topology={"character":C,"method":"Lewiner marching cubes with minimal signed-field level recovery","trials":trials,"chosen":chosen,"grid_pitch":step,"quality_pass":False,"releaseApproved":False}
if chosen is not None:topology.update(chosen)
dump(O/"topology_audit.json",topology)
print("P555_TOPOLOGY",json.dumps(topology),flush=True)
assert chosen is not None,("no valid topology candidate",trials)
p=np.asarray([tuple(v.co) for v in me.vertices],np.float32)
faces=np.asarray([tuple(f.vertices) for f in me.polygons],np.int32)
norm=np.asarray([tuple(v.normal) for v in me.vertices],np.float32)

# P555 boundary refinement: sample original 4K SDF in 3D at 0.00006
# intervals along each actual mesh normal, without allocating a 1000x
# larger dense volume. Keep the P555 coarse mesh connectivity.
fine_pitch=step/100
offsets=np.arange(-100,101,dtype=np.float32)*fine_pitch
base_p=p.copy();base_norm=norm.copy()
# Chunk the surface probes to keep memory bounded. One 4K SDF per source,
# float32 running minimum for the entire 201-sample normal search.
chunk=4096
residual=np.full((len(p),len(offsets)),1.,np.float32)
for i,(n,a) in enumerate(angles.items()):
    im,b,h,mid=load_view(n);x0,y0,x1,y1=b
    mask=np.pad(im[y0:y1+1,x0:x1+1,3]>=128,4,constant_values=False)
    sdf=(ndi.distance_transform_edt(mask)-ndi.distance_transform_edt(~mask)).astype(np.float32)/h
    for k in range(0,len(p),chunk):
        sl=slice(k,min(k+chunk,len(p)))
        probes=base_p[sl,None,:]+base_norm[sl,None,:]*offsets[None,:,None]
        u=probes[:,:,0]*math.cos(a)+probes[:,:,1]*math.sin(a)
        px=u*h+(x1-x0)/2+4;py=-probes[:,:,2]*h+4
        q=ndi.map_coordinates(sdf,[py,px],order=1,mode="constant",cval=-.10,prefilter=False)
        np.minimum(residual[sl],q+float(regression["selected"]["slack"][i])-float(chosen["iso_level"]),out=residual[sl])
        del probes,u,px,py,q
    print("P555_SURFACE_PROBES",C,n,len(p),len(offsets),flush=True)
    del im,mask,sdf;gc.collect()
if best_v is not None:
    for n,cal in vertical_cal.items():
        im,b,h,mid=load_view(n);mask=im[:,:,3]>=128
        scale=cal["scale_px_per_H"];mx,my=cal["center_px"];sgn=cal["up_sign"]
        sdf=(ndi.distance_transform_edt(mask)-ndi.distance_transform_edt(~mask)).astype(np.float32)/scale
        for k in range(0,len(p),chunk):
            sl=slice(k,min(k+chunk,len(p)))
            probes=base_p[sl,None,:]+base_norm[sl,None,:]*offsets[None,:,None]
            px=probes[:,:,0]*scale+mx;py=my-sgn*probes[:,:,1]*scale
            q=ndi.map_coordinates(sdf,[py,px],order=1,mode="constant",cval=-.10,prefilter=False)
            np.minimum(residual[sl],q+best_v["slack_H"]-float(chosen["iso_level"]),out=residual[sl])
            del probes,px,py,q
        del im,mask,sdf;gc.collect()
# Choose nearest actual sign crossing in each chunk; do not invent a root.
shift=np.zeros(len(p),np.float32)
crossing_count=0
for k in range(0,len(p),chunk):
    sl=slice(k,min(k+chunk,len(p)));q=residual[sl]
    cross=(q[:,:-1]>0)!=(q[:,1:]>0)
    denom=q[:,:-1]-q[:,1:]
    t=np.clip(q[:,:-1]/np.where(np.abs(denom)>1e-10,denom,1.),0,1)
    roots=offsets[:-1][None,:]+fine_pitch*t
    cost=np.where(cross,np.abs(roots),np.inf)
    idx=np.argmin(cost,axis=1);row=np.arange(len(q));has=np.any(cross,axis=1)
    shift[sl]=np.where(has,roots[row,idx],0.)
    crossing_count+=int(has.sum())
    del q,cross,denom,t,roots,cost,idx,row,has
del residual;gc.collect()
# Smooth only the scalar displacement along the original normals, preserving
# the topology and avoiding sharp pointwise changes at inconsistent views.
edges=np.unique(np.sort(np.concatenate((faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]])),axis=1),axis=0)
ii=np.concatenate((edges[:,0],edges[:,1]));jj=np.concatenate((edges[:,1],edges[:,0]))
degree=np.maximum(1,np.bincount(ii,minlength=len(p)))
for _ in range(3):
    shift=.6*shift+.4*np.bincount(ii,weights=shift[jj],minlength=len(p))/degree
shift=np.clip(shift,-step,step)
# Score actual BVH geometry on unchanged camera/reference coordinates.
# The separate 4K measurement redraw above tests the 2D measurement itself.
RW=192;rspan=max(1.12,2*half+step);rg=np.linspace(-rspan/2,rspan/2,RW)
refm={}
for n,a in angles.items():
    im,b,h,mid=load_view(n);x0,y0,x1,y1=b
    xx,yy=np.meshgrid(rg,rg[::-1])
    refm[n]=ndi.map_coordinates(im[:,:,3],[y0-(yy-.5)*h,xx*h+mid],order=0,mode="constant",cval=0,prefilter=False)>=128
    del im
def mesh_scores(verts):
    t=BVHTree.FromPolygons([Vector(v) for v in verts],faces.tolist(),all_triangles=True)
    out={}
    for n,a in angles.items():
        d=np.array([math.sin(a),-math.cos(a),0.]);right=np.array([math.cos(a),math.sin(a),0.]);up=np.array([0.,0.,1.]);center=np.array([0.,0.,-.5])+d*3
        pred=np.zeros((RW,RW),bool);dv=Vector(-d)
        for iy,yy in enumerate(rg[::-1]):
            for ix,xx in enumerate(rg):
                q,_,_,_=t.ray_cast(Vector(center+right*xx+up*yy),dv,6)
                pred[iy,ix]=q is not None
        ref=refm[n];out[n]=float((pred&ref).sum()/max(1,(pred|ref).sum()))
    return out
before_mesh=mesh_scores(base_p);chosen_mesh=before_mesh;gain_best=0.;p=base_p
def fnorm(v):
    return np.cross(v[faces[:,1]]-v[faces[:,0]],v[faces[:,2]]-v[faces[:,0]])
original_norm=fnorm(base_p);fine_trials=[]
for gain in (.25,.5,1.):
    candidate=(base_p+base_norm*shift[:,None]*gain).astype(np.float32)
    nn=fnorm(candidate)
    # Reject local flips and microscopic triangles; do not relax P555 QA.
    bad=int(np.count_nonzero((np.linalg.norm(nn,axis=1)<=2e-14)|(np.sum(nn*original_norm,axis=1)<=0)))
    if bad:
        fine_trials.append({"gain":gain,"rejected_face_count":bad});continue
    vals=mesh_scores(candidate)
    fine_trials.append({"gain":gain,"scores":vals,"objective":score(vals)})
    if score(vals)>score(chosen_mesh)+1e-7 and min(vals.values())>=min(before_mesh.values())-.002:
        p=candidate;chosen_mesh=vals;gain_best=gain
# Preserve a valid coarse mesh if fine sampling does not improve the match.
me.vertices.foreach_set("co",p.ravel());me.update()
bm=bmesh.new();bm.from_mesh(me)
boundary2=sum(not e.is_manifold for e in bm.edges)
bad2=sum(not v.is_manifold for v in bm.verts)
deg2=sum(f.calc_area()<=1e-14 for f in bm.faces)
vol2=float(bm.calc_volume(signed=True))
bm.free()
assert not(boundary2 or bad2 or deg2) and vol2>0,("fine stock topology",boundary2,bad2,deg2,vol2)
norm=np.asarray([tuple(v.normal) for v in me.vertices],np.float32)
fine_audit={"character":C,"coarse_grid_pitch":step,"boundary_probe_pitch":fine_pitch,"probe_interval_multiplier":100,"relative_to_P553":10,"vertices_with_crossing":crossing_count,"probe_chunk":chunk,"probe_samples_per_vertex":len(offsets),"vertices":len(p),"coarse_mesh_scores":before_mesh,"fine_mesh_scores":chosen_mesh,"selected_gain":gain_best,"trials":fine_trials,"max_actual_displacement":float(np.linalg.norm(p-base_p,axis=1).max()),"nonmanifold_edges":boundary2,"nonmanifold_vertices":bad2,"degenerate_faces":deg2,"signed_volume":vol2,"source_masks_unchanged":True,"full_volume_grid_100x":False,"quality_pass":False,"releaseApproved":False}
dump(O/"fine_boundary_audit.json",fine_audit)
print("P555_FINE_BOUNDARY",json.dumps(fine_audit),flush=True)
del base_p,base_norm,original_norm,edges,ii,jj,degree,shift;gc.collect()

# Cylindrical texture from actual multiview projections, not a skin color preset.
# Solve radius against the current stock at each atlas point. Unobserved inner
# anatomy is not synthesized. Color agreement is reviewed, not certified.
zaxis=np.linspace(ax[2][0],ax[2][-1],len(ax[2]));centers=[]
for k in range(len(ax[2])):
    ij=np.argwhere(field[:,:,k]>0)
    centers.append([float((ax[0][ij[:,0]].min()+ax[0][ij[:,0]].max())*.5),float((ax[1][ij[:,1]].min()+ax[1][ij[:,1]].max())*.5)] if len(ij) else [np.nan,np.nan])
centers=np.asarray(centers);ok=np.isfinite(centers[:,0]);assert ok.sum()>20
for j in range(2):centers[:,j]=ndi.gaussian_filter1d(np.interp(zaxis,zaxis[ok],centers[ok,j]),2)
# Use true mesh/field rather than assumed ellipse for cylindrical UV.
R=720;theta=np.linspace(-np.pi,np.pi,R,endpoint=False)
rr=np.arange(0,half*1.55+step,step*.6)
rad=np.zeros((len(ax[2]),R),np.float32)
for k in np.flatnonzero(ok):
    xx=(centers[k,0]+np.sin(theta[:,None])*rr-ax[0][0])/step
    yy=(centers[k,1]-np.cos(theta[:,None])*rr-ax[1][0])/step
    s=ndi.map_coordinates(field[:,:,k],[xx,yy],order=1,mode="constant",cval=-1,prefilter=False)
    idx=np.max(np.where(s>0,np.arange(len(rr))[None,:],0),axis=1)
    rad[k]=rr[idx]
for j in range(R):rad[:,j]=np.interp(zaxis,zaxis[ok],rad[ok,j])
TW,TH=4096,2048
acc=np.zeros((TH,TW,3),np.float32);ws=np.zeros((TH,TW),np.float32)
za=np.linspace(ax[2][-1],ax[2][0],TH);ta=np.linspace(-np.pi,np.pi,TW,endpoint=False)
ti=np.arange(TW)*R/TW
for n,a in angles.items():
    im,b,h,mid=load_view(n);x0,y0,x1,y1=b
    # Nearest source samples are weighted by visibility and viewing angle.
    # Keep full 4K source coordinates, avoid projected background contamination.
    normal_weight=np.maximum(np.cos(ta-a),0)**5
    for j in range(0,TH,48):
        z=za[j:j+48,None];rows=(z-ax[2][0])/step
        ri,tt=np.broadcast_arrays(rows,ti[None,:])
        radius=ndi.map_coordinates(rad,[ri,tt],order=1,mode="wrap",prefilter=False)
        cx=np.interp(z,zaxis,centers[:,0]);cy=np.interp(z,zaxis,centers[:,1])
        x=cx+radius*np.sin(ta);y=cy-radius*np.cos(ta)
        u=x*np.cos(a)+y*np.sin(a)
        px=u*h+mid;py=np.broadcast_to(y0-z*h,px.shape)
        mask=ndi.map_coordinates(im[:,:,3], [py,px],order=0,mode="constant",cval=0,prefilter=False)>=128
        w=mask*normal_weight[None,:]
        rgb=np.stack([ndi.map_coordinates(im[:,:,k],[py,px],order=1,mode="nearest",prefilter=False) for k in range(3)],axis=2)
        acc[j:j+len(z)]+=rgb*w[:,:,None];ws[j:j+len(z)]+=w
    del im;gc.collect()
known=ws>.0001;assert known.mean()>.55,("texture coverage",float(known.mean()))
tex=np.uint8(np.clip(acc/np.maximum(ws[:,:,None],.0001),0,255))
del acc,ws
# Only nearest observed source pixels fill tiny unsampled texels; record estimate.
near=ndi.distance_transform_edt(~known,return_distances=False,return_indices=True)
tex[~known]=tex[near[0][~known],near[1][~known]]
coverage=float(known.mean());del near,known
texpath=O/"P555_skin_atlas.png";Image.fromarray(tex).save(texpath)
mat=bpy.data.materials.new("Common_source_skin_UV");mat.use_nodes=True
nodes=mat.node_tree.nodes;bs=nodes.get("Principled BSDF");bs.inputs["Roughness"].default_value=.58
node=nodes.new("ShaderNodeTexImage");node.image=bpy.data.images.load(str(texpath.resolve()));node.image.pack()
mat.node_tree.links.new(node.outputs["Color"],bs.inputs["Base Color"]);nodes.active=node
def uv_for(pp):
    z=pp[:,2];x=pp[:,0]-np.interp(z,zaxis,centers[:,0]);y=pp[:,1]-np.interp(z,zaxis,centers[:,1])
    return np.column_stack((np.arctan2(x,-y)/(2*np.pi)+.5,(z-ax[2][0])/(ax[2][-1]-ax[2][0])))
uv=uv_for(p)
# Split source-detected visible facial areas; these are skin surface patches,
# not independently recovered deep anatomy. No fabricated ear or eye contours.
front=Q["bald/front"];f=front["face"]["features_normalized"]
x0,y0,x1,y1=clean_meta["front"]["bbox"];w,h=clean_meta["front"]["size"];H=y1-y0;mid=(x0+x1)/2
def feature(k):
    q=np.asarray(f[k],float)
    return np.column_stack(((q[:,0]*w-mid)/H,-(q[:,1]*h-y0)/H))
def inside(x,y,poly):
    hit=np.zeros(len(x),bool)
    for a,b in zip(poly,np.roll(poly,-1,axis=0)):
        if abs(b[1]-a[1])<1e-10:continue
        hit^=((a[1]>y)!=(b[1]>y))&(x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0])
    return hit
cc=p[faces].mean(1);isfront=cc[:,1]<np.interp(cc[:,2],zaxis,centers[:,1])
labels=np.zeros(len(faces),np.int8);contours={}
for j,k in enumerate(("nose_outline","lip_outer","eye_image_left","eye_image_right"),1):
    poly=feature(k)
    if k.startswith("eye_"):
        c=poly.mean(0);poly=c+(poly-c)*[1.18,1.65]
    contours[k]=poly.tolist()
    labels[inside(cc[:,0],cc[:,2],poly)&isfront]=j
# Keep exact shared border vertices. Preserve one full stock separately in BLEND
# data only if needed; export the split stock so inspection is honest.
objects=[];part_stats={}
for j,name in enumerate(("skin_stock","nose_surface","lip_surface","eye_region_L","eye_region_R")):
    ff=faces[labels==j]
    if not len(ff):
        part_stats[name]={"faces":0,"status":"not_detected_on_stock"};continue
    ids=np.unique(ff);lookup=np.full(len(p),-1,np.int32);lookup[ids]=np.arange(len(ids))
    mesh=bpy.data.meshes.new("P555_"+name);mesh.from_pydata(p[ids].tolist(),[],lookup[ff].tolist());mesh.update()
    ob=bpy.data.objects.new("P555_"+name,mesh);bpy.context.collection.objects.link(ob);mesh.materials.append(mat)
    layer=mesh.uv_layers.new(name="UVMap");loop=np.empty((len(mesh.loops),2),np.float32)
    for face in mesh.polygons:
        face.use_smooth=True;q=uv[ids[np.asarray(face.vertices)]].copy()
        if np.ptp(q[:,0])>.5:q[q[:,0]<.5,0]+=1
        loop[face.loop_start:face.loop_start+face.loop_total]=q
    layer.data.foreach_set("uv",loop.ravel())
    mesh.normals_split_custom_set_from_vertices(norm[ids].tolist());mesh.update()
    objects.append(ob);part_stats[name]={"vertices":len(ids),"faces":len(ff),"status":"source_detected_surface_patch","shared_boundary":True}
assert sum(x["faces"] for x in part_stats.values())==len(faces)
bpy.data.meshes.remove(me)
# Output diagnostic comparisons before rendering/export; all use same stock.
# Actual mesh BVH ray cast against 6 known directions plus 2 uncalibrated
# vertical references. Source IoU is meaningful only for the stated alignment.
tree=BVHTree.FromPolygons([Vector(v) for v in p],faces.tolist(),all_triangles=False)
W=320;span=max(1.12,2*half+step);center=np.array([0.,0.,-.5])
panel=Image.new("RGB",(4*W,8*(W+24)),(27,31,38));dr=ImageDraw.Draw(panel);scores={}
def render_view(n,a,vertical=0):
    if vertical:
        d=np.array([0.,0.,float(vertical)]);right=np.array([1.,0.,0.]);up=np.array([0.,float(vertical),0.])
    else:
        d=np.array([math.sin(a),-math.cos(a),0.]);right=np.array([math.cos(a),math.sin(a),0.]);up=np.array([0.,0.,1.])
    xyz0=np.linspace(-span/2,span/2,W);img=np.zeros((W,W,3),np.uint8)+35;clay=img.copy();pred=np.zeros((W,W),bool)
    light=Vector((-.3,-.55,.72)).normalized();dv=Vector(-d)
    for iy,yy in enumerate(xyz0[::-1]):
        for ix,xx in enumerate(xyz0):
            q,no,idx,dist=tree.ray_cast(Vector(center+right*xx+up*yy+d*3),dv,6)
            if q is None:continue
            pred[iy,ix]=True
            v=uv_for(np.asarray([q],np.float32))[0]
            col=tex[int(np.clip((1-v[1])*(TH-1),0,TH-1)),int(v[0]*TW)%TW]
            shade=.65+.35*max(0.,no.dot(light));img[iy,ix]=np.uint8(np.clip(col*shade,0,255));clay[iy,ix]=np.uint8(np.array([190,182,172])*shade)
    im,b,h,mid=load_view(n);x0,y0,x1,y1=b
    if vertical:
        # Vertical sources lack camera calibration, display for visual review only.
        src=Image.fromarray(im);src.thumbnail((W,W));board=Image.new("RGB",(W,W),(35,35,35));board.paste(src,((W-src.width)//2,(W-src.height)//2),src)
        cal=vertical_cal[n];xx,yy=np.meshgrid(xyz0,xyz0[::-1]);px=xx*cal["scale_px_per_H"]+cal["center_px"][0];py=cal["center_px"][1]-yy*cal["scale_px_per_H"]
        ref=ndi.map_coordinates(im[:,:,3],[py,px],order=0,mode="constant",cval=0,prefilter=False)>=128
        rgb=np.stack([ndi.map_coordinates(im[:,:,k],[py,px],order=1,mode="nearest",prefilter=False) for k in range(3)],axis=2)
        board=Image.fromarray(np.where(ref[:,:,None],rgb,35).astype(np.uint8))
        score=float((ref&pred).sum()/max(1,(ref|pred).sum()))
        error=np.zeros((W,W,3),np.uint8)+35;error[ref&pred]=[88,190,125];error[ref&~pred]=[235,75,75];error[pred&~ref]=[70,155,235]
    else:
        xx,yy=np.meshgrid(xyz0,xyz0[::-1]);px=xx*h+mid;py=y0-(yy-.5)*h
        ref=ndi.map_coordinates(im[:,:,3],[py,px],order=0,mode="constant",cval=0,prefilter=False)>=128
        rgb=np.stack([ndi.map_coordinates(im[:,:,k],[py,px],order=1,mode="nearest",prefilter=False) for k in range(3)],axis=2)
        board=Image.fromarray(np.where(ref[:,:,None],rgb,35).astype(np.uint8))
        score=float((ref&pred).sum()/max(1,(ref|pred).sum()))
        error=np.zeros((W,W,3),np.uint8)+35;error[ref&pred]=[88,190,125];error[ref&~pred]=[235,75,75];error[pred&~ref]=[70,155,235]
    return board,Image.fromarray(clay),Image.fromarray(img),Image.fromarray(error),score
for j,(n,a) in enumerate(list(angles.items())+[("top",0),("bottom",0)]):
    src,clay,img,error,score=render_view(n,a,1 if n=="top" else -1 if n=="bottom" else 0)
    y=j*(W+24);scores[n]=score
    for k,(pic,label) in enumerate([(src,n+" source"),(clay,"stock / "+("uncalibrated" if score is None else "IoU %.1f%%"%(score*100))),(img,"source UV preview"),(error,"red missing / blue extra" if score is not None else "uncalibrated")]):
        panel.paste(pic,(k*W,y+24));dr.text((k*W+5,y+5),label,fill="white")
    print("P555_COMPARISON",C,n,score,flush=True)
panel.save(O/"P555_head_comparison.jpg",quality=94)
# Export and save actual Blender scene. Do not claim release or completed anatomy.
bpy.ops.object.select_all(action="DESELECT")
for ob in objects:ob.select_set(True)
bpy.context.view_layer.objects.active=objects[0]
out=O/(C+"_P550_head_stock_REVIEW.glb")
bpy.ops.export_scene.gltf(filepath=str(out.resolve()),export_format="GLB",use_selection=True,export_animations=False)
bpy.ops.wm.save_as_mainfile(filepath=str((O/(C+"_P550_head_stock.blend")).resolve()),compress=True)
report={"character":C,"revision":"P555","status":"STOCK_EXPORTED","source_scope":S["source_scope"],"identity_sha256":M["identity_reference_sha256"],"geometry_started":True,"old_mesh_used":False,"manual_character_profile_used":False,"source_4k_verified":sorted(required),"source_front_landmark_repeatability":front["face"]["median_repeatability_normalized"],"camera_registration":"independent crown-to-neck normalized silhouettes; approximate","vertical_views":"estimated isotropic scale; soft constraints evaluated; not calibrated","vertical_regression":vertical_audit,"mask_cleanup":clean_report,"orientation":orientation,"grid_pitch":step,"grid_shape":shape,"raw_stock_voxels":raw_count,"disconnected_voxels_removed":removed,"combined_stock_nonmanifold_edges":boundary,"topology":topology,"regression":regression,"dense_measurement":dense_report,"fine_boundary":fine_audit,"six_direction_target_pass":all(scores[k]>=.95 for k in angles),"vertices":len(p),"faces":len(faces),"part_stats":part_stats,"source_contours":contours,"source_iou":scores,"mean_iou":float(np.mean([scores[k] for k in angles])),"mean_iou_8_approx":float(np.mean(list(scores.values()))),"texture_atlas":[TW,TH],"texture_projected_fraction":coverage,"texture_unobserved_fill":"nearest measured color; inferred","source_comparison":"BVH actual mesh diagnostic, not beauty render","ears":"not isolated; unresolved anatomical trace","eyes":"surface regions only; no independent eyeball","oral":"lip surface only; no cavity/teeth","hair_attached":False,"expression_morphs":False,"quality_pass":False,"releaseApproved":False,"glb_sha256":sha(out),"glb_bytes":out.stat().st_size}
dump(O/"audit.json",report);dump(O/"status.json",report)
# Re-import generated GLB in a clean Blender scene and verify mesh/material/UV.
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(out.resolve()))
obs=[o for o in bpy.context.scene.objects if o.type=="MESH"]
assert len(obs)==len(objects) and all(len(o.data.vertices)>0 and len(o.data.uv_layers)>0 and len(o.data.materials)>0 for o in obs)
assert all(math.isfinite(co) for o in obs for v in o.data.vertices for co in v.co)
report.update(status="STOCK_REIMPORTED_REVIEW_ONLY",glb_reimport_meshes=len(obs),blender_version=bpy.app.version_string)
dump(O/"audit.json",report);dump(O/"status.json",report)
print("P555_COMPLETE",json.dumps({k:report[k] for k in ("character","status","mean_iou","glb_bytes","glb_reimport_meshes","quality_pass","releaseApproved")}),flush=True)
