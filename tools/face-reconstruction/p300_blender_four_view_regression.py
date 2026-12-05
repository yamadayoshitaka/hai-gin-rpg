"""P300 P294 extended quality loop. Runs ONLY inside Blender.
Input: actual P291 editable trace cage. Geometry only, no fake complete approval.
Four-view pixel masks are segmented from the original images once; camera
registration is fixed before candidate tests. Approximate registration is
NOT certified calibration. No personal identity or part/action approval.
"""
import bpy,bmesh,sys,math,json,hashlib,zipfile,os,time,itertools
from pathlib import Path
from mathutils import Vector
import numpy as np
from PIL import Image,ImageFilter
src,previous,out=map(lambda p:Path(p).resolve(),sys.argv[sys.argv.index("--")+1:])
out.mkdir(parents=True,exist_ok=True)
# Parent passes a monotonic deadline, reserving time for export and evidence.
deadline=float(os.environ.get("FACE_DEADLINE_MONOTONIC", time.monotonic()+1800))
regression_deadline=deadline-180
trial_seconds=15.0
audit={"stage":"P300_NEUTRAL_REGRESSION","blender":bpy.app.version_string,"releaseApproved":False,"full_pipeline_pass":False,"trials":[],"parts":"NOT_IMPLEMENTED","actions":"NOT_IMPLEMENTED","landmarks":"NOT_CALIBRATED","visual_pass":False,"camera_calibrated":False}
def save():
    (out/"audit.json").write_text(json.dumps(audit,indent=2))
save()
with zipfile.ZipFile(src) as z:
    cells=[n for n in z.namelist() if n.startswith("candidate/iris/") and n.endswith(".png")]
    audit["input_cells"]=len(cells);assert len(cells)==40
    refs={}
    for angle,name in [(0,"front"),(90,"side90"),(180,"back"),(270,"side270")]:
        import io
        im=Image.open(io.BytesIO(z.read(f"candidate/iris/01_bald/{name}.png"))).convert("RGB").resize((512,512))
        refs[angle]=np.array(im)
audit["source_sha256"]=hashlib.sha256(src.read_bytes()).hexdigest()
checkpoint=previous/"iris_P300_EDITABLE_INCOMPLETE.blend"
partial=previous/"best_checkpoint.blend"
resuming=checkpoint.is_file() or partial.is_file()
if resuming:
    prior=json.loads((previous/"audit.json").read_text())
    prior_batch=json.loads((previous.parent/"batch_audit.json").read_text())
    assert prior["source_sha256"]==audit["source_sha256"]==prior_batch["input_sha256"]
    if prior.get("glb_reimported") and checkpoint.is_file():
        expected=prior_batch["neutral_review"]["checkpoint_sha256"]
    else:
        # A renderer failure after the mesh checkpoint does not invalidate
        # the mesh. Verify the actual saved best candidate hash.
        checkpoint=partial
        expected=prior["best_checkpoint_sha256"]
        audit["restored_partial_checkpoint"]=True
        audit["prior_error"]=prior_batch.get("failure_reason")
    assert checkpoint.is_file() and hashlib.sha256(checkpoint.read_bytes()).hexdigest()==expected
    audit["prior_metrics"]=prior["selected_metrics"]
    audit["prior_run_id"]=prior_batch["run_id"]
else:checkpoint=previous/"iris_P291_trace_checkpoint.blend"
assert checkpoint.is_file()
bpy.ops.wm.open_mainfile(filepath=str(checkpoint))
scene=bpy.context.scene
ob=next(o for o in bpy.data.objects if o.type=="MESH")
assert len(ob.data.vertices)==128*140+1
# Native subdivision remains live; each candidate replaces the control cage.
for m in ob.modifiers:
    if m.type=="SUBSURF":m.levels=1;m.render_levels=1
