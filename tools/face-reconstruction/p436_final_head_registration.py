"""P436: measure the final face checkpoint, not the pre-face normalized head.
Use its evaluated world-space mesh to calibrate the native source cameras.
No source image changes; no release or hair quality gate relaxation."""
from pathlib import Path
import py_compile
p=Path("tools/face-reconstruction/p417_groom_trial.py")
s=p.read_text()
def replace(old,new):
    global s
    assert s.count(old)==1,(old[:140],s.count(old))
    s=s.replace(old,new,1)
replace('    views={};pics=[];polar={}', '''    # Re-measure the actual post-face mesh at the neutral frame.
    # All geometry and source calibration use the same world-space axes.
    import cv2
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    eo=skin.evaluated_get(dg);me=eo.to_mesh()
    try:
        me.calc_loop_triangles()
        measured=np.array([tuple(eo.matrix_world@v.co) for v in me.vertices],float)
        triangles=np.array([tuple(t.vertices) for t in me.loop_triangles],int)
    finally:eo.to_mesh_clear()
    assert len(measured)>100 and len(triangles)>100 and np.isfinite(measured).all()
    head=measured
    neutral=tree_for([skin],True)
    R=320;W=1.4;CZ=.55
    A["p436_final_head_measurement"]={"frame":int(scene.frame_current),"mesh":skin.name,"checkpoint_sha256":hashlib.sha256((F/"complete_candidate_INCOMPLETE.blend").read_bytes()).hexdigest(),"vertex_count":len(measured),"world_min":measured.min(axis=0).tolist(),"world_max":measured.max(axis=0).tolist(),"world_height":float(np.ptp(measured[:,2])),"views":{},"polar":{},"local_surface_depth_used":True}
    def raster_projection(u,v):
        pts=np.rint(np.column_stack((R/2+u*R/W,R/2-v*R/W))).astype(np.int32)
        m=np.zeros((R,R),np.uint8)
        for tri in pts[triangles]:cv2.fillConvexPoly(m,tri,1)
        return m.astype(bool)
    def fit_projection(n,raw,actual,initial,polar_mode=False):
        # initial=(pixels/world x,pixels/world y,source x at world origin,
        # source y at camera vertical origin). The actual mesh is fixed.
        raw=np.uint8(raw)*255
        srcim=Image.fromarray(raw)
        a=np.asarray(initial,float)
        def reference(q):
            sx,sy,cx,cy=q;kx=W*sx/R;ky=W*sy/R
            return np.asarray(srcim.transform((R,R),Image.Transform.AFFINE,(kx,0,cx-kx*R/2,0,ky,cy-ky*R/2),Image.Resampling.NEAREST))>127
        def score(q):
            ref=reference(q);inter=actual&ref;union=actual|ref
            full=float(inter.sum()/max(1,union.sum()))
            # Upper head is more relevant to hair attachment than neck.
            # Keep full-head overlap as a simultaneous guard.
            if polar_mode:return full,full
            upper=np.arange(R)[:,None]<R/2+(.55-.36)*R/W
            upper_iou=float((inter&upper).sum()/max(1,(union&upper).sum()))
            return full,upper_iou
        def obj(q):
            f,u=score(q);return .45*f+.55*u
        baseline=score(a);best=a.copy();bestval=obj(a)
        lo=a+np.array([-.15*a[0],-.15*a[1],-.10*a[0],-.10*a[1]])
        hi=a+np.array([ .15*a[0], .15*a[1], .10*a[0], .10*a[1]])
        # Multiresolution search, one shared scale in horizontal views.
        # Limit calibration to plausible camera framing, not local warps.
        for scale in (.04,.02,.01,.004,.002):
            delta=np.array([a[0]*scale,a[1]*scale,a[0]*scale,a[1]*scale])
            directions=[(1,1,0,0),(0,0,1,0),(0,0,0,1)]
            if polar_mode:directions=[(1,0,0,0),(0,1,0,0),(0,0,1,0),(0,0,0,1)]
            for _ in range(8):
                old=bestval;origin=best.copy()
                for d in directions:
                    for sign in (-1,1):
                        q=np.clip(origin+sign*delta*np.array(d),lo,hi)
                        f,u=score(q);v=.45*f+.55*u
                        if f>=baseline[0]-.002 and u>=baseline[1]-.002 and v>bestval+.00002:
                            best=q;bestval=v
                if bestval<=old+.00002:break
        after=score(best);ref=reference(best)
        # Save measured residual per height station without treating them
        # as observed 3-D depth or forcing the mesh to fit the image.
        stations=[]
        for row in range(0,R,4):
            x=np.flatnonzero(actual[row]);y=np.flatnonzero(ref[row])
            if len(x) and len(y):
                stations.append({"camera_vertical":float((R/2-row)*W/R),"actual_left":float((x[0]-R/2)*W/R),"actual_right":float((x[-1]-R/2)*W/R),"reference_left":float((y[0]-R/2)*W/R),"reference_right":float((y[-1]-R/2)*W/R)})
        def extent(m):
            yy,xx=np.where(m)
            return [int(xx.min()),int(yy.min()),int(xx.max()),int(yy.max())] if len(xx) else None
        record={"before":{"full_iou":baseline[0],"upper_iou":baseline[1],"parameters":a.tolist(),"source_projection_bbox":extent(reference(a))},"after":{"full_iou":after[0],"upper_iou":after[1],"parameters":best.tolist(),"source_projection_bbox":extent(ref)},"actual_mesh_projection_bbox":extent(actual),"scale_ratio":(best[:2]/a[:2]).tolist(),"translation_px":(best[2:]-a[2:]).tolist(),"stations":stations,"inferred_camera_fit":True,"source_pixels_unchanged":True}
        diag=np.zeros((R,R,3),np.uint8);diag[actual&ref]=[185,185,185];diag[ref&~actual]=[255,65,65];diag[actual&~ref]=[65,155,255]
        return best,record,Image.fromarray(diag)
    calibration_pics=[]
    views={};pics=[];polar={}''')
