"""P380 experimental full-head assembly from the single existing character sheet.
All geometry creation, mesh splitting, UV and shape-key work executes in Blender.
Source evidence, inferred geometry and failed checks remain distinct.
"""
import bpy,bmesh,math,os,json,runpy,traceback,subprocess,tempfile
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageOps
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path("work/p383");O.mkdir(parents=True,exist_ok=True)
P=Path("work/p379");N=Path("work/p360/native")
A={"revision":"P383","status":"failure","releaseApproved":False,"quality_pass":False,"parts":{},"stages":{},"errors":[]}
def save(): (O/"audit.json").write_text(json.dumps(A,indent=2,allow_nan=False))
def stage(name):A["stages"][name]="done";save()
def material(name,col):
    m=bpy.data.materials.new(name);m.diffuse_color=(*col,1);m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF");p.inputs["Base Color"].default_value=(*col,1);p.inputs["Roughness"].default_value=.65
    return m
def mesh(name,verts,faces,mat=None):
    m=bpy.data.meshes.new(name);m.from_pydata(np.asarray(verts).tolist(),[],faces);m.update()
    o=bpy.data.objects.new(name,m);bpy.context.collection.objects.link(o)
    if mat:m.materials.append(mat)
    for p in m.polygons:p.use_smooth=True
    return o