W=128;H=140
original=np.array([tuple(v.co) for v in ob.data.vertices],dtype=float)
angles=(0,90,180,270)
S=512;SCALE=.00065
# All masks are provisional: skin segmentation, neck cropped at a fixed row
# to avoid the clothing. No per-candidate or per-view resizing.
def refmask(rgb):
    r,g,b=rgb.astype(float).transpose(2,0,1)
    mask=(r-b>13)&(r-g>3)&(r>88)&(g>60)
    # Fill internal eyes/nostrils; the foreground silhouette is the purpose.
    for y in range(S):
        q=np.flatnonzero(mask[y])
        if len(q)>5:mask[y,q[0]:q[-1]+1]=True
    mask[400:]=False
    return mask
targets={a:refmask(refs[a]) for a in angles}
for a,m in targets.items():
    assert m.sum()>3000
    Image.fromarray(m.astype(np.uint8)*255).save(out/f"reference_mask_{a:03}.png")
# Source centers estimated from image grid. These are fixed assumptions,
# not an accurate photogrammetric calibration.
centers={0:256,90:278,180:256,270:234}
def boundary(m):
    padded=np.pad(m,1)
    inner=padded[1:-1,1:-1]&padded[:-2,1:-1]&padded[2:,1:-1]&padded[1:-1,:-2]&padded[1:-1,2:]
    return m&~inner
def dilate(m,r):
    return np.asarray(Image.fromarray(m.astype(np.uint8)*255).filter(ImageFilter.MaxFilter(2*r+1)))>0
def score(m,t):
    m=m.copy();m[400:]=False
    union=(m|t).sum();inter=(m&t).sum()
    x,y=boundary(m),boundary(t)
    tol=max(1,round((np.ptp(np.flatnonzero(t.any(axis=0)))+1)*.01))
    p=float((x&dilate(y,tol)).sum()/max(x.sum(),1));r=float((y&dilate(x,tol)).sum()/max(y.sum(),1))
    return {"iou":float(inter/max(union,1)),"f1":2*p*r/max(p+r,1e-12),"tolerance_px":tol}
def setmesh(arr):
    for v,co in zip(ob.data.vertices,arr):v.co=tuple(co)
    ob.data.update();bpy.context.view_layer.update()
# Render actual evaluated mesh with transparent background. Alpha is the mask,
# independent of baked shadows or colors. Use Cycles CPU (headless).
scene.render.engine="CYCLES";scene.cycles.samples=2;scene.cycles.use_denoising=False
scene.render.film_transparent=True
scene.render.resolution_x=S;scene.render.resolution_y=S;scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG";scene.render.image_settings.color_mode="RGBA"
camdata=bpy.data.cameras.new("P294 fixed reference camera");camdata.type="ORTHO";camdata.ortho_scale=S*SCALE
cam=bpy.data.objects.new("P294 fixed reference camera",camdata);scene.collection.objects.link(cam);scene.camera=cam
for o in scene.objects:
    if o.type!="MESH" and o!=cam:o.hide_render=True
# Align fixed world origin to the estimated reference centers; project
# positive world x right at front, positive world y right at 90.
def camera(a):
    t=math.radians(a);right=Vector((math.cos(t),math.sin(t),0))
    center=right*((256-centers[a])*SCALE)+Vector((0,0,(420-256)*SCALE))
    cam.location=center+Vector((math.sin(t)*.85,-math.cos(t)*.85,0))
    cam.rotation_euler=(center-cam.location).to_track_quat("-Z","Y").to_euler()
def evaluate(tag):
    values={}
    for a in angles:
        camera(a)
        path=out/f"mask_{tag}_{a:03}.png"
        scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)
        m=np.array(Image.open(path).convert("RGBA"))[:,:,3]>127
        values[str(a)]=score(m,targets[a])
        # Red reference-only, cyan mesh-only, gray intersection.
        image=refs[a].copy();image[targets[a]&~m]=[225,72,72];image[m&~targets[a]]=[55,190,220];image[m&targets[a]]=(image[m&targets[a]]*.6+np.array([120,120,120])*.4).astype(np.uint8)
        Image.fromarray(image).save(out/f"overlay_{tag}_{a:03}.jpg",quality=92)
    return values
