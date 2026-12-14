import numpy as np
import cv2
from scipy.optimize import least_squares
from calibration import calibrate
from masks import head_silhouette

def fit_hidden(cells,facial):
    from head_checkpoint import restore
    cached=restore(cells,facial)
    if cached is not None: return cached
    views=[]
    known={f["id"]:f for f in facial.get("fits",[]) if f.get("passed")}
    for c in cells:
        if c["group"]!="bald" or not c.get("geometry_reference"): continue
        rgb=cv2.cvtColor(cv2.imread(c["processed_file"]),cv2.COLOR_BGR2RGB)
        try: mask,_=head_silhouette(rgb)
        except ValueError: continue
        mask=np.asarray(mask)>0
        y,x=np.where(mask)
        if not len(x): continue
        f=known.get(c["id"])
        views.append((c,mask,f))
    fixed=[v for v in views if v[2]]
    if not facial.get("facial_fit_gate") or len({v[0]["direction"] for v in fixed})<3: return {"passed":False,"reason":"Three verified facial projections required","fixed_ids":[v[0]["id"] for v in fixed],"facial_fit":facial}
    # Shared volume is bounded by the calibrated source silhouettes.
    from source_measure import measured_bounds
    refs=[]
    for c,m,f in fixed:
        p,d=calibrate(c["direction"],f["origin"],f["scale"])
        refs.append({"mask":m,"projection":p,"camera_direction":d})
    try: bounds=measured_bounds(refs)
    except Exception as e: return {"passed":False,"reason":str(e)}
    axes=[np.linspace(lo,hi,96) for lo,hi in bounds]
    xyz=np.stack(np.meshgrid(*axes,indexing="ij"),-1).reshape(-1,3)
    for v in refs:
        p=v["projection"]; m=v["mask"]
        uv=np.rint(xyz@p[:,:3].T+p[:,3]).astype(int)
        ok=(uv[:,0]>=0)&(uv[:,0]<m.shape[1])&(uv[:,1]>=0)&(uv[:,1]<m.shape[0])
        keep=np.zeros(len(xyz),bool); keep[ok]=m[uv[ok,1],uv[ok,0]]
        xyz=xyz[keep]
    if not len(xyz): return {"passed":False,"reason":"Empty common volume"}
    results=[]
    for c,m,f in views:
        if f: continue
        p,_=calibrate(c["direction"],[0,0],1)
        q=xyz@p[:,:3].T
        y,x=np.where(m)
        target=np.array([x.min(),y.min(),x.max(),y.max()],float)
        lo=q.min(0); hi=q.max(0)
        scale=float(np.dot(hi-lo,target[2:]-target[:2])/max(np.dot(hi-lo,hi-lo),1e-12))
        if scale<=0: continue
        origin=(target[:2]+target[2:])/2-scale*(lo+hi)/2
        # Optimize camera against dense projected occupancy at increasing resolutions.
        from scipy.optimize import minimize
        q=np.unique(np.round(q,5),axis=0)
        initial_scale=scale
        initial_origin=origin.copy()
        history=[]
        for limit in (256,512,1024):
            ratio=min(1.,limit/max(m.shape))
            shape=(round(m.shape[1]*ratio),round(m.shape[0]*ratio))
            ref=cv2.resize(m.astype(np.uint8),shape,interpolation=cv2.INTER_NEAREST)>0
            def score(params):
                sc=initial_scale*np.exp(params[0])
                org=initial_origin+np.asarray(params[1:])*max(m.shape)
                uv=np.rint((q*sc+org)*ratio).astype(np.int32)
                valid=(uv[:,0]>=0)&(uv[:,0]<shape[0])&(uv[:,1]>=0)&(uv[:,1]<shape[1])
                uv=uv[valid]
                pred=np.zeros(ref.shape,np.uint8)
                pred[uv[:,1],uv[:,0]]=1
                step=max(1,int(np.ceil(sc*ratio*max(abs(a[1]-a[0]) for a in axes))))
                kernel=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*step+1,2*step+1))
                pred=cv2.morphologyEx(pred,cv2.MORPH_CLOSE,kernel)>0
                return float(np.count_nonzero(pred&ref)/max(1,np.count_nonzero(pred|ref)))
            start=np.r_[np.log(scale/initial_scale),(origin-initial_origin)/max(m.shape)]
            opt=minimize(lambda p:1-score(p),start,method="Powell",bounds=[(-.35,.35),(-.15,.15),(-.15,.15)],options={"maxiter":12,"maxfev":100,"xtol":.0001})
            best=opt.x if score(opt.x)>=score(start) else start
            scale=float(initial_scale*np.exp(best[0]))
            origin=initial_origin+best[1:]*max(m.shape)
            iou=score(best)
            history.append({"resolution":limit,"iou":iou,"evaluations":int(opt.nfev)})
        results.append({"id":c["id"],"direction":c["direction"],"origin":origin.tolist(),"scale":scale,"silhouette_iou":iou,"optimization":history,"verified":False})
    # Reconstruct from all available original silhouettes, not just facial views.
    from pathlib import Path
    from geometry import carve,surface
    from regression import evaluate
    import bpy
    candidates={f["id"]:f for f in results}
    calibrated={}
    for c,m,f in views:
        f=f or candidates.get(c["id"])
        if not f: continue
        p,d=calibrate(c["direction"],f["origin"],f["scale"])
        calibrated[c["direction"]]={"mask":m.astype(np.uint8)*255,"projection":p,"direction":d}
    out=Path(cells[0]["processed_file"]).parent/"joint_head_review"
    out.mkdir(exist_ok=True)
    # Oblique underside and overhead illustrations are not orthographic geometry inputs.
    excluded_views={}
    bounds=measured_bounds(list(calibrated.values()))
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    from scipy.ndimage import gaussian_filter, binary_fill_holes, label
    def regularize(volume):
        solid=binary_fill_holes(volume)
        solid=gaussian_filter(solid.astype(np.float32),2.5)>=.48
        labels,n=label(solid)
        counts=np.bincount(labels.ravel()); counts[0]=0
        return labels==counts.argmax() if n else volume
    # Smooth source contours in physical scale before intersecting the views.
    from scipy.ndimage import distance_transform_edt
    for v in calibrated.values():
        m=v["mask"]>0
        scale=np.linalg.norm(v["projection"][0,:3])
        signed=distance_transform_edt(m)-distance_transform_edt(~m)
        # Preserve facial features while rounding the cranial and jaw contours.
        sigma=max(1.,scale*.0025)
        v["raw_mask"]=v["mask"].copy()
        v["mask"]=(gaussian_filter(signed.astype(np.float32),sigma)>=0).astype(np.uint8)*255
    occupancy,grid=carve([(v["mask"],v["projection"]) for v in calibrated.values()],bounds,resolution=384)
    occupancy=regularize(occupancy)
    obj=surface("Joint_head_review_only",occupancy,grid)
    baseline=evaluate([obj],calibrated,out/"baseline")
    from joint_recovery import recover,improves
    restored,history=recover(occupancy,grid,calibrated)
    if history:
        candidate=surface("Recovered_head_review_only",regularize(restored),grid)
        trial=evaluate([candidate],calibrated)
        if improves([trial[k]["iou"] for k in baseline],[baseline[k]["iou"] for k in baseline]):
            bpy.data.objects.remove(obj,do_unlink=True)
            obj=candidate
        else:
            bpy.data.objects.remove(candidate,do_unlink=True)
    # Fixed source cameras: do not refit them to a damaged mesh.
    # Alternate hidden camera fitting with surface correction. Facial cameras remain anchored.
    from regression import project
    from scipy.optimize import minimize
    camera_history=[]
    for cycle in range(0):
        for name,v in calibrated.items():
            if name in {c["direction"] for c,m,f in fixed}: continue
            original=v["projection"].copy()
            mask=v["mask"]>0
            ratio=min(1.,512/max(mask.shape))
            ref=cv2.resize(mask.astype(np.uint8),(round(mask.shape[1]*ratio),round(mask.shape[0]*ratio)),interpolation=cv2.INTER_NEAREST)>0
            # Fit the rendered silhouette via image-space affine transform, not arbitrary mesh deformation.
            pred=project([obj],original*ratio,ref.shape)>0
            def matrix(x):
                sc=np.exp(x[0]); center=np.array([ref.shape[1],ref.shape[0]])/2
                return np.column_stack((np.eye(2)*sc,center*(1-sc)+np.array(x[1:])))
            def loss(x):
                a=cv2.warpAffine(pred.astype(np.uint8),matrix(x),(ref.shape[1],ref.shape[0]),flags=cv2.INTER_NEAREST)>0
                return 1-np.count_nonzero(a&ref)/max(1,np.count_nonzero(a|ref))
            opt=minimize(loss,[0,0,0],method="Powell",bounds=[(-.08,.08),(-20,20),(-20,20)],options={"maxfev":80})
            before=evaluate([obj],{name:v})[name]["iou"]
            affine=matrix(opt.x)
            v["projection"]=original*np.exp(opt.x[0])
            v["projection"][:,3]+=affine[:,2]/ratio
            after=evaluate([obj],{name:v})[name]["iou"]
            if after<=before: v["projection"]=original
            else: camera_history.append({"cycle":cycle,"view":name,"before":before,"after":after})
        if not camera_history: break
    # Rebuild from the updated shared cameras using a smooth signed-distance consensus.
    # Vertical photos are oblique: do not let their inaccurate orthographic cuts flatten the skull.
    from scipy.ndimage import map_coordinates
    field=np.zeros(tuple(len(a) for a in grid),np.float32)
    worst=np.full(field.shape,np.inf,np.float32)
    count=0
    for name,v in calibrated.items():
        if name in ("top","bottom"): continue
        m=v["mask"]>0
        p=v["projection"]; scale=np.linalg.norm(p[0,:3])
        sdf=(distance_transform_edt(m)-distance_transform_edt(~m))/scale
        for i in range(0,len(grid[0]),8):
            xyz=np.stack(np.meshgrid(grid[0][i:i+8],grid[1],grid[2],indexing="ij"),-1)
            uv=xyz@p[:,:3].T+p[:,3]
            dist=map_coordinates(sdf,[uv[...,1],uv[...,0]],order=1,mode="constant",cval=-.1)
            sl=slice(i,i+8)
            worst[sl]=np.minimum(worst[sl],dist)
            field[sl]+=np.exp(np.clip(-dist/.003,-30,30))
        count+=1
    consensus=-.003*np.log(np.maximum(field/count,1e-12))
    consensus=gaussian_filter(consensus,2.0)
    rebuilt=regularize((consensus>=0)&(worst>=-.006))
    reconstruction_report={"accepted":False}
    if rebuilt.any():
        candidate=surface("Overlay_reconstructed_head",rebuilt,grid)
        old=evaluate([obj],calibrated); new=evaluate([candidate],calibrated)
        horizontal=[k for k in old if k not in ("top","bottom")]
        accepted=all(new[k]["iou"]>=old[k]["iou"]-.015 for k in horizontal)
        reconstruction_report={"accepted":accepted,"before":old,"after":new}
        if accepted:
            bpy.data.objects.remove(obj,do_unlink=True); obj=candidate
        else: bpy.data.objects.remove(candidate,do_unlink=True)
    del field,worst,consensus,rebuilt
    # Smooth and reduce topology before baking; keep the original if silhouette loss is excessive.
    before=evaluate([obj],calibrated)
    simplified=obj.copy(); simplified.data=obj.data.copy()
    bpy.context.collection.objects.link(simplified)
    bpy.context.view_layer.objects.active=simplified
    mod=simplified.modifiers.new("Review decimation","DECIMATE")
    mod.ratio=min(1.,60000/max(1,len(simplified.data.polygons)*2))
    bpy.ops.object.modifier_apply(modifier=mod.name)
    mod=simplified.modifiers.new("Review smoothing","SMOOTH")
    mod.factor=.45; mod.iterations=4
    bpy.ops.object.modifier_apply(modifier=mod.name)
    trial=evaluate([simplified],calibrated)
    if all(trial[k]["iou"]>=min(.95,before[k]["iou"]-.003) for k in before):
        bpy.data.objects.remove(obj,do_unlink=True); obj=simplified
    else:
        bpy.data.objects.remove(simplified,do_unlink=True)
    # Bound review topology even when the strict silhouette candidate was rejected.
    if len(obj.data.polygons)>90000:
        bpy.context.view_layer.objects.active=obj
        mod=obj.modifiers.new("Bounded review topology","DECIMATE")
        mod.ratio=85000/len(obj.data.polygons)
        bpy.ops.object.modifier_apply(modifier=mod.name)
    # Taubin smoothing removes voxel terraces without cumulative shrinkage.
    import scipy.sparse as sp
    mesh=obj.data
    xyz=np.array([tuple(v.co) for v in mesh.vertices],dtype=np.float64)
    edges=np.array([tuple(e.vertices) for e in mesh.edges],dtype=np.int32)
    a=sp.csr_matrix((np.ones(len(edges)*2),(np.r_[edges[:,0],edges[:,1]],np.r_[edges[:,1],edges[:,0]])),shape=(len(xyz),len(xyz)))
    degree=np.maximum(np.asarray(a.sum(axis=1)).ravel(),1)
    original=xyz.copy()
    baseline_smooth=evaluate([obj],calibrated)
    smooth_history=[]
    for count in (12,24,40):
        candidate=original.copy()
        for _ in range(count):
            for factor in (.55,-.48):
                candidate+=factor*((a@candidate)/degree[:,None]-candidate)
        delta=candidate-original
        candidate=original+delta*np.minimum(1,.003/np.maximum(np.linalg.norm(delta,axis=1),1e-12))[:,None]
        mesh.vertices.foreach_set("co",candidate.astype(np.float32).ravel()); mesh.update()
        score=evaluate([obj],calibrated)
        accepted=all(score[k]["iou"]>=baseline_smooth[k]["iou"]-.003 for k in score)
        smooth_history.append({"iterations":count,"accepted":accepted})
        if accepted: best=candidate.copy()
    if not any(x["accepted"] for x in smooth_history): best=original
    mesh.vertices.foreach_set("co",best.astype(np.float32).ravel()); mesh.update()
    for poly in obj.data.polygons: poly.use_smooth=True
    # Reconstruct small sharp surface defects using a local median of adjacent vertices.
    import bmesh
    bm=bmesh.new(); bm.from_mesh(obj.data)
    for _ in range(5):
        changes=[]
        for v in bm.verts:
            neighbors=[e.other_vert(v).co[:] for e in v.link_edges]
            if len(neighbors)<3: continue
            med=np.median(neighbors,axis=0); delta=med-np.array(v.co)
            if np.linalg.norm(delta)>.0012: changes.append((v,np.array(v.co)+.5*delta))
        for v,co in changes: v.co=co.tolist()
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces)); bm.to_mesh(obj.data); bm.free(); obj.data.update()
    # Fair broad cranial and jaw surfaces using a wider geodesic neighborhood.
    # Keep central facial anatomy and ears protected by position and normals.
    mesh=obj.data
    xyz=np.array([tuple(v.co) for v in mesh.vertices],dtype=np.float64)
    edges=np.array([tuple(e.vertices) for e in mesh.edges],dtype=np.int32)
    a=sp.csr_matrix((np.ones(len(edges)*2),(np.r_[edges[:,0],edges[:,1]],np.r_[edges[:,1],edges[:,0]])),shape=(len(xyz),len(xyz)))
    degree=np.maximum(np.asarray(a.sum(axis=1)).ravel(),1)
    lo=xyz.min(0); hi=xyz.max(0); span=np.maximum(hi-lo,1e-8)
    q=(xyz-lo)/span
    crown=np.clip((q[:,2]-.67)/.16,0,1)
    rear=np.clip((q[:,1]-.58)/.22,0,1)
    jaw=np.clip((.40-q[:,2])/.13,0,1)*np.clip((q[:,2]-.08)/.12,0,1)
    weight=np.maximum.reduce([crown,rear,jaw])
    weight*=1-np.clip((np.abs(q[:,0]-.5)-.32)/.12,0,1)*(1-crown)*(1-jaw)
    base=xyz.copy()
    prior=evaluate([obj],calibrated)
    for count in (80,40,20):
        trial=base.copy()
        for _ in range(count):
            trial+=.45*weight[:,None]*((a@trial)/degree[:,None]-trial)
        delta=trial-base
        trial=base+delta*np.minimum(1,.006/np.maximum(np.linalg.norm(delta,axis=1),1e-12))[:,None]
        mesh.vertices.foreach_set("co",trial.astype(np.float32).ravel()); mesh.update()
        scores=evaluate([obj],calibrated)
        if all(scores[k]["iou"]>=prior[k]["iou"]-.012 for k in prior):
            break
    else:
        mesh.vertices.foreach_set("co",base.astype(np.float32).ravel()); mesh.update()
    # Regional bidirectional contour fitting in shared calibrated coordinates.
    from regional_contours import fit_regions
    jaw_report=fit_regions(obj,calibrated,out)
    # Reconstruct jaw and skull from independently smoothed source contour fields.
    from contour_volume import rebuild
    obj,curve_report=rebuild(obj,calibrated,out)
    jaw_report["curve_reconstruction"]=curve_report
    for v in calibrated.values():
        v["mask"]=v.pop("raw_mask")
    import json
    (out/"review_cameras.json").write_text(json.dumps({k:{"projection":v["projection"].tolist(),"direction":v["direction"].tolist(),"shape":list(v["mask"].shape)} for k,v in calibrated.items()}))
    from local_shape import source_regress
    overlay_report=source_regress(obj,list(calibrated.values()),out/"fixed_original_overlay",limit=40,seconds=60)
    # Measure local facial recesses before texture projection.
    from face_recess import apply as cut_recesses
    local_views={}
    for c,m,f in views:
        name=c["direction"]
        if name not in ("front","front_left","front_right") or name not in calibrated: continue
        local_views[name]={**calibrated[name],"rgb":cv2.cvtColor(cv2.imread(c["processed_file"]),cv2.COLOR_BGR2RGB)}
    backup=np.array([tuple(v.co) for v in obj.data.vertices],dtype=np.float32)
    prior=evaluate([obj],calibrated)
    recess_report=cut_recesses(obj,local_views)
    after=evaluate([obj],calibrated)
    if any(after[k]["iou"]<prior[k]["iou"]-.002 for k in prior):
        obj.data.vertices.foreach_set("co",backup.ravel()); obj.data.update()
        recess_report["status"]="rolled_back"
    from face_components import build as build_components
    components,component_report=build_components(obj,local_views)
    # Overlaid fan patches are not fitted anatomy; exclude them from smooth-head review.
    # Preserve independent component candidates for inspection, not unverified overlap in the main model.
    if components:
        bpy.ops.object.select_all(action="DESELECT")
        for part in components: part.select_set(True)
        bpy.ops.export_scene.gltf(filepath=str(out/"face_parts_review.glb"),export_format="GLB",use_selection=True)
        for part in components:
            part.hide_set(True); part.hide_render=True; part.select_set(False)
    component_report["status"]="independent_review_only_pending_contact_validation"
    front_source=local_views["front"]
    del local_views
    # Preserve geometry-only output even if texture generation fails.
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(out/"head_review.glb"),export_format="GLB",use_selection=True)
    texture_report={"coverage":0,"status":"not_started"}
    if len(obj.data.polygons)<=100000:
        from texture import bake
        texture_views=[]
        for c,m,f in views:
            name=c["direction"]
            if name not in calibrated: continue
            v=calibrated[name]
            rgb=cv2.cvtColor(cv2.imread(c["processed_file"]),cv2.COLOR_BGR2RGB)
            texture_views.append({**v,"rgb":rgb,"name":name})
        texture_report=bake(obj,texture_views,size=4096,unlit=False)
    else:
        # High-density fallback: project original colors onto vertices in bounded batches.
        from projected_color import apply
        texture_report=apply(obj,[(calibrated[c["direction"]],c["processed_file"]) for c,m,f in views if c["direction"] in calibrated])
    report=evaluate([obj],calibrated,out)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/"head_review.blend"))
    bpy.ops.export_scene.gltf(filepath=str(out/"head_review.glb"),export_format="GLB")
    from head_checkpoint import save
    save(cells,facial,obj,components,front_source,out)
    from full_review import run
    full_report=run(obj,components,cells,out.parent,front_source)
    return {"full_review":full_report,"fixed_original_overlay":overlay_report,"passed":False,"candidates":results,"joint_shape_scores":report,"baseline_scores":baseline,"recovery_history":history,"camera_history":camera_history,"texture":texture_report,"overlay_reconstruction":reconstruction_report,"surface_smoothing":smooth_history,"jaw_reconstruction":jaw_report,"face_recess":recess_report,"face_components":component_report,"reason":"Review-only geometry; independent validation pending"}
