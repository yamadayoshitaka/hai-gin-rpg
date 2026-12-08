"""P417 native groom silhouette trial in Blender. No old character hair geometry.
Four horizontal observations are registered; top/underside retained separately.
Review-only until measured render, component, and collision gates pass."""
import bpy,bmesh,math,json,hashlib,os,runpy,traceback
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes
from PIL import Image,ImageDraw,ImageOps
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path("work/p417");O.mkdir(parents=True,exist_ok=True)
N=Path("work/p412/native")
F=Path("work/p386")
A={"revision":"P417","status":"failure","releaseApproved":False,"quality_pass":False,"target_iou":.95,"stages":{},"parts":{}}
def save(): (O/"audit.json").write_text(json.dumps(A,indent=2,allow_nan=False))
def stage(n): A["stages"][n]="done";save()
def montage(items,name,cols=4,cell=320):
    if not items:return
    out=Image.new("RGB",(cols*cell,math.ceil(len(items)/cols)*(cell+24)),(35,35,39));d=ImageDraw.Draw(out)
    for i,(im,n) in enumerate(items):
        im=ImageOps.contain(im.convert("RGB"),(cell-4,cell-4));x=i%cols*cell;y=i//cols*(cell+24);out.paste(im,(x+(cell-im.width)//2,y));d.text((x+5,y+cell+3),n,fill="white")
    out.save(O/name,quality=94)
def load(n):return np.asarray(Image.open(N/(n+".png")).convert("RGB"),np.uint8)
def mask(im):
    b=np.r_[im[:,0:3].reshape(-1,3),im[:,-3:].reshape(-1,3)]
    bg=np.median(b,axis=0);delta=np.linalg.norm(im.astype(float)-bg,axis=2)
    m=ndi.binary_closing(delta>15,iterations=1)
    lab,_=ndi.label(m);cnt=np.bincount(lab.ravel());cnt[0]=0
    m=np.isin(lab,np.flatnonzero(cnt>=max(9,round(m.size*.0003))))
    assert .03<m.mean()<.88,"invalid isolated groom foreground"
    return m
def blue(im):
    r,g,b=np.moveaxis(im.astype(float),2,0)
    return (b>r*1.07)&(b>g*1.07)&(b>35)&(r<135)
def tree_for(obs,evaluated=False):
    vv=[];ff=[];dg=bpy.context.evaluated_depsgraph_get()
    for ob in obs:
        eo=ob.evaluated_get(dg) if evaluated else ob;me=eo.to_mesh() if evaluated else eo.data;off=len(vv)
        vv.extend(eo.matrix_world@v.co for v in me.vertices);ff.extend(tuple(off+i for i in p.vertices) for p in me.polygons)
        if evaluated:eo.to_mesh_clear()
    return BVHTree.FromPolygons(vv,ff,all_triangles=False)
def signed(tree,p):
    hit,n,_,dist=tree.find_nearest(Vector(p))
    if hit is None:return 1.
    return float((Vector(p)-hit).dot(n))