def objective(d):
    return min(min(v["iou"],v["f1"]) for v in d.values())
base=evaluate("00_base");best=original.copy();best_scores=base;best_tag="00_base"
audit["baseline"]=base;save()
# Local silhouette constraints: compare horizontal envelopes by height in
# the two opposing views; no changing the camera. Correction is bounded
# and constrained to outer contour supports, not indiscriminate scaling.
def envelope(m):
    lo=np.full(S,np.nan);hi=lo.copy()
    for y in range(S):
        q=np.flatnonzero(m[y])
        if len(q)>5:lo[y],hi[y]=q[0],q[-1]
    for arr in (lo,hi):
        ok=np.flatnonzero(np.isfinite(arr))
        arr[:]=np.interp(np.arange(S),ok,arr[ok])
        arr[:]=np.convolve(np.pad(arr,(8,8),mode="edge"),np.ones(17)/17,mode="valid")
    return lo,hi
env={a:envelope(targets[a]) for a in angles}
# Rebuild control cage candidate from measured envelope constraints,
# using native Blender BMesh smoothing on its jaw/neck transition.
def candidate(gain,relax):
    arr=best.copy();coords=arr[:-1].reshape(H,W,3)
    t=np.arange(W)*2*np.pi/W
    for j in range(H):
        row=coords[j]
        for k,p in enumerate(row):
            y=int(np.clip(round(420-p[2]/SCALE),18,390))
            if j<3 or p[2]<(420-395)*SCALE:continue
            x,d=p[:2]
            sx=math.sin(t[k]);cx=math.cos(t[k])
            # Only outer supports move toward reference; central facial relief
            # and features are protected by small angular weights.
            desired_x=((env[0][1][y] if sx>=0 else env[0][0][y])-centers[0])*SCALE
            desired_d=((env[90][1][y] if d>=0 else env[90][0][y])-centers[90])*SCALE
            dx=np.clip(desired_x-x,-.004,.004)*abs(sx)**8*gain
            dd=np.clip(desired_d-d,-.004,.004)*abs(cx)**10*gain
            p[0]+=dx;p[1]+=dd
    setmesh(arr)
    bm=bmesh.new();bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    selected=[v for v in bm.verts if .023<v.co.z<.097 and abs(v.co.x)>.017]
    for _ in range(5):
        if selected:bmesh.ops.smooth_vert(bm,verts=selected,factor=relax,use_axis_x=True,use_axis_y=True,use_axis_z=False)
    assert all(e.is_manifold for e in bm.edges)
    bm.to_mesh(ob.data);bm.free();ob.data.update();bpy.context.view_layer.update()
    return np.array([tuple(v.co) for v in ob.data.vertices])
# Bounded internal loop: candidates are actually rendered and rejected if
# any view falls by >0.5 percentage points. Never silently declare 90%.
for i,(gain,relax) in enumerate(() if resuming else ((.25,.2),(.5,.3),(.75,.35),(.35,.15)),1):
    tag=f"{i:02}_candidate"
    arr=candidate(gain,relax)
    d=evaluate(tag)
    preserve=all(d[a][m]>=best_scores[a][m]-.005 for a in d for m in ("iou","f1"))
    accepted=bool(preserve and objective(d)>objective(best_scores)+1e-5)
    audit["trials"].append({"tag":tag,"gain":gain,"relax":relax,"metrics":d,"accepted":accepted})
    if accepted:best=arr.copy();best_scores=d;best_tag=tag
    setmesh(best);save()
