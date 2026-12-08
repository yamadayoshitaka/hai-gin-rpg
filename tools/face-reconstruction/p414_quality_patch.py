"""P414: source-visible side fit, measured neck envelope and neutral texture diagnostics.
Run only after p413_anatomy_adapter.py in isolated checkout."""
from pathlib import Path
import py_compile
p=Path("tools/face-reconstruction/p392_anatomical_fit.py")
s=p.read_text()
def replace(old,new):
    global s
    assert s.count(old)==1,(old[:120],s.count(old))
    s=s.replace(old,new,1)
def section(start,end,new):
    global s
    assert s.count(start)==1 and s.count(end)==1,(start,end)
    a=s.index(start);b=s.index(end,a)
    s=s[:a]+new+s[b:]
replace('A={"revision":"P379"','A={"revision":"P414"')
# Do not infer a camera yaw from the occluded half of a predicted face.
# The input is a nominal orthographic profile, not a calibrated camera.
section('        # Near-side landmarks are weighted;', '    # Solve dense horizontal landmark coordinates', '''        # Fixed nominal profile; calibrate scale/translation using only
        # visible midline and near-side observations. Hold out separate points.
        # Far-side inferred points must not participate in this fit or solve.
        near=[263,362,374,386,291] if nominal>0 else [33,133,145,159,61]
        train=np.array([1,4,19,152,168]+near[:2],int)
        hold=np.array([6,197,199]+near[2:],int)
        stable=np.unique(np.r_[train,hold])
        weight=np.zeros(468,float);weight[stable]=.55
        weight[train]=1.0
        base=project(T,nominal)
        def residual(x):
            pred=base*x[0]+x[1:3]
            return (pred[train]-P[train]).ravel()
        fit=least_squares(residual,[1,0,0],bounds=([.75,-.16,-.16],[1.25,.16,.16]),loss="soft_l1",f_scale=.025,max_nfev=80)
        x=np.r_[nominal,fit.x]
        pred=base*x[1]+x[2:4]
        err=np.linalg.norm(pred-P,axis=1)
        error=float(np.median(err[train]));hold_error=float(np.median(err[hold]))
        accepted=bool(fit.success and error<=.075 and hold_error<=.075 and np.max(err[hold])<=.15)
        camera_fit[n]={"angle":float(nominal),"scale":float(x[1]),"translation":x[2:].tolist(),"median_stable_error":error,"holdout_median_error":hold_error,"holdout_max_error":float(np.max(err[hold])),"used":accepted,"detector_occlusion_inferred":True,"nominal_profile_not_independently_calibrated":True,"train_indices":train.tolist(),"held_out_indices":hold.tolist(),"excluded_landmark_count":468-len(stable)}
        if accepted:obs[n]=(P,x,weight)
''')
# Source-constrained neck envelope, smooth transition extending above the
# previous narrow lower band. No changes above the measured chin.
section('    cutoff=max(.09,chinZ-.05);blend=', '    best_score=score(best)[0]', '''    # Smooth measured width/center fields before applying the lower-neck
    # cross-section constraint. Avoid abrupt deformation at one height.
    def smooth_rows(n,k):
        return np.interp(t,ix,ndi.gaussian_filter1d(views[n][k],9.0))
    xl,xr=smooth_rows("front","left"),smooth_rows("front","right")
    yl=(smooth_rows("left90","left")-smooth_rows("right90","right"))/2
    yr=(smooth_rows("left90","right")-smooth_rows("right90","left"))/2
    xm,ym=(xl+xr)/2,(yl+yr)/2
    rx=np.maximum(.012,(xr-xl)/2);ry=np.maximum(.012,(yr-yl)/2)
    phi=np.arctan2((best[:,1]-ym)/ry,(best[:,0]-xm)/rx)
    nx=xm+rx*np.cos(phi);ny=ym+ry*np.sin(phi)
    cutoff=max(.075,chinZ-.022);lower=max(.025,cutoff*.42)
    blend=np.clip((cutoff-z)/max(.025,cutoff-lower),0,1);blend=blend*blend*(3-2*blend)
    # Candidate comparison against same four observed contours; preserve
    # existing reference tolerance and topology if correction worsens fit.
    neck_base=best.copy();base_profile=profile_score(neck_base)
    best_neck=neck_base.copy();best_neck_strength=0.;best_neck_score=-1.
    trials=[]
    for strength in (.45,.70,1.0):
        b=blend*strength;candidate=neck_base.copy()
        candidate[:,0]=(1-b)*neck_base[:,0]+b*nx
        candidate[:,1]=(1-b)*neck_base[:,1]+b*ny
        pp=profile_score(candidate);flips,area=distortion(candidate)
        eligible=bool(all(pp[n]>=base_profile[n]-.015 for n in pp) and flips<.02 and area<1.3)
        value=float(np.mean(list(pp.values())))
        trials.append({"strength":strength,"profile":pp,"normal_flip_fraction":flips,"area_log_strain_p95":area,"eligible":eligible})
        # Prefer stronger smoothing when silhouette is within the protected
        # band; actual final render still decides geometry acceptance.
        if eligible and value+.01*strength>best_neck_score:
            best_neck=candidate;best_neck_strength=strength;best_neck_score=value+.01*strength
    best=best_neck
    A["neck_surface_fit"]={"source":"smoothed native front and both side widths by height","upper_blend_z":float(cutoff),"lower_full_blend_z":float(lower),"vertices_adjusted":int(np.sum(blend>0)) if best_neck_strength else 0,"selected_strength":best_neck_strength,"baseline_profile":base_profile,"trials":trials,"not_independent_depth_measurement":True}
''')
replace('skin=material("Projected original skin",(.62,.45,.39));head=mesh("Character_fitted_anatomy",best,F,skin)', 'skin=material("Projected original skin",(.62,.45,.39));bs=skin.node_tree.nodes.get("Principled BSDF");bs.inputs["Roughness"].default_value=.65;bs.inputs["Specular IOR Level"].default_value=.25;head=mesh("Character_fitted_anatomy",best,F,skin)')
replace('scene.display.shading.color_type=kind;scene.display.shading.single_color=(.65,.50,.43)', 'scene.display.shading.color_type=kind;scene.display.shading.single_color=(.65,.50,.43)\n        scene.display.shading.show_specular_highlight=False\n        scene.display.shading.light="FLAT" if kind=="MATERIAL" or name.startswith("albedo_") else "STUDIO"')
replace('    # Separate rendered silhouette evaluation, not a color score that could', '''    # Compare texture without double illumination, independent of clay review.
    albedo=[]
    for n,a in (("front",0),("left90",90),("back",180),("right90",270)):
        render(a,0,"albedo_"+n+".jpg","TEXTURE")
        albedo.append((Image.open(O/("albedo_"+n+".jpg")),n+" flat albedo review"))
    montage(albedo,O/"albedo_review.jpg")
    A["p414_texture_diagnostics"]={"native_reference_preserved":True,"native_detail_recovered":False,"flat_albedo_review":True,"lit_and_clay_review":True}
    # Separate rendered silhouette evaluation, not a color score that could''')
# Retain old gate criteria plus stricter side held-out check, do not claim final release.
replace('and len(obs)>=1)', 'and len(obs)==2)')
replace('A["status"]="review_only";A["render_count"]=31','A["status"]="review_only";A["render_count"]=33')
replace('    if not A["geometry_gate"]:raise RuntimeError("anatomical geometry quality gate failed; inspect actual review artifacts")', '''    A["p414_quality_contract"]={"geometry_gate_only":True,"final_quality_pass":False,"camera_angles_nominal":True,"top_bottom_fit_pending":True,"independent_parts_pending":True,"texture_visual_review_pending":True}
    save()
    print("P414_DIAGNOSTICS="+json.dumps({"camera_fit":A["camera_fit"],"silhouette_iou":metrics,"neck_fit":A["neck_surface_fit"],"geometry_gate":A["geometry_gate"]},allow_nan=False),flush=True)
    if not A["geometry_gate"]:raise RuntimeError("anatomical geometry quality gate failed; inspect actual review artifacts")''')
p.write_text(s);py_compile.compile(str(p),doraise=True)
print("P414 isolated quality patch compiled")
