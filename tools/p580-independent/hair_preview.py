import bpy, cv2, numpy as np, json
from pathlib import Path
from calibration import calibrate
from geometry import carve,surface
from scipy.ndimage import label
from mathutils import Vector

def preview_hair(head,cells,root):
    root=Path(root); out=root/"provisional_hair"; out.mkdir(exist_ok=True)
    refs=[]; names=[]; views={}
    pts=np.array([tuple(head.matrix_world@Vector(v)) for v in head.bound_box])
    lo=pts.min(axis=0); hi=pts.max(axis=0)
    for c in cells:
        if c["group"]!="hair" or not c.get("geometry_reference") or c["direction"] in ("top","bottom"): continue
        m=cv2.imread(str(root/"mask_review"/c["id"]/"mask.png"),0)
        if m is None or not m.any(): continue
        y,x=np.nonzero(m)
        # Estimated scale only: align hair crown to head crown, retain hanging hair.
        unit,_=calibrate(c["direction"],[0,0],1.)
        projected=pts@unit[:,:3].T
        scale=(x.max()-x.min()+1)/max(.01,np.ptp(projected[:,0])*1.12)
        scale=max(scale,1.)
        origin=[float((x.min()+x.max())/2-scale*(projected[:,0].min()+projected[:,0].max())/2),float(y.min()-scale*projected[:,1].min())]
        p,d=calibrate(c["direction"],origin,scale)
        refs.append((m,p)); names.append(c["direction"]); views[c["direction"]]={"mask":m,"projection":p,"direction":d,"rgb":cv2.cvtColor(cv2.imread(c["processed_file"]),cv2.COLOR_BGR2RGB)}
    if len(refs)<2: raise ValueError("Insufficient hair masks")
    # A crown-aligned silhouette is not a verified assembly registration.
    # Reject candidate geometry occupying the anterior lower face.
    bpy.context.view_layer.update()
    bounds=[[float(lo[0]-.05),float(hi[0]+.05)],[float(lo[1]-.05),float(hi[1]+.05)],[float(lo[2]-.12),float(hi[2]+.04)]]
    # Vote-based provisional volume; not a strand reconstruction.
    votes=None
    for ref in refs:
        occ,axes=carve([ref],bounds,resolution=128)
        if votes is None: votes=np.zeros(occ.shape,np.uint8)
        votes+=occ
    occ=votes>=max(2,int(np.ceil(len(refs)*.75)))
    labels,n=label(occ)
    sizes=np.bincount(labels.ravel()); sizes[0]=0
    if not sizes.max(): raise ValueError("Empty hair volume")
    occ=labels==sizes.argmax()
    from scipy.ndimage import binary_fill_holes, binary_closing
    occ=binary_fill_holes(binary_closing(occ,iterations=2))
    # Remove deep scalp interior before surface extraction.
    from mathutils.bvhtree import BVHTree
    tree=BVHTree.FromObject(head,bpy.context.evaluated_depsgraph_get())
    for i,j,k in np.argwhere(occ):
        point=Vector((axes[0][i],axes[1][j],axes[2][k]))
        nearest,normal,_,dist=tree.find_nearest(point)
        if nearest is not None and (point-nearest).dot(normal)<-.002:
            occ[i,j,k]=False
    # Protect the central anterior face below the brow; side locks remain permitted.
    center=(lo+hi)/2
    span=hi-lo
    xx,yy,zz=np.ix_(*axes)
    forbidden=(np.abs(xx-center[0])<.32*span[0]) & (yy<center[1]-.12*span[1]) & (zz<lo[2]+.65*span[2])
    occ &= ~forbidden
    if not occ.any(): raise ValueError("Hair volume entirely inside scalp")
    hair=surface("hair_volume_review_only",occ,axes)
    bpy.ops.object.select_all(action="DESELECT"); hair.select_set(True); bpy.context.view_layer.objects.active=hair
    mod=hair.modifiers.new("Preview smoothing","SMOOTH"); mod.factor=.5; mod.iterations=12
    bpy.ops.object.modifier_apply(modifier=mod.name)
    mat=bpy.data.materials.new("Hair preview"); mat.diffuse_color=(.22,.12,.07,1); hair.data.materials.append(mat)
    for poly in hair.data.polygons: poly.use_smooth=True
    from regression import regress
    from calibration import propose
    correction=regress([hair],views,propose,out/"regression",limit=1000,seconds=120,threshold=.95)
    from mathutils.bvhtree import BVHTree
    deps=bpy.context.evaluated_depsgraph_get()
    def world_tree(obj):
        ev=obj.evaluated_get(deps); mesh=ev.to_mesh()
        try:
            return BVHTree.FromPolygons([ev.matrix_world@v.co for v in mesh.vertices],[tuple(p.vertices) for p in mesh.polygons])
        finally: ev.to_mesh_clear()
    head_tree=world_tree(head); hair_tree=world_tree(hair)
    from regression import evaluate
    baseline=evaluate([hair],views,out/"before_contact")
    contact_history=[]
    for iteration in range(4):
        snapshot=[v.co.copy() for v in hair.data.vertices]
        moved=0
        inv=hair.matrix_world.inverted()
        for v in hair.data.vertices:
            point=hair.matrix_world@v.co
            nearest,normal,idx,dist=head_tree.find_nearest(point)
            if nearest is None: continue
            depth=-(point-nearest).dot(normal)
            if depth<=.0015: continue
            v.co=inv@(point+normal*min(.001,depth-.0005)); moved+=1
        if not moved: break
        hair.data.update(); bpy.context.view_layer.update()
        trial=evaluate([hair],views,out/"contact_trial")
        accepted=all(trial[k]["iou"]>=baseline[k]["iou"] for k in baseline)
        contact_history.append({"iteration":iteration,"moved":moved,"accepted":accepted})
        if not accepted:
            for v,co in zip(hair.data.vertices,snapshot): v.co=co
            hair.data.update(); bpy.context.view_layer.update(); break
        baseline=trial
    hair_tree=world_tree(hair)
    overlaps=head_tree.overlap(hair_tree)
    internal=0
    for v in hair.data.vertices:
        point=hair.matrix_world@v.co
        nearest,normal,idx,dist=head_tree.find_nearest(point)
        if nearest is not None and (point-nearest).dot(normal)<-0.0005: internal+=1
    collision_audit={"intersecting_face_pairs":len(overlaps),"estimated_internal_vertices":internal,"hair_vertices":len(hair.data.vertices),"root_contact_classified":False,"intersection_gate":False}
    from projected_color import apply
    color_report=apply(hair,[(views[c["direction"]],c["processed_file"]) for c in cells if c["group"]=="hair" and c.get("geometry_reference") and c["direction"] in views])
    # Partition existing surface for review; not independent source reconstruction.
    import bmesh
    regions={}
    center=(lo+hi)/2; width=max(.001,hi[0]-lo[0]); depth=max(.001,hi[1]-lo[1]); height=max(.001,hi[2]-lo[2])
    for poly in hair.data.polygons:
        x,y,z=hair.matrix_world@poly.center
        side="left" if x<center[0] else "right"
        if z<lo[2]+.15*height: name="nape_"+side
        elif y<center[1]-.18*depth: name="fringe" if abs(x-center[0])<.28*width else "side_lock_"+side
        elif abs(x-center[0])>.32*width: name="temple_"+side
        else: name="rear_base"
        regions.setdefault(name,[]).append(poly.index)
    parts=[]
    for name,indices in regions.items():
        mesh=hair.data.copy(); bm=bmesh.new(); bm.from_mesh(mesh); bm.faces.ensure_lookup_table()
        keep=set(indices); bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.index not in keep],context="FACES")
        bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context="VERTS")
        bm.to_mesh(mesh); bm.free(); mesh.update()
        obj=bpy.data.objects.new("hair_"+name,mesh); bpy.context.collection.objects.link(obj); obj.matrix_world=hair.matrix_world.copy(); parts.append(obj)
    # Measure isolated detail references without inventing their 3D placement.
    detail_measurements={}
    for c in cells:
        if c["group"]!="hair" or c.get("geometry_reference"): continue
        m=cv2.imread(str(root/"mask_review"/c["id"]/"mask.png"),0)
        if m is None or not m.any(): continue
        y,x=np.nonzero(m)
        contours,_=cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
        detail_measurements[c["id"]]={"bbox_px":[int(x.min()),int(y.min()),int(x.max()),int(y.max())],"area_px":int(len(x)),"centroid_px":[float(x.mean()),float(y.mean())],"aspect":float((x.max()-x.min()+1)/(y.max()-y.min()+1)),"contours":[cv2.approxPolyDP(t,1.0,True).reshape(-1,2).tolist() for t in contours if cv2.contourArea(t)>32],"placement_verified":False}
    (out/"hair_detail_measurements.json").write_text(json.dumps(detail_measurements,indent=2))
    # Independent detail meshes in a separate inspection collection.
    # Single-view depth is an estimate, never an approved assembly placement.
    detail_collection=bpy.data.collections.new("source_detail_review")
    bpy.context.scene.collection.children.link(detail_collection)
    detail_objects=[]
    for name,measurement in detail_measurements.items():
        m=cv2.imread(str(root/"mask_review"/name/"mask.png"),0)
        if m is None: continue
        x0,y0,x1,y1=measurement["bbox_px"]
        crop=m[y0:y1+1,x0:x1+1]
        ratio=min(1.,192/max(crop.shape))
        mask=cv2.resize(crop,None,fx=ratio,fy=ratio,interpolation=cv2.INTER_AREA)>127
        # Preserve the source silhouette; use an explicitly provisional depth.
        h,w=mask.shape
        if min(h,w)<2: continue
        from scipy.ndimage import distance_transform_edt
        dist=distance_transform_edt(mask)
        depth_px=np.maximum(1,np.ceil(dist*.25)).astype(int)
        half=min(24,int(depth_px.max()))
        zz=np.arange(-half,half+1)
        occ=(mask.T[:,None,::-1] & (np.abs(zz)[None,:,None]<=depth_px.T[:,None,::-1]))
        unit=.0005
        axes=[(np.arange(w)-(w-1)/2)*unit,zz*unit,(np.arange(h)-(h-1)/2)*unit]
        obj=surface("detail_"+name,occ,axes)
        for col in list(obj.users_collection): col.objects.unlink(obj)
        detail_collection.objects.link(obj)
        obj.data.materials.append(mat)
        for poly in obj.data.polygons: poly.use_smooth=True
        obj.location=(len(detail_objects)*.12,.35,0)
        detail_objects.append(obj)
        measurement["mesh_vertices"]=len(obj.data.vertices)
        measurement["depth_estimated"]=True
    if detail_objects:
        bpy.ops.object.select_all(action="DESELECT")
        for obj in detail_objects: obj.select_set(True)
        bpy.ops.export_scene.gltf(filepath=str((out/"hair_details_review_only.glb").resolve()),export_format="GLB",use_selection=True)
        for obj in detail_objects: obj.select_set(False); obj.hide_set(True); obj.hide_render=True
        hair.select_set(True)
    (out/"hair_detail_measurements.json").write_text(json.dumps(detail_measurements,indent=2))
    partition_scores=evaluate(parts,views,out/"partition_review")
    partition_ok=all(partition_scores[k]["iou"]>=baseline[k]["iou"] for k in baseline)
    if partition_ok:
        hair.hide_set(True); hair.hide_render=True; hair.select_set(False)
        for obj in parts: obj.select_set(True)
    else:
        for obj in parts: bpy.data.objects.remove(obj,do_unlink=True)
    # Trial placement against the registered multi-direction silhouette.
    assembly_trials=[]
    targets={"fringe":"fringe","side_left":"side_lock_left","side_right":"side_lock_right","rear_base":"rear_base","nape":"nape_left"}
    active_parts=parts if partition_ok else [hair]
    if partition_ok:
        for obj in detail_objects:
            key=obj.name.removeprefix("detail_hair_")
            target=next((p for p in parts if p.name=="hair_"+targets.get(key,"")),None)
            if target is None: continue
            obj.hide_set(False); obj.hide_render=False
            bpy.context.view_layer.update()
            a=np.array([tuple(target.matrix_world@Vector(v)) for v in target.bound_box])
            b=np.array([tuple(v) for v in obj.bound_box])
            span=np.maximum(b.max(0)-b.min(0),.00001)
            obj.scale=tuple(np.maximum(a.max(0)-a.min(0),.00001)/span)
            obj.location=Vector((a.max(0)+a.min(0))/2)-Vector((b.max(0)+b.min(0))/2)*1.0
            bpy.context.view_layer.update()
            trial_parts=[p for p in active_parts if p!=target]+[obj]
            trial=evaluate(trial_parts,views,out/("assy_"+key))
            accepted=all(trial[k]["iou"]>=baseline[k]["iou"] for k in baseline)
            intersections=len(head_tree.overlap(world_tree(obj)))
            accepted=accepted and intersections==0
            assembly_trials.append({"part":key,"accepted":accepted,"head_intersections":intersections,"scores":trial})
            if accepted:
                target.hide_set(True); target.hide_render=True; target.select_set(False)
                obj.select_set(True); active_parts=trial_parts; baseline=trial
            else:
                obj.hide_set(True); obj.hide_render=True; obj.select_set(False)
    bpy.ops.object.select_all(action="DESELECT")
    for part in active_parts: part.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str((out/"hair_only.glb").resolve()),export_format="GLB",use_selection=True)
    head.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str((out/"head_hair_review_only.glb").resolve()),export_format="GLB",use_selection=True)
    bpy.ops.wm.save_as_mainfile(filepath=str((out/"head_hair.blend").resolve()))
    report={"reference_views":names,"releaseApproved":False,"method":"estimated visual hull; no strand separation, collision or texture validation"}
    scores=evaluate([hair],views,out/"regression")
    report["partition"]={"method":"spatial surface partition only","accepted":partition_ok,"regions":{k:len(v) for k,v in regions.items()},"scores":partition_scores,"detail_measurements":list(detail_measurements),"source_part_reconstruction":False,"missing":["braid","bun","ribbon","clasp"]}
    report["assembly_trials"]=assembly_trials
    report["texture"]=color_report
    report["assembly_scores"]=evaluate(active_parts,views,out/"assembly_final")
    report["contact_correction"]=contact_history
    report["correction"]=correction
    report["collision"]=collision_audit
    expected={c["direction"] for c in cells if c["group"]=="hair" and c.get("geometry_reference")}
    report.update({"scores":scores,"threshold":.95,"missing":sorted(expected-set(scores)),"silhouette_gate":set(scores)==expected and all(v["iou"]>=.95 for v in scores.values())})
    # Never include a failed hair candidate in the combined head review.
    report["assembly_registration_verified"]=False
    report["excluded_from_combined_review"]=True
    for obj in active_parts:
        obj.hide_set(True); obj.hide_render=True; obj.select_set(False)
    (out/"audit.json").write_text(json.dumps(report,indent=2))
    return report