# P300: measure the signed contour error from actual renders, using all four
# fixed views. Opposite views constrain the same support in world coordinates.
# This is a distinct candidate family, not a repeat of the absolute envelope fit.
def residual_envelope(mask,target):
    result=[]
    for m in (mask,target):
        lo=np.full(S,np.nan);hi=lo.copy()
        for yy in range(18,390):
            q=np.flatnonzero(m[yy])
            if len(q)>5:lo[yy],hi[yy]=q[0],q[-1]
        result.append((lo,hi))
    rows=[]
    for i in (0,1):
        delta=result[1][i]-result[0][i]
        ok=np.flatnonzero(np.isfinite(delta))
        if len(ok)<20:raise ValueError("insufficient common silhouette rows")
        v=np.zeros(S);v[ok]=np.clip(delta[ok],-12,12)
        v=np.convolve(v,np.ones(9)/9,mode="same")
        rows.append(v)
    return rows
def residual_candidate(gain,relax,tag):
    residual={}
    for a in angles:
        with Image.open(out/f"mask_{tag}_{a:03}.png") as im:
            m=np.array(im.convert("RGBA"))[:,:,3]>127
        residual[a]=residual_envelope(m,targets[a])
    arr=best.copy()
    for row in arr[:-1].reshape(H,W,3):
        xmid=(row[:,0].max()+row[:,0].min())/2
        ymid=(row[:,1].max()+row[:,1].min())/2
        xr=max(np.ptp(row[:,0])/2,1e-6);yr=max(np.ptp(row[:,1])/2,1e-6)
        for p in row:
            yy=int(round(420-p[2]/SCALE))
            if not 18<=yy<390:continue
            nx=float(np.clip((p[0]-xmid)/xr,-1,1));ny=float(np.clip((p[1]-ymid)/yr,-1,1))
            ix=1 if nx>=0 else 0;iy=1 if ny>=0 else 0
            dx=(residual[0][ix][yy]-residual[180][1-ix][yy])/2
            dy=(residual[90][iy][yy]-residual[270][1-iy][yy])/2
            p[0]+=gain*SCALE*dx*abs(nx)**6
            p[1]+=gain*SCALE*dy*abs(ny)**8
    setmesh(arr)
    bm=bmesh.new();bm.from_mesh(ob.data)
    selected=[v for v in bm.verts if .023<v.co.z<.097 and abs(v.co.x)>.017]
    if selected:bmesh.ops.smooth_vert(bm,verts=selected,factor=relax,use_axis_x=True,use_axis_y=True,use_axis_z=False)
    assert all(e.is_manifold for e in bm.edges)
    bm.to_mesh(ob.data);bm.free();ob.data.update();bpy.context.view_layer.update()
    return np.array([tuple(v.co) for v in ob.data.vertices])
for i,(gain,relax) in enumerate(() if resuming else ((.35,.08),(.65,.08),(.85,.05),(.5,.05)),5):
    tag=f"{i:02}_residual"
    arr=residual_candidate(gain,relax,best_tag)
    d=evaluate(tag)
    preserve=all(d[a][m]>=best_scores[a][m]-.005 for a in d for m in ("iou","f1"))
    accepted=bool(preserve and objective(d)>objective(best_scores)+1e-5)
    audit["trials"].append({"tag":tag,"method":"four_view_signed_render_residual","gain":gain,"relax":relax,"metrics":d,"accepted":accepted})
    if accepted:best=arr.copy();best_scores=d;best_tag=tag
    setmesh(best);save()
# Resume from the best checkpoint. Measure opposite-view inconsistency
# independently of the current mesh, and expand the correction support
# to the crown and lower neck that were excluded by the earlier loop.
def support(m):
    lo=np.full(S,np.nan);hi=lo.copy()
    for yy in range(0,400):
        q=np.flatnonzero(m[yy])
        if len(q)>2:lo[yy],hi[yy]=q[0],q[-1]
    return np.stack((lo,hi))
def opposing_disagreement(a,b):
    x=support(targets[a])-centers[a];y=-(support(targets[b])[::-1]-centers[b])
    d=x-y;ok=np.isfinite(d)
    return {"common_samples":int(ok.sum()),"mean_abs_px":float(np.mean(np.abs(d[ok]))),"p90_abs_px":float(np.percentile(np.abs(d[ok]),90))}