replace('gm=reviewed_groom_mask(groom,n);q=src["prepare"](Image.fromarray(bald),"bald");h=float(q["bottom"]-q["top"]);cx=float(calibrated[n]);top=float(q["top"])', '''gm=reviewed_groom_mask(groom,n);q=src["prepare"](Image.fromarray(bald),"bald");h=float(q["bottom"]-q["top"]);cx=float(calibrated[n]);top=float(q["top"])
        rad=math.radians(angle);axis0=np.array([math.cos(rad),math.sin(rad),0.])
        actual=raster_projection(measured@axis0,measured[:,2]-CZ)
        old_h=h;old_top=top
        fit,record,diag=fit_projection(n,q["mask"],actual,[h,h,cx,top+(1-CZ)*h])
        h=float(fit[0]);cx=float(fit[2]);top=float(fit[3]-(1-CZ)*h)
        record.update({"old_native_head_height_px":old_h,"new_pixels_per_world_height":h,"old_top_px":old_top,"new_world_z1_px":top,"world_height":float(np.ptp(measured[:,2]))})
        A["p436_final_head_measurement"]["views"][n]=record
        calibration_pics.append((diag,n+" final head %.1f%% -> %.1f%%"%(record["before"]["full_iou"]*100,record["after"]["full_iou"]*100)))''')
replace('        envelope=ndi.binary_fill_holes(ndi.binary_closing(pm,iterations=3))', '''        actual=raster_projection(measured[:,0],sign*measured[:,1])
        fit,record,diag=fit_projection(n,bm,actual,[sx,sy,cx,cy],True)
        sx,sy,cx,cy=map(float,fit)
        A["p436_final_head_measurement"]["polar"][n]=record
        calibration_pics.append((diag,n+" final head polar %.1f%% -> %.1f%%"%(record["before"]["full_iou"]*100,record["after"]["full_iou"]*100)))
        envelope=ndi.binary_fill_holes(ndi.binary_closing(pm,iterations=3))''')
replace('    montage(pics,"hair_registration_review.jpg");stage("source_registration")', '''    montage(calibration_pics,"p436_final_head_calibration.jpg",cols=3,cell=360)
    A["p436_final_head_measurement"]["limitations"]=["Fits source camera framing to final evaluated mesh, not a measured physical camera.","Local residuals are reported; no independently observed oblique source.","Original hair and bald source pixels remain unchanged."]
    (O/"p436_final_head_measurement.json").write_text(json.dumps(A["p436_final_head_measurement"],indent=2,allow_nan=False))
    print("P436_HEAD_CALIBRATION="+json.dumps({k:{"before":v["before"],"after":v["after"],"scale_ratio":v["scale_ratio"],"translation_px":v["translation_px"]} for k,v in A["p436_final_head_measurement"]["views"].items()}),flush=True)
    montage(pics,"hair_registration_review.jpg");stage("source_registration")''')
p.write_text(s);py_compile.compile(str(p),doraise=True)
print("P436 final evaluated head reprojection calibration installed")
