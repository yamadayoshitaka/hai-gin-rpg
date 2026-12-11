"""P563: Asshi source-driven jaw and fringe corrections for P562.
Apply only in the isolated build checkout. Do not change Lucia baseline.
"""
from pathlib import Path
import ast
ROOT=Path(__file__).resolve().parent
def change(s,a,b):
    assert s.count(a)==1,("P563 adapter anchor",a[:90],s.count(a))
    return s.replace(a,b,1)
def save(name,s):
    ast.parse(s);(ROOT/name).write_text(s)

# Add the observed front face oval and eyebrow/eye landmarks to the source
# profile. Retain the existing original images and detector provenance.
s=(ROOT/"p562_source_adapter.py").read_text()
s=change(s,'    assert .5<profile["crown_chin_ratio"]<1.1,"unreasonable crown-chin ratio"',
'''    jaw=transform(f[[234,93,132,58,172,136,150,149,176,148,152,377,400,378,379,365,397,288,361,323,454]],cams["front"])
    jaw=np.column_stack((jaw[:,0]/383*1.1-.55,.05-jaw[:,1]/383*1.1))
    profile["jawline_xz"]=jaw.tolist()
    profile["chin_xz"]=jaw[10].tolist()
    brow=transform(f[[70,63,105,66,107,336,296,334,293,300]],cams["front"])
    profile["brow_xz"]=np.column_stack((brow[:,0]/383*1.1-.55,.05-brow[:,1]/383*1.1)).tolist()
    assert .5<profile["crown_chin_ratio"]<1.1,"unreasonable crown-chin ratio"''')
s=change(s,'        hviews[n]={"hair_bbox_review_px":hb,"landmarks_review_px":anchors,"observed":True}',
'''        hviews[n]={"hair_bbox_review_px":hb,"landmarks_review_px":anchors,"observed":True}
        if n=="front":
            # Crown-connected dark material only. Exclude eyes, eyebrows,
            # beard and clothes from the frontal hair registration.
            eye_y=float(np.min(p[[159,160,158,386,385,387],1]))
            eye_x=sorted([float(p[[33,133],0].mean()),float(p[[362,263],0].mean())])
            span=eye_x[1]-eye_x[0];assert span>10
            xx=np.arange(region.shape[1])[None,:];yy=np.arange(region.shape[0])[:,None]
            central=(xx>eye_x[0]-.38*span)&(xx<eye_x[1]+.38*span)
            region &= ~(central & (yy>=eye_y-.055*span))
            # Remove unrelated blobs; preserve the actual crown-connected
            # component, not separate dark eyebrow/eyelash pixels.
            lab,num=ndi.label(region);sizes=np.bincount(lab.ravel());sizes[0]=0
            crown=lab[:max(1,int(y0+.28*hh))]
            roots=np.bincount(crown.ravel(),minlength=len(sizes));roots[0]=0
            keep=(roots>=100)&(sizes>=max(1000,sizes.max()*.025));keep[0]=False
            assert keep.any(),"no crown-connected hair in assembly source"
            region=keep[lab];hb=box(region)
            # Small reduced mask is used only for projection guard. The
            # original detection remains at the actual 4K working size.
            mpth=out/"front_assembly_hair_mask.png"
            Image.fromarray(np.uint8(region)*255).save(mpth)
            hviews[n].update(hair_bbox_review_px=hb,front_hair_mask=str(mpth.resolve()),front_eye_clearance_source_px=float(eye_y-.055*span))''')
s=change(s,'"source_estimated":True}\n    dump(asset/"hair-source-v2/assembly_registration.json",cfg)','"source_estimated":True,"front_eye_visibility_required":True}\n    dump(asset/"hair-source-v2/assembly_registration.json",cfg)')
save("p562_source_adapter.py",s)