audit["diagnosis"]={"opposing_reference_disagreement":{"front_back":opposing_disagreement(0,180),"sides":opposing_disagreement(90,270)},"camera_certified":False,"observed":"prior residual correction excluded crown and rows 390-399 and concentrated displacement at narrow angular supports","hypothesis":"remaining contour mismatch includes local support, crown or incompatible reference registration; no certified camera cause yet"}
def adapt(gain,power,smooth,vertical,tag):
    residual={};tops=[]
    for a in angles:
        with Image.open(out/f"mask_{tag}_{a:03}.png") as im:m=np.array(im.convert("RGBA"))[:,:,3]>127
        v=support(targets[a])-support(m)
        valid=np.isfinite(v);v=np.where(valid,np.clip(v,-10,10),0.)
        kernel=np.ones(smooth)/smooth
        residual[a]=np.stack([np.convolve(q,kernel,mode="same") for q in v])
        tops.append(float(np.flatnonzero(m.any(axis=1))[0]-np.flatnonzero(targets[a].any(axis=1))[0]))
    dz=float(np.clip(np.median(tops),-8,8))*SCALE*vertical
    arr=best.copy()
    ztop=arr[:,2].max()
    for row in arr[:-1].reshape(H,W,3):
        midpoint=(row[:,:2].max(axis=0)+row[:,:2].min(axis=0))/2
        radii=np.maximum(np.ptp(row[:,:2],axis=0)/2,1e-6)
        for p in row:
            yy=int(round(420-p[2]/SCALE))
            if not 0<=yy<400:continue
            nx,ny=np.clip((p[:2]-midpoint)/radii,-1,1)
            ix=int(nx>=0);iy=int(ny>=0)
            # Match the physical opposing-view support without altering cameras.
            dx=(residual[0][ix,yy]-residual[180][1-ix,yy])/2
            dy=(residual[90][iy,yy]-residual[270][1-iy,yy])/2
            p[0]+=gain*SCALE*dx*abs(nx)**power
            p[1]+=gain*SCALE*dy*abs(ny)**power
            p[2]+=dz*max(0.,1-(ztop-p[2])/.035)**2
    arr[-1,2]+=dz*max(0.,1-(ztop-arr[-1,2])/.035)**2
    setmesh(arr)
    bm=bmesh.new();bm.from_mesh(ob.data)
    assert all(e.is_manifold for e in bm.edges);bm.free()
    return arr
# Time-controlled loop; change method after three non-improving attempts.
# Keep the best mesh on disk even if the next candidate is interrupted.
def checkpoint_best():
    setmesh(best)
    path=out/"best_checkpoint.blend"
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    audit["selected"]=best_tag
    audit["selected_metrics"]=best_scores
    audit["best_checkpoint_sha256"]=hashlib.sha256(path.read_bytes()).hexdigest()
    audit["failed_gates"]=[{"direction":a,"metric":k,"actual":v[k],"threshold":.9,
        "evidence":f"overlay_{best_tag}_{int(a):03}.jpg"} for a,v in best_scores.items() for k in ("iou","f1") if v[k]<.9]
    save()
checkpoint_best()
def wide_support(gain,tag):
    # Reconstruct each control-ring envelope from the opposite-view render
    # residual, scaling the complete ring rather than narrow support points.
    arr=best.copy()
    residual={}
    for a in angles:
        with Image.open(out/f"mask_{tag}_{a:03}.png") as im:
            m=np.asarray(im.convert("RGBA"))[:,:,3]>127
        v=support(targets[a])-support(m)
        v=np.where(np.isfinite(v),np.clip(v,-8,8),0)
        residual[a]=np.stack([np.convolve(q,np.ones(5)/5,mode="same") for q in v])
    for row in arr[:-1].reshape(H,W,3):
        mid=(row[:,:2].max(0)+row[:,:2].min(0))/2
        rad=np.maximum(np.ptp(row[:,:2],axis=0)/2,1e-6)
        for p in row:
            yy=int(round(420-p[2]/SCALE))
            if not 0<=yy<400:continue
            n=np.clip((p[:2]-mid)/rad,-1,1)
            for axis,a,b in ((0,0,180),(1,90,270)):
                d=(residual[a][:,yy]-residual[b][::-1,yy])/2
                p[axis]+=gain*SCALE*((1-n[axis])*d[0]+(1+n[axis])*d[1])/2
    setmesh(arr)
    return arr