def main():
    base=json.loads((F/"audit.json").read_text());source=json.loads(Path("work/p412/audit.json").read_text())
    assert base["revision"]=="P415" and base["stages"]["face_stage_review_complete"]=="done" and base["patch_assy"]["passed"]
    assert base["p415_source_contract"]["source_sha256"]==source["source_sha256"]==hashlib.sha256(Path(os.environ["FACE_SHEET"]).read_bytes()).hexdigest()
    dims=json.loads((F/"source_dimensions.json").read_text())
    lms=json.loads((F/"action_source_landmarks.json").read_text())
    bpy.ops.wm.open_mainfile(filepath=str((F/"complete_candidate_INCOMPLETE.blend").resolve()))
    scene=bpy.context.scene;scene.frame_set(1)
    skin=bpy.data.objects["Character_skin_continuous"];assert skin and skin.data.shape_keys
    # Preserve face animation and existing topology. New hair only.
    assert not any(o.name.startswith("Character_hair_") for o in scene.objects)
    neutral=tree_for([skin]);head=np.array([tuple(skin.matrix_world@v.co) for v in skin.data.vertices])
    A["input"]={"sha256":source["source_sha256"],"base_face_stage":"P416","old_hair_used":False}
    src=runpy.run_path("tools/face-reconstruction/p372_common_input.py",run_name="p417_source")
    VIEWS={"front":("front",0),"left90":("left_facing",90),"back":("back",180),"right90":("right_facing",270)}
    views={};pics=[]
    for n,(label,angle) in VIEWS.items():
        bald=load("bald_"+label);attached=load("hair_head_"+label);groom=load("groom_"+label)
        gm=mask(groom);q=src["prepare"](Image.fromarray(bald),"bald");h=float(q["bottom"]-q["top"]);cx=float(np.median(q["center"][145:365]));top=float(q["top"])
        # Use the same neutral face coordinates as P414/P416. Match stable
        # projected facial landmarks between hair-on and bald portraits.
        key="hair_"+n;bk="bald_"+n
        if n!="back" and lms.get(key,{}).get("detected") and lms.get(bk,{}).get("detected"):
            aa=np.array(lms[key]["points"]);bb=np.array(lms[bk]["points"])
            ids=[1,4,6,19,33,133,152,168,263,362,291,61] if n=="front" else [1,4,6,19,152,168]
            x=aa[ids,:2];y=bb[ids,:2];xm=x.mean(0);ym=y.mean(0)
            scale=float(np.clip(np.sum((x-xm)*(y-ym))/max(1e-7,np.sum((x-xm)**2)),.65,1.45))
            shift=ym-scale*xm;err=float(np.median(np.linalg.norm(x*scale+shift-y,axis=1)))
        else:
            scale=bald.shape[0]/attached.shape[0];shift=np.array([(bald.shape[1]-attached.shape[1]*scale)/2,0.]);err=None
        # Register isolated hair with its attached portrait. Search bounded
        # isotropic scale and translation using the matching native hair color
        # and gradient pattern on mask interior (not surrounding skin).
        import cv2
        gray=cv2.cvtColor(groom,cv2.COLOR_RGB2GRAY).astype(np.float32)
        target=cv2.cvtColor(attached,cv2.COLOR_RGB2GRAY).astype(np.float32)
        gy,gx=np.where(gm);box=(int(gx.min()),int(gy.min()),int(gx.max()+1),int(gy.max()+1))
        x0,y0,x1,y1=box;core=ndi.binary_erosion(gm,iterations=2)
        core&=~blue(groom)
        if core.sum()<25:core=gm
        pad=round(max(attached.shape[:2])*.3);t=np.pad(target,pad,mode="edge")
        best=None;nominal=attached.shape[0]/groom.shape[0]
        for ss in np.linspace(nominal*.82,nominal*1.18,19):
            w=max(4,round((x1-x0)*ss));hh=max(4,round((y1-y0)*ss))
            templ=cv2.resize(gray[y0:y1,x0:x1],(w,hh));m=cv2.resize(core[y0:y1,x0:x1].astype(np.uint8),(w,hh),interpolation=cv2.INTER_NEAREST)*255
            if w>t.shape[1] or hh>t.shape[0] or not m.any():continue
            out=cv2.matchTemplate(t,templ,cv2.TM_CCORR_NORMED,mask=m)
            out=np.nan_to_num(out,nan=-1,posinf=-1,neginf=-1)
            # Limit search around original matching framing.
            yy,xx=np.indices(out.shape);dx=xx-pad-x0*ss;dy=yy-pad-y0*ss
            permitted=(abs(dx)<attached.shape[1]*.17)&(abs(dy)<attached.shape[0]*.17)
            out[~permitted]=-1
            ix=np.unravel_index(np.argmax(out),out.shape);score=float(out[ix])-.015*abs(ss/nominal-1)
            if best is None or score>best[0]:best=(score,float(ss),np.array([ix[1]-pad-x0*ss,ix[0]-pad-y0*ss]))
        assert best is not None and best[0]>.65,(n,"hair registration failed")
        score,gs,gt=best;factor=gs*scale;offset=gt*scale+shift
        # Map raw isolated hair mask into native bald reference frame.
        mat=np.array([[factor,0,offset[0]],[0,factor,offset[1]]],float)
        size=(bald.shape[1],bald.shape[0])
        reg=cv2.warpAffine(gm.astype(np.uint8),mat,size,flags=cv2.INTER_NEAREST)>0
        reg_rgb=cv2.warpAffine(groom,mat,size,flags=cv2.INTER_LINEAR)
        ribbon=cv2.warpAffine((blue(groom)&gm).astype(np.uint8),mat,size,flags=cv2.INTER_NEAREST)>0
        assert reg.sum()>100
        Image.fromarray(np.uint8(reg)*255).save(O/(n+"_mask.png"))
        Image.fromarray(reg_rgb).save(O/(n+"_registered.png"))
        overlay=attached.copy()
        # Review in bald coordinate space (same as mesh projection).
        overlay=bald.copy();overlay[reg]=(.38*overlay[reg]+.62*reg_rgb[reg]).astype(np.uint8)
        pics.extend([(Image.fromarray(groom),n+" isolated"),(Image.fromarray(overlay),n+" registered on bald")])
        rad=math.radians(angle);axis=np.array([math.cos(rad),math.sin(rad),0.])
        views[n]={"a":angle,"h":h,"cx":cx,"top":top,"axis":axis,"mask":reg,"rgb":reg_rgb,"ribbon":ribbon,"distance":ndi.distance_transform_edt(~reg)}
        A.setdefault("registration",{})[n]={"raw_native_size":list(groom.shape[:2][::-1]),"scale":factor,"offset":offset.tolist(),"masked_correlation_proxy":score,"portrait_landmark_median_px":err,"native_hair_pixels":int(gm.sum()),"registered_hair_pixels":int(reg.sum()),"not_independent_camera_calibration":True}
    for n in ("top","underside"):
        im=load("groom_"+n);m=mask(im);Image.fromarray(np.uint8(m)*255).save(O/(n+"_native_mask.png"));pics.append((Image.fromarray(im),n+" preserved observation"))
    montage(pics,"hair_registration_review.jpg");stage("source_registration")
    A["top_bottom_fit"]="native images retained; calibrated polar registration pending"
    # Four horizontal views determine the candidate volume. Use actual
    # bald coordinate calibration and a limited one-pixel tolerance.
    step=.006
    xs=np.arange(-.43,.431,step);ys=np.arange(-.50,.601,step);zs=np.arange(-.075,1.211,step)
    X,Y,Z=np.meshgrid(xs,ys,zs,indexing="ij",sparse=True)
    occ=np.ones((len(xs),len(ys),len(zs)),bool)
    for v in views.values():
        px=np.broadcast_to(v["cx"]+v["h"]*(X*v["axis"][0]+Y*v["axis"][1]),occ.shape)
        py=np.broadcast_to(v["top"]+(1-Z)*v["h"],occ.shape)
        dist=ndi.map_coordinates(v["distance"],[py,px],order=1,mode="constant",cval=100.)
        occ&=dist<=1.5
    idx=np.argwhere(occ);assert len(idx)>200,"insufficient four-view groom hull"
    points=np.column_stack((xs[idx[:,0]],ys[idx[:,1]],zs[idx[:,2]]))
    # Remove genuine skin volume; keep narrow root attachment only.
    clearance=np.array([signed(neutral,p) for p in points])
    keep=clearance>=.001
    occ[:]=False;idx=idx[keep];occ[tuple(idx.T)]=True
    lab,_=ndi.label(occ);counts=np.bincount(lab.ravel());counts[0]=0
    occ=np.isin(lab,np.flatnonzero(counts>=25));assert occ.sum()>200
    A["hull"]={"voxel_pitch_head_units":step,"outside_skin_voxels":int(occ.sum()),"native_views_used":list(views),"independent_top_bottom_fit":False,"hidden_volume_inferred":True}
    # Partition actual hull by anatomically registered spatial regions.
    # These are first-pass locks, not yet individually traced braid fibers.
    # Classify ribbon only where blue pixels are observed on rear or sides.
    label=np.zeros(occ.shape,np.uint8)
    ijk=np.argwhere(occ);p=np.column_stack((xs[ijk[:,0]],ys[ijk[:,1]],zs[ijk[:,2]]))
    x,y,z=p.T;tag=np.ones(len(p),np.uint8)
    # Independent crown, front fringe, lateral locks, rear/braid and nape.
    tag[(y<-.045)&(z>.58)&(z<.97)]=np.where(x[(y<-.045)&(z>.58)&(z<.97)]<0,2,3)
    lateral=(abs(x)>.10)&(y<.12)&(z<.70)
    tag[lateral]=np.where(x[lateral]<0,4,5)
    rear=(y>.055)&(z<.80);tag[rear]=6
    braid=(y>.02)&(z>.58)&(z<.85)&(abs(x)>.10);tag[braid]=np.where(x[braid]<0,7,8)
    bun=(y>.20)&(z>.36)&(z<.69);tag[bun]=9
    tag[(y>.10)&(z<.44)]=10
    ribbonvotes=np.zeros(len(p),int)
    for n in ("back","left90","right90"):
        v=views[n];px=v["cx"]+(p@v["axis"])*v["h"];py=v["top"]+(1-z)*v["h"]
        hit=ndi.map_coordinates(v["ribbon"].astype(float),[py,px],order=0,mode="constant",cval=0)>.5
        ribbonvotes+=hit
    tag[(ribbonvotes>=2)&(y>.09)]=11
    label[tuple(ijk.T)]=tag
    names={1:"crown",2:"fringe_L",3:"fringe_R",4:"sideburn_L",5:"sideburn_R",6:"rear_base",7:"braid_L",8:"braid_R",9:"bun",10:"nape",11:"ribbon"}
    # Shared image atlas contains registered, genuine source pixels. For
    # hidden triangles nearest measured mask sample is an inferred fill.
    tile=512;atlas=Image.new("RGB",(tile*2,tile*2))
    order=list(views)
    for j,n in enumerate(order):
        v=views[n];rgb=v["rgb"].copy();_,ni=ndi.distance_transform_edt(~v["mask"],return_indices=True)
        rgb[~v["mask"]]=rgb[ni[0][~v["mask"]],ni[1][~v["mask"]]]
        atlas.paste(Image.fromarray(rgb).resize((tile,tile),Image.Resampling.LANCZOS),(j%2*tile,j//2*tile))
    tex=O/"hair_native_projection_atlas.png";atlas.save(tex)
    im=bpy.data.images.load(str(tex.resolve()));im.pack()
    mat=bpy.data.materials.new("Hair native view atlas");mat.use_nodes=True
    bs=mat.node_tree.nodes.get("Principled BSDF");bs.inputs["Roughness"].default_value=.52
    node=mat.node_tree.nodes.new("ShaderNodeTexImage");node.image=im;mat.node_tree.links.new(node.outputs["Color"],bs.inputs["Base Color"]);mat.diffuse_color=(.43,.40,.37,1)
    parts=[];movable={}
    for k,name in names.items():
        region=label==k
        if region.sum()<20:
            A["parts"][name]={"generated":False,"voxels":int(region.sum())};continue
        # Smooth only narrow transition band; preserve fine locks.
        field=ndi.gaussian_filter(region.astype(np.float32),.65)
        if field.max()<=.35:continue
        vv,ff,_,_=marching_cubes(field,level=.35,spacing=(step,step,step),allow_degenerate=False)
        vv+=np.array([xs[0],ys[0],zs[0]])
        # Remove any skin penetration introduced by surface interpolation.
        moved=0
        for j,co in enumerate(vv):
            hit,normal,_,_=neutral.find_nearest(Vector(co))
            if hit is not None:
                d=float((Vector(co)-hit).dot(normal))
                if d<.0008:vv[j]=np.array(hit+normal*.0008);moved+=1
        mesh=bpy.data.meshes.new("Hair_"+name);mesh.from_pydata(vv.tolist(),[],ff.tolist());mesh.update()
        ob=bpy.data.objects.new("Character_hair_"+name,mesh);scene.collection.objects.link(ob);mesh.materials.append(mat)
        bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free()
        uv=mesh.uv_layers.new(name="Observed native projection")
        for poly in mesh.polygons:
            poly.use_smooth=True;normal=np.array(poly.normal)
            # Select closest-facing actual source; use adjacent masks where
            # the triangle is not observed in the nominal view.
            scores=[]
            for n,v in views.items():
                angle=math.radians(v["a"]);direction=np.array([math.sin(angle),-math.cos(angle),0.])
                co=np.array(poly.center);px=v["cx"]+co@v["axis"]*v["h"];py=v["top"]+(1-co[2])*v["h"]
                d=float(ndi.map_coordinates(v["distance"],[[py],[px]],order=1,mode="constant",cval=100.)[0])
                scores.append(float(normal@direction)-min(d,20)*.075)
            j=int(np.argmax(scores));v=views[order[j]];H,W=v["mask"].shape
            for li in poly.loop_indices:
                co=np.array(mesh.vertices[mesh.loops[li].vertex_index].co);px=v["cx"]+co@v["axis"]*v["h"];py=v["top"]+(1-co[2])*v["h"]
                u=np.clip((px+.5)/W,0.002,.998);t=np.clip((py+.5)/H,.002,.998)
                uv.data[li].uv=((j%2+u)/2,1-(j//2+t)/2)
        parts.append(ob);movable[ob.name]=name in ("fringe_L","fringe_R","sideburn_L","sideburn_R","nape","ribbon")
        A["parts"][name]={"generated":True,"voxels":int(region.sum()),"vertices":len(mesh.vertices),"faces":len(mesh.polygons),"clearance_adjusted_vertices":moved,"movable":movable[ob.name],"part_boundaries_inferred":True}
    assert len(parts)>=5,"insufficient separated groom components"
    stage("hair_meshes")
    # Save the candidate before any expensive motion tests.
    def export(name):
        bpy.ops.object.select_all(action="DESELECT")
        for ob in scene.objects:
            if ob.type in ("MESH","ARMATURE") and ob.name.startswith("Character_"):ob.select_set(True)
        bpy.ops.wm.save_as_mainfile(filepath=str((O/(name+".blend")).resolve()),copy=True,compress=True)
        bpy.ops.export_scene.gltf(filepath=str((O/(name+".glb")).resolve()),export_format="GLB",use_selection=True,export_morph=True,export_animations=True)
    export("hair_assembly_INCOMPLETE")
    rigmod=runpy.run_path("tools/face-reconstruction/p398_volume.py")
    rig,chains=rigmod["rig"](parts,movable,scene);assert chains,"no movable locks with bone chains"
    frames=json.loads((F/"frames.json").read_text());clips=frames["clips"]
    # Sample all existing action peaks and a bounded range of sway.
    # Never mark root-adjacent or between-frame clearance as fully proven.
    base_frames=sorted(set([1]+[v["peak_frame"] for v in clips.values()]))
    def check(amplitude,all_poses=True):
        trials=[];worst=0
        fs=base_frames if all_poses else [1]
        for f in fs:
            scene.frame_set(f);tree=tree_for([skin],True)
            for sign in ((-1,0,1) if amplitude else (0,)):
                for name,(bones,_,_) in chains.items():
                    for j,b in enumerate(bones):rig.pose.bones[b].rotation_mode="XYZ";rig.pose.bones[b].rotation_euler=(0,0,sign*amplitude*(j+1)/3)
                bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
                count=0;tested=0;min_d=1.
                for ob in parts:
                    ev=ob.evaluated_get(dg);me=ev.to_mesh()
                    try:
                        # Deterministic subsampling for the candidate search;
                        # final inspection below is still a sampled proxy.
                        stride=max(1,len(me.vertices)//1600)
                        for vi in range(0,len(me.vertices),int(stride)):
                            v=me.vertices[vi]
                            d=signed(tree,ev.matrix_world@v.co);tested+=1;min_d=min(min_d,d);count+=d<-.0015
                    finally:ev.to_mesh_clear()
                worst=max(worst,count);trials.append({"frame":f,"direction":sign,"penetration_samples":int(count),"tested":tested,"minimum_signed_distance":min_d})
        return worst,trials
    safe=0.;motion=[];neutral_worst,neutral_checks=check(0.,False)
    for amp in (.035,.018,.008):
        worst,checks=check(amp,False);motion.append({"amplitude":amp,"worst_penetration_samples":worst,"checks":checks})
        if worst==0:safe=amp;break
    worst,checks=check(safe,True)
    if worst:safe=0.
    for b in rig.pose.bones:b.rotation_euler=(0,0,0)
    rig["safe_sway_amplitude_proxy"]=safe
    A["motion"]={"chains":len(chains),"neutral_penetration_samples":neutral_worst,"candidate_trials":motion,"evaluated_pose_peak_checks":checks,"safe_sway_amplitude_proxy":safe,"continuous_collision_verified":False,"all_pose_peak_samples_clear":worst==0}
    # Preserve existing action frame definitions and add named sway ranges.
    frame=max(v["end_frame"] for v in clips.values())+2
    for name,sign in (("hair_sway_L",-1),("hair_sway_R",1)):
        clips[name]={"start_frame":frame,"peak_frame":frame+6,"end_frame":frame+12,"nonzero_motion":safe>0}
        scene.timeline_markers.new(name,frame=frame)
        for _,(bones,_,_) in chains.items():
            for j,bn in enumerate(bones):
                b=rig.pose.bones[bn];b.rotation_mode="XYZ"
                for f,amp in ((frame,0),(frame+6,sign*safe),(frame+12,0)):
                    b.rotation_euler=(0,0,amp*(j+1)/3);b.keyframe_insert(data_path="rotation_euler",frame=f)
        frame+=14
    scene.frame_end=frame;scene.frame_set(1);(O/"frames.json").write_text(json.dumps(frames,indent=2))
    stage("hair_rig_trial")
    # Actual Blender renders with a separate hair-only mask. Compare only
    # registered observed horizontal silhouettes, not fabricated obliques.
    cam=scene.camera;scene.render.engine="BLENDER_WORKBENCH";scene.render.resolution_x=scene.render.resolution_y=512;scene.render.resolution_percentage=100
    scene.display.shading.background_type="WORLD";scene.display.shading.show_shadows=False;scene.display.shading.show_cavity=False;scene.display.shading.show_specular_highlight=False
    def render(name,a,e=0,flat=False):
        c=Vector((0,0,.55));aa,ee=math.radians(a),math.radians(e)
        cam.location=c+Vector((math.sin(aa)*math.cos(ee),-math.cos(aa)*math.cos(ee),math.sin(ee)))*3
        cam.rotation_euler=(c-cam.location).to_track_quat("-Z","Y").to_euler();cam.data.type="ORTHO";cam.data.ortho_scale=1.40
        scene.display.shading.light="FLAT" if flat else "STUDIO";scene.display.shading.color_type="SINGLE" if flat else "TEXTURE"
        scene.display.shading.single_color=(1.,1.,1.);scene.world.color=(0,0,0) if flat else (.13,.13,.13)
        scene.view_settings.view_transform="Standard";scene.render.image_settings.file_format="PNG" if flat else "JPEG";scene.render.image_settings.quality=94
        scene.render.filepath=str((O/name).resolve());bpy.ops.render.render(write_still=True);return Image.open(O/name).copy()
    pics=[];metrics={};diags=[]
    others=[o for o in scene.objects if o.type=="MESH" and o not in parts]
    hidden={o:o.hide_render for o in others}
    for n,v in views.items():
        pics.append((render("assembled_"+n+".jpg",v["a"]),n+" assembly"))
        for ob in others:ob.hide_render=True
        try:got=np.asarray(render("hair_mask_"+n+".png",v["a"],flat=True).convert("RGB")).max(axis=2)>127
        finally:
            for ob,state in hidden.items():ob.hide_render=state
        k=1.40*v["h"]/512;tr=(k,0,v["cx"]-k*256,0,k,v["top"]+(1-.55)*v["h"]-k*256)
        expected=np.asarray(Image.fromarray(np.uint8(v["mask"])*255).transform((512,512),Image.Transform.AFFINE,tr,Image.Resampling.NEAREST))>127
        iou=float((got&expected).sum()/max(1,(got|expected).sum()))
        diag=np.zeros((512,512,3),np.uint8);diag[got&expected]=[185,185,185];diag[expected&~got]=[255,65,65];diag[got&~expected]=[65,155,255]
        diags.append((Image.fromarray(diag),n+" IoU %.1f%%"%(100*iou)));metrics[n]={"iou":iou,"registered_reference_proxy":True}
    for n,a,e in (("left45",45,0),("right45",315,0),("top",0,89),("under",0,-89)):
        pics.append((render("assembled_"+n+".jpg",a,e),n+" uncalibrated view"))
    montage(pics,"hair_assembly_review.jpg");montage(diags,"hair_overlap_review.jpg")
    A["rendered_hair_iou"]=metrics
    scene.frame_set(1);export("complete_candidate_INCOMPLETE")
    A["status"]="review_only";A["checks"]={"four_horizontal_hair_iou_95":all(q["iou"]>=.95 for q in metrics.values()),"all_requested_parts":all(A["parts"].get(n,{}).get("generated",False) for n in names.values()),"sampled_nonzero_sway_clear":safe>0 and worst==0,"braid_fiber_geometry_verified":False,"top_bottom_registration_verified":False,"full_release_verified":False}
    stage("hair_review_complete")
    print("P417_DIAGNOSTICS="+json.dumps({"parts":A["parts"],"hair_iou":metrics,"checks":A["checks"],"safe_sway":safe},allow_nan=False),flush=True)
    if not all(A["checks"][n] for n in ("four_horizontal_hair_iou_95","all_requested_parts","sampled_nonzero_sway_clear")):raise RuntimeError("P417 provisional hair quality gate failed; inspect actual rendered reviews")
try:main()
except Exception as e:
    A["error"]=str(e);save();traceback.print_exc();raise