# Reuse generated P562 consumers and add localized corrections only.
s=(ROOT/"p562_head.py").read_text()
s=change(s,'field=ndi.gaussian_filter(field,1.25)',
'''# Preserve the actual observed front jawline and the sagittal chin-to-neck
# depth transition. Remove only anterior stock below the mandibular curve.
jaw_fix=None
if profile and profile.get("jawline_xz"):
    jp=np.asarray(profile["jawline_xz"],float);cp=np.asarray(profile["chin_xz"],float)
    order=np.argsort(jp[:,0]);jx,jz=jp[order].T
    jx,ii=np.unique(jx,return_index=True);jz=jz[ii]
    chin_z=float(cp[1]);chin_y=float(np.interp(chin_z,zrow,yf))
    measured_neck=float(np.interp(max(-.98,chin_z-.10*H),zrow,yf))
    # A minimum small recessed transition is an explicit inferred anatomical
    # prior if the reference neck silhouette is flat; never move the chin tip.
    neck_y=max(measured_neck,chin_y+.045*H)
    jcurve=np.interp(ax[0],jx,jz)
    margin=.025*H
    lateral=np.clip((ax[0]-jx[0]+margin)/margin,0,1)*np.clip((jx[-1]+margin-ax[0])/margin,0,1)
    removed=0
    for k,zv in enumerate(zrow):
        if zv>chin_z+.26*H or zv<chin_z-.23*H:continue
        blend=np.clip((jcurve-zv)/(.085*H),0,1)
        blend=blend*blend*(3-2*blend)*lateral
        # Use source neck contour and taper back to the existing stock.
        blend*=np.clip((zv-(chin_z-.23*H))/(.065*H),0,1)
        lim=yf[k]+np.maximum(neck_y-yf[k],0.)*blend
        orig=field[:,:,k].copy()
        active=blend[:,None]>.001
        tool=yy-lim[:,None]
        field[:,:,k]=np.where(active,np.minimum(orig,tool),orig)
        removed+=int(np.count_nonzero((orig>0)&(field[:,:,k]<=0)))
    jaw_fix={"removed_anterior_voxels":removed,"source_chin_z":chin_z,"observed_neck_y":measured_neck,"target_neck_y":neck_y,"prior_used":bool(neck_y>measured_neck+1e-6),"front_jawline_points":len(jp)}
    (O/"P563_jaw_audit.json").write_text(json.dumps(jaw_fix,indent=2))
field=ndi.gaussian_filter(field,1.25)''')
s=change(s,'    face*=np.clip((zz+.85)/.045,0,1)',
'''    if profile and profile.get("jawline_xz"):
        # Preserve chin color down to the measured facial boundary, then
        # blend over a broad neck band instead of a fixed horizontal strip.
        jproj=np.interp(x,jx,jz)
        face*=np.clip((zz-jproj+.075*H)/(.10*H),0,1)
    else:
        face*=np.clip((zz+.85)/.045,0,1)''')
save("p562_head.py",s)

s=(ROOT/"p562_hair.py").read_text()
s=change(s,'    scale=target_width/source_width',
'''    scale=target_width/source_width
    if n=="front" and cfg.get("front_eye_visibility_required"):
        # Match both measured extents with one isotropic scale. Do not
        # stretch the front hair to the bounding width and ignore its height.
        scale=min(scale,target_height/source_height)''')
s=change(s,'    registration[n]={"method":mode,',
'''    if n=="front" and cfg.get("front_eye_visibility_required"):
        # Keep the registered crown top but constrain the lower fringe using
        # the actual eyes and the independent assembly source mask.
        fm=np.asarray(Image.open(ref["front_hair_mask"]).convert("L"))>=128
        fac=min(1.,1024/max(fm.shape))
        fm=cv2.resize(fm.astype(np.uint8),None,fx=fac,fy=fac,interpolation=cv2.INTER_NEAREST)>0
        fsdf=(ndi.distance_transform_edt(fm)-ndi.distance_transform_edt(~fm)).astype(np.float32)
        front_assembly_guard={"sdf":fsdf,"factor":fac,"scale":ref_scale,"origin":origin}
    registration[n]={"method":mode,''')