i=0;stalled=0;method=0
while not all(v["iou"]>=.9 and v["f1"]>=.9 for v in best_scores.values()):
    if time.monotonic()+max(20,trial_seconds*1.5)>=regression_deadline:break
    t0=time.monotonic();i+=1
    tag=f"adaptive_{i:04}"
    gain=(.75,1.,.5,.9,.35)[(i-1)%5]
    try:
        if method%3==0:
            name="adaptive_support_crown";arr=adapt(gain,3+(i%4),5,.5,best_tag)
        elif method%3==1:
            name="wide_ring_reconstruction";arr=wide_support(gain,best_tag)
        else:
            name="signed_residual_with_local_bmesh_relaxation";arr=residual_candidate(gain,.08,best_tag)
        d=evaluate(tag)
        # Never regress a previously passing metric below the threshold.
        preserve=all(d[a][m]>=.9 if best_scores[a][m]>=.9 else d[a][m]>=best_scores[a][m]-.005 for a in d for m in ("iou","f1"))
        accepted=bool(preserve and objective(d)>objective(best_scores)+1e-5)
        audit["trials"].append({"tag":tag,"method":name,"gain":gain,"metrics":d,"accepted":accepted})
        if accepted:
            best=arr.copy();best_scores=d;best_tag=tag;stalled=0;checkpoint_best()
        else:stalled+=1
    except Exception as exc:
        audit["trials"].append({"tag":tag,"method_index":method,"error":str(exc),"accepted":False})
        stalled+=1
    finally:
        setmesh(best);save()
    if stalled>=3:
        method+=1;stalled=0
        audit.setdefault("method_switches",[]).append({"trial":i,"next_method":method%3,"cause":"three attempts without improvement"})
        save()
    trial_seconds=max(1,time.monotonic()-t0)
# Visual regression: the actual previous JPG exposes severe horizontal ridges
# on the otherwise passing neutral head. Do not treat a silhouette pass as
# permission to stop. Correct the longitudinal and circumferential cage
# continuity, while rendering every candidate at the same fixed cameras.
def ridge_metric(arr):
    rings=arr[:-1].reshape(H,W,3)
    e=np.diff(rings,axis=0)
    en=e/np.maximum(np.linalg.norm(e,axis=2,keepdims=True),1e-9)
    # A turn-angle residual on all non-apex/non-cap strips, not pixel shading.
    turns=np.linalg.norm(np.diff(en,axis=0),axis=2)[3:-4]
    tang=np.roll(rings,-1,axis=1)-rings
    tn=tang/np.maximum(np.linalg.norm(tang,axis=2,keepdims=True),1e-9)
    across=np.linalg.norm(tn-np.roll(tn,1,axis=1),axis=2)[4:-4]
    return float(np.mean(turns**2)+.35*np.mean(across**2))