def montage(items,name,cols=4,cell=320):
    if not items:return
    im=Image.new("RGB",(cols*cell,math.ceil(len(items)/cols)*(cell+24)),(32,32,35));d=ImageDraw.Draw(im)
    for i,(p,label) in enumerate(items):
        p=ImageOps.contain(p.convert("RGB"),(cell-4,cell-4));x=i%cols*cell;y=i//cols*(cell+24)
        im.paste(p,(x+(cell-p.width)//2,y+(cell-p.height)//2));d.text((x+4,y+cell+3),label,fill="white")
    im.save(O/name,quality=95)
def export(name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in bpy.context.scene.objects:
        if o.type in ("MESH","ARMATURE") and o.name.startswith("Character_"):o.select_set(True)
    bpy.ops.wm.save_as_mainfile(filepath=str((O/(name+".blend")).resolve()),copy=True,compress=True)
    bpy.ops.export_scene.gltf(filepath=str((O/(name+".glb")).resolve()),export_format="GLB",use_selection=True,export_morph=True,export_animations=True)
def main():
    source=P/"anatomical_head_INCOMPLETE.blend";assert source.is_file(),"P379 base export missing"
    base=json.loads((P/"audit.json").read_text());A["base_geometry_gate"]=base.get("geometry_gate",False);A["base_render_metrics"]=base.get("actual_render_silhouettes",{})
    bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
    head=bpy.data.objects.get("Character_head") or bpy.data.objects.get("Character_UNSPLIT_REVIEW");neck=bpy.data.objects.get("Character_neck")
    assert head and neck,"separated head/neck required"
    subprocess.run([os.environ["LANDMARK_PYTHON"],"tools/face-reconstruction/p380_detect_actions.py",str(N),str(O)],check=True,timeout=240)
    D=json.loads((O/"action_source_landmarks.json").read_text())
    src=runpy.run_path("tools/face-reconstruction/p372_common_input.py",run_name="p380_source")
    views={}
    for n,a in src["ANGLES"].items():
        q=src["prepare"](Image.open(N/("bald_"+n+".png")),"bald")
        views[n]={"q":q,"a":a,"h":q["bottom"]-q["top"],"cx":float(np.median(q["center"][145:365]))}
    v=views["front"];h=v["h"];cx=v["cx"];top=v["q"]["top"]
    lm=np.array(D["bald_front"]["points"],float);target=np.stack(((lm[:,0]-cx)/h,1-(lm[:,1]-top)/h),axis=1)
    A["input"]={"file":os.environ["FACE_SHEET"],"native_front_size":D["bald_front"]["size"],"source_only":True,"image_generation_api_calls":0}
    # Record native observations and the normalized geometric constraints.
    # Upsampled coordinates are never counted as newly observed detail.
    dims={"units":"native pixels and normalized bald head height","bald":{},"hair":{},"mouth":{},"features":{}}
    def bounds(p):
        p=np.asarray(p,float);return {"min":p.min(axis=0).tolist(),"max":p.max(axis=0).tolist(),"width":float(np.ptp(p[:,0])),"height":float(np.ptp(p[:,1]))}
    for n,v0 in views.items():
        q=v0["q"];rows=[]
        for y,row in enumerate(q["mask"]):
            xs=np.flatnonzero(row)
            if len(xs):rows.append([y,int(xs.min()),int(xs.max())])
        dims["bald"][n]={"native_head_height":v0["h"],"native_rows_y_left_right":rows}
    ids0={"eye_L":[33,133,159,145],"eye_R":[263,362,386,374],"iris_L":[468,469,470,471,472],"iris_R":[473,474,475,476,477],"nose":[1,2,4,5,6,19,94,98,327,168,195,197],"lips":[61,291,0,17,13,14,78,308],"jaw":[152,172,136,150,149,176,148,377,400,378,379,365,397]}
    for n,ids in ids0.items():
        dims["features"][n]={"native_points":lm[ids,:2].tolist(),"native_extent":bounds(lm[ids,:2]),"normalized_extent":bounds(target[ids])}
    (O/"source_dimensions.json").write_text(json.dumps(dims,indent=2))
    stage("source_measurements")
    scene=bpy.context.scene;cam=scene.camera
    scene.render.engine="BLENDER_WORKBENCH";scene.render.resolution_x=scene.render.resolution_y=512;scene.render.resolution_percentage=100
    scene.view_settings.view_transform="Standard";scene.display.shading.background_type="WORLD";scene.world.color=(.13,.13,.13)
    def render(name,a=0,e=0,kind="TEXTURE",flat=False,center=(0,0,.5),zoom=1.24):
        c=Vector(center);aa,ee=math.radians(a),math.radians(e);cam.location=c+Vector((math.sin(aa)*math.cos(ee),-math.cos(aa)*math.cos(ee),math.sin(ee)))*3
        cam.rotation_euler=(c-cam.location).to_track_quat("-Z","Y").to_euler();cam.data.type="ORTHO";cam.data.ortho_scale=zoom
        scene.display.shading.light="FLAT" if flat else "STUDIO";scene.display.shading.color_type=kind;scene.display.shading.single_color=(.72,.57,.49)
        scene.display.shading.show_shadows=False;scene.display.shading.show_cavity=False;scene.render.image_settings.file_format="PNG" if name.endswith(".png") else "JPEG";scene.render.image_settings.quality=95
        output=(O/name).resolve()
        with tempfile.TemporaryDirectory() as td:
            cp=Path(td)/"view.blend";bpy.ops.wm.save_as_mainfile(filepath=str(cp),copy=True,compress=True)
            env=os.environ.copy();env.update(LIBGL_ALWAYS_SOFTWARE="1",LP_NUM_THREADS="2",OMP_NUM_THREADS="2",MESA_SHADER_CACHE_DISABLE="true")
            expr="import bpy;bpy.context.scene.render.filepath="+repr(str(output))+";bpy.ops.render.render(write_still=True)"
            for i in range(3):
                try:
                    if output.exists():output.unlink()
                    r=subprocess.run([bpy.app.binary_path,"-b",str(cp),"-t","2","--python-exit-code","1","--python-expr",expr],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=90)
                    (O/(Path(name).stem+"_render.log")).write_bytes(r.stdout)
                    if r.returncode==0 and output.is_file():
                        with Image.open(output) as im:im.verify()
                        return Image.open(output).copy()
                except Exception as exc:print("retry",exc,flush=True)
        raise RuntimeError("render failed: "+name)
    # Real before/after back comparison and a smooth, small cranial/neck
    # contour fit. Apply identical height-dependent transform to both rims.
    def vertices(o):return np.array([tuple(o.matrix_world@v.co) for v in o.data.vertices],float)
    old={o.name:vertices(o) for o in (head,neck)}
    vv=np.concatenate(list(old.values()));zz=np.linspace(.02,.98,97)
    def extrema(z,axis,points):
        lo=[];hi=[]
        for y in z:
            m=abs(points[:,2]-y)<.016;p=points[m]@axis
            lo.append(float(p.min()) if len(p) else np.nan);hi.append(float(p.max()) if len(p) else np.nan)
        def fill(x):
            x=np.array(x);ok=np.isfinite(x);return ndi.gaussian_filter1d(np.interp(z,z[ok],x[ok]),1.5)
        return fill(lo),fill(hi)
    def desired(n):
        v=views[n];q=v["q"];t=(1-zz)*1023;ix=np.arange(1024)
        l=(q["center"]-q["radius"]-v["cx"])/v["h"];r=(q["center"]+q["radius"]-v["cx"])/v["h"]
        return np.interp(t,ix,l),np.interp(t,ix,r)
    fl,fr=desired("front");bl,br=desired("back");tl=(fl-br)/2;tr=(fr-bl)/2
    l,r=extrema(zz,np.array([1.,0,0]),vv);ratio=np.clip((tr-tl)/np.maximum(r-l,.01),.88,1.12);shift=np.clip((tl+tr-l-r)/2,-.015,.015)
    def transform(v,strength):
        z=v[:,2];x=v[:,0];y=v[:,1];rear=np.clip((y+.02)/.20,0,1);rear=rear*rear*(3-2*rear)
        w=strength*rear;out=v.copy();mid=np.interp(z,zz,(l+r)/2)
        out[:,0]=x+w*((x-mid)*(np.interp(z,zz,ratio)-1)+np.interp(z,zz,shift))
        return out
    def proxy(points):
        scores={}
        for n,v in views.items():
            a=math.radians(v["a"]);axis=np.array([math.cos(a),math.sin(a),0]);a0,b0=extrema(zz,axis,points);c,d=desired(n)
            scores[n]=float(np.maximum(0,np.minimum(b0,d)-np.maximum(a0,c)).sum()/max(1e-9,(np.maximum(b0,d)-np.minimum(a0,c)).sum()))
        return scores
    baseline=proxy(vv);best=0;score=baseline["back"];trials=[]
    for s in (.2,.4,.6,.8,1.):
        m=proxy(transform(vv,s));ok=m["back"]>score and all(m[n]>=baseline[n]-.006 for n in m)
        trials.append({"strength":s,"proxy":m,"accepted":bool(ok)})
        if ok:best=s;score=m["back"]
    for o in (head,neck):
        pts=transform(old[o.name],best);inv=o.matrix_world.inverted()
        for v,p in zip(o.data.vertices,pts):v.co=inv@Vector(p)
        o.data.update()
    A["rear_fit"]={"baseline_proxy":baseline,"selected_strength":best,"trials":trials,"not_actual_render_iou":True}
    # Fit cervical cross-sections to the measured front/back and both side
    # widths. Same mapping on the two pieces preserves the Assy seam.
    # The ellipse is an anatomical regularizer, not observed hidden depth.
    nl,nr=desired("left90");ql,qr=desired("right90")
    yl=(nl-qr)/2;yr=(nr-ql)/2
    tcx=ndi.gaussian_filter1d((tl+tr)/2,2);tcy=ndi.gaussian_filter1d((yl+yr)/2,2)
    trx=ndi.gaussian_filter1d(np.maximum((tr-tl)/2,.015),2);try_=ndi.gaussian_filter1d(np.maximum((yr-yl)/2,.015),2)
    neckpts={o.name:vertices(o) for o in (head,neck)}
    joined=np.concatenate(list(neckpts.values()))
    ox0,ox1=extrema(zz,np.array([1.,0,0]),joined);oy0,oy1=extrema(zz,np.array([0.,1,0]),joined)
    ocx=(ox0+ox1)/2;ocy=(oy0+oy1)/2;orx=np.maximum((ox1-ox0)/2,.01);ory=np.maximum((oy1-oy0)/2,.01)
    chin=float(target[152,1]);seam=float(base["head_neck"].get("seam_z",.12))
    upper=max(seam+.025,chin-.025);lower=min(seam,max(.03,upper-.06))
    def neck_fit(p,strength):
        out=p.copy();z=np.clip(p[:,2],zz[0],zz[-1])
        x0=np.interp(z,zz,ocx);y0=np.interp(z,zz,ocy)
        u=(p[:,0]-x0)/np.interp(z,zz,orx);v=(p[:,1]-y0)/np.interp(z,zz,ory)
        r=np.sqrt(u*u+v*v);a=np.arctan2(v,u)
        # Preserve cap interior while rounding the actual cervical surface.
        radial=np.minimum(r,1.)
        if len(radial):radial=np.where(p[:,2]>.013,1.,radial)
        nx=np.interp(z,zz,tcx)+np.interp(z,zz,trx)*radial*np.cos(a)
        ny=np.interp(z,zz,tcy)+np.interp(z,zz,try_)*radial*np.sin(a)
        w=np.clip((upper-p[:,2])/max(.015,upper-lower),0,1);w=w*w*(3-2*w)*strength
        out[:,0]=(1-w)*p[:,0]+w*nx;out[:,1]=(1-w)*p[:,1]+w*ny
        return out
    stations=np.linspace(.015,min(upper-.005,max(.025,seam)),33)
    def neck_errors(p):
        xx0,xx1=extrema(stations,np.array([1.,0,0]),p);yy0,yy1=extrema(stations,np.array([0.,1,0]),p)
        xw=np.interp(stations,zz,2*trx);yw=np.interp(stations,zz,2*try_)
        return float(np.mean(abs(xx1-xx0-xw)/np.maximum(xw,.02)+abs(yy1-yy0-yw)/np.maximum(yw,.02))/2)
    before=neck_errors(joined);besterr=before;strength=0.
    for s in (.25,.50,.75,1.):
        err=neck_errors(neck_fit(joined,s))
        if err<besterr:strength=s;besterr=err
    # Rounding is desirable even when the silhouette already matches, but
    # accept only a candidate that does not worsen the measured dimensions.
    if strength==0 and neck_errors(neck_fit(joined,.50))<=before+.005:strength=.50;besterr=neck_errors(neck_fit(joined,strength))
    for o in (head,neck):
        pts=neck_fit(neckpts[o.name],strength);inv=o.matrix_world.inverted()
        for vert,p in zip(o.data.vertices,pts):vert.co=inv@Vector(p)
        o.data.update()
    dims["neck"]={"stations_z":stations.tolist(),"target_width":np.interp(stations,zz,2*trx).tolist(),"target_depth":np.interp(stations,zz,2*try_).tolist(),"before_dimension_relative_error":before,"after_dimension_relative_error":besterr,"selected_strength":strength,"unobserved_cross_section_regularized":True}
    A["neck_dimensions"]=dims["neck"]
    # Actual neutral flat render is compared at corresponding source
    # coordinates, not lit material thumbnails.
    original=Image.open(N/"bald_front.png").convert("RGB")
    k=1.24*h/512;tr0=(k,0,cx-k*256,0,k,top+h/2-k*256)
    ref=original.transform((512,512),Image.Transform.AFFINE,tr0,Image.Resampling.BICUBIC)
    precolor=render("skin_before_flat.jpg",flat=True)
    def rgb_sample(pic):
        rgb=np.asarray(pic.convert("RGB"),float)/255.;yy,xx=np.indices(rgb.shape[:2])
        wx=(xx-256)*1.24/512;wz=.5-(yy-256)*1.24/512
        # Exclude eyes, nose, lips, silhouette edge and background.
        mask=(abs(wx)<.065)&(wz>.76)&(wz<.86)
        mask|=(abs(wx)>.08)&(abs(wx)<.13)&(wz>.49)&(wz<.60)
        return np.median(rgb[mask],axis=0)
    source_rgb=rgb_sample(ref);model_rgb=rgb_sample(precolor)
    ratio_rgb=np.clip(source_rgb/np.maximum(model_rgb,.10),.80,1.60)
    images={}
    for o in (head,neck):
        for mat in o.data.materials:
            if not mat or not mat.use_nodes:continue
            for node in mat.node_tree.nodes:
                if node.type=="TEX_IMAGE" and node.image:images[node.image.name]=node.image
    changes=[]
    for im in images.values():
        w,h0=im.size;pix=np.empty(w*h0*4,np.float32);im.pixels.foreach_get(pix);rgba=pix.reshape(h0,w,4)
        # Blender image pixel buffer is scene-linear. Use a bounded gain
        # based on sRGB render comparison; avoid indiscriminate whitening.
        gain=ratio_rgb**2.2
        oldrgb=rgba[:,:,:3].copy();rgba[:,:,:3]=np.clip(oldrgb*gain,0,1)
        # Fill only the neck UV islands with a locally regularized color.
        # Preserve observed facial detail, lips and eye-region contrast.
        from PIL import ImageDraw
        maskimg=Image.new("L",(w,h0),0);draw=ImageDraw.Draw(maskimg)
        uv=neck.data.uv_layers.active
        if uv:
            for poly in neck.data.polygons:
                mat=neck.data.materials[poly.material_index]
                if not mat or not mat.use_nodes or not any(n.type=="TEX_IMAGE" and n.image==im for n in mat.node_tree.nodes):continue
                draw.polygon([(float(uv.data[i].uv.x*(w-1)),float(uv.data[i].uv.y*(h0-1))) for i in poly.loop_indices],fill=255)
            m=np.asarray(maskimg)>0
            if m.any():
                sr=np.asarray(ref,float)/255;sy,sx=np.indices(sr.shape[:2]);wx=(sx-256)*1.24/512;wz=.5-(sy-256)*1.24/512
                mm=(abs(wx)<.04)&(wz>.035)&(wz<max(.06,min(seam,.16)))
                if mm.any():
                    rgb=np.median(sr[mm],axis=0);linear=np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
                    blend=ndi.gaussian_filter(m.astype(np.float32),2.)*.58
                    rgba[:,:,:3]=rgba[:,:,:3]*(1-blend[:,:,None])+linear[None,None,:]*blend[:,:,None]
        im.pixels.foreach_set(rgba.ravel());im.update()
        path=(O/"skin_corrected.png").resolve();im.filepath_raw=str(path);im.file_format="PNG";im.save();im.pack()
        changes.append(im.name)
    aftercolor=render("skin_after_flat.jpg",flat=True);after_rgb=rgb_sample(aftercolor)
    montage([(ref,"source"),(precolor,"before flat"),(aftercolor,"after flat")],"skin_color_review.jpg",cols=3)
    A["skin_color"]={"source_srgb":source_rgb.tolist(),"before_srgb":model_rgb.tolist(),"after_srgb":after_rgb.tolist(),"applied_gain_srgb":ratio_rgb.tolist(),"images":changes,"before_mae":float(np.mean(abs(source_rgb-model_rgb))),"after_mae":float(np.mean(abs(source_rgb-after_rgb))),"not_true_intrinsic_albedo":True}
    (O/"source_dimensions.json").write_text(json.dumps(dims,indent=2))
    stage("rear_contour")
    render("bald_before_parts_front.jpg");render("bald_before_parts_back.jpg",180)
    export("bald_corrected_INCOMPLETE")
    # Actual surface points from frontal rays. Never count detector-inferred
    # hidden landmarks as measured depth.
    headV=vertices(head);headF=[tuple(p.vertices) for p in head.data.polygons]
    tree=BVHTree.FromPolygons([Vector(x) for x in headV],headF,all_triangles=False)
    lm3=[];hitflags=[]
    for x,z in target[:468]:
        hit,_,_,_=tree.ray_cast(Vector((float(x),-3,float(z))),Vector((0,1,0)),6)
        if hit is None:hit,_,_,_=tree.find_nearest(Vector((float(x),-.15,float(z))));hitflags.append(False)
        else:hitflags.append(True)
        lm3.append(tuple(hit))
    lm3=np.array(lm3);assert sum(hitflags)>=380
    # Distinct face sets are cut out of the existing actual skin topology.
    # All source vertices are retained and shared boundaries are coincident.
    # These are skin patches, not standalone closed organ volumes.
    eyeL=[33,7,163,144,145,153,154,155,133,173,157,158,159,160,161,246]
    eyeR=[263,249,390,373,374,380,381,382,362,398,384,385,386,387,388,466]
    upperL=[33,246,161,160,159,158,157,173,133];lowerL=[33,7,163,144,145,153,154,155,133]
    upperR=[263,466,388,387,386,385,384,398,362];lowerR=[263,249,390,373,374,380,381,382,362]
    lipU=[61,185,40,39,37,0,267,269,270,409,291,308,415,310,311,312,13,82,81,80,191,78]
    lipD=[61,146,91,181,84,17,314,405,321,375,291,308,324,318,402,317,14,87,178,88,95,78]
    nose=[1,2,4,5,6,19,94,97,98,327,326,168,195,197,64,294,49,279,48,278,115,344,220,440]
    region_ids={"lid_upper_L":upperL,"lid_lower_L":lowerL,"lid_upper_R":upperR,"lid_lower_R":lowerR,"lip_upper":lipU,"lip_lower":lipD,"nose":nose}
    source_ranges={};region_centers={}
    for k,ids in region_ids.items():
        pts=lm3[ids];source_ranges[k]={"native_points":lm[ids,:2].tolist(),"native_width_px":float(np.ptp(lm[ids,0])),"native_height_px":float(np.ptp(lm[ids,1])),"depth_inferred":True}
        region_centers[k]=cKDTree(pts)
    cent=np.array([headV[list(f)].mean(axis=0) for f in headF]);label=np.full(len(headF),"skin",object)
    # Limit patch masks to the face, so backside or inner-mouth faces
    # cannot be selected by an image-plane bounding box alone.
    thresholds={"lid_upper_L":.014,"lid_lower_L":.014,"lid_upper_R":.014,"lid_lower_R":.014,"lip_upper":.019,"lip_lower":.019,"nose":.027}
    bestd=np.full(len(cent),np.inf)
    for k,tree0 in region_centers.items():
        d=tree0.query(cent)[0]/thresholds[k]
        ok=(d<1)&(d<bestd)&(cent[:,1]<.035)
        label[ok]=k;bestd[ok]=d[ok]
    # Ear skin patches: use measured lateral extent and ear region from
    # the actual generic head. Boundaries are approximate pending ear trace.
    for side,sgn in (("L",-1),("R",1)):
        x=sgn*cent[:,0];z=cent[:,2]
        ear=(x>np.quantile(abs(headV[:,0]),.90))&(z>target[152,1]+.06)&(z<target[168,1]+.045)&(cent[:,1]>-.035)
        label[ear]="ear_"+side
    # Create a genuine narrow oral slit through the visible lip contact
    # surface, not an extra painted patch. Remove only source-local faces.
    inner_upper=[61,78,191,80,81,82,13,312,311,310,415,308,291]
    inner_lower=[61,78,95,88,178,87,14,317,402,318,324,308,291]
    def curve_at(ids,x):
        arr=target[ids];order=np.argsort(arr[:,0])
        return np.interp(x,arr[order,0],arr[order,1])
    left=float(min(target[61,0],target[291,0]));right=float(max(target[61,0],target[291,0]))
    midx=(left+right)/2;half=(right-left)/2
    def slit_mid(x):return .5*(curve_at(inner_upper,x)+curve_at(inner_lower,x))
    mouth_y=float(lm3[[13,14,78,308],1].mean())
    centx=cent[:,0];cf=np.clip(1-((centx-midx)/max(half,1e-6))**2,0,1)
    contact=slit_mid(centx)
    band=(abs(cent[:,2]-contact)<(.0025+.0020*cf))&(cf>.12)&(cent[:,1]<mouth_y+.035)&(cent[:,1]>mouth_y-.025)&np.isin(label,["lip_upper","lip_lower","skin"])
    label[band]="oral_slit_removed"
    removed=int(band.sum())
    A["oral_slit"]={"removed_contact_faces":removed,"width":float(right-left),"depth_inferred":True,"passed":removed>=3}
    # Identify actual cut boundary vertices, independently of the region
    # labels, so upper/lower contact edges can move apart without averaging.
    edge_count={}
    for j,face in enumerate(headF):
        for i,u in enumerate(face):
            v1=face[(i+1)%len(face)];k=tuple(sorted((u,v1)))
            e=edge_count.setdefault(k,[0,0]);e[int(band[j])]+=1
    slit_boundary=sorted({i for k,e in edge_count.items() if e[0]>0 and e[1]>0 for i in k})
    A["oral_slit"]["boundary_vertices"]=len(slit_boundary)
    seam_mid=slit_mid(headV[:,0]);side_of_lip=np.where(headV[:,2]>=seam_mid,1.,-1.)
    mouth_weight=np.exp(-((headV[:,1]-mouth_y)/.040)**2)*np.clip(1-((headV[:,0]-midx)/max(half*1.12,1e-5))**2,0,1)
    close_weight=np.exp(-((headV[:,2]-seam_mid)/.023)**2)*mouth_weight
    # Morph displacement is computed on the complete mesh before splitting
    # so every shared boundary uses precisely the same displacement.
    stable=[1,4,6,33,133,263,362,168,197,234,454,10]
    groups={
      "mouth":sorted(set(lipU+lipD+[13,14,17,0,61,291,78,308,152,199,175,200])),
      "eyes":sorted(set(eyeL+eyeR)),
      "brows":[70,63,105,66,107,55,65,52,53,46,336,296,334,293,300,285,295,282,283,276],
      "cheek":[50,101,205,187,123,116,280,330,425,411,352,345,206,426,216,436]}
    actions={"joy":"expr_joy","anger":"expr_anger","sadness":"expr_sadness","fun":"expr_fun","surprise":"expr_surprise","confusion":"expr_confusion","shy":"expr_shy","resolve":"expr_resolve",**{k:"viseme_"+k for k in "AIUEO"}}
    def align(a):
        # Fit a 2D similarity from relatively stable points. No full face
        # affine warp that would erase the desired facial movement.
        x=a[stable,:2];y=lm[stable,:2];xm=x.mean(axis=0);ym=y.mean(axis=0)
        u,s,vt=np.linalg.svd((x-xm).T@(y-ym));r=u@vt
        if np.linalg.det(r)<0:u[:,-1]*=-1;r=u@vt
        scale=float(np.sum(s)/max(1e-9,np.sum((x-xm)**2)))
        return (a[:,:2]-xm)@r*scale+ym,float(np.sqrt(np.mean(np.sum(((x-xm)@r*scale+ym-y)**2,axis=1))))
    morphs={};action_records={}
    allids=sorted(set(sum(groups.values(),[])))
    for name,cell in actions.items():
        if not D.get(cell,{}).get("detected"):
            action_records[name]={"passed":False,"reason":"source landmark detection failed"};continue
        a=np.array(D[cell]["points"]);aligned,err=align(a)
        delta=(aligned-lm[:,:2])/h;delta[:,1]*=-1
        use=groups["mouth"] if name in "AIUEO" and len(name)==1 else allids
        # Use smooth compact local transfer, preserving the skull and seam.
        pts=lm3[use];d=delta[use];mag=np.linalg.norm(d,axis=1);d*=np.minimum(1,.10/np.maximum(mag,1e-8))[:,None]
        ds,ids=cKDTree(pts).query(headV,k=min(12,len(pts)));weights=np.exp(-.5*(ds/.028)**2)
        move=np.sum(d[ids]*weights[:,:,None],axis=1)/np.maximum(weights.sum(axis=1),.25)[:,None]
        disp=np.zeros_like(headV);disp[:,0]=move[:,0];disp[:,2]=move[:,1]
        # An inferred jaw recession for opening, only around lower mouth.
        gap=(aligned[14,1]-aligned[13,1]-(lm[14,1]-lm[13,1]))/h
        if gap>0:
            lower=np.exp(-((headV[:,0]-lm3[152,0])/.10)**2-((headV[:,2]-lm3[152,2])/.065)**2-((headV[:,1]-lm3[152,1])/.09)**2)
            disp[:,1]+=.16*gap*lower
        # Source-normalized inner lip separation, applied to real upper
        # and lower contact vertices separately. The old weighted average
        # collapsed the opening into a nearly closed mouth.
        if name in ("A","I","U","E","O","fun","surprise"):
            ax=(aligned[:,0]-cx)/h;az=1-(aligned[:,1]-top)/h
            acx=float((ax[61]+ax[291])/2);ahalf=max(.005,float(abs(ax[291]-ax[61])/2))
            u=np.clip((headV[:,0]-midx)/max(half,1e-6),-1,1)
            newx=acx+u*ahalf
            def acurve(ids):
                xx=ax[ids];yy=az[ids];order=np.argsort(xx)
                return np.interp(newx,xx[order],yy[order])
            au=acurve(inner_upper);al=acurve(inner_lower)
            # Keep the lower jaw continuous and move it with the lower lip.
            expected=np.maximum(0,au-al)
            newz=np.where(side_of_lip>0,au,al)
            oldz=np.where(side_of_lip>0,curve_at(inner_upper,headV[:,0]),curve_at(inner_lower,headV[:,0]))
            localdz=np.clip(newz-oldz,-.085,.035)
            wlocal=np.clip(close_weight*1.25,0,1)
            disp[:,2]=(1-wlocal)*disp[:,2]+wlocal*localdz
            disp[:,0]=(1-wlocal)*disp[:,0]+wlocal*np.clip(newx-headV[:,0],-.035,.035)
            if slit_boundary:
                si=np.array(slit_boundary,int);disp[si,2]=localdz[si];disp[si,0]=np.clip(newx[si]-headV[si,0],-.035,.035)
            chinfall=float(np.clip((aligned[152,1]-lm[152,1])/h,0,.065))
            jaw_w=np.exp(-((headV[:,0]-midx)/.13)**2-((headV[:,2]-lm3[152,2])/.075)**2-((headV[:,1]-lm3[152,1])/.11)**2)
            disp[:,2]-=.55*chinfall*jaw_w*(1-wlocal)
            # Record 65 cross sections of the inner opening and outer lip
            # thickness. At the actual slit edge, use absolute target
            # height rather than a displacement from an assumed old edge.
            if slit_boundary:
                si=np.array(slit_boundary,int)
                disp[si,2]=np.clip(newz[si]-headV[si,2],-.085,.045)
            xx=np.linspace(acx-ahalf,acx+ahalf,65)
            def measure_curve(ids):
                order=np.argsort(ax[ids]);return np.interp(xx,ax[ids][order],az[ids][order])
            up=measure_curve(inner_upper);dn=measure_curve(inner_lower)
            top_lip=measure_curve([61,185,40,39,37,0,267,269,270,409,291])
            bot_lip=measure_curve([61,146,91,181,84,17,314,405,321,375,291])
            dims["mouth"][name]={"columns_x":xx.tolist(),"upper_inner_z":up.tolist(),"lower_inner_z":dn.tolist(),"opening_height":np.maximum(0,up-dn).tolist(),"upper_lip_thickness":np.maximum(0,top_lip-up).tolist(),"lower_lip_thickness":np.maximum(0,dn-bot_lip).tolist(),"width":float(2*ahalf),"inferred_depth":True}
            (O/"source_dimensions.json").write_text(json.dumps(dims,indent=2))
            A.setdefault("mouth_targets",{})[name]={"center_opening":float(max(0,az[13]-az[14])),"source_width":float(2*ahalf),"inner_polygon":[[float(ax[i]),float(az[i])] for i in inner_upper+inner_lower[::-1]]}
        # Protect the fixed cervical interface.
        seam=base["head_neck"].get("seam_z",.12);w=np.clip((headV[:,2]-seam)/.07,0,1);disp*=w[:,None]
        maximum=float(np.max(np.linalg.norm(disp,axis=1)));valid=bool(maximum>.0005 and np.isfinite(disp).all() and err/h<.10)
        action_records[name]={"source_cell":cell,"stable_alignment_error_native_px":err,"max_displacement":maximum,"passed":valid,"source_depth_inferred":True}
        if valid:morphs[name]=disp
    # Blink from the measured eyelid curves; keep corners anchored.
    for side,upper,lower in (("L",upperL,lowerL),("R",upperR,lowerR)):
        ids=upper+lower;pts=lm3[ids];mid=(lm3[upper]+lm3[lower])/2
        delta=np.concatenate((mid-lm3[upper],mid-lm3[lower]),axis=0)
        ds,ix=cKDTree(pts).query(headV,k=6);w=np.exp(-.5*(ds/.013)**2)
        disp=np.sum(delta[ix]*w[:,:,None],axis=1)/np.maximum(w.sum(axis=1),.3)[:,None]
        morphs["blink_"+side]=disp;action_records["blink_"+side]={"passed":bool(np.max(abs(disp))>.0001),"source":"neutral lid closure approximation"}
    oldmat=list(head.data.materials);uv=head.data.uv_layers.active
    uvdata=[tuple(x.uv) for x in uv.data] if uv else None
    mats=[p.material_index for p in head.data.polygons]
    original_normals=[tuple(v.normal) for v in head.data.vertices]
    loopids=[list(p.loop_indices) for p in head.data.polygons]
    pieces={};part_items=[]
    # No overlapping duplicate facial patches: each original polygon is
    # assigned exactly once, and all morphs share original vertex indices.
    for k in ("skin",*region_ids,"ear_L","ear_R"):
        fs=np.flatnonzero(label==k)
        if not len(fs):
            A["parts"][k]={"passed":False,"reason":"no assigned surface faces"};continue
        ids=sorted(set(i for j in fs for i in headF[j]));mapping={i:j for j,i in enumerate(ids)}
        faces=[tuple(mapping[i] for i in headF[j]) for j in fs]
        ob=mesh("Character_"+k,headV[ids],faces)
        for m in oldmat:ob.data.materials.append(m)
        nu=ob.data.uv_layers.new(name="Original skin UV") if uvdata else None
        for p,j in zip(ob.data.polygons,fs):
            p.material_index=mats[j]
            if nu:
                for li,oi in zip(p.loop_indices,loopids[j]):nu.data[li].uv=uvdata[oi]
        ob.data.normals_split_custom_set_from_vertices([original_normals[i] for i in ids])
        ob.shape_key_add(name="Basis")
        for name,disp in morphs.items():
            kb=ob.shape_key_add(name=name)
            for i,p in enumerate(kb.data):p.co=Vector(headV[ids[i]]+disp[ids[i]])
        pieces[k]=(ob,ids)
        A["parts"][k]={"vertices":len(ids),"faces":int(len(fs)),"bbox":np.ptp(headV[ids],axis=0).tolist(),"source_dimensions":source_ranges.get(k),"type":"independent open skin topology patch","passed":bool(len(fs)>=3)}
    bpy.data.objects.remove(head,do_unlink=True)
    # Verify every seam, including each morph, using exact shared indices.
    seen={};gap=0.;morphgap=0.;shared=0
    for k,(ob,ids) in pieces.items():
        for j,i in enumerate(ids):
            if i in seen:
                other,oi=seen[i];gap=max(gap,(ob.data.vertices[j].co-other.data.vertices[oi].co).length);shared+=1
                for name in morphs:
                    morphgap=max(morphgap,(ob.data.shape_keys.key_blocks[name].data[j].co-other.data.shape_keys.key_blocks[name].data[oi].co).length)
            else:seen[i]=(ob,j)
    A["patch_assy"]={"original_faces":len(headF),"intentional_oral_slit_removed_faces":removed,"assigned_faces":int(sum(v["faces"] for v in A["parts"].values() if "faces" in v)),"shared_vertex_checks":shared,"neutral_max_gap":gap,"morph_max_gap":morphgap,"passed":bool(gap<1e-6 and morphgap<1e-6 and shared>0 and sum(v["faces"] for v in A["parts"].values() if "faces" in v)+removed==len(headF))}
    A["actions"]=action_records;stage("independent_skin_patches")
    # Inner mouth, teeth and tongue are inferred from native lip aperture,
    # not a second painted mouth over the original face.
    lipc=lm3[[13,14]].mean(axis=0);mouthw=float(abs(target[291,0]-target[61,0]));mouthh=max(.008,float(abs(target[14,1]-target[13,1])))
    oral=material("Oral mucosa",(.12,.027,.034));tooth=material("Tooth enamel",(.86,.81,.70));tongue=material("Tongue",(.42,.12,.15))
    def sphere(name,center,scale,mat):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=20,location=tuple(center));o=bpy.context.object;o.name=name;o.scale=scale
        bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mat)
        for p in o.data.polygons:p.use_smooth=True
        return o
    cavity=sphere("Character_oral_cavity",(lipc[0],lipc[1]+.047,lipc[2]),(mouthw*.49,.032,max(.032,mouthh*.90)),oral)
    # Two arches, each with separate teeth within the oral cavity.
    # Depth, teeth count visible and occlusion cannot be verified in the
    # low-resolution source, so mark as inferred and review-only.
    teeth=[]
    for row,sgn in (("upper",1),("lower",-1)):
        for i in range(8):
            u=(i-3.5)/4.;x=lipc[0]+u*mouthw*.43;y=lipc[1]+.034+.018*u*u;z=lipc[2]+sgn*.010
            o=sphere("Character_teeth_"+row+"_"+str(i+1),(x,y,z),(mouthw*.048,.007,.0075 if row=="upper" else .006),tooth);teeth.append(o)
    t=sphere("Character_tongue",(lipc[0],lipc[1]+.042,lipc[2]-.015),(mouthw*.30,.024,.009),tongue)
    for ob in [cavity,t]+[o for o in teeth if "_lower_" in o.name]:
        ob.shape_key_add(name="Basis")
        for name,disp in morphs.items():
            kb=ob.shape_key_add(name=name);dy=float(np.mean(disp[cKDTree(headV).query(lm3[[14,17,152]],k=4)[1],2]))
            for p,vv0 in zip(kb.data,ob.data.vertices):p.co=vv0.co+Vector((0,0,dy*(.5 if ob==cavity else 1.)))
    A["parts"]["oral_cavity"]={"passed":True,"type":"inferred interior","native_mouth_width_px":mouthw*h,"native_opening_height_px":mouthh*h}
    A["parts"]["teeth"]={"passed":True,"count":len(teeth),"type":"provisional dental arches, not verified against source"}
    A["parts"]["tongue"]={"passed":True,"type":"inferred interior"}
    # Brows and lashes are separate slender curves fitted to actual
    # surface landmarks. Convert to mesh for GLB export.
    browmat=material("Brow hair",(.075,.047,.035));lashmat=material("Lashes",(.026,.020,.018))
    def strand(name,pts,radii,mat):
        curve=bpy.data.curves.new(name,"CURVE");curve.dimensions="3D";curve.resolution_u=8;curve.bevel_depth=.001;curve.bevel_resolution=2
        sp=curve.splines.new("POLY");sp.points.add(len(pts)-1)
        for p,v,r in zip(sp.points,pts,radii):p.co=(*v,1);p.radius=float(r)
        ob=bpy.data.objects.new(name,curve);scene.collection.objects.link(ob);curve.materials.append(mat)
        bpy.ops.object.select_all(action="DESELECT");ob.select_set(True);bpy.context.view_layer.objects.active=ob;bpy.ops.object.convert(target="MESH")
        ob=bpy.context.object
        # Transfer face displacement to each new attachment vertex.
        v=np.array([tuple(x.co) for x in ob.data.vertices]);ds,ix=cKDTree(headV).query(v,k=4);w=1/np.maximum(ds,1e-5);w/=w.sum(axis=1,keepdims=True)
        ob.shape_key_add(name="Basis")
        for name,disp in morphs.items():
            kb=ob.shape_key_add(name=name);mv=np.sum(disp[ix]*w[:,:,None],axis=1)
            for p,b,d in zip(kb.data,v,mv):p.co=Vector(b+d)
        return ob
    for side,brows,upper in (("L",[70,63,105,66,107],upperL),("R",[300,293,334,296,336],upperR)):
        p=lm3[brows].copy();p[:,1]-=.0018;ob=strand("Character_brow_"+side,p,[.3,1.6,2.2,1.4,.25],browmat)
        A["parts"]["brow_"+side]={"passed":True,"vertices":len(ob.data.vertices),"type":"source landmark curve, not individual hairs"}
        p=lm3[upper].copy();p[:,1]-=.0015;ob=strand("Character_lash_"+side,p,[.25]+[.85]*(len(p)-2)+[.25],lashmat)
        A["parts"]["lash_"+side]={"passed":True,"vertices":len(ob.data.vertices),"type":"source landmark curve, not individual lashes"}
    stage("oral_brows_lashes")
    # Save actual facial assembly before the independent hair stage.
    export("face_parts_INCOMPLETE")
    render("face_parts_front.jpg");render("face_parts_side.jpg",90)
    hair=None;hair_parts=[];hair_rig=None;hair_chains={}
    def hide_hair(state):
        for ob in hair_parts:ob.hide_render=state
    try:
        # Hair: carve a volumetric silhouette hull from the original multi-view
        # hair crops, with head geometry excluded from the interior. Use the
        # two reliable face-aligned views, and additional views when registered.
        hairdata=[]
        for n,a in src["ANGLES"].items():
            im=Image.open(N/("hair_"+n+".png")).convert("RGB");q=src["prepare"](im,"hair");bw=v0=views[n]
            # Skin landmark-based similarity if a reliable face is visible.
            key="hair_"+n;bkey="bald_"+n
            if D.get(key,{}).get("detected") and D.get(bkey,{}).get("detected"):
                aa=np.array(D[key]["points"]);bb=np.array(D[bkey]["points"])
                si=[1,4,6,33,133,263,362,168,197,234,454]
                xa=aa[si,:2];xb=bb[si,:2];centerA=xa.mean(axis=0);centerB=xb.mean(axis=0)
                sc=float(np.sqrt(np.sum((xb-centerB)**2)/max(1e-8,np.sum((xa-centerA)**2))))
                off=centerB-centerA*sc
                err=float(np.sqrt(np.mean(np.sum((xa*sc+off-xb)**2,axis=1)))/v0["h"])
                if not .2<sc<2.5 or err>.10:continue
                reg="face landmarks"
            else:
                # Back/profile registration is uncertain. Match silhouette
                # width around cranial level; do not treat hair height as skin height.
                qh=q["bottom"]-q["top"];sc=v0["h"]/max(1,qh)*1.12
                hc=float(np.median(q["center"][145:365]));off=np.array([v0["cx"]-hc*sc,v0["q"]["top"]-q["top"]*sc-.07*v0["h"]])
                err=None;reg="estimated silhouette registration"
            raw=np.array(im);m=q["mask"].copy()
            # Exclude shoulder/armor band; long hair below this band is not
            # recoverable from these crops without additional segmentation.
            m[int(im.height*.84):]=False
            hairdata.append({"name":n,"angle":a,"rgb":raw,"mask":m,"scale":sc,"offset":off,"registration":reg,"error":err})
        assert len(hairdata)>=3,"not enough hair source views"
        from skimage.measure import marching_cubes
        step=.006;gx=np.arange(-.46,.461,step);gy=np.arange(-.50,.501,step);gz=np.arange(.13,1.19,step)
        X,Y,Z=np.meshgrid(gx,gy,gz,indexing="ij",sparse=True)
        shape=(len(gx),len(gy),len(gz))
        # Continuous signed distances at source-pixel scale; a soft minimum
        # avoids hard planar intersections and staircase artifacts.
        volume=np.full(shape,10.,dtype=np.float32);mask_review=[]
        for hd in hairdata:
            v0=views[hd["name"]];ang=math.radians(hd["angle"]);u=X*math.cos(ang)+Y*math.sin(ang)
            raw=hd["rgb"].astype(float);m=hd["mask"].copy();hh,ww=m.shape
            # Separate visible skin and background from the hair. Source
            # forehead/cheek color is estimated from the corresponding bald
            # source, not a fixed character-specific RGB value.
            bald=v0["q"]["rgb"];skinpix=bald[v0["q"]["mask"]]
            skincol=np.median(skinpix,axis=0);skinspread=np.maximum(np.median(abs(skinpix-skincol),axis=0)*2.5,12.)
            skinlike=np.sqrt(np.mean(((raw-skincol)/skinspread)**2,axis=2))<1.30
            # Use silhouette for outer support, keep a separate hair-color
            # mask to exclude visible face and clothing from the texture.
            yc,xc=np.indices(m.shape)
            worldz=1-(yc*hd["scale"]+hd["offset"][1]-v0["q"]["top"])/v0["h"]
            # Neck/armor is not hair: constrain the shell to the crown and
            # nape; later thin locks may extend lower.
            crown_mask=m&(worldz>.36)
            if hd["name"]=="back":color_mask=crown_mask&(worldz>.40)
            else:color_mask=crown_mask&(~skinlike | (worldz>.81))
            color_mask=ndi.binary_closing(color_mask,iterations=1)&m
            if color_mask.sum()<20:color_mask=crown_mask
            hd["color_mask"]=color_mask
            sdf=ndi.distance_transform_edt(crown_mask)-ndi.distance_transform_edt(~crown_mask)
            sdf=ndi.gaussian_filter(sdf.astype(np.float32),1.6)*hd["scale"]/v0["h"]
            sx=(v0["cx"]+u*v0["h"]-hd["offset"][0])/hd["scale"];sy=(v0["q"]["top"]+(1-Z)*v0["h"]-hd["offset"][1])/hd["scale"]
            sx,sy=np.broadcast_arrays(sx,sy)
            ds=ndi.map_coordinates(sdf,[sy,sx],order=1,mode="constant",cval=-.15).astype(np.float32)
            # Registration uncertainty is larger for profile/back without
            # landmarks; a bounded tolerance avoids over-carving those views.
            ds+=.008 if hd["error"] is not None else .018
            volume=np.minimum(volume,ds)
            diagnostic=raw.copy();diagnostic[~color_mask]*=.25
            mask_review.append((Image.fromarray(np.uint8(diagnostic)),hd["name"]+" source color mask"))
        montage(mask_review,"hair_source_mask_review.jpg",cols=5,cell=240)
        # Rounded angular cross-sections from the soft hull. Suppress
        # polygonal intersection corners with periodic angular smoothing,
        # not by increasing voxel count alone.
        angles=np.linspace(0,2*np.pi,192,endpoint=False);rr=np.linspace(0,.48,121)
        hx=np.zeros(len(gz));hy=np.zeros(len(gz));rx=np.zeros(len(gz));ry=np.zeros(len(gz))
        for j,z in enumerate(gz):
            sel=abs(headV[:,2]-z)<.025
            if sel.sum()>=8:
                p=headV[sel];lo=p.min(axis=0);hi=p.max(axis=0);hx[j],hy[j]=(lo[:2]+hi[:2])/2;rx[j],ry[j]=np.maximum((hi[:2]-lo[:2])/2,.004)
            else:hx[j]=hy[j]=np.nan;rx[j]=ry[j]=np.nan
        for arr in (hx,hy,rx,ry):
            good=np.isfinite(arr);arr[:]=ndi.gaussian_filter1d(np.interp(gz,gz[good],arr[good]),2.)
        outer=np.zeros((len(gz),len(angles)),np.float32)
        for j,z in enumerate(gz):
            xx=hx[j]+np.cos(angles)[:,None]*rr;yy=hy[j]+np.sin(angles)[:,None]*rr
            ds=ndi.map_coordinates(volume[:,:,j],[(xx-gx[0])/step,(yy-gy[0])/step],order=1,mode="constant",cval=-.1)
            outer[j]=np.max(np.where(ds>0,rr[None,:],0),axis=1)
        outer=ndi.gaussian_filter(outer,(3.,5.),mode=("nearest","wrap"))
        # Extract source silhouette limits by row in the same normalized
        # coordinates as the head. The hard hull itself was too broad.
        # Fit a scalp-conforming thickness from the observed excess width.
        limits={}
        for hd in hairdata:
            v0=views[hd["name"]];rows=[]
            for iy,row in enumerate(hd["mask"]):
                xs=np.flatnonzero(row)
                if len(xs)<3:continue
                z=1-(iy*hd["scale"]+hd["offset"][1]-v0["q"]["top"])/v0["h"]
                lo=(xs.min()*hd["scale"]+hd["offset"][0]-v0["cx"])/v0["h"]
                hi=(xs.max()*hd["scale"]+hd["offset"][0]-v0["cx"])/v0["h"]
                rows.append([z,lo,hi])
            a0=np.array(rows,float);a0=a0[np.argsort(a0[:,0])]
            limits[hd["name"]]=a0
            dims["hair"][hd["name"]]={"native_size":[hd["rgb"].shape[1],hd["rgb"].shape[0]],"normalized_rows_z_left_right":a0.tolist(),"registration":hd["registration"],"registration_error":hd["error"]}
        anggrid=angles[None,:]
        scalp=1/np.sqrt((np.cos(anggrid)/np.maximum(rx[:,None],.004))**2+(np.sin(anggrid)/np.maximum(ry[:,None],.004))**2)
        outer_before=outer.copy();cap=np.full_like(outer,.48)
        # Every observed view gives a bound on radius along its projection.
        for hd in hairdata:
            a=math.radians(hd["angle"]);rows=limits[hd["name"]]
            lo=np.interp(gz,rows[:,0],rows[:,1]);hi=np.interp(gz,rows[:,0],rows[:,2])
            center=hx*math.cos(a)+hy*math.sin(a)
            proj=np.cos(angles-a)[None,:]
            bound=np.where(proj>.12,(hi-center)[:,None]/np.maximum(proj,.12),np.where(proj<-.12,(lo-center)[:,None]/np.minimum(proj,-.12),.48))
            cap=np.minimum(cap,np.maximum(0,bound+.004))
        # Preserve a local shell only where the image supports it; cap the
        # uncertain between-view bulk using a modest anatomical prior.
        excess=np.maximum(0,cap-scalp);sideweight=abs(np.cos(anggrid))
        maxthick=.025+.025*(1-sideweight)+.020*np.clip(np.sin(anggrid),0,1)
        # Keep the crown volume measured above the bald scalp; the cap on
        # thickness is most important at temples and mid-head.
        upper=np.clip((gz[:,None]-.91)/.08,0,1)
        maxthick=maxthick*(1-upper)+.15*upper
        outer=np.minimum(outer,np.minimum(cap,scalp+np.minimum(excess,maxthick)))
        outer=ndi.gaussian_filter(outer,(1.4,2.2),mode=("nearest","wrap"))
        A["hair_dimensions"]={"source_views":list(limits),"stations":len(gz),"angular_samples":len(angles),"median_radial_reduction":float(np.median(np.maximum(0,outer_before-outer))),"thickness_prior_is_inferred":True}
        dims["hair"]["radial_profile"]={"heights":gz.tolist(),"angles_degrees":np.degrees(angles).tolist(),"outer_radius":outer.tolist()}
        (O/"source_dimensions.json").write_text(json.dumps(dims,indent=2))

        # Continuous rounded scalp envelope from actual cross-sections.
        # Hairline follows a curved front/temple boundary, not a flat cut.
        theta=np.mod(np.arctan2(Y-hy[None,None,:],X-hx[None,None,:]),2*np.pi)
        radius=np.sqrt((X-hx[None,None,:])**2+(Y-hy[None,None,:])**2)
        zj=np.broadcast_to(np.arange(len(gz))[None,None,:],shape)
        oa=ndi.map_coordinates(outer,[zj,theta*len(angles)/(2*np.pi)],order=1,mode="wrap")
        inner=1/np.sqrt((np.cos(theta)/np.maximum(rx[None,None,:],.004))**2+(np.sin(theta)/np.maximum(ry[None,None,:],.004))**2)
        frontness=np.clip(-np.sin(theta),0,1)
        side=np.abs(np.cos(theta))
        line=.41+(.35*frontness**2)+.025*side
        # Keep central face clear. Rounded nape and temples remain intact.
        field=np.minimum(oa-radius,radius-inner+.006)
        field=np.minimum(field,(Z-line)*.7)
        field=ndi.gaussian_filter(field.astype(np.float32),2.0)
        if float(field.max())<=0:raise RuntimeError("hair shell empty after smooth signed-distance reconstruction")
        hv,hf,_,_=marching_cubes(field,level=0,spacing=(step,step,step));hv+=np.array([gx[0],gy[0],gz[0]])
        # Source-guided surface locks. Braided bands are enabled for the
        # demonstrated braided source, not forced on all character styles.
        # These are inferred guide meshes with physical volume and taper.
        partsV=[hv];partsF=[hf];guide_count=0
        def scalp_pos(z,a,offset=0.):
            ri=float(np.interp(z,gz,rx));rj=float(np.interp(z,gz,ry));ri=max(.004,ri);rj=max(.004,rj)
            rr0=1/math.sqrt((math.cos(a)/ri)**2+(math.sin(a)/rj)**2)
            r=float(ndi.map_coordinates(outer,[[np.interp(z,gz,np.arange(len(gz)))],[a%(2*np.pi)*len(angles)/(2*np.pi)]],order=1,mode="wrap")[0])
            if r<rr0+.001:return None
            return np.array([np.interp(z,gz,hx)+(r+offset)*math.cos(a),np.interp(z,gz,hy)+(r+offset)*math.sin(a),z])
        def tube(points,width,depth):
            global_dummy=0
            pts=np.array(points);n=len(pts)
            if n<12:return
            vv=[];ff=[];sides=8
            for i,p in enumerate(pts):
                tangent=pts[min(n-1,i+1)]-pts[max(0,i-1)];tangent/=max(1e-9,np.linalg.norm(tangent))
                normal=np.array([p[0]-np.interp(p[2],gz,hx),p[1]-np.interp(p[2],gz,hy),0.])
                normal-=tangent*np.dot(normal,tangent);normal/=max(1e-9,np.linalg.norm(normal))
                cross=np.cross(tangent,normal);t=i/max(1,n-1);taper=max(.15,math.sin(math.pi*t)**.35)
                for j in range(sides):
                    a=2*math.pi*j/sides;vv.append(p+taper*(cross*width*math.cos(a)+normal*depth*math.sin(a)))
            for i in range(n-1):
                for j in range(sides):
                    k=(j+1)%sides;a=i*sides+j;b=i*sides+k;ff.extend(((a,b,b+sides),(a,b+sides,a+sides)))
            # Closed tapered ends.
            ff.extend((0,j+1,j) for j in range(1,sides-1));start=(n-1)*sides
            ff.extend((start,start+j,start+j+1) for j in range(1,sides-1))
            offset=sum(len(v) for v in partsV);partsV.append(np.array(vv));partsF.append(np.array(ff,int)+offset)
        # Guide lines vary around the crown and flow toward the rear.
        for sign in (-1,1):
            for j in range(14):
                a0=(-math.pi/2)+(sign*(.20+j*.12));a1=math.pi/2+sign*(.35+j*.035)
                # Pick the shortest angular path from the front to rear.
                da=(a1-a0+math.pi)%(2*math.pi)-math.pi
                points=[]
                for t in np.linspace(0,1,50):
                    z=.96-.30*t+.035*math.sin(math.pi*t);p=scalp_pos(z,a0+da*t,.002)
                    if p is not None:points.append(p)
                if len(points)>=38:
                    tube(points,.007,.0025);guide_count+=1
        style=os.environ.get("HAIR_STYLE","auto")
        braid_count=0
        if style=="braided":
            # Two three-strand bands. Their location follows the source's
            # visible side-to-back braid and the measured shell radius.
            for sign in (-1,1):
                a0=-math.pi/2+sign*.95;a1=math.pi/2+sign*.25
                da=(a1-a0+math.pi)%(2*math.pi)-math.pi
                basepts=[]
                for t in np.linspace(0,1,78):
                    p=scalp_pos(.88-.24*t,a0+da*t,.007)
                    if p is not None:basepts.append(p)
                if len(basepts)<55:continue
                pp=np.array(basepts);n=len(pp)
                for k in range(3):
                    points=[]
                    for i,p in enumerate(pp):
                        tangent=pp[min(n-1,i+1)]-pp[max(0,i-1)];tangent/=max(1e-8,np.linalg.norm(tangent))
                        normal=np.array([p[0]-np.interp(p[2],gz,hx),p[1]-np.interp(p[2],gz,hy),0.]);normal-=tangent*np.dot(normal,tangent);normal/=max(1e-8,np.linalg.norm(normal))
                        cross=np.cross(tangent,normal);phase=2*math.pi*(4.5*i/(n-1)+k/3)
                        points.append(p+.014*math.cos(phase)*cross+.009*math.sin(phase)*normal)
                    tube(points,.010,.006);braid_count+=1
        hv=np.concatenate(partsV);hf=np.concatenate(partsF)
        A["hair_guides"]={"style":style,"surface_lock_count":guide_count,"braid_strand_count":braid_count,"inferred_guide_geometry":True,"source_detail":"detail_braid.png","not_strand_identity_approved":True}
        hmat=material("Hair projected source",(.28,.22,.18));hair=mesh("Character_hair",hv,hf.tolist(),hmat)
        bm=bmesh.new();bm.from_mesh(hair.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(hair.data);bm.free()
        bpy.ops.object.select_all(action="DESELECT");hair.select_set(True);bpy.context.view_layer.objects.active=hair
        mod=hair.modifiers.new("Rounded source hull","SMOOTH");mod.factor=.42;mod.iterations=6;bpy.ops.object.modifier_apply(modifier=mod.name)
        # Color from original images, weighted by view direction. Vertex
        # colors are retained in GLB; no texture synthesized by an image API.
        hv=np.array([tuple(x.co) for x in hair.data.vertices]);norm=np.array([tuple(x.normal) for x in hair.data.vertices])
        acc=np.zeros((len(hv),3));den=np.zeros(len(hv))
        for hd in hairdata:
            v0=views[hd["name"]];ang=math.radians(hd["angle"]);axis=np.array([math.cos(ang),math.sin(ang),0]);out=np.array([math.sin(ang),-math.cos(ang),0])
            sx=(v0["cx"]+(hv@axis)*v0["h"]-hd["offset"][0])/hd["scale"];sy=(v0["q"]["top"]+(1-hv[:,2])*v0["h"]-hd["offset"][1])/hd["scale"]
            mask=ndi.map_coordinates(hd["color_mask"].astype(float),[sy,sx],order=1,mode="constant",cval=0)
            w=np.maximum(0,norm@out)**5*mask**4
            for ch in range(3):acc[:,ch]+=w*ndi.map_coordinates(hd["rgb"][:,:,ch].astype(float),[sy,sx],order=1,mode="nearest")
            den+=w
        fallback=np.median(hairdata[0]["rgb"][hairdata[0]["color_mask"]],axis=0)
        col=np.tile(fallback,(len(hv),1)).astype(float);ok=den>1e-7;col[ok]=acc[ok]/den[ok,None];col/=255
        ca=hair.data.color_attributes.new(name="HairOriginalColor",type="FLOAT_COLOR",domain="POINT")
        for a,c in zip(ca.data,col):
            linear=np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4);a.color=(*linear,1)
        nodes=hmat.node_tree.nodes;vc=nodes.new("ShaderNodeVertexColor");vc.layer_name=ca.name;hmat.node_tree.links.new(vc.outputs["Color"],nodes.get("Principled BSDF").inputs["Base Color"])
        # UV atlas from actual projected vertex colors; Workbench TEXTURE
        # and GLB both display hair color rather than a plain clay block.
        hc=hv.copy();hc[:,0]-=np.interp(hv[:,2],gz,hx);hc[:,1]-=np.interp(hv[:,2],gz,hy)
        uvx=np.mod(np.arctan2(hc[:,1],hc[:,0])/(2*np.pi),1.);uvz=np.clip((hv[:,2]-gz[0])/(gz[-1]-gz[0]),0,1)
        # Nearest angular/height surface samples, including periodic seam.
        pairs=np.stack((uvx,uvz),axis=1);aug=np.concatenate((pairs,pairs+[1,0],pairs-[1,0]));co=np.concatenate((col,col,col))
        W,H=1024,1024;uu,vv0=np.meshgrid(np.linspace(0,1,W),np.linspace(1,0,H))
        _,near0=cKDTree(aug).query(np.stack((uu.ravel(),vv0.ravel()),axis=1))
        atlas=np.uint8(np.clip(co[near0].reshape(H,W,3)*255,0,255));path=O/"hair_projected_uv.png";Image.fromarray(atlas).save(path)
        uv=hair.data.uv_layers.new(name="Hair angular UV")
        for poly in hair.data.polygons:
            ix=np.array(poly.vertices);u=uvx[ix].copy()
            if np.ptp(u)>.5:u[u<.5]+=1
            for j,li in enumerate(poly.loop_indices):uv.data[li].uv=(float(u[j]),float(uvz[ix[j]]))
        tex=bpy.data.images.load(str(path.resolve()));tex.pack();node=nodes.new("ShaderNodeTexImage");node.image=tex;nodes.active=node
        hmat.node_tree.links.new(node.outputs["Color"],nodes.get("Principled BSDF").inputs["Base Color"])
        # Hair motion is an independent shape-key test, not a validated physics rig.
        hair.shape_key_add(name="Basis")
        for k,sign in (("hair_sway_L",-1),("hair_sway_R",1)):
            kb=hair.shape_key_add(name=k)
            for p,vv0 in zip(kb.data,hv):
                w=float(np.clip((.80-vv0[2])/.45,0,1))**2;p.co=Vector(vv0+np.array([sign*.025*w,0,0]))
        A["parts"]["hair"]={"passed":True,"vertices":len(hv),"faces":len(hf),"observed_color_fraction":float(ok.mean()),"source_views":[{k:v for k,v in d.items() if k in ("name","registration","error")} for d in hairdata],"type":"rounded shell with tapered guide locks and optional three-strand bands, source hair-color UV; strand details not validated","sway_test":True}
        hair_parts=[hair]
        helper=runpy.run_path("tools/face-reconstruction/p383_hair_parts.py")
        A["hair_regression"]=helper["fit"](hair,headV,hairdata,views,render,O,scene,material,montage);save()
        hair_parts,hair_rig,hair_chains,part_report=helper["split_rig"](hair,scene,mesh,headV,O,render,montage)
        hair=hair_parts[0]
        A["hair_part_dimensions"]=part_report;A["hair_bones"]={"chains":len(hair_chains),"bones":1+3*len(hair_chains),"root_fixed":True,"physics_verified":False}
        (O/"hair_part_dimensions.json").write_text(json.dumps(part_report,indent=2))
        # Compare each independently editable region in isolation.
        partpics=[]
        for name,angle in (("crown",0),("front",0),("side_L",90),("side_R",270),("back",180),("locks",45)):
            for ob in hair_parts:
                ob.hide_render=not (ob.name.endswith("_"+name) if name!="locks" else "_lock_" in ob.name)
            partpics.append((render("hair_part_"+name+".jpg",angle),name))
        hide_hair(False);montage(partpics,"hair_parts_review.jpg",cols=3)
        stage("hair")
    except Exception as exc:
        A["parts"]["hair"]={"passed":False,"reason":str(exc)};A["errors"].append("hair: "+str(exc));save();traceback.print_exc()
    # Actual source comparison and render montage. Hair uses Workbench
    # vertex color view for a separate check; GLB carries material colors.
    export("complete_candidate_INCOMPLETE")
    items=[]
    for n,a,e in (("front",0,0),("left45",45,0),("left90",90,0),("back",180,0),("right90",270,0),("right45",315,0),("top",0,89),("bottom",0,-89)):
        items.append((render("complete_"+n+".jpg",a,e),n))
        montage(items,"complete_texture_review.jpg")
    if hair is not None:
        # Hair-only review from all angles.
        hidden=[]
        for ob in scene.objects:
            if ob.type=="MESH" and ob not in hair_parts:hidden.append(ob);ob.hide_render=True
        hi=[]
        for n,a in (("front",0),("left45",45),("left90",90),("back",180),("right90",270)):
            hi.append((render("hair_only_"+n+".jpg",a,kind="VERTEX"),n))
            montage(hi,"hair_review.jpg",cols=3)
        for ob in hidden:ob.hide_render=False
    # Actual hair coverage and assembled cranial silhouette. Source
    # hair-color segmentation remains a proxy, not strand ground truth.
    hair_measure={};hair_diag=[]
    if hair is not None and A["parts"].get("hair",{}).get("passed"):
        white_h=material("Hair diagnostic white",(1,1,1));black_h=material("Hair diagnostic black",(0,0,0))
        saved={}
        for ob in scene.objects:
            if ob.type=="MESH" and not ob.hide_render:
                saved[ob.name]=list(ob.data.materials)
                for i in range(len(ob.data.materials)):ob.data.materials[i]=white_h if ob in hair_parts else black_h
        scene.world.color=(0,0,0)
        for hd in hairdata:
            n=hd["name"];v0=views[n];k=1.24*v0["h"]/512;sc=hd["scale"];off=hd["offset"]
            affine=(k/sc,0,(v0["cx"]-k*256-off[0])/sc,0,k/sc,(v0["q"]["top"]+v0["h"]/2-k*256-off[1])/sc)
            target_mask=np.asarray(Image.fromarray(hd["color_mask"].astype(np.uint8)*255).transform((512,512),Image.Transform.AFFINE,affine,Image.Resampling.NEAREST))>127
            actual=np.asarray(render("hair_visible_mask_"+n+".png",hd["angle"],kind="MATERIAL",flat=True).convert("RGB")).max(axis=2)>127
            actual_rows=[];ref_rows=[];errors=[]
            for y in range(512):
                srcx=np.flatnonzero(target_mask[y]);gotx=np.flatnonzero(actual[y])
                if len(srcx):ref_rows.append([y,int(srcx.min()),int(srcx.max()),int(len(srcx))])
                if len(gotx):actual_rows.append([y,int(gotx.min()),int(gotx.max()),int(len(gotx))])
                if len(srcx)>3:errors.append(abs((int(gotx.max()-gotx.min()) if len(gotx) else 0)-int(srcx.max()-srcx.min()))/max(4,int(srcx.max()-srcx.min())))
            iou=float((actual&target_mask).sum()/max(1,(actual|target_mask).sum()))
            hair_measure[n]={"visible_mask_iou_proxy":iou,"row_span_mean_relative_error":float(np.mean(errors)) if errors else None,"source_rows":ref_rows,"model_rows":actual_rows}
            rgb=np.zeros((512,512,3),np.uint8);rgb[actual&target_mask]=[75,220,150];rgb[target_mask&~actual]=[255,70,70];rgb[actual&~target_mask]=[70,155,255]
            hair_diag.append((Image.fromarray(rgb),n+" hair proxy %.1f%%"%(100*iou)))
        scene.world.color=(.13,.13,.13)
        for name,ms in saved.items():
            for i,m in enumerate(ms):bpy.data.objects[name].data.materials[i]=m
        montage(hair_diag,"hair_dimension_review.jpg",cols=3)
        # Show native image and actual textured render at identical alignment.
        overlay=[]
        for hd in hairdata:
            n=hd["name"];v0=views[n];k=1.24*v0["h"]/512;sc=hd["scale"];off=hd["offset"]
            af=(k/sc,0,(v0["cx"]-k*256-off[0])/sc,0,k/sc,(v0["q"]["top"]+v0["h"]/2-k*256-off[1])/sc)
            ref=Image.fromarray(hd["rgb"]).convert("RGB").transform((512,512),Image.Transform.AFFINE,af,Image.Resampling.BICUBIC)
            actual=render("hair_final_overlay_"+n+".jpg",hd["angle"],flat=True)
            overlay.extend([(ref,n+" source"),(actual,n+" actual")]+[(Image.blend(ref,actual,t),str(int(t*100))+"% model") for t in (.25,.50,.75)])
            montage(overlay,"hair_transparent_review.jpg",cols=5,cell=280)
    (O/"actual_hair_dimensions.json").write_text(json.dumps(hair_measure,indent=2))
    A["hair_dimension_comparison"]={n:{k:v for k,v in d.items() if k not in ("source_rows","model_rows")} for n,d in hair_measure.items()};save()
    # Bald neutral render with hair hidden, source overlay and measured IoU.
    if hair is not None:hide_hair(True)
    over=[];metrics={}
    white=material("Diagnostic white",(1,1,1));saved={}
    for n,v0 in views.items():
        a=v0["a"];k=1.24*v0["h"]/512;tr=(k,0,v0["cx"]-k*256,0,k,v0["q"]["top"]+v0["h"]/2-k*256)
        ref=Image.open(N/("bald_"+n+".png")).convert("RGB").transform((512,512),Image.Transform.AFFINE,tr,Image.Resampling.BICUBIC)
        got=render("bald_final_"+n+".jpg",a,flat=True)
        over.extend([(ref,n+" original"),(got,n+" actual"),(Image.blend(ref,got,.25),"25% model"),(Image.blend(ref,got,.5),"50% model"),(Image.blend(ref,got,.75),"75% model")]);montage(over,"transparent_bald_review.jpg",cols=5,cell=300)
        saved={}
        for ob in scene.objects:
            if ob.type=="MESH" and not ob.hide_render:
                saved[ob.name]=list(ob.data.materials)
                for i in range(len(ob.data.materials)):ob.data.materials[i]=white
        scene.world.color=(0,0,0)
        # render sets background mode, not world color.
        mi=render("mask_"+n+".png",a,kind="MATERIAL",flat=True)
        scene.world.color=(.13,.13,.13)
        for name,ms in saved.items():
            ob=bpy.data.objects[name]
            for i,m in enumerate(ms):ob.data.materials[i]=m
        mask=np.asarray(mi.convert("RGB")).max(axis=2)>127
        tgt=np.asarray(Image.fromarray(v0["q"]["mask"].astype(np.uint8)*255).transform((512,512),Image.Transform.AFFINE,tr,Image.Resampling.NEAREST))>127
        metrics[n]={"iou":float((mask&tgt).sum()/max(1,(mask|tgt).sum()))}
        # Rows of the real neck render in the same camera coordinates.
        neckrows=[]
        for z0 in stations:
            yy=int(round(256+(.5-z0)*512/1.24));yy=int(np.clip(yy,0,511))
            sx=np.flatnonzero(tgt[yy]);gx0=np.flatnonzero(mask[yy])
            if len(sx):
                sw=int(sx.max()-sx.min()+1);gw=int(gx0.max()-gx0.min()+1) if len(gx0) else 0
                neckrows.append({"z":float(z0),"source_width_render_px":sw,"actual_width_render_px":gw,"relative_error":abs(gw-sw)/sw})
        metrics[n]["neck_rows"]=neckrows
        metrics[n]["neck_mean_width_error"]=float(np.mean([d["relative_error"] for d in neckrows])) if neckrows else None

    A["actual_bald_silhouettes"]=metrics
    (O/"actual_neck_dimensions.json").write_text(json.dumps({n:d["neck_rows"] for n,d in metrics.items()},indent=2));stage("neutral_renders")
    black=material("Diagnostic black",(0,0,0));saved={}
    for ob in scene.objects:
        if ob.type=="MESH" and not ob.hide_render:
            saved[ob.name]=list(ob.data.materials)
            for i in range(len(ob.data.materials)):ob.data.materials[i]=white if ob.name.startswith("Character_eye_") else black
    scene.world.color=(0,0,0)
    eye_mask=np.asarray(render("visible_eye_mask.png",kind="MATERIAL",flat=True).convert("RGB")).max(axis=2)>127
    scene.world.color=(.13,.13,.13)
    for name,ms in saved.items():
        for i,m in enumerate(ms):bpy.data.objects[name].data.materials[i]=m
    eye_metrics={};refmask=Image.new("L",(512,512));dr=ImageDraw.Draw(refmask)
    for side,ids in (("L",eyeL),("R",eyeR)):
        d=ImageDraw.Draw(refmask)
        d.polygon([(float(256+target[i,0]*512/1.24),float(256+(.5-target[i,1])*512/1.24)) for i in ids],fill=255)
    rm=np.array(refmask)>127
    for side,sl in (("L",slice(0,256)),("R",slice(256,512))):
        g=eye_mask[:,sl];r=rm[:,sl]
        eye_metrics[side]={"visible_iou":float((g&r).sum()/max(1,(g|r).sum())),"actual_area_px":int(g.sum()),"reference_area_px":int(r.sum())}
    rgba=np.zeros((512,512,3),np.uint8);rgba[rm&eye_mask]=[80,230,150];rgba[rm&~eye_mask]=[255,75,75];rgba[eye_mask&~rm]=[70,155,255]
    Image.fromarray(rgba).save(O/"eye_aperture_review.jpg",quality=96)
    A["eye_aperture"]=eye_metrics;save()
    # Every detected action is rendered and exported as an actual shape-key
    # animation clip, not a source image or a label-only placeholder.
    animobs=[ob for ob in scene.objects if ob.type=="MESH" and ob.data.shape_keys and ob not in hair_parts]
    action_review=[]
    for name in actions:
        if name not in morphs:continue
        for ob in animobs:
            kb=ob.data.shape_keys.key_blocks.get(name)
            if kb:kb.value=1.
        pic=render("action_"+name+".jpg",center=(0,-.02,.60),zoom=.86)
        original=Image.open(N/(actions[name]+".png")).convert("RGB")
        action_review.extend([(original,name+" source"),(pic,name+" actual morph")]);montage(action_review,"expression_viseme_review.jpg",cols=4,cell=280)
        for ob in animobs:
            kb=ob.data.shape_keys.key_blocks.get(name)
            if kb:kb.value=0.
    for name in ("blink_L","blink_R"):
        for ob in animobs:
            kb=ob.data.shape_keys.key_blocks.get(name)
            if kb:kb.value=1.
        render(name+".jpg",center=(0,-.02,.66),zoom=.62)
        for ob in animobs:
            kb=ob.data.shape_keys.key_blocks.get(name)
            if kb:kb.value=0.
    # Evaluate actual visible oral interior, not just the presence of
    # morph names. Render diagnostic white oral surfaces against black skin.
    mouthmetrics={};mouthitems=[]
    for name in "AIUEO":
        if name not in morphs or name not in A.get("mouth_targets",{}):continue
        for ob in animobs:
            kb=ob.data.shape_keys.key_blocks.get(name)
            if kb:kb.value=1.
        saved={}
        for ob in scene.objects:
            if ob.type=="MESH" and not ob.hide_render:
                saved[ob.name]=list(ob.data.materials)
                oralpart=ob.name.startswith(("Character_oral_","Character_teeth_","Character_tongue"))
                for i in range(len(ob.data.materials)):ob.data.materials[i]=white if oralpart else black
        scene.world.color=(0,0,0);got=np.asarray(render("mouth_mask_"+name+".png",kind="MATERIAL",flat=True).convert("RGB")).max(axis=2)>127
        scene.world.color=(.13,.13,.13)
        for objname,ms in saved.items():
            for i,m in enumerate(ms):bpy.data.objects[objname].data.materials[i]=m
        ref=Image.new("L",(512,512));d=ImageDraw.Draw(ref)
        d.polygon([(float(256+x*512/1.24),float(256+(.5-z)*512/1.24)) for x,z in A["mouth_targets"][name]["inner_polygon"]],fill=255)
        expected=np.array(ref)>127
        iou=float((got&expected).sum()/max(1,(got|expected).sum()))
        def aperture_columns(mask):
            out=[]
            for xx in np.flatnonzero(mask.any(axis=0)):
                yy=np.flatnonzero(mask[:,xx]);out.append([int(xx),int(yy.min()),int(yy.max()),int(len(yy))])
            return out
        mouthmetrics[name]={"actual_open_pixels":int(got.sum()),"source_open_pixels":int(expected.sum()),"visible_mouth_iou":iou,"actual_columns_x_top_bottom_count":aperture_columns(got),"source_columns_x_top_bottom_count":aperture_columns(expected)}
        diag=np.zeros((512,512,3),np.uint8);diag[got&expected]=[70,230,150];diag[expected&~got]=[255,70,70];diag[got&~expected]=[70,155,255]
        mouthitems.extend([(render("mouth_actual_"+name+".jpg",center=(0,-.02,.47),zoom=.55),name+" actual"),(Image.fromarray(diag),name+" IoU %.1f%%"%(100*iou))])
        montage(mouthitems,"mouth_aperture_review.jpg",cols=4,cell=300)
        if name=="A":
            if hair is not None:hide_hair(False)
            aa=[]
            for n,ang in (("front",0),("left45",45),("left90",90),("right45",315)):
                aa.append((render("open_with_hair_"+n+".jpg",ang),n+" actual A"))
                montage(aa,"open_with_hair_review.jpg",cols=4)
            if hair is not None:hide_hair(True)
        for ob in animobs:
            kb=ob.data.shape_keys.key_blocks.get(name)
            if kb:kb.value=0.
    A["mouth_aperture"]=mouthmetrics
    (O/"actual_mouth_dimensions.json").write_text(json.dumps(mouthmetrics,indent=2));save()
    if hair is not None:hide_hair(False)
    # One preview timeline, with named markers for individual action ranges.
    # All mesh shape keys remain independently addressable by runtime.
    frame=1;fps=30;scene.render.fps=fps;clips={}
    for name in list(morphs):
        clips[name]={"start_frame":frame,"peak_frame":frame+6,"end_frame":frame+12}
        scene.timeline_markers.new(name,frame=frame)
        for ob in scene.objects:
            if ob.type!="MESH" or not ob.data.shape_keys:continue
            kb=ob.data.shape_keys.key_blocks.get(name)
            if not kb:continue
            for f,val in ((frame,0.),(frame+6,1.),(frame+12,0.)):
                kb.value=val;kb.keyframe_insert(data_path="value",frame=f)
        frame+=14
    if hair_rig is not None:
        for name,sign in (("hair_sway_L",-1),("hair_sway_R",1)):
            clips[name]={"start_frame":frame,"peak_frame":frame+6,"end_frame":frame+12}
            scene.timeline_markers.new(name,frame=frame)
            for names,_,_ in hair_chains.values():
                for i,n in enumerate(names):
                    b=hair_rig.pose.bones[n];b.rotation_mode="XYZ"
                    for f,s in ((frame,0),(frame+6,sign),(frame+12,0)):
                        b.rotation_euler=(0,0,s*float(hair_rig.get("safe_sway_amplitude_proxy",0.))*(.035+.025*i));b.keyframe_insert(data_path="rotation_euler",frame=f)
            frame+=14
    scene.frame_start=1;scene.frame_end=frame;scene.frame_set(1)
    A["animation"]={"fps":fps,"clips":clips,"format":"shape keys and preview timeline","voice_sync":"runtime viseme names and timing metadata only; no audio alignment executed"}
    (O/"viseme_mapping.json").write_text(json.dumps({"visemes":{n:clips[n] for n in "AIUEO" if n in clips},"runtime":"set morph weights from voice phoneme timestamps; no audio provided"},indent=2))
    export("complete_candidate_INCOMPLETE")
    stage("animations_exported")
    A["status"]="review_only";A["quality_pass"]=False
    A["checks"]={"all_bald_iou_90":all(v["iou"]>=.90 for v in metrics.values()),"patch_assy":A["patch_assy"]["passed"],"all_required_morphs":all(action_records.get(n,{}).get("passed",False) for n in actions),"all_patch_regions":all(A["parts"].get(n,{}).get("passed",False) for n in list(region_ids)+["ear_L","ear_R"]),"hair_generated":bool(A["parts"].get("hair",{}).get("passed",False)),"hair_bone_chains":bool(hair_chains),"hair_sway_proxy":hair_rig is not None and float(hair_rig.get("safe_sway_amplitude_proxy",0.))>0,"hair_regression_nonregression":bool(A.get("hair_regression")) and all(A["hair_regression"]["final"][n]>=v-.006 for n,v in A["hair_regression"]["baseline"].items()),"eye_aperture_90":all(v["visible_iou"]>=.90 for v in eye_metrics.values()),"mouth_aperture_90":len(mouthmetrics)==5 and all(v["visible_mouth_iou"]>=.90 for v in mouthmetrics.values()),"oral_slit":A["oral_slit"]["passed"],"neck_width_10pct":all(d["neck_mean_width_error"] is not None and d["neck_mean_width_error"]<=.10 for d in metrics.values()),"skin_color_nonregression":A["skin_color"]["after_mae"]<=A["skin_color"]["before_mae"]+.005,"hair_mask_proxy_90":len(hair_measure)>=3 and all(d["visible_mask_iou_proxy"]>=.90 for d in hair_measure.values()),"identity_approved":False,"oral_collision_verified":False,"hair_strand_quality_verified":False}
    A["limitations"]=["Open facial skin patches share neutral and morph boundaries; not closed independently sculpted organs.","Eye globe visibility and actual source aperture still require validation.","Hair hull and oral interior are inferred. No strand-level likeness or collision approval.","Source views have uncalibrated relative depth and low native resolution.","Voice synchronization not tested without audio.","No automatic publication of unapproved candidate."]
    save()
    # Stage completion is distinct from quality. The workflow must remain
    # failure/review-only when any required verification is missing.
    if not all(A["checks"].values()):raise RuntimeError("full pipeline rendered; final quality or required verification incomplete")
try:main()
except Exception as exc:
    A["errors"].append(str(exc));save();traceback.print_exc();raise