s=change(s,'face_guard=protect_source_face(field,ax,V,[eyeL,eyeR],H,step)',
'''face_guard=protect_source_face(field,ax,V,[eyeL,eyeR],H,step)
if cfg.get("front_eye_visibility_required"):
    g=front_assembly_guard
    ec=np.mean([eyeL,eyeR],axis=0)
    span=abs(float(eyeR[0]-eyeL[0]))
    assert span>.01 and g["origin"] is not None
    eyes_all=np.concatenate([mesh_arrays([o])[0] for o in head if "eyeball_" in o.name.lower()])
    eye_top=float(eyes_all[:,2].max())
    # Keep a clearance above the actual eye apertures in the central
    # forehead zone; taper to unmodified temple and ear hair.
    xa=ax[0];ya=ax[1]
    xdist=np.abs(xa-ec[0])
    central=np.clip((span*.94-xdist)/max(.16*span,step),0,1)
    central=central*central*(3-2*central)
    cutoff=eye_top+.018*H
    front_depth=ya<ec[1]+.025*H
    px=(xa-g["origin"][0])/g["scale"]*g["factor"]
    removed=0
    for k,zv in enumerate(ax[2]):
        if zv>cutoff+.16*H or zv<ec[2]-.20*H:continue
        py=(g["origin"][1]-zv)/g["scale"]*g["factor"]
        src=ndi.map_coordinates(g["sdf"],[np.full_like(px,py),px],order=1,mode="constant",cval=-100,prefilter=False)
        # Source has no hair here: remove frontal material in front of
        # facial anatomy, while retaining independently supported rear hair.
        deny_source=(src<-1.5)&(central>.03)
        # Explicit user requirement: eyes cannot be hidden by fringe.
        deny_eye=(zv<cutoff)&(central>.45)
        bad=(deny_source|deny_eye)[:,None]&front_depth[None,:]
        slab=field[:,:,k]
        removed+=int(np.count_nonzero(bad&(slab>0)))
        slab[bad]=np.minimum(slab[bad],-step)
    face_guard["P563_eye_clearance"]={"removed_voxels":removed,"cutoff_z":cutoff,"front_source_mask_used":True,"temple_and_rear_preserved":True}
    (O/"P563_fringe_audit.json").write_text(json.dumps(face_guard["P563_eye_clearance"],indent=2))''')
save("p562_hair.py",s)

# Evaluate actual skinned assembly eye visibility, not merely the input mask.
s=(ROOT/"p528_hair_assy.py").read_text()
s=change(s,'checks={}\nfor frame in (1,11,21,31,41,61):',
'''def eye_visibility():
    dg=bpy.context.evaluated_depsgraph_get()
    def tree(obs):
        pp=[];ff=[];off=0
        for o in obs:
            e=o.evaluated_get(dg);me=e.to_mesh()
            try:
                pp.extend(e.matrix_world@v.co for v in me.vertices)
                ff.extend(tuple(off+i for i in p.vertices) for p in me.polygons)
                off+=len(me.vertices)
            finally:e.to_mesh_clear()
        return BVHTree.FromPolygons(pp,ff,all_triangles=False)
    eyes=[o for o in head if "eyeball_" in o.name.lower()]
    assert len(eyes)>=2,"eye parts missing"
    et=tree(eyes);ht=tree(head);hairtree=tree(hair)
    p=np.concatenate([points(o) for o in eyes]);lo,hi=p.min(0),p.max(0)
    samples=0;blocked=0
    for z in np.linspace(lo[2],hi[2],32):
        for x in np.linspace(lo[0],hi[0],96):
            origin=Vector((float(x),float(lo[1]-2),float(z)));d=Vector((0,1,0))
            e,_,_,ed=et.ray_cast(origin,d,4);h,_,_,hd=ht.ray_cast(origin,d,4)
            if e is None or (h is not None and hd<ed-.0008):continue
            samples+=1
            q,_,_,qd=hairtree.ray_cast(origin,d,4)
            blocked+=int(q is not None and qd<ed-.0008)
    return {"visible_eye_samples_without_hair":samples,"hair_blocked_samples":blocked,"occlusion_fraction":blocked/max(1,samples),"pass":bool(samples>=20 and blocked/max(1,samples)<=.02)}
checks={};eye_checks={}
for frame in (1,11,21,31,41,61):''')
s=change(s,'scene.frame_set(frame);bpy.context.view_layer.update();checks[str(frame)]=collision()','scene.frame_set(frame);bpy.context.view_layer.update();checks[str(frame)]=collision();eye_checks[str(frame)]=eye_visibility()')
s=change(s,'scene.frame_set(1);bpy.context.view_layer.update()\nbpy.ops.object.select_all(action="DESELECT")',
'''(O/"P563_eye_visibility_audit.json").write_text(json.dumps({"frames":eye_checks,"pass":all(q["pass"] for q in eye_checks.values()),"review_only":True},indent=2))
scene.frame_set(1);bpy.context.view_layer.update()
bpy.ops.object.select_all(action="DESELECT")''')
save("p528_hair_assy.py",s)
print("P563_JAW_FRINGE_ADAPTER_READY",flush=True)