ridge_start=ridge_metric(best);ridge_best=ridge_start
audit["surface_regression"]={"observed":"previous clay and textured JPG show strong horizontal ridges on skull, cheeks and neck","confirmed_lighting_bug":"previous runs retain hidden lights, then texture review unhides all of them","before_turn_energy":ridge_start,"trials":[],"visual_pass":False}
# Improvement target is a diagnostic, not a substitute for visual approval.
# Use an immutable passing baseline as a displacement bound.
surface_base=best.copy();surface_round=0;surface_stalled=0;surface_method=0
def surface_candidate(strength,passes,method):
    coords=best.copy();rings=coords[:-1].reshape(H,W,3)
    base=surface_base[:-1].reshape(H,W,3)
    t=np.arange(W)*2*np.pi/W
    # Smooth lateral/rear strips more than the central facial relief. Avoid
    # cap/apex contraction and keep the upper/lower neck cut fixed.
    face=np.maximum(np.cos(t),0)**14
    row=np.minimum(np.minimum(np.arange(H)/7,(H-1-np.arange(H))/9),1.)
    weight=row[:,None]*(1-.85*face[None,:])
    for _ in range(passes):
        nxt=rings.copy()
        # Nonuniform longitudinal edge lengths (jaw ring is warped in z).
        aa=rings[:-2];bb=rings[1:-1];cc=rings[2:]
        l1=np.maximum(np.linalg.norm(bb-aa,axis=2),1e-7)
        l2=np.maximum(np.linalg.norm(cc-bb,axis=2),1e-7)
        target=(aa*l2[...,None]+cc*l1[...,None])/(l1+l2)[...,None]
        delta=target-bb
        if method%3==0:
            nxt[1:-1]+=strength*weight[1:-1,:,None]*delta
        elif method%3==1:
            angular=.5*(np.roll(rings,1,axis=1)+np.roll(rings,-1,axis=1))-rings
            nxt[1:-1]+=strength*weight[1:-1,:,None]*(.65*delta+.35*angular[1:-1])
        else:
            # Larger support removes long-wavelength terraces, not just noise.
            wide=(rings[:-4]+rings[4:])*.5-rings[2:-2]
            nxt[2:-2]+=strength*weight[2:-2,:,None]*wide
        shift=nxt-base
        norms=np.linalg.norm(shift,axis=2,keepdims=True)
        # Bound accumulated movement so the face does not drift from source.
        nxt=base+shift*np.minimum(1.,.004/np.maximum(norms,1e-9))
        rings[:]=nxt
    return coords
while all(v["iou"]>=.9 and v["f1"]>=.9 for v in best_scores.values()):
    if time.monotonic()+max(25,trial_seconds*1.5)>=regression_deadline:break
    if ridge_best<=ridge_start*.45:break
    surface_round+=1;t0=time.monotonic()
    strength=(.22,.35,.12,.45,.18)[(surface_round-1)%5]
    passes=(4,8,12)[surface_method%3]
    tag=f"surface_{surface_round:04}"
    arr=surface_candidate(strength,passes,surface_method)
    energy=ridge_metric(arr);setmesh(arr)
    try:
        d=evaluate(tag)
        accepted=bool(energy<ridge_best*.998 and all(v["iou"]>=.9 and v["f1"]>=.9 for v in d.values()))
        audit["surface_regression"]["trials"].append({"tag":tag,"method":surface_method%3,"strength":strength,"passes":passes,"turn_energy":energy,"metrics":d,"accepted":accepted})
        if accepted:
            best=arr.copy();best_scores=d;best_tag=tag;ridge_best=energy;surface_stalled=0;checkpoint_best()
        else:surface_stalled+=1
    except Exception as exc:
        surface_stalled+=1
        audit["surface_regression"]["trials"].append({"tag":tag,"error":str(exc),"accepted":False})
    finally:
        setmesh(best);save()
    if surface_stalled>=3:
        surface_method+=1;surface_stalled=0
        audit["surface_regression"].setdefault("method_switches",[]).append(surface_round)
    trial_seconds=max(1,time.monotonic()-t0)
    # Identical geometry at the displacement bound cannot be further corrected
    # by this method; retain evidence and move to the next required stage.
    if np.max(np.abs(best-surface_base))<1e-10 and surface_method>=3:
        audit["surface_regression"]["blocked"]="all three surface correction families rejected; anatomical reconstruction required"
        break
