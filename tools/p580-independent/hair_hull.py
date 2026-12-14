import bpy, cv2, numpy as np, json
from scipy.ndimage import label, gaussian_filter, binary_closing, binary_fill_holes
from skimage.measure import marching_cubes
from mathutils import Vector

def generate(head,cells,root,out):
    # Provisional registration: fit isolated crop to corresponding assembly
    # silhouette bounds, never claim independent camera calibration.
    cameras=json.loads((root/"joint_head_review"/"review_cameras.json").read_text())
    refs={}
    registration={}
    assembly_refs={}
    for c in cells:
        if c.get("group") in ("assembly","assy","head_assembly","joint_head") and c.get("direction") in cameras:
            assembly_refs[c["direction"]]=c

    for c in cells:
        d=c.get("direction")
        if c["group"]!="hair" or not c.get("geometry_reference") or d not in cameras: continue
        m=cv2.imread(str(root/"mask_review"/c["id"]/"mask.png"),0)
        rgb=cv2.imread(c["processed_file"])
        if m is None or rgb is None or not m.any(): continue
        # Assembly masks are not produced at this stage. Use the calibrated
        # bald camera image dimensions and preserve the isolated image aspect.
        camera=cameras[d]
        p=np.asarray(camera["projection"],float).copy()
        h,w=m.shape
        ch,cw=camera["shape"]
        # Isotropic crop transform; differing aspect ratios are valid.
        scale=min(w/cw,h/ch)
        p[:,:3]*=scale; p[:,3]*=scale
        p[:,3]+=np.array([(w-cw*scale)/2,(h-ch*scale)/2])
        if rgb.shape[:2]!=m.shape: rgb=cv2.resize(rgb,(w,h))
        # Use the assembly hair region to register the isolated crop when available.
        ac=assembly_refs.get(d)
        verified=False
        if ac:
            ar=cv2.imread(ac["processed_file"])
            if ar is not None:
                ar=cv2.resize(ar,(cw,ch))
                ah=cv2.cvtColor(ar,cv2.COLOR_BGR2HSV)
                # Conservative silver-hair candidate; exclude skin and saturated backdrop.
                am=(ah[:,:,1]<55)&(ah[:,:,2]>100)
                hm=(m>0)&(cv2.cvtColor(rgb,cv2.COLOR_BGR2HSV)[:,:,1]<55)
                ay,ax=np.where(am); hy,hx=np.where(hm)
                if len(ax)>100 and len(hx)>100:
                    ab=np.array([np.percentile(ax,[5,95]),np.percentile(ay,[5,95])])
                    hb=np.array([np.percentile(hx,[5,95]),np.percentile(hy,[5,95])])
                    ratios=(hb[:,1]-hb[:,0])/np.maximum(ab[:,1]-ab[:,0],1)
                    factor=float(np.median(ratios))
                    if .25<factor<4 and max(ratios)/max(min(ratios),.001)<1.3:
                        p=np.asarray(camera["projection"],float).copy()*factor
                        p[:,3]+=hb.mean(1)-factor*ab.mean(1)
                        verified=True
        registration[d]={"assembly_color_bbox_candidate":verified,"landmark_verified":False}
        refs[d]=(p,m>0,rgb)
    (out/"hair_registration_audit.json").write_text(json.dumps({"views":registration,"cell_groups":sorted(set(c.get("group","") for c in cells)),"registration_verified":False},indent=2))
    if len(refs)<6: return {"status":"blocked_insufficient_views","views":list(refs),"available_cameras":list(cameras),"hair_directions":[c.get("direction") for c in cells if c["group"]=="hair"]}
    pts=np.array([tuple(head.matrix_world@Vector(v)) for v in head.bound_box])
    lo=pts.min(0); hi=pts.max(0); span=hi-lo
    # Anatomical reference dimensions from the fixed bald mesh, not image canvas.
    head_xyz=np.asarray([tuple(head.matrix_world@vv.co) for vv in head.data.vertices])
    def bounds2(uv):
        return np.array([uv.min(0),uv.max(0)])
    def measure(points):
        result={}
        for name,(p,m,rgb) in refs.items():
            hb=bounds2(head_xyz@p[:,:3].T+p[:,3])
            y,x=np.where(m)
            rb=bounds2(np.column_stack((x,y)))
            mb=bounds2(points@p[:,:3].T+p[:,3])
            size=np.maximum(hb[1]-hb[0],1)
            result[name]={"head_pixels":size.tolist(),"source_hair_to_head_ratio":((rb[1]-rb[0])/size).tolist(),"model_hair_to_head_ratio":((mb[1]-mb[0])/size).tolist(),"source_offset_head_units":((rb.mean(0)-hb.mean(0))/size).tolist(),"model_offset_head_units":((mb.mean(0)-hb.mean(0))/size).tolist()}
        return result
    lower=lo-span*.3; upper=hi+span*.3
    n=128; spacing=(upper-lower)/(n-1)
    grid=np.stack(np.meshgrid(*[np.linspace(lower[i],upper[i],n) for i in range(3)],indexing="ij"),axis=-1).reshape(-1,3)
    votes=np.zeros(len(grid),np.uint8)
    evidence=[]
    opening_veto=np.zeros(len(grid),bool)
    opening_masks={}
    from mathutils.bvhtree import BVHTree
    head_tree=BVHTree.FromObject(head,bpy.context.evaluated_depsgraph_get())
    for direction,(p,m,rgb) in refs.items():
        radius=max(2,round(min(m.shape)*.015))
        mask=cv2.dilate(m.astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*radius+1,2*radius+1)))>0
        # Preserve internal negative space and reject confident skin/background colors.
        hsv=cv2.cvtColor(rgb,cv2.COLOR_BGR2HSV)
        skin=(hsv[:,:,0]<25)&(hsv[:,:,1]>45)&(hsv[:,:,2]>135)
        blue=(hsv[:,:,0]>85)&(hsv[:,:,0]<140)&(hsv[:,:,1]>65)
        holes=binary_fill_holes(m)&~m
        negative=holes | (m & skin) | (m & blue)
        negative=cv2.erode(negative.astype(np.uint8),np.ones((9,9),np.uint8))>0
        opening_masks[direction]=negative
        # A negative pixel is only a veto in front of the bald surface,
        # not on the hidden rear hair along the same projection ray.
        ray=np.cross(p[0,:3],p[1,:3]); ray/=max(np.linalg.norm(ray),1e-9)
        expected={"front":(0,-1,0),"back":(0,1,0),"left":(-1,0,0),"right":(1,0,0),"front_left":(-1,-1,0),"front_right":(1,-1,0),"back_left":(-1,1,0),"back_right":(1,1,0),"top":(0,0,1),"bottom":(0,0,-1)}.get(direction)
        if expected is not None and np.dot(ray,expected)<0: ray=-ray
        hits=0
        for start in range(0,len(grid),100000):
            end=min(start+100000,len(grid))
            uv=np.rint(grid[start:end]@p[:,:3].T+p[:,3]).astype(int)
            x,y=uv.T; h,w=m.shape
            valid=(x>=0)&(x<w)&(y>=0)&(y<h)
            hit=np.zeros(len(x),bool); hit[valid]=mask[y[valid],x[valid]]
            votes[start:end]+=hit.astype(np.uint8)
            hits+=int(hit.sum())
            if expected is not None and direction not in ("back","top","bottom","back_left","back_right"):
                neg=np.zeros(len(x),bool); neg[valid]=negative[y[valid],x[valid]]
                for idx in np.flatnonzero(neg):
                    point=grid[start+idx]
                    origin=Vector(point+ray*max(span)*3)
                    loc,_,_,_=head_tree.ray_cast(origin,Vector(-ray))
                    if loc is not None and np.dot(point-np.array(loc),ray)>-max(spacing):
                        opening_veto[start+idx]=True
        evidence.append({'direction':direction,'supported_voxels':hits,'tolerance_px':radius})
    strict=int((votes==len(refs)).sum())
    keep=votes>=len(refs)-1
    (out/'hair_hull_cut_audit.json').write_text(json.dumps({'views':evidence,'strict_voxels':strict,'relaxed_voxels':int(keep.sum()),'threshold':len(refs)-1},indent=2))
    volume=keep.reshape((n,)*3)
    labs,count=label(volume)
    if not count: return {"status":"blocked_empty_hull","views":list(refs)}
    sizes=np.bincount(labs.ravel()); sizes[0]=0
    minimum=max(32,int(sizes.max()*.015))
    accepted=np.flatnonzero(sizes>=minimum)
    volume=np.isin(labs,accepted)
    if volume.sum()<n**3*.002: return {'status':'blocked_low_volume','voxels':int(volume.sum()),'views':list(refs)}
    volume=binary_fill_holes(binary_closing(np.pad(volume,2),iterations=1))[2:-2,2:-2,2:-2]
    before_opening=int(volume.sum())
    volume &= ~opening_veto.reshape(volume.shape)
    (out/"hair_opening_audit.json").write_text(json.dumps({"before_voxels":before_opening,"after_voxels":int(volume.sum()),"negative_pixels":{k:int(v.sum()) for k,v in opening_masks.items()},"semantic_verified":False},indent=2))
    field=gaussian_filter(np.pad(volume,1).astype(np.float32),1.15)
    if field.max()<=.5: return {"status":"blocked_thin_hull"}
    v,f,_,_=marching_cubes(field,.5,spacing=tuple(spacing)); v+=lower-spacing
    # Fit the hair stock against fixed source cameras before cavity cutting.
    # Optimize independent world-axis dimensions and translation, never the head.
    from scipy.optimize import minimize
    center=(lo+hi)/2
    samples=[]
    for name,(p,m,rgb) in refs.items():
        h,w=m.shape
        ratio=min(1.,512/max(h,w))
        small=cv2.resize(m.astype(np.uint8),(round(w*ratio),round(h*ratio)),interpolation=cv2.INTER_NEAREST)
        samples.append((name,p*ratio,small>0))
    def transform(q):
        return (v-center)*np.asarray(q[:3])+center+span*np.asarray(q[3:])
    # Use projected occupied surface points with filled triangle silhouettes.
    # Downsample only the optimization raster; final audit remains native resolution.
    def score(q):
        points=transform(q)
        results=[]
        for name,p,mask in samples:
            uv=np.rint(points@p[:,:3].T+p[:,3]).astype(np.int32)
            pred=np.zeros(mask.shape,np.uint8)
            for tri in f:
                cv2.fillConvexPoly(pred,uv[tri],1)
            pred=pred>0
            results.append(float((pred&mask).sum()/max(1,(pred|mask).sum())))
        return results
    initial=np.array([1.,1.,1.,0.,0.,0.])
    baseline=score(initial)
    # Bounded coordinate search, accepting only improved aggregate overlap.
    best_q=initial.copy(); best_scores=baseline
    history=[]
    for step in (.12,.06,.03,.015):
        for axis in range(6):
            for sign in (-1,1):
                trial=best_q.copy(); trial[axis]+=sign*step
                if not (.65<=trial[axis]<=1.15 if axis<3 else abs(trial[axis])<=.15): continue
                result=score(trial)
                if np.mean(result)>np.mean(best_scores)+.0001 and min(result)>=min(baseline)-.01:
                    best_q=trial; best_scores=result
        history.append({"step":step,"parameters":best_q.tolist(),"mean_iou":float(np.mean(best_scores))})
    measurements_before=measure(v)
    v=transform(best_q)
    measurements_after=measure(v)
    measurement_report={"before":measurements_before,"after":measurements_after,"head_world_dimensions":span.tolist(),"registration_verified":False}
    (out/"hair_relative_measurements.json").write_text(json.dumps(measurement_report,indent=2))
    print("HAIR_RELATIVE_MEASUREMENTS:",json.dumps(measurement_report),flush=True)
    print("HAIR_DIMENSION_REGRESSION:",json.dumps({"before":baseline,"after":best_scores,"parameters":best_q.tolist()}),flush=True)
    (out/"hair_dimension_regression.json").write_text(json.dumps({"views":[x[0] for x in samples],"before":baseline,"after":best_scores,"scale_xyz":best_q[:3].tolist(),"translation_head_fraction":best_q[3:].tolist(),"history":history,"registration_verified":False,"target":.95},indent=2))
    mesh=bpy.data.meshes.new("hair_hull_diagnostic"); mesh.from_pydata(v.tolist(),[],f.tolist()); mesh.update()
    ob=bpy.data.objects.new(mesh.name,mesh); bpy.context.collection.objects.link(ob)
    # Normal-weighted source colors, stored as a glTF-compatible color attribute.
    xyz=np.asarray([tuple(x.co) for x in mesh.vertices]); normals=np.asarray([tuple(x.normal) for x in mesh.vertices])
    colors=np.zeros((len(xyz),3)); weights=np.zeros(len(xyz))
    best=np.zeros(len(xyz))
    for p,m,rgb in refs.values():
        direction=np.cross(p[0,:3],p[1,:3]); direction/=max(np.linalg.norm(direction),1e-9)
        uv=np.rint(xyz@p[:,:3].T+p[:,3]).astype(int); x,y=uv.T; h,w=m.shape
        valid=(x>=0)&(x<w)&(y>=0)&(y<h); ids=np.flatnonzero(valid); ids=ids[m[y[ids],x[ids]]]
        hsv=cv2.cvtColor(rgb,cv2.COLOR_BGR2HSV)
        sample=hsv[y[ids],x[ids]]
        ids=ids[~(((sample[:,0]<25)&(sample[:,1]>45)&(sample[:,2]>135))|((sample[:,0]>85)&(sample[:,0]<140)&(sample[:,1]>65)))]
        weight=np.maximum(np.abs(normals[ids]@direction),.01)**8
        # Choose a dominant view rather than averaging opposing textures.
        take=weight>best[ids]; ids=ids[take]; weight=weight[take]
        colors[ids]=rgb[y[ids],x[ids],::-1]/255.*weight[:,None]; weights[ids]=weight; best[ids]=weight
    colors=np.divide(colors,weights[:,None],out=np.full_like(colors,.55),where=weights[:,None]>0)
    scores={}
    for name,(p,m,rgb) in refs.items():
        uv=np.rint(xyz@p[:,:3].T+p[:,3]).astype(np.int32)
        predicted=np.zeros(m.shape,np.uint8)
        for tri in f:
            cv2.fillConvexPoly(predicted,uv[tri],1)
        pred=predicted>0
        overlay=np.zeros((*m.shape,3),np.uint8)
        overlay[m&pred]=(180,180,180)
        overlay[m&~pred]=(0,180,0)
        overlay[pred&~m]=(0,0,230)
        cv2.imwrite(str(out/("hair_overlap_"+name+".jpg")),overlay)
        scores[name]=float((pred&m).sum()/max(1,(pred|m).sum()))
    (out/"hair_hull_projection_audit.json").write_text(json.dumps({"iou":scores,"registration_verified":False},indent=2))
    attr=mesh.color_attributes.new(name="SourceColor",type="FLOAT_COLOR",domain="POINT")
    attr.data.foreach_set("color",np.column_stack((colors,np.ones(len(colors)))).astype(np.float32).ravel())
    mat=bpy.data.materials.new("Hair source projection"); mat.use_nodes=True
    node=mat.node_tree.nodes.new("ShaderNodeVertexColor"); node.layer_name=attr.name
    mat.node_tree.links.new(node.outputs["Color"],mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"]); mesh.materials.append(mat)
    for poly in mesh.polygons: poly.use_smooth=True
    bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True); bpy.context.view_layer.objects.active=ob
    bpy.ops.export_scene.gltf(filepath=str(out/"hair_hull_diagnostic.glb"),export_format="GLB",use_selection=True)
    # Preserve the outer hull checkpoint; subtract the actual bald head on a copy.
    cutter=head.copy(); cutter.data=head.data.copy()
    bpy.context.collection.objects.link(cutter)
    cutter.matrix_world=head.matrix_world.copy()
    from mathutils.bvhtree import BVHTree
    import bmesh
    bm=bmesh.new(); bm.from_mesh(cutter.data)
    closed=all(e.is_manifold for e in bm.edges)
    bm.free()
    # Retry with progressively inset copies; preserve the original head and outer hair.
    center=(lo+hi)/2
    inv=cutter.matrix_world.inverted()
    cavity={"status":"blocked_nonmanifold_head"}
    if closed:
        original_coords=[vert.co.copy() for vert in cutter.data.vertices]
        for inset in (.025,.05,.10,.15,.20,.30,.40):
            for vert,base in zip(cutter.data.vertices,original_coords):
                q=np.asarray(tuple(cutter.matrix_world@base))
                vert.co=inv@Vector(center+(q-center)*(1-inset))
            cutter.data.update()
            bpy.context.view_layer.update()
            hollow=ob.copy(); hollow.data=ob.data.copy()
            bpy.context.collection.objects.link(hollow)
            bpy.ops.object.select_all(action="DESELECT")
            hollow.select_set(True); bpy.context.view_layer.objects.active=hollow
            mod=hollow.modifiers.new("Bald head cavity","BOOLEAN")
            mod.operation="DIFFERENCE"; mod.solver="EXACT"; mod.object=cutter
            try:
                bpy.ops.object.modifier_apply(modifier=mod.name)
                if not len(hollow.data.polygons): raise ValueError("empty cavity result")
                # Protect the original exterior in every calibrated view.
                hollow.data.calc_loop_triangles()
                hxyz=np.asarray([tuple(hollow.matrix_world@vv.co) for vv in hollow.data.vertices])
                hf=np.asarray([tuple(tri.vertices) for tri in hollow.data.loop_triangles])
                losses={}
                for name,(p,m,rgb) in refs.items():
                    before=np.zeros(m.shape,np.uint8); after=np.zeros_like(before)
                    a=np.rint(xyz@p[:,:3].T+p[:,3]).astype(np.int32)
                    b=np.rint(hxyz@p[:,:3].T+p[:,3]).astype(np.int32)
                    for tri in f: cv2.fillConvexPoly(before,a[tri],1)
                    for tri in hf: cv2.fillConvexPoly(after,b[tri],1)
                    lost=(before>0)&(after==0)
                    losses[name]={"pixels":int(lost.sum()),"fraction":float(lost.sum()/max(1,before.sum()))}
                (out/"hair_cavity_protection.json").write_text(json.dumps({"inset_fraction":inset,"losses":losses},indent=2))
                if any(x["fraction"]>.001 for x in losses.values()):
                    raise ValueError("exterior silhouette loss; retain original hull")
                # Require a genuine volume reduction, not a no-op Boolean.
                def mesh_volume(obj):
                    bm=bmesh.new(); bm.from_mesh(obj.data)
                    value=abs(bm.calc_volume(signed=True)); bm.free()
                    return value
                original_volume=mesh_volume(ob)
                cut_volume=mesh_volume(hollow)
                if not 0 < cut_volume < original_volume*.999:
                    raise ValueError("Boolean did not remove measurable volume")
                bpy.ops.export_scene.gltf(filepath=str(out/"hair_hollow_diagnostic.glb"),export_format="GLB",use_selection=True)
                head.select_set(True)
                bpy.ops.export_scene.gltf(filepath=str(out/"hair_head_assy.glb"),export_format="GLB",use_selection=True)
                head.select_set(False)
                cavity={"status":"diagnostic_only","faces":len(hollow.data.polygons),"inset_fraction":inset,"removed_volume":original_volume-cut_volume}
                break
            except Exception as exc:
                cavity={"status":"blocked_boolean","error":str(exc)}
            finally:
                bpy.data.objects.remove(hollow,do_unlink=True)
    bpy.data.objects.remove(cutter,do_unlink=True)
    (out/"hair_cavity_audit.json").write_text(json.dumps(cavity,indent=2))
    if cavity["status"]!="diagnostic_only":
        raise RuntimeError("Hair cavity failed: "+json.dumps(cavity))
    bpy.data.objects.remove(ob,do_unlink=True)
    return {"status":"diagnostic_only","views":list(refs),"registration_verified":False,"vertices":len(v),"faces":len(f)}