audit["surface_regression"]["after_turn_energy"]=ridge_best
audit["surface_regression"]["relative_reduction"]=1-ridge_best/max(ridge_start,1e-12)
audit["regression_stop"]="PROVISIONAL_CONTOUR_PASS" if all(v["iou"]>=.9 and v["f1"]>=.9 for v in best_scores.values()) else "TIME_BUDGET"
audit["selected"]=best_tag;audit["selected_metrics"]=best_scores
audit["failed_gates"]=[{"direction":a,"metric":k,"actual":v[k],"threshold":.9,"gap":.9-v[k],"observed":"fixed provisional rendered silhouette mismatch","cause_hypothesis":"camera registration and/or contour geometry","cause_confirmed":False,"evidence":f"overlay_{best_tag}_{int(a):03}.jpg"} for a,v in best_scores.items() for k in ("iou","f1") if v[k]<.9]
audit["restart_stage"]="camera calibration and landmark-constrained neutral reconstruction"
audit["provisional_four_view_mask_pass"]=all(v["iou"]>=.9 and v["f1"]>=.9 for v in best_scores.values())
audit["status"]="INCOMPLETE";audit["remaining"]=["certified camera calibration","landmarks","ears/eyes/mouth/anatomy","UV and hair","actual actions and combined regression","visual approval","final export and viewer"]
setmesh(best)
# Restore visible neutral review material/lighting; packed image references
# remain. Preserve the editable mesh and candidate comparison sheet.
scene.render.film_transparent=False;scene.cycles.samples=64;scene.cycles.use_denoising=False
audit["render_recovery"]={"cause":"distribution Blender lacks OpenImageDenoiser","fix":"native Cycles 64 samples without denoiser"}
# Prevent accumulated light objects on every resume.
for old_light in list(scene.objects):
    if old_light.type=="LIGHT":bpy.data.objects.remove(old_light,do_unlink=True)
scene.world=bpy.data.worlds.new("P294 neutral inspection world");scene.world.use_nodes=True
scene.world.node_tree.nodes.get("Background").inputs[0].default_value=(.25,.25,.25,1)
scene.world.node_tree.nodes.get("Background").inputs[1].default_value=.5
scene.view_settings.view_transform="AgX"
scene.view_settings.exposure=-.25
for name,pos,power in [("Key",(-.35,-.55,.5),4),("Fill",(.45,-.35,.3),2.5),("Rim",(.1,.45,.4),3)]:
    l=bpy.data.lights.new(name,"AREA");l.energy=power;l.shape="DISK";l.size=.5
    o=bpy.data.objects.new(name,l);scene.collection.objects.link(o);o.location=pos;o.rotation_euler=(Vector((0,0,.135))-o.location).to_track_quat("-Z","Y").to_euler()
bpy.ops.wm.save_as_mainfile(filepath=str(out/"iris_P300_EDITABLE_INCOMPLETE.blend"))
sheet=Image.new("RGB",(4*S,2*S))
for i,a in enumerate(angles):
    camera(a);scene.render.filepath=str(out/f"neutral_{a:03}.png");bpy.ops.render.render(write_still=True)
    with Image.open(out/f"neutral_{a:03}.png") as im:sheet.paste(im.convert("RGB"),(i*S,0))
    with Image.open(out/f"overlay_{best_tag}_{a:03}.jpg") as im:sheet.paste(im,(i*S,S))
sheet.save(out/"iris_P300_four_view_review.jpg",quality=93)
# Export only interim neutral head. This cannot pass P293 part/action gate.
bpy.ops.object.select_all(action="DESELECT");ob.select_set(True);bpy.context.view_layer.objects.active=ob
g=out/"iris_P300_NEUTRAL_INCOMPLETE.glb"
bpy.ops.export_scene.gltf(filepath=str(g),export_format="GLB",use_selection=True,export_apply=True)
audit["glb_sha256"]=hashlib.sha256(g.read_bytes()).hexdigest()
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(g))
assert len([o for o in bpy.data.objects if o.type=="MESH"])==1
audit["glb_reimported"]=True
audit["checkpoint_sha256"]=hashlib.sha256((out/"iris_P300_EDITABLE_INCOMPLETE.blend").read_bytes()).hexdigest()
save();print("P300 AUDIT",json.dumps(audit))
