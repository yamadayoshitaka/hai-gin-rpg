"""P324: direct image boundary -> Blender polygon -> extrusion -> Boolean intersection.
No donor mesh, generic head, elliptical sections, or synthetic facial relief.
The result is a visual hull; silhouettes cannot uniquely recover interior facial anatomy.
"""
import bpy, bmesh, json, math, time, hashlib, traceback
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps
from scipy import ndimage as ndi
from skimage.measure import find_contours, approximate_polygon
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree
O=Path("work/p321").resolve()
A=O/"audit.json"; a=json.loads(A.read_text())
a.update(experiment="P334",status="running",quality_pass=False,releaseApproved=False,prior_glb_imported=False)
RUN_STARTED_AT=time.monotonic()
views=[("front",0,446),("left90",90,678),("back",180,795),("right90",-90,907),("left45",45,563),("right45",20,1015)]
def save():
    A.write_text(json.dumps(a,indent=2,ensure_ascii=False,default=lambda x:x.item() if isinstance(x,np.generic) else x.tolist()))
def check(ok,msg):
    if not ok:raise RuntimeError(msg)
def stage(n):
    a["stages"][n]="done";save()
def budget():
    check(time.monotonic()-RUN_STARTED_AT<1550,"neutral production time budget exceeded")
def make(n,verts,faces):
    m=bpy.data.meshes.new(n);m.from_pydata(verts,[],faces);m.validate(verbose=False);m.update()
    ob=bpy.data.objects.new(n,m);bpy.context.collection.objects.link(ob)
    bm=bmesh.new();bm.from_mesh(m);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(m);bm.free()
    return ob
def closed(ob):
    bm=bmesh.new();bm.from_mesh(ob.data);n=sum(not e.is_manifold for e in bm.edges);v=abs(bm.calc_volume(signed=True));bm.free()
    return n,float(v)
def select(ob):
    bpy.ops.object.select_all(action="DESELECT");ob.select_set(True);bpy.context.view_layer.objects.active=ob
def panel(items,path,cols=3,cell=400):
    out=Image.new("RGB",(cols*cell,((len(items)+cols-1)//cols)*(cell+28)),(35,35,38));d=ImageDraw.Draw(out)
    for i,(p,n) in enumerate(items):
        x=i%cols*cell;y=i//cols*(cell+28)
        with Image.open(p) as im:
            q=ImageOps.contain(im.convert("RGB"),(cell,cell));out.paste(q,(x+(cell-q.width)//2,y+(cell-q.height)//2))
        d.text((x+6,y+cell+5),n,fill="white")
    out.save(path,quality=94)
def mat(n,c,rough=.62):
    m=bpy.data.materials.new(n);m.diffuse_color=(*c,1);m.use_nodes=True
    bs=m.node_tree.nodes.get("Principled BSDF");bs.inputs["Base Color"].default_value=(*c,1);bs.inputs["Roughness"].default_value=rough
    return m
def mesh(n,v,f,m):
    me=bpy.data.meshes.new(n);me.from_pydata(v,[],f);me.update()
    ob=bpy.data.objects.new(n,me);bpy.context.collection.objects.link(ob)
    if m:me.materials.append(m)
    for p in me.polygons:p.use_smooth=True
    return ob
def sphere(n,loc,sc,m):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16,location=loc)
    ob=bpy.context.object;ob.name=n;ob.scale=sc;ob.data.materials.append(m)
    for p in ob.data.polygons:p.use_smooth=True
    return ob
def tube(n,points,radii,m,segments=8):
    if len(points)<2 or len(points)!=len(radii):
        raise ValueError(f"{n}: invalid strand samples: points={len(points)}, radii={len(radii)}")
    v=[];f=[];points=[Vector(p) for p in points]
    for i,p in enumerate(points):
        t=(points[min(i+1,len(points)-1)]-points[max(0,i-1)]).normalized()
        q=t.cross(Vector((0,1,0)))
        if q.length<.01:q=t.cross(Vector((1,0,0)))
        q.normalize();s=t.cross(q).normalized()
        for j in range(segments):
            th=2*math.pi*j/segments;v.append(tuple(p+(q*math.cos(th)+s*math.sin(th))*radii[i]))
    for i in range(len(points)-1):
        for j in range(segments):
            k=i*segments+j;l=i*segments+(j+1)%segments;f.append((k,l,l+segments,k+segments))
    f += [tuple(reversed(range(segments))),tuple((len(points)-1)*segments+j for j in range(segments))]
    return mesh(n,v,f,m)

def main():
    check(a["stages"].get("split")=="done","missing source split")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    a["blender_version"]=bpy.app.version_string
    a["method"]="P334 C2 spline neutral, source-conforming ear roots, transported hair frames and triangle UV projection; not recovered original P245 implementation"
    a["limits"]=["source correction is bounded contour/color processing, not a new observation","camera anchors estimated","native crops below target resolution","hidden anatomy and hair inferred from source","independent visual, collision and audio quality not established"]
    a["pose_note"]="right45 source cell actually faces same side as left45; approximate +20 degrees, not independent opposite view"
    import sys
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from p334_source import main as correct_source
    correct_source()
    correction=json.loads((O/"source_correction.json").read_text())
    stage("source_correction")
    from p334_resolution import prepare
    a["high_resolution_inputs"]=prepare(O)
    stage("source_4k_restoration")
    from p333_design import load_design
    design=load_design(O/"design")
    check(design["source_sha256"]==hashlib.sha256(Path("assets/face-jobs/lucia/lucia_sheet.png").read_bytes()).hexdigest(),"registered guide does not match original")
    stage("source_design_loaded")
    refs=[];trace=[];trace_dir=O/"traces";trace_dir.mkdir(exist_ok=True)
    for n,ang,crown in views:
        p=O/"native"/("bald_"+n+".png");im=np.asarray(Image.open(p).convert("RGB"));h,w=im.shape[:2];rgb=im.astype(float)
        raw_dir=O/"source_correction";meta=correction["views"][n]
        mask=np.asarray(Image.open(raw_dir/(n+"_raw_mask.png")))>127
        top=float(meta["top"]);ppu=float(meta["ppu"]);cx=float(meta["cx"])
        theta=math.radians(ang);right=np.array([math.cos(theta),math.sin(theta),0.]);cam=np.array([math.sin(theta),-math.cos(theta),0.])
        contour=np.load(raw_dir/(n+"_contour.npy"))
        contour=approximate_polygon(contour,tolerance=.18)
        if np.linalg.norm(contour[0]-contour[-1])<1e-6:contour=contour[:-1]
        check(len(contour)>=12,"too few border vertices "+n)
        pts=np.c_[contour[:,1],contour[:,0]]
        world=(pts[:,0,None]-cx)/ppu*right[None,:]+np.c_[np.zeros(len(pts)),np.zeros(len(pts)),2-(pts[:,1]-top+.5)/ppu]
        # Import the source image in the actual scene as a calibrated Blender image empty.
        ref=bpy.data.objects.new("SOURCE_"+n,None);bpy.context.collection.objects.link(ref);ref.empty_display_type="IMAGE";ref.data=bpy.data.images.load(str(O/"highres"/p.name),check_existing=False)
        ref.empty_display_size=max(w,h)/ppu;ref.empty_image_depth="BACK"
        target=right*((w-1)/2-cx)/ppu+np.array([0.,0.,2-((h-1)/2-top+.5)/ppu])
        ref.location=Vector(target-cam*2.8);ref.rotation_euler=Vector(cam).to_track_quat("Z","Y").to_euler();ref.hide_render=True
        # Trace object remains editable in Blender. Extrusion uses exactly the same boundary.
        cr=bpy.data.curves.new("TRACE_"+n,"CURVE");cr.dimensions="3D";sp=cr.splines.new("POLY");sp.points.add(len(world)-1)
        for q,co in zip(sp.points,world):q.co=(*co,1)
        sp.use_cyclic_u=True;tr=bpy.data.objects.new("TRACE_"+n,cr);bpy.context.collection.objects.link(tr);tr.hide_render=True;tr.hide_set(True)
        # Source contour remains a reference curve only, never extruded into final geometry.
        ob=tr
        pic=Image.fromarray(im.copy());d=ImageDraw.Draw(pic);d.line([tuple(q) for q in np.r_[pts,pts[:1]]],fill=(0,255,95),width=1)
        jpg=trace_dir/(n+".jpg");pic.resize((w*4,h*4),Image.Resampling.NEAREST).save(jpg,quality=95);trace.append((jpg,n))
        Image.fromarray(mask.astype(np.uint8)*255).save(trace_dir/(n+"_mask.png"))
        refs.append(dict(name=n,angle=ang,im=im,texture_im=np.asarray(Image.open(raw_dir/(n+"_color.png")).convert("RGB")),mask=mask,top=top,ppu=ppu,cx=cx,right=right,cam=cam,object=ob))
    panel(trace,O/"boundary_trace_review.jpg")
    a["contours"]=[dict(name=c["name"],angle=c["angle"],ppu=c["ppu"],cx=c["cx"],vertices=len(c["object"].data.splines[0].points)) for c in refs];stage("boundary_trace")
    # Direct continuous anatomical surface from orthogonal measured profiles.
    # Separate the protruding ear interval before fitting the cranial surface.
    # Smooth profiles on the source pixel scale, not on each polygon/scanline.
    from scipy.interpolate import PchipInterpolator
    byname={c["name"]:c for c in refs}
    fc=byname["front"];nz=176;na=192
    zz=np.linspace(.006,1.994,nz);th=np.arange(na)*2*np.pi/na
    def bounds(c):
        m=c["mask"];rows=[];left=[];right=[]
        for row in range(len(m)):
            xx=np.flatnonzero(m[row])
            if len(xx):
                rows.append(2-(row-c["top"]+.5)/c["ppu"])
                left.append((xx[0]-.5-c["cx"])/c["ppu"])
                right.append((xx[-1]+.5-c["cx"])/c["ppu"])
        return np.interp(zz,rows[::-1],left[::-1]),np.interp(zz,rows[::-1],right[::-1])
    fl,fr=bounds(fc);bl,br=bounds(byname["back"])
    l0,l1=bounds(byname["left90"]);r0,r1=bounds(byname["right90"])
    xmin=.72*fl+.28*(-br);xmax=.72*fr+.28*(-bl)
    ymin=.5*(l0-r1);ymax=.5*(l1-r0)
    ear_top=2-(55-fc["top"]+.5)/fc["ppu"];ear_bottom=2-(89-fc["top"]+.5)/fc["ppu"]
    earband=(zz>ear_bottom)&(zz<ear_top)
    def clean_width(v):
        # Replace the broad ear envelope with a smooth interpolation between jaw and temple.
        good=~earband
        return PchipInterpolator(zz[good],v[good],extrapolate=True)(zz)
    def smooth(v,sigma):return ndi.gaussian_filter1d(v,sigma,mode="nearest")
    xmin=smooth(clean_width(xmin),2.7);xmax=smooth(clean_width(xmax),2.7)
    centerx=smooth((xmin+xmax)/2,4);rx=np.maximum(.006,(xmax-xmin)/2)
    back=smooth(ymax,3.5);front=smooth(ymin,2.3);front_base=smooth(ymin,8.0)
    cy=(front_base+back)/2;ry=np.maximum(.012,(back-front_base)/2)
    def xy(name):
        x,y=design["front_landmarks"][name]
        return (x-fc["cx"])/fc["ppu"],2-(y-fc["top"]+.5)/fc["ppu"]
    from p334_anatomical_cage import sculpt_head
    neutral,sculpt_audit=sculpt_head(zz,xmin,xmax,front,back,{n:xy(n) for n in design["front_landmarks"]},O,budget)
    v=np.array([tuple(q.co) for q in neutral.data.vertices]);faces=[tuple(p.vertices) for p in neutral.data.polygons]
    a["anatomical_sculpt"]=sculpt_audit
    bad,vol=closed(neutral);check(bad==0 and vol>0,"new neutral surface not closed")
    candidates=[("anatomical",neutral)]
    for c in refs:c["object"].hide_render=True;c["object"].hide_set(True)
    for _,ob in candidates:
        for face in ob.data.polygons:face.use_smooth=True
        clay_mat=bpy.data.materials.new("Neutral clay");clay_mat.diffuse_color=(.58,.55,.51,1);ob.data.materials.clear();ob.data.materials.append(clay_mat)
    base_z=zz.copy();base_center_x=centerx.copy();base_center_y=cy.copy();base_rx=rx.copy()
    a["new_head_method"]={"vertices":len(v),"faces":len(faces),"ear_band_separated":True,"profile_smoothing":True,"internal_relief_inferred":True,"boolean_used":False}
    stage("continuous_anatomical_base")
    a["legacy_stage_replaced"]="implicit isosurface replaced by anatomical quad control cage with regional sculpt layers and Blender subdivision";save()
    sc=bpy.context.scene;sc.render.engine="BLENDER_WORKBENCH";sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGBA";sc.render.film_transparent=True
    sc.view_settings.view_transform="Standard";sc.render.resolution_percentage=100
    sc.display.shading.light="STUDIO";sc.display.shading.color_type="MATERIAL";sc.display.shading.show_shadows=False;sc.display.shading.show_cavity=False
    bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.type="ORTHO";sc.camera=cam
    rd=O/"renders";rd.mkdir(exist_ok=True)
    def render(tag,c):
        budget();h,w=c["mask"].shape;scale=640/max(h,w)
        sc.render.resolution_x=round(w*scale);sc.render.resolution_y=round(h*scale)
        target=c["right"]*((w-1)/2-c["cx"])/c["ppu"]+np.array([0.,0.,2-((h-1)/2-c["top"]+.5)/c["ppu"]])
        cam.data.ortho_scale=max(w,h)/c["ppu"];cam.location=Vector(target+c["cam"]*6);cam.rotation_euler=(Vector(target)-cam.location).to_track_quat("-Z","Y").to_euler()
        p=rd/(tag+"_"+c["name"]+".png");sc.render.filepath=str(p);check("FINISHED" in bpy.ops.render.render(write_still=True),"render failed")
        with Image.open(p) as im:
            im=im.convert("RGBA");pr=np.asarray(im.resize((w,h)))[:,:,3]>127;bg=Image.new("RGBA",im.size,(45,45,48,255));bg.alpha_composite(im);jpg=p.with_suffix(".jpg");bg.convert("RGB").save(jpg,quality=95)
        r=c["mask"];rb=r^ndi.binary_erosion(r);pb=pr^ndi.binary_erosion(pr);re=float((rb&ndi.binary_dilation(pb,iterations=2)).sum()/max(1,rb.sum()));pe=float((pb&ndi.binary_dilation(rb,iterations=2)).sum()/max(1,pb.sum()))
        metric=dict(view=c["name"],iou=float((pr&r).sum()/max(1,(pr|r).sum())),f1=float(2*re*pe/max(1e-9,re+pe)))
        overlay=c["im"].copy();overlay[rb]=[40,255,80];overlay[pb]=[255,55,65];overlay[rb&pb]=[255,255,40]
        op=rd/(tag+"_"+c["name"]+"_overlay.jpg");Image.fromarray(overlay).resize((w*4,h*4),Image.Resampling.NEAREST).save(op,quality=95)
        return jpg,op,metric
    results=[]
    for tag,ob in candidates:
        for _,other in candidates:other.hide_render=other!=ob;other.hide_set(other!=ob)
        pics=[];over=[];ms=[]
        for c in refs:
            jpg,op,m=render(tag,c);pics.append((jpg,c["name"]));over.append((op,c["name"]));ms.append(m)
        panel(pics,O/(tag+"_review.jpg"));panel(over,O/(tag+"_overlay.jpg"))
        results.append(dict(candidate=tag,metrics=ms));a["real_render_results"]=results;save()
    # Selection is based on measured worst view, never a fixed successful flag.
    best=max(results,key=lambda x:(min(m["f1"] for m in x["metrics"]),min(m["iou"] for m in x["metrics"])))
    tag=best["candidate"];winner=dict(candidates)[tag]
    import shutil
    shutil.copyfile(O/(tag+"_review.jpg"),O/"bald_review.jpg");shutil.copyfile(O/(tag+"_overlay.jpg"),O/"source_overlay_review.jpg")
    for _,ob in candidates:ob.hide_render=ob!=winner;ob.hide_set(ob!=winner)
    select(winner)
    # Save editable reference scene and selected neutral GLB, then actually re-import it.
    bpy.ops.wm.save_as_mainfile(filepath=str(O/"neutral_head.blend"),compress=True)
    gp=O/"neutral_head.glb";check("FINISHED" in bpy.ops.export_scene.gltf(filepath=str(gp),export_format="GLB",use_selection=True),"GLB export failed")
    a["glb"]={"bytes":gp.stat().st_size,"sha256":hashlib.sha256(gp.read_bytes()).hexdigest()}
    passed=all(m["f1"]>=.9 and m["iou"]>=.9 for m in best["metrics"])
    a.update(neutral_processing_complete=True,selected_candidate=tag,boundary_pass=passed,quality_pass=False,releaseApproved=False)
    stage("neutral_export")
    # All downstream work is in this same Blender process. The initial GLB is generated
    # above in this run; no previous character meshes or earlier GLBs are imported.
    # Keep the editable neutral checkpoint on disk and delete hidden construction objects from working scene.
    for ob in list(bpy.context.scene.objects):
        if ob not in (winner,cam):bpy.data.objects.remove(ob,do_unlink=True)
    head=winner;head.name="Lucia_P334_source_head";head.hide_render=False;head.hide_set(False);select(head)
    # Read coordinates from the actual source cell. Coordinates below are measured native image pixels.
    fc=next(c for c in refs if c["name"]=="front")
    def world(px,py):return ((px-fc["cx"])/fc["ppu"],2-(py-fc["top"]+.5)/fc["ppu"])
    landmarks={n:world(x,y) for n,(x,y) in design["front_landmarks"].items()}
    a["feature_coordinates"]={k:list(v) for k,v in landmarks.items()}
    def bvh(ob):
        bm=bmesh.new();bm.from_mesh(ob.data);tree=BVHTree.FromBMesh(bm);bm.free();return tree
    tree=bvh(head)
    def surface(x,z):
        p,_,_,_=tree.ray_cast(Vector((x,-4,z)),Vector((0,1,0)),8)
        if p is not None:return p.y
        p,_,_,_=tree.find_nearest(Vector((x,-.4,z)))
        return p.y if p is not None else -.4
    # P334: source-constrained multi-view vertex feedback, not just smoothing candidates.
    # All calculations operate on actual Blender vertices; the original boolean hull is the starting surface.
    feedback={"head":[],"regional":[],"eyes":[],"mouth":[],"hair":[],"texture":[]}
    def checkpoint_feedback():
        (O/"part_feedback.json").write_text(json.dumps(feedback,indent=2,default=lambda x:x.item() if isinstance(x,np.generic) else x.tolist()))
    def getco(ob):
        out=np.empty(len(ob.data.vertices)*3,dtype=np.float32);ob.data.vertices.foreach_get("co",out);return out.reshape(-1,3).astype(float)
    def putco(ob,v):
        ob.data.vertices.foreach_set("co",np.asarray(v,dtype=np.float32).ravel());ob.data.update()
    def row_profile(c):
        m=c["mask"];h,w=m.shape;lo=np.full(h,np.nan);hi=lo.copy()
        for row in range(h):
            xx=np.flatnonzero(m[row])
            if len(xx):lo[row]=xx[0]-.5;hi[row]=xx[-1]+.5
        return lo,hi
    profiles=[row_profile(c) for c in refs]
    # Use corrected subpixel contours for auxiliary synthesis only, raw masks for acceptance.
    def corrected_profile(c):
        q=np.load(O/"source_correction"/(c["name"]+"_contour.npy"))
        lo=np.full(c["mask"].shape[0],np.nan);hi=lo.copy()
        q=np.vstack([q,q[0]])
        for y in range(len(lo)):
            a0=q[:-1];a1=q[1:];cross=((a0[:,0]<=y)&(a1[:,0]>y))|((a1[:,0]<=y)&(a0[:,0]>y))
            if not cross.any():continue
            p0=a0[cross];p1=a1[cross];x=p0[:,1]+(y-p0[:,0])*(p1[:,1]-p0[:,1])/(p1[:,0]-p0[:,0])
            lo[y]=x.min();hi[y]=x.max()
        return lo,hi
    corrected_profiles=[corrected_profile(c) for c in refs]
    # P334: generate independent-of-mesh auxiliary silhouettes by periodic interpolation
    # of measured angular support functions. These are synthetic constraints, not observed views.
    import sys
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from p333_angles import interpolate_supports
    zgrid=np.linspace(0.,2.,161)
    angles=[float(c["angle"])%360 for c in refs]
    samples=[]
    for c,(lo,hi) in zip(refs,corrected_profiles):
        good=np.isfinite(lo)&np.isfinite(hi)
        zz=2-(np.arange(len(lo))-c["top"]+.5)/c["ppu"]
        zz=zz[good][::-1]
        samples.append((np.interp(zgrid,zz,(lo[good][::-1]-c["cx"])/c["ppu"]),np.interp(zgrid,zz,(hi[good][::-1]-c["cx"])/c["ppu"])))
    target_angles=[float(k) for k in range(360) if all(abs((k-t+180)%360-180)>.5 for t in angles)]
    check(len(target_angles)==354 and len(angles)==6,"expected 360 angular directions including six source cells")
    interpolated=interpolate_supports(angles,samples,target_angles)
    aux=[];aux_dir=O/"angle_interpolation";aux_dir.mkdir(exist_ok=True)
    aux_review=[]
    # Common metric scale for virtual masks, matching the mean of the source cameras.
    ap=float(np.median([c["ppu"] for c in refs]));h=int(math.ceil(2*ap))+5
    w=int(math.ceil(2.5*ap))+5;cx=(w-1)/2;top=2.
    zz=2-(np.arange(h)-top+.5)/ap
    records=[]
    for k,(lower,upper) in zip(target_angles,interpolated):
        angle=math.radians(k);lo=np.interp(zz,zgrid,lower)*ap+cx;hi=np.interp(zz,zgrid,upper)*ap+cx
        valid=(zz>=0)&(zz<=2)&(hi>=lo)
        mask=valid[:,None]&(np.arange(w)[None,:]>=lo[:,None])&(np.arange(w)[None,:]<=hi[:,None])
        lo[~valid]=np.nan;hi[~valid]=np.nan
        name="aux_%03d"%int(k)
        path=aux_dir/(name+".png")
        Image.fromarray(mask.astype(np.uint8)*255).save(path)
        # Display synthetic silhouette as a neutral mask, not a photorealistic reference.
        im=Image.fromarray(mask.astype(np.uint8)*210).convert("RGB")
        im=im.resize((w*3,h*3),Image.Resampling.NEAREST)
        jp=aux_dir/(name+".jpg");im.save(jp,quality=92)
        aux_review.append((jp,"%03d deg / interpolated"%int(k)))
        aux.append((dict(name=name,angle=k,mask=mask,top=top,ppu=ap,cx=cx,right=np.array([math.cos(angle),math.sin(angle),0.]),synthetic=True),(lo,hi)))
        records.append({"name":name,"angle":k,"source_type":"interpolated_angular_support","image":str(path.relative_to(O)),"relative_weight":.35})
    # Preserve every one-degree mask. A compact overview and separate numbered contact sheets
    # avoid a single impractically tall image.
    panel([item for item,k in zip(aux_review,target_angles) if int(k)%15==0],O/"angle_interpolation_review.jpg",cols=6,cell=220)
    for i in range(0,len(aux_review),30):
        panel(aux_review[i:i+30],aux_dir/("sheet_%02d.jpg"%(i//30+1)),cols=6,cell=200)
    aux_dirs=np.array([c["right"][:2] for c,_ in aux],dtype=float)
    aux_lo=np.stack([p[0] for _,p in aux],axis=1)
    aux_hi=np.stack([p[1] for _,p in aux],axis=1)
    # Normalize TOTAL auxiliary contribution so many synthetic views cannot outvote real ones.
    aux_weight=.35*len(refs)/max(1,len(aux))
    (O/"angle_interpolation.json").write_text(json.dumps({"observed_angles":angles,"method":"periodic PCHIP of angular support functions with projection symmetry","synthetic_angles":records,"step_degrees":1,"total_directions":360,"effective_per_view_weight":aux_weight,"aggregate_relative_weight":.35,"native_detail_added":False},indent=2))
    a["angle_interpolation"]={"observed_views":len(refs),"synthetic_views":len(aux),"total_directions":360,"step_degrees":1,"aggregate_relative_weight":.35,"independent_observation":False}
    stage("angle_interpolation")
    # Match each source scanline's left/right boundary using nearby extremal vertices.
    # Work in native pixels, preserve smoothness and evaluate the same objective after every step.
    from p333_angles import dense_support_feedback
    def residual(v,gradient=False,include_aux=False,priority=False,details=False):
        d=np.zeros_like(v);weights=np.zeros(len(v));err=[];errw=[]
        pairs=[(c,p,2.5 if priority and c["name"]=="back" else 1.) for c,p in zip(refs,profiles)]
        # Dense 354-direction support evaluation is batched per axial row below.
        for c,(lo,hi),view_weight in pairs:
            h,w=c["mask"].shape
            u=c["cx"]+c["ppu"]*(v@c["right"]);q=c["top"]+c["ppu"]*(2-v[:,2])-.5
            bins=np.clip(np.rint(q).astype(int),0,h-1)
            mn=np.full(h,np.inf);mx=np.full(h,-np.inf)
            valid=(q>=-.5)&(q<=h-.5)
            np.minimum.at(mn,bins[valid],u[valid]);np.maximum.at(mx,bins[valid],u[valid])
            rows=np.isfinite(lo)&np.isfinite(mn)&np.isfinite(mx)
            if not rows.any():continue
            e0=np.zeros(h);e1=np.zeros(h);e0[rows]=lo[rows]-mn[rows];e1[rows]=hi[rows]-mx[rows]
            # Compare in equivalent median-native-pixel units; normalize each view's contribution.
            es=np.r_[np.abs(e0[rows]),np.abs(e1[rows])]*ap/c["ppu"]
            err.append(float(es.mean()));errw.append(view_weight)
            if not gradient:continue
            for target,ext in ((e0,mn),(e1,mx)):
                near=np.abs(u-ext[bins]);wt=np.exp(-.5*(near/2.0)**2)*valid*rows[bins]*view_weight
                shift=np.clip(target[bins]/c["ppu"],-.045,.045)
                d+=wt[:,None]*shift[:,None]*c["right"];weights+=wt
        if details:return np.asarray(err)
        if include_aux:
            es,ds,ws=dense_support_feedback(v,aux_dirs,aux_lo,aux_hi,ap,cx,top,aux_weight,gradient)
            err.extend(es.tolist());errw.extend([aux_weight]*len(es))
            if gradient:d+=ds;weights+=ws
        return (float(np.average(err,weights=errw)) if err else 1e6,d/np.maximum(1.,weights[:,None]))
    # The new mesh has its own continuous topology. Do not reintroduce scanline extrusion,
    # radial reconstruction of a Boolean hull or dense row-wise displacement.
    base=getco(head)
    # Ear relief follows the actual source close-up outline; thickness is inferred.
    ear_source=np.asarray(Image.open(O/"native"/"detail_ear.png").convert("RGB"))
    ear_path=np.array(design["maps"]["detail_ear"]["paths"][0][:-1],dtype=float)
    from scipy.interpolate import CubicSpline
    path=np.vstack([ear_path,ear_path[0]])
    ds=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
    curve=CubicSpline(ds, path,bc_type="periodic")(np.linspace(0,ds[-1],64,endpoint=False))
    # Side ear landmark bounds traced in native side reference pixels.
    ears=[]
    for side,name in ((1,"left90"),(-1,"right90")):
        c=byname[name]
        center_u=63. if side==1 else 46.;center_v=75.
        yc=(center_u-c["cx"])/c["ppu"]*(1 if side==1 else -1)
        zc=2-(center_v-c["top"]+.5)/c["ppu"]
        # Independent helix/concha relief with outer rim and depressed interior.
        desired=np.interp(zc,base_z,fr if side==1 else -fl)
        hit,_,_,_=tree.ray_cast(Vector((side*2.5,yc,zc)),Vector((-side,0,0)),4.)
        xbase=abs(hit.x) if hit is not None else np.interp(zc,base_z,xmax if side==1 else -xmin)
        protrusion=max(.020,min(.085,desired-xbase+.010))
        ev=[];ef=[];N=64;R=12;center=np.mean(curve,axis=0)
        # Rim depth is deliberately separate from skull silhouette.
        for i in range(R):
            u=(i+1)/R
            for px,py in curve:
                q=center+u*(np.array([px,py])-center)
                ey=yc+(q[0]-center[0])*.31*(1 if side==1 else -1)
                ez=zc-(q[1]-center[1])*.43
                # Helix ridge, inner bowl, root inset.
                rel=.38+.60*np.exp(-((u-.78)/.18)**2)-.55*np.exp(-((u-.28)/.27)**2)
                # Sample the actual skull at this point, rather than a flat ear root plane.
                local,_,_,_=tree.ray_cast(Vector((side*2.5,ey,ez)),Vector((-side,0,0)),4.)
                localx=abs(local.x) if local is not None else xbase
                root=xbase*.25+localx*.75
                ex=side*(root-.027+protrusion*rel)
                ev.append((ex,ey,ez))
        for i in range(R-1):
            for j in range(N):
                k=i*N+j;l=i*N+(j+1)%N;ef.append((k,l,l+N,k+N))
        # Close back/root independently to avoid the silhouette extrusion bulge.
        centerpole=len(ev);ev.append((side*(xbase-.025+protrusion*.10),yc,zc))
        pole=len(ev);ev.append((side*(xbase-.045),yc,zc))
        for j in range(N):
            ef.append((centerpole,(j+1)%N,j));ef.append((pole,(R-1)*N+j,(R-1)*N+(j+1)%N))
        ear=make("ear_independent_"+name,ev,ef);ears.append(ear)
        for poly in ear.data.polygons:poly.use_smooth=True
        ear.data.materials.append(head.data.materials[0])
    # Keep original source depth estimates and new inferred anatomy distinct.
    feedback["continuous_surface"]={"method":"anatomical quad cage and Catmull-Clark subdivision, no implicit field or radial ring mesh","vertices":len(base),"faces":len(head.data.polygons),"ear_meshes":2,"inferred_depth":True,"initial_roughness":None,"final_roughness":None}
    metrics={"initial_roughness":None,"final_roughness":None}
    checkpoint_feedback()
    select(head);tree=bvh(head)
    oldpics=[]
    for c in refs:
        jp,_,_=render("before_continuous_surface",c);oldpics.append((jp,c["name"]))
    panel(oldpics,O/"before_surface_review.jpg")

    # Initial fairing before silhouette optimization; fixed boundary and bounded displacement.
    e0=np.array([tuple(e.vertices) for e in head.data.edges],dtype=int)
    rr0=np.r_[e0[:,0],e0[:,1]];cc0=np.r_[e0[:,1],e0[:,0]]
    v0=getco(head);v1=v0.copy();ct0=np.bincount(rr0,minlength=len(v0))
    for _ in range(14):
        sm=np.zeros_like(v1);np.add.at(sm,rr0,v1[cc0]);lap=sm/np.maximum(ct0[:,None],1)-v1
        wt=np.clip((v0[:,2]-.025)/.15,0,1)
        v1+=.38*wt[:,None]*lap
    disp=v1-v0;disp*=np.minimum(1,.022/np.maximum(np.linalg.norm(disp,axis=1),1e-8))[:,None]
    putco(head,v0+disp);tree=bvh(head)
    feedback["continuous_surface"]["bounded_fairing_max_displacement"]=float(np.linalg.norm(disp,axis=1).max())
    # Reconstruct the documented P235 constrained fairing strategy: twenty independent
    # surface candidates, regularized before any source texture or facial aperture.
    # Only target mesh vertices generated in this run are used.
    from scipy.sparse import coo_matrix,diags
    rr=np.r_[e0[:,0],e0[:,1]];cc=np.r_[e0[:,1],e0[:,0]]
    adj=coo_matrix((np.ones(len(rr)),(rr,cc)),shape=(len(v0),len(v0))).tocsr()
    adj=diags(1/np.maximum(1,np.asarray(adj.sum(axis=1)).ravel()))@adj
    def fair_score(v):
        lap=adj@v-v
        return float(np.sqrt(np.mean(np.sum(lap**2,axis=1))))
    original=getco(head);rough0=fair_score(original);candidates=[]
    for i in range(20):
        budget()
        v=original.copy()
        gain=.14+.07*(i%5)
        for j in range(3+3*(i//5)):
            _,delta=residual(v,gradient=True,include_aux=False)
            for _ in range(6):delta=.25*delta+.75*(adj@delta)
            v+=gain*delta+.32*(adj@v-v)
            # Bound each candidate to the target-only initial surface.
            d=v-original;d*=np.minimum(1,.075/np.maximum(np.linalg.norm(d,axis=1),1e-9))[:,None]
            v=original+d
        err,_=residual(v,include_aux=False)
        candidates.append((float(err),fair_score(v),i,v))
    # Assess the baseline and three Pareto candidates with actual six-view Blender masks.
    shortlist=sorted(candidates,key=lambda q:q[0]+16*q[1])[:3]
    records=[];best=None;baseline_rough=rough0
    for err,rough,i,v in [(float(residual(original)[0]),rough0,-1,original)]+shortlist:
        putco(head,v);bpy.context.view_layer.update()
        pm=[render("p235_candidate_%s"%i,c)[2] for c in refs]
        worst=min(min(m["iou"],m["f1"]) for m in pm)
        score=(worst,-rough)
        records.append({"candidate":i,"support_error":err,"laplacian_rms":rough,"worst_view":worst,"views":pm})
        if rough<=baseline_rough*1.08 and (best is None or score>best[0]):best=(score,v.copy(),i)
    check(best is not None,"no acceptable constrained fairing candidate")
    putco(head,best[1]);tree=bvh(head)
    feedback["p235_style_fairing"]={"selected":best[2],"candidate_count":20,"actual_render_checks":records,"baseline_roughness":rough0,"selected_roughness":fair_score(best[1]),"exact_p245_code_recovered":False}
    (O/"p235_style_fairing.json").write_text(json.dumps(feedback["p235_style_fairing"],indent=2))
    checkpoint_feedback()
    # Re-render the refined geometry, rather than judging only its pre-refinement checkpoint.
    pics=[];over=[];final_boundary=[]
    for c in refs:
        jpg,op,m=render("refined_head",c);pics.append((jpg,c["name"]));over.append((op,c["name"]));final_boundary.append(m)
    panel(pics,O/"bald_review.jpg");panel(over,O/"source_overlay_review.jpg")
    # Regress actual rendered masks, not only projected vertex extrema.
    # Keep the original cameras fixed. A single failing observed direction blocks downstream.
    overlay_history=[]
    regdir=O/"render_overlay_regression";regdir.mkdir(exist_ok=True)
    def overlay_score(ms):
        return (min(min(m["iou"],m["f1"]) for m in ms),float(np.mean([min(m["iou"],m["f1"]) for m in ms])))
    def actual_overlay(tag):
        pics=[];over=[];ms=[];masks=[]
        for c in refs:
            jp,op,m=render(tag,c);pics.append((jp,c["name"]));over.append((op,c["name"]));ms.append(m)
            with Image.open(rd/(tag+"_"+c["name"]+".png")) as im:
                h,w=c["mask"].shape
                masks.append(np.asarray(im.convert("RGBA").resize((w,h)))[:,:,3]>127)
        return pics,over,ms,masks
    def overlay_delta(v,masks,ms):
        d=np.zeros_like(v);weights=np.zeros(len(v))
        for c,pr,m in zip(refs,masks,ms):
            h,w=pr.shape;src=c["mask"]
            pe=pr^ndi.binary_erosion(pr);se=src^ndi.binary_erosion(src)
            if not pe.any() or not se.any():continue
            dp,ip=ndi.distance_transform_edt(~pe,return_indices=True)
            ds,isrc=ndi.distance_transform_edt(~se,return_indices=True)
            u=c["cx"]+c["ppu"]*(v@c["right"]);q=c["top"]+c["ppu"]*(2-v[:,2])-.5
            xx=np.rint(u).astype(int).clip(0,w-1);yy=np.rint(q).astype(int).clip(0,h-1)
            py=ip[0,yy,xx];px=ip[1,yy,xx]
            ty=isrc[0,py,px];tx=isrc[1,py,px]
            visible=(u>=0)&(u<w)&(q>=0)&(q<h)
            weight=np.exp(-.5*(dp[yy,xx]/1.8)**2)*visible*(1+4*max(0,.90-m["f1"]))
            dx=np.clip((tx-px)/c["ppu"],-.045,.045)
            dz=np.clip(-(ty-py)/c["ppu"],-.045,.045)
            d+=weight[:,None]*(dx[:,None]*c["right"]+dz[:,None]*np.array([0.,0.,1.]))
            weights+=weight
        return d/np.maximum(weights[:,None],1.)
    from scipy.sparse import coo_matrix,diags
    e=np.array([tuple(q.vertices) for q in head.data.edges],dtype=int)
    nv=len(head.data.vertices);rr=np.r_[e[:,0],e[:,1]];cc=np.r_[e[:,1],e[:,0]]
    adj2=coo_matrix((np.ones(len(rr)),(rr,cc)),shape=(nv,nv)).tocsr()
    adj2=diags(1/np.maximum(1,np.asarray(adj2.sum(axis=1)).ravel()))@adj2
    cur=getco(head);origin2=cur.copy();gain=.55
    bp,bo,bm,bmask=actual_overlay("overlay_initial")
    for it in range(1000):
        budget()
        if overlay_score(bm)[0]>=.90 or time.monotonic()-RUN_STARTED_AT>280:break
        d=overlay_delta(cur,bmask,bm)
        for _ in range(8):d=.25*d+.75*(adj2@d)
        if np.max(np.abs(d))<1e-6 or gain<.012:break
        trial=origin2+np.clip(cur+gain*d-origin2,-.045,.045)
        putco(head,trial);bpy.context.view_layer.update()
        pp,oo,mm,ma=actual_overlay("overlay_%04d"%it)
        # Do not allow an already passing view to become failing.
        guard=all(min(n["iou"],n["f1"])>=min(b["iou"],b["f1"])-.005 and (min(n["iou"],n["f1"])>=.90 or min(b["iou"],b["f1"])<.90) for b,n in zip(bm,mm))
        accept=guard and overlay_score(mm)>overlay_score(bm)
        overlay_history.append({"iteration":it,"before":bm,"candidate":mm,"accepted":bool(accept),"gain":gain})
        (regdir/"history.json").write_text(json.dumps(overlay_history,indent=2))
        if accept:
            cur=trial;bp,bo,bm,bmask=pp,oo,mm,ma;gain=min(.75,gain*1.04)
        else:
            putco(head,cur);gain*=.5
        panel(bp,O/"bald_review.jpg");panel(bo,O/"source_overlay_review.jpg")
        a["render_overlay_regression"]={"iterations":len(overlay_history),"worst_score":overlay_score(bm)[0],"views":bm}
        save()
    putco(head,cur);tree=bvh(head)
    # 36 micro-patches instead of three broad regions; actual topology changes before UV/morphs.
    from p334_local_retopology import rebuild,measure
    from p334_micro_patch import setup,stats,patch_ids,roi_scores
    retopo_start=time.monotonic()
    retopo_records=[];candidate_summary=[];selected_regions=[]
    initial_topology=measure(head.data)
    before_pics=list(bp);before_over=list(bo)
    panel(before_pics,O/"retopology_before_clay.jpg")
    panel(before_over,O/"retopology_before_overlay.jpg")
    bpy.ops.wm.save_as_mainfile(filepath=str(O/"retopology_before.blend"),compress=True)
    frame=setup(head.data);lo,hi,center,*_=frame
    def source_delta(v):return overlay_delta(v,bmask,bm)
    initial_stats=stats(head.data,frame,source_delta)
    initial_rois={q["id"]:roi_scores(getco(head),frame,q["id"],refs,bmask) for q in initial_stats}
    # Screen every patch. Only high residual/roughness regions become reconstruction candidates.
    def priority(q):
        return q["residual_rms"]/.012+q["normal_jump_rms"]/.22
    ranked=sorted((q for q in initial_stats if q["vertices"]>=20),key=priority,reverse=True)
    variants=((2,.18,.38),(3,.16,.32),(2,.30,.30),(3,.10,.48),(3,.28,.24))
    # Candidate budget is bounded so downstream rendering/export still fits in 30 minutes.
    for patch in ranked[:12]:
        budget()
        if time.monotonic()-retopo_start>160 or time.monotonic()-RUN_STARTED_AT>580:break
        pid=patch["id"];mode=patch["name"];old=head.data;old_metric=measure(old);oldco=getco(head)
        current=stats(old,frame,source_delta)[pid]
        if current["residual_rms"]<.003 and current["normal_jump_rms"]<.12:continue
        mask=patch_ids(oldco,lo,hi,center)==pid
        delta=source_delta(oldco);before_roi=roi_scores(oldco,frame,pid,refs,bmask)
        trials=[]
        for vi,(cuts,gain,fairing) in enumerate(variants):
            if time.monotonic()-retopo_start>155 or time.monotonic()-RUN_STARTED_AT>575:break
            candidate,detail=rebuild(head,delta,landmarks,mode,budget,source_delta,cuts=cuts,gain=gain,fair=fairing,steps=5,mask_override=mask)
            if candidate is None:
                candidate_summary.append({"patch":mode,"variant":vi,"status":"no_patch_edges"});continue
            metric=measure(candidate);local=stats(candidate,frame,source_delta)[pid]
            ratio=current["median_face_area"]/max(local["median_face_area"],1e-12)
            # Normal jump uses fixed spatial samples instead of rewarding mere subdivision.
            valid=metric["nonmanifold_edges"]==0 and abs(metric["volume"]/max(old_metric["volume"],1e-9)-1)<.025
            rank=local["residual_rms"]/.012+local["normal_jump_rms"]/.22
            record={"patch":mode,"variant":vi,**detail,"local_before":current,"local_candidate":local,"area_density_ratio":ratio,"valid":bool(valid),"screen_score":rank,"status":"screened"}
            candidate_summary.append(record)
            if valid:trials.append((rank,vi,candidate,metric,local,record))
            else:bpy.data.meshes.remove(candidate)
        if not trials:continue
        # Real six-direction overlay for the best two numerical candidates.
        trials.sort(key=lambda x:x[0]);best=None
        for rank,vi,candidate,metric,local,record in trials[:2]:
            budget()
            head.data=candidate;bpy.context.view_layer.update()
            pp,oo,mm,ma=actual_overlay("micro_%02d_%d"%(pid,vi))
            after_roi=roi_scores(oldco,frame,pid,refs,ma)
            guards=all(min(n["iou"],n["f1"])>=min(o["iou"],o["f1"])-.005 and (min(o["iou"],o["f1"])<.90 or min(n["iou"],n["f1"])>=.90) for o,n in zip(bm,mm))
            roi_guard=sum(q["error_pixels"] for q in after_roi)<=sum(q["error_pixels"] for q in before_roi)+2
            smooth_ok=local["normal_jump_rms"]<=current["normal_jump_rms"]*1.02
            improvement=overlay_score(mm)>overlay_score(bm) or local["normal_jump_rms"]<current["normal_jump_rms"]*.98
            changed=metric["vertices"]!=old_metric["vertices"] or metric["faces"]!=old_metric["faces"]
            acceptable=bool(changed and guards and roi_guard and smooth_ok and improvement)
            record.update(status="rendered",acceptable=acceptable,roi_before=before_roi,roi_after=after_roi,views_before=bm,views_after=mm)
            score=(overlay_score(mm)[0],-local["normal_jump_rms"],-rank)
            if acceptable and (best is None or score>best[0]):best=(score,vi,candidate,pp,oo,mm,ma,record,metric)
            head.data=old;bpy.context.view_layer.update()
        if best is not None:
            _,vi,winner,pp,oo,mm,ma,record,metric=best
            head.data=winner;bpy.context.view_layer.update()
            bpy.data.meshes.remove(old);bp,bo,bm,bmask=pp,oo,mm,ma
            record["status"]="accepted";selected_regions.append(pid)
            retopo_records.append({"region":mode,"accepted":True,"variant":vi,"before":old_metric,"candidate":metric,"area_density_ratio":record["area_density_ratio"]})
        else:retopo_records.append({"region":mode,"accepted":False,"reason":"no candidate passed actual render and local continuity guards"})
        for _,vi,candidate,_,_,record in trials:
            if best is None or candidate!=best[2]:
                if record["status"]=="rendered":record["status"]="rolled_back"
                bpy.data.meshes.remove(candidate)
        (O/"local_patch_candidate_summary.json").write_text(json.dumps(candidate_summary,indent=2))
        panel(bp,O/"retopology_after_clay.jpg");panel(bo,O/"retopology_after_overlay.jpg")
    tree=bvh(head);final_topology=measure(head.data)
    final_stats=stats(head.data,frame,source_delta)
    final_rois={q["id"]:roi_scores(getco(head),frame,q["id"],refs,bmask) for q in final_stats}
    patch_results=[]
    for q,r in zip(initial_stats,final_stats):
        patch_results.append({"id":q["id"],"name":q["name"],"before":q,"after":r,"roi_before":initial_rois[q["id"]],"roi_after":final_rois[q["id"]],"area_density_ratio":q["median_face_area"]/max(r["median_face_area"],1e-12),"accepted":q["id"] in selected_regions})
    (O/"local_patch_scores.json").write_text(json.dumps(patch_results,indent=2))
    (O/"local_patch_candidate_summary.json").write_text(json.dumps(candidate_summary,indent=2))
    # Actual before/after clay crop pairs at the fixed native-source ROI, one pair per patch.
    patch_items=[];patch_dir=O/"micro_patch_crops";patch_dir.mkdir(exist_ok=True)
    for q in patch_results:
        rois=q["roi_before"]
        if not rois:continue
        roi=max(rois,key=lambda r:r["error_pixels"])
        k=next(i for i,c in enumerate(refs) if c["name"]==roi["view"])
        h,w=refs[k]["mask"].shape
        for label,collection in (("before",before_pics),("after",bp)):
            with Image.open(collection[k][0]) as im:
                x0,y0,x1,y1=roi["roi"];box=(int(x0*im.width/w),int(y0*im.height/h),max(1,int(x1*im.width/w)),max(1,int(y1*im.height/h)))
                path=patch_dir/("%02d_%s.jpg"%(q["id"],label));im.convert("RGB").crop(box).save(path,quality=95)
            patch_items.append((path,"%02d %s %s"%(q["id"],q["name"],label)))
    panel(patch_items,O/"local_patch_review.jpg",cols=6,cell=210)
    retopo_report={"initial":initial_topology,"selected":final_topology,"iterations":retopo_records,"accepted_count":len(selected_regions),"patch_count":36,"candidate_count":len(candidate_summary),"candidate_limit":60,"target_face_area_ratio":.1,"before_shape_keys":head.data.shape_keys is None,"before_uv":len(head.data.uv_layers)==0}
    (O/"retopology_regression.json").write_text(json.dumps(retopo_report,indent=2))
    panel(bp,O/"retopology_after_clay.jpg");panel(bo,O/"retopology_after_overlay.jpg")
    feedback["local_retopology"]=retopo_report;checkpoint_feedback()
    a["local_retopology"]=retopo_report;stage("local_retopology")
    bpy.ops.wm.save_as_mainfile(filepath=str(O/"retopology_checkpoint.blend"),compress=True)
    pics,over,final_boundary=bp,bo,bm
    panel(pics,O/"bald_review.jpg");panel(over,O/"source_overlay_review.jpg")
    a["render_overlay_regression"]={"iterations":len(overlay_history),"worst_score":overlay_score(bm)[0],"views":bm}
    bpy.ops.wm.save_as_mainfile(filepath=str(O/"head_overlay_checkpoint.blend"),compress=True)
    a["refined_boundary"]=final_boundary
    passed=all(m["f1"]>=.9 and m["iou"]>=.9 for m in final_boundary)
    a["boundary_pass"]=passed
    stage("head_detail")
    # Continue diagnostic candidate generation even on failure; never approve release.
    if not passed:a["head_gate_failed_diagnostic_continuation"]=True
    # Single continuous cylindrical UV texture, blending calibrated original views
    # rather than switching source tile at every face boundary.
    from p334_projection import build_texture
    from p334_texture import uv_coords
    texdir=O/"textures";texdir.mkdir(exist_ok=True)
    head.data.update()
    normals=np.array([tuple(v.normal) for v in head.data.vertices])
    # Temporary 1K UV material for part registration only. Final 4K is built after parts.
    texpath=texdir/"skin_registration_preview.png"
    texmetrics=build_texture(getco(head),normals,refs,texpath,budget,highres=O/"highres",prefix="bald_",size=1024,objects=[head])
    feedback["texture"].append(texmetrics)
    tex=bpy.data.images.load(str(texpath));tex.colorspace_settings.name="sRGB";tex.pack()
    skin=mat("Lucia fused source skin",(.54,.38,.33),.67)
    node=skin.node_tree.nodes.new("ShaderNodeTexImage");node.image=tex;node.extension="REPEAT";skin.node_tree.links.new(node.outputs["Color"],skin.node_tree.nodes["Principled BSDF"].inputs["Base Color"]);skin.node_tree.nodes.active=node
    head.data.materials.clear();head.data.materials.append(skin)
    def assign_uv(ob):
        uv=ob.data.uv_layers.get("FusedUV") or ob.data.uv_layers.new(name="FusedUV")
        values=uv_coords(getco(ob))
        for poly in ob.data.polygons:
            ls=list(poly.loop_indices);v=np.array([values[ob.data.loops[i].vertex_index] for i in ls])
            if np.ptp(v[:,0])>.5:v[v[:,0]<.5,0]+=1
            for li,q in zip(ls,v):uv.data[li].uv=tuple(q)
    assign_uv(head)
    # Real close-up texture for independent ears (UV projected from the side).
    earim=bpy.data.images.load(str(O/"highres"/"detail_ear.png"),check_existing=False);earim.pack()
    earmat=mat("source ear relief",(.54,.38,.33),.65)
    earnd=earmat.node_tree.nodes.new("ShaderNodeTexImage");earnd.image=earim;earnd.extension="EXTEND"
    earmat.node_tree.links.new(earnd.outputs["Color"],earmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"]);earmat.node_tree.nodes.active=earnd
    for ear in ears:
        ear.data.materials.clear();ear.data.materials.append(earmat)
        uv=ear.data.uv_layers.new(name="EarSourceUV");vv=getco(ear);lo=vv.min(axis=0);hi=vv.max(axis=0)
        for loop in ear.data.loops:
            y,z=vv[loop.vertex_index,1:];u=(y-lo[1])/max(1e-6,hi[1]-lo[1]);v=(z-lo[2])/max(1e-6,hi[2]-lo[2])
            if ear.name.endswith("right90"):u=1-u
            uv.data[loop.index].uv=(.22+.6*u,.12+.80*v)

    # Per-stage textured render registration and bounded mesh correction.
    # All scores refer to fixed original-image coordinates, not independently
    # rescaled candidate crops. Approximate camera registration is explicitly flagged.
    from skimage.registration import optical_flow_tvl1
    from mathutils import Matrix
    ovroot=O/"stage_overlays";ovroot.mkdir(exist_ok=True)
    stage_results={}
    def boxmask(im,box):
        h,w=im.shape[:2];m=np.zeros((h,w),bool)
        x0,y0,x1,y1=box
        m[max(0,int(y0)):min(h,int(math.ceil(y1))),max(0,int(x0)):min(w,int(math.ceil(x1)))]=True
        return m
    def original_ref(c,roi=None):
        q=dict(c);q["roi"]=dict(roi or {"head":c["mask"]});q["registration"]="bald estimated orthographic";return q
    def remap_ref(c,filename,k,dx,dy,regions):
        im=np.asarray(Image.open(O/"native"/(filename+".png")).convert("RGB"))
        q=dict(c);q.update(name=filename,im=im,ppu=c["ppu"]*k,cx=c["cx"]*k+dx,top=(c["top"]-.5)*k+dy+.5,
                          roi=regions(im),registration="fixed approximate source landmark similarity")
        return q
    def rgbgray(im):
        return np.asarray(im,dtype=np.float32)@np.array([.2126,.7152,.0722],dtype=np.float32)/255.
    def edge_map(g,roi):
        e=np.hypot(ndi.sobel(ndi.gaussian_filter(g,.65),0),ndi.sobel(ndi.gaussian_filter(g,.65),1))
        v=e[roi];threshold=max(.055,float(np.percentile(v,75))) if v.size else 1.
        return (e>=threshold)&roi
    def image_scores(src,dst,roi,alpha):
        if roi.sum()<12:return {"score":0.,"color":0.,"edge_f1":0.,"pixels":int(roi.sum())}
        a0=rgbgray(src);b0=rgbgray(dst)
        aa=edge_map(a0,roi);bb=edge_map(b0,roi)
        p=float((bb&ndi.binary_dilation(aa,iterations=1)).sum()/max(1,bb.sum()))
        re=float((aa&ndi.binary_dilation(bb,iterations=1)).sum()/max(1,aa.sum()))
        ef=2*p*re/max(1e-9,p+re)
        color=float(np.sum(np.where(alpha[roi],1-np.mean(abs(src.astype(float)[roi]-dst.astype(float)[roi]),axis=1)/255.,0.))/roi.sum())
        visible=float((alpha&roi).sum()/roi.sum())
        return {"score":float(min(color,ef,visible)),"color":color,"edge_f1":ef,"visible":visible,"pixels":int(roi.sum())}
    def capture_stage(tag,refs2,lighting="STUDIO",write=False):
        sc.render.engine="BLENDER_WORKBENCH";sc.view_settings.view_transform="Standard";sc.view_settings.exposure=0
        sc.display.shading.light="STUDIO" if lighting=="GEOMETRY" else lighting;sc.display.shading.color_type="SINGLE" if lighting=="GEOMETRY" else "TEXTURE"
        sc.render.film_transparent=True;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGBA"
        scores={};frames=[]
        folder=ovroot/tag;folder.mkdir(exist_ok=True)
        for c in refs2:
            budget();h,w=c["im"].shape[:2];scale=2
            sc.render.resolution_x=w*scale;sc.render.resolution_y=h*scale
            target=c["right"]*((w-1)/2-c["cx"])/c["ppu"]+np.array([0.,0.,2-((h-1)/2-c["top"]+.5)/c["ppu"]])
            cam.data.ortho_scale=max(w,h)/c["ppu"];cam.location=Vector(target+c["cam"]*6)
            cam.rotation_euler=(Vector(target)-cam.location).to_track_quat("-Z","Y").to_euler()
            tmp=folder/"current.png";sc.render.filepath=str(tmp)
            check("FINISHED" in bpy.ops.render.render(write_still=True),"stage textured render failed")
            with Image.open(tmp) as im:rgba=np.asarray(im.convert("RGBA").resize((w,h),Image.Resampling.LANCZOS))
            alpha=rgba[:,:,3]>127
            # Never copy reference pixels into candidate output. Missing areas remain missing.
            dst=np.where(alpha[:,:,None],rgba[:,:,:3],np.array([45,45,48],dtype=np.uint8)).astype(np.uint8)
            Image.fromarray(rgba).save(folder/(c["name"]+"_actual_rgba.png"))
            active=np.zeros((h,w),bool)
            for name,roi in c["roi"].items():
                roi=np.asarray(roi,bool);active|=roi
                if lighting=="GEOMETRY":
                    rb=roi^ndi.binary_erosion(roi);pb=alpha^ndi.binary_erosion(alpha)
                    re=float((rb&ndi.binary_dilation(pb,iterations=2)).sum()/max(1,rb.sum()));pr=float((pb&ndi.binary_dilation(rb,iterations=2)).sum()/max(1,pb.sum()))
                    f1=2*re*pr/max(1e-9,re+pr);iou=float((roi&alpha).sum()/max(1,(roi|alpha).sum()))
                    scores[c["name"]+"/"+name]={"score":min(iou,f1),"iou":iou,"edge_f1":f1,"pixels":int(roi.sum())}
                else:scores[c["name"]+"/"+name]=image_scores(c["im"],dst,roi,alpha)
            frames.append((c,dst,alpha,active))
        if write:write_stage(tag,frames,scores)
        return scores,frames
    def write_stage(tag,frames,scores):
        folder=ovroot/tag;folder.mkdir(exist_ok=True);items=[]
        for c,dst,alpha,roi in frames:
            src=c["im"];h,w=src.shape[:2]
            diff=np.uint8(np.clip(abs(src.astype(float)-dst.astype(float))*3,0,255))
            diff[~roi]=0;diff[roi&~alpha]=[255,0,255];blend=np.uint8(.5*src+.5*dst)
            boundary=roi^ndi.binary_erosion(roi);blend[boundary]=[40,240,90]
            for label,im in (("source",src),("render",dst),("overlay",blend),("difference",diff)):
                p=folder/(c["name"]+"_"+label+".jpg");Image.fromarray(im).resize((w*2,h*2),Image.Resampling.BICUBIC).save(p,quality=95)
                items.append((p,c["name"]+" "+label))
        panel(items,O/(tag+"_overlay_review.jpg"),cols=4,cell=260)
        (folder/"scores.json").write_text(json.dumps(scores,indent=2))
    def scorekey(scores):
        v=[q["score"] for q in scores.values()];return (min(v),float(np.mean(v))) if v else (0.,0.)
    def snap(objs,key=None):
        return [np.array([tuple(q.co) for q in (key.data if key is not None else ob.data.vertices)],dtype=float) for ob in objs]
    def restore(objs,values,key=None):
        for ob,old in zip(objs,values):
            if key is not None:
                for q,v in zip(key.data,old):q.co=Vector(v)
            else:
                now=getco(ob);change=old-now
                # Keep existing blink basis/close geometry coherent with neutral edits.
                if ob.data.shape_keys:
                    for sk in ob.data.shape_keys.key_blocks:
                        for q,delta in zip(sk.data,change):q.co+=Vector(delta)
                putco(ob,old)
        bpy.context.view_layer.update()
    def fit_delta(objs,frames,base,key=None,mode="flow"):
        # World-space displacement inferred from textured image registration,
        # visibility against all scene meshes. This cannot infer hidden anatomy.
        allworld=[]
        for ob in bpy.context.scene.objects:
            if ob.type!="MESH" or ob.hide_render or ob.hide_get():continue
            vv=getco(ob);M=np.array(ob.matrix_world);allworld.append(vv@M[:3,:3].T+M[:3,3])
        scenepts=np.concatenate(allworld,axis=0)
        result=[]
        flows=[]
        for c,dst,alpha,roi in frames:
            sg=rgbgray(c["im"]);dg=rgbgray(dst)
            # Actual renderer -> original source optical flow; background cannot drive vertices.
            if mode=="edge":
                # Nearest observed feature edges in the same fixed camera, including missing regions.
                se=edge_map(sg,roi);de=edge_map(dg,roi)&alpha
                f=np.zeros((2,*roi.shape),dtype=float)
                if se.any() and de.any():
                    _,nearest=ndi.distance_transform_edt(~se,return_indices=True)
                    dist,near_render=ndi.distance_transform_edt(~de,return_indices=True)
                    yy,xx=near_render;weight=np.exp(-dist**2/18.)
                    f[0]=(nearest[0,yy,xx]-yy)*weight
                    f[1]=(nearest[1,yy,xx]-xx)*weight
            elif mode=="silhouette":
                # Only full-head references have observed silhouette masks.
                f=np.zeros((2,*roi.shape),dtype=float)
                if "head" in c["roi"]:
                    se=c["roi"]["head"]^ndi.binary_erosion(c["roi"]["head"])
                    de=alpha^ndi.binary_erosion(alpha)
                    if se.any() and de.any():
                        _,nearest=ndi.distance_transform_edt(~se,return_indices=True)
                        dist,nr=ndi.distance_transform_edt(~de,return_indices=True)
                        yy,xx=nr;weight=np.exp(-dist**2/18.)
                        f[0]=(nearest[0,yy,xx]-yy)*weight;f[1]=(nearest[1,yy,xx]-xx)*weight
            elif mode=="fair":
                f=np.zeros((2,*roi.shape),dtype=float)
            else:
                f=optical_flow_tvl1(dg,sg,attachment=10,tightness=.3,num_warp=3,num_iter=8)
            h,w=roi.shape
            u=c["cx"]+c["ppu"]*(scenepts@c["right"]);v=c["top"]+c["ppu"]*(2-scenepts[:,2])-.5
            xx=np.rint(u).astype(int);yy=np.rint(v).astype(int);good=(xx>=0)&(xx<w)&(yy>=0)&(yy<h)
            zb=np.full((h,w),-np.inf);np.maximum.at(zb,(yy[good],xx[good]),scenepts[good]@c["cam"])
            zb=ndi.maximum_filter(zb,size=3)
            flows.append((c,f,alpha,roi,zb))
        for ob,local in zip(objs,base):
            M=np.array(ob.matrix_world);world=local@M[:3,:3].T+M[:3,3]
            d=np.zeros_like(world);weight=np.zeros(len(world))
            for c,f,alpha,roi,zb in flows:
                h,w=roi.shape;u=c["cx"]+c["ppu"]*(world@c["right"]);v=c["top"]+c["ppu"]*(2-world[:,2])-.5
                xx=np.rint(u).astype(int).clip(0,w-1);yy=np.rint(v).astype(int).clip(0,h-1)
                active=(u>=0)&(u<w)&(v>=0)&(v<h)&roi[yy,xx]&alpha[yy,xx]
                depth=world@c["cam"];active &= depth>=zb[yy,xx]-.06
                dx=np.clip(f[1,yy,xx]/c["ppu"],-.04,.04);dz=np.clip(-f[0,yy,xx]/c["ppu"],-.04,.04)
                d+=active[:,None]*(dx[:,None]*c["right"]+dz[:,None]*np.array([0.,0.,1.]));weight+=active
            d=d/np.maximum(weight[:,None],1.)
            # Smooth displacement, not source image, along actual mesh edges.
            e=np.array([tuple(x.vertices) for x in ob.data.edges],dtype=int)
            if len(e):
                rr=np.r_[e[:,0],e[:,1]];cc=np.r_[e[:,1],e[:,0]]
                sums=np.zeros_like(d);counts=np.zeros(len(d));np.add.at(sums,rr,d[cc]);np.add.at(counts,rr,1.)
                d=.65*d+.35*sums/np.maximum(counts[:,None],1.)
            result.append(d@np.linalg.inv(M[:3,:3]).T)
        return result
    def fit_stage(tag,refs2,objs,lighting="STUDIO",key=None,smooth=False,seconds=70):
        started=time.monotonic();history=[]
        bs,bf=capture_stage(tag,refs2,lighting,True)
        base=snap(objs,key);origin=[v.copy() for v in base];gain=.5;stale=0
        write_stage(tag+"_before",bf,bs)
        modes=["silhouette","fair","reverse_silhouette"] if lighting=="GEOMETRY" else (["flow","edge","fair","reverse_flow","silhouette","reverse_edge"] if smooth else ["flow","edge","reverse_flow","reverse_edge"])
        # Limit wall-clock per stage, and preserve export/review time in the shared budget.
        for it in range(1000):
            if scorekey(bs)[0]>=.90 or stale>=len(modes)*2 or time.monotonic()-started>=seconds or time.monotonic()-RUN_STARTED_AT>1320:break
            mode=modes[stale%len(modes)]
            direction=-1 if mode.startswith("reverse_") else 1
            delta=fit_delta(objs,bf,base,key,mode.replace("reverse_",""))
            delta=[direction*d for d in delta]
            gain=max(.10,.5*(.55**(stale//len(modes))))
            trial=[]
            for ob,v,o,d in zip(objs,base,origin,delta):
                if mode=="fair" and key is None:
                    e=np.array([tuple(x.vertices) for x in ob.data.edges],dtype=int)
                    rr=np.r_[e[:,0],e[:,1]];cc=np.r_[e[:,1],e[:,0]]
                    sums=np.zeros_like(v);counts=np.zeros(len(v));np.add.at(sums,rr,v[cc]);np.add.at(counts,rr,1.)
                    lap=sums/np.maximum(counts[:,None],1.)-v
                    d=d+1.2*lap
                # Bound cumulative motion in world units, including scaled eye/teeth objects.
                M=np.array(ob.matrix_world)[:3,:3];dd=(v+gain*d-o)@M.T
                limit=.025 if ob==head and key is None else .065
                dd*=np.minimum(1.,limit/np.maximum(np.linalg.norm(dd,axis=1),1e-9))[:,None]
                trial.append(o+dd@np.linalg.inv(M).T)
            restore(objs,trial,key)
            ns,nf=capture_stage(tag,refs2,lighting)
            # Do not trade one region's degradation for another's improvement.
            guard=all(ns[n]["score"]>=q["score"]-.005 and (q["score"]<.90 or ns[n]["score"]>=.90) for n,q in bs.items())
            accept=guard and scorekey(ns)>scorekey(bs)
            history.append({"iteration":it,"method":mode,"gain":gain,"accepted":bool(accept),"before":bs,"candidate":ns})
            if accept:
                base=trial;bs,bf=ns,nf;stale=0;write_stage(tag,bf,bs)
            else:
                restore(objs,base,key);stale+=1
            stage_results[tag]={"scores":bs,"worst_score":scorekey(bs)[0],"pass_90":scorekey(bs)[0]>=.90,"history":history,"registration":[c["registration"] for c in refs2],"metric":"minimum RGB similarity, local edge F1 and visible coverage; not 3D ground truth"}
            (O/"stage_image_regression.json").write_text(json.dumps(stage_results,indent=2));save()
        restore(objs,base,key);bs,bf=capture_stage(tag,refs2,lighting,True)
        stage_results[tag]={"scores":bs,"worst_score":scorekey(bs)[0],"pass_90":scorekey(bs)[0]>=.90,"history":history,"registration":[c["registration"] for c in refs2],"metric":"minimum RGB similarity, local edge F1 and visible coverage; not 3D ground truth"}
        (O/"stage_image_regression.json").write_text(json.dumps(stage_results,indent=2));save()
        write_stage(tag+"_after",bf,bs)
        return bs
    def local_uv_residual(im,frames):
        # Map visible rendered pixel residuals back to texture coordinates, not to reference image.
        W,H=map(int,im.size);resolution=256
        sums=np.zeros((resolution,resolution,3),dtype=np.float32);count=np.zeros((resolution,resolution),dtype=np.float32)
        objects=[]
        for ob in bpy.context.scene.objects:
            if ob.type!="MESH" or ob.hide_render or ob.hide_get() or not ob.data.uv_layers.active:continue
            if not any(m and m.use_nodes and any(n.type=="TEX_IMAGE" and n.image==im for n in m.node_tree.nodes) for m in ob.data.materials):continue
            me=ob.data;uv=me.uv_layers.active.data
            li=np.empty(len(me.loops),dtype=np.int32);me.loops.foreach_get("vertex_index",li)
            coords=np.empty(len(uv)*2,dtype=np.float32);uv.foreach_get("uv",coords);coords=coords.reshape(-1,2)
            M=np.array(ob.matrix_world);v=getco(ob)@M[:3,:3].T+M[:3,3]
            objects.append((v,li,coords))
        if not objects:return np.zeros((H,W,3),dtype=np.float32)
        allworld=np.concatenate([q[0] for q in objects],axis=0)
        for c,dst,alpha,roi in frames:
            h,w=roi.shape
            x=np.rint(c["cx"]+c["ppu"]*(allworld@c["right"])).astype(int)
            y=np.rint(c["top"]+c["ppu"]*(2-allworld[:,2])-.5).astype(int)
            good=(x>=0)&(x<w)&(y>=0)&(y<h);zb=np.full((h,w),-np.inf)
            np.maximum.at(zb,(y[good],x[good]),allworld[good]@c["cam"]);zb=ndi.maximum_filter(zb,size=3)
            for v,li,coords in objects:
                x=np.rint(c["cx"]+c["ppu"]*(v@c["right"])).astype(int);y=np.rint(c["top"]+c["ppu"]*(2-v[:,2])-.5).astype(int)
                good=(x>=0)&(x<w)&(y>=0)&(y<h);x=x.clip(0,w-1);y=y.clip(0,h-1)
                good &= roi[y,x]&alpha[y,x]&(v@c["cam"]>=zb[y,x]-.045)
                valid=good[li];ids=li[valid];q=coords[valid]
                u=np.floor((q[:,0]%1)*resolution).astype(int).clip(0,resolution-1);vv=np.floor(q[:,1]*resolution).astype(int).clip(0,resolution-1)
                residual=(c["im"][y[ids],x[ids]].astype(float)-dst[y[ids],x[ids]].astype(float))/255.
                np.add.at(sums,(vv,u),residual);np.add.at(count,(vv,u),1.)
        den=ndi.gaussian_filter(count,2,mode=("nearest","wrap"))
        sm=np.stack([ndi.gaussian_filter(sums[:,:,j],2,mode=("nearest","wrap")) for j in range(3)],axis=-1)
        correction=sm/np.maximum(den[:,:,None],.05)
        return np.stack([np.asarray(Image.fromarray(correction[:,:,j].astype(np.float32)).resize((W,H),Image.Resampling.BILINEAR)) for j in range(3)],axis=-1)
    def texture_fit(tag,refs2,im,seconds=50):
        t0=time.monotonic();bs,bf=capture_stage(tag,refs2,"FLAT",True);hist=[]
        pix=np.empty(len(im.pixels),dtype=np.float32);im.pixels.foreach_get(pix);base=pix.reshape(-1,4).copy()
        gain=.25;stale=0;write_stage(tag+"_before",bf,bs)
        for it in range(1000):
            if scorekey(bs)[0]>=.90 or stale>=6 or time.monotonic()-t0>seconds or time.monotonic()-RUN_STARTED_AT>1320:break
            diffs=[]
            for c,dst,alpha,roi in bf:
                valid=roi&alpha
                if valid.any():diffs.append(np.median(c["im"][valid].astype(float)-dst[valid].astype(float),axis=0)/255.)
            if not diffs:break
            mode=("local_uv","global_color","reverse_local")[stale%3]
            gain=.25*(.5**(stale//3))
            if mode=="global_color":
                delta=np.clip(np.median(diffs,axis=0)*gain,-.025,.025)
            else:
                delta=local_uv_residual(im,bf).reshape(-1,3)
                delta=np.clip(delta*gain*(-1 if mode=="reverse_local" else 1),-.045,.045)
            trial=base.copy();trial[:,:3]=np.clip(trial[:,:3]+delta,0,1);im.pixels.foreach_set(trial.ravel());im.update()
            ns,nf=capture_stage(tag,refs2,"FLAT")
            accept=scorekey(ns)>scorekey(bs) and all(ns[n]["score"]>=q["score"]-.005 and (q["score"]<.90 or ns[n]["score"]>=.90) for n,q in bs.items())
            hist.append({"iteration":it,"method":mode,"accepted":bool(accept),"before":bs,"candidate":ns})
            if accept:base=trial;bs,bf=ns,nf;stale=0;write_stage(tag,bf,bs)
            else:im.pixels.foreach_set(base.ravel());im.update();stale+=1
        im.pixels.foreach_set(base.ravel());im.update();im.pack()
        bs,bf=capture_stage(tag,refs2,"FLAT",True)
        stage_results[tag]={"scores":bs,"worst_score":scorekey(bs)[0],"pass_90":scorekey(bs)[0]>=.90,"history":hist,"registration":[c["registration"] for c in refs2],"metric":"fixed source RGB and edge score; local UV residual and global color candidates"}
        (O/"stage_image_regression.json").write_text(json.dumps(stage_results,indent=2));save()
        write_stage(tag+"_after",bf,bs)
    # Independent facial regions, with original image coordinate anchors.
    headrefs=[original_ref(c) for c in refs]
    # P245 preserves the neutral face. Do not drive the entire surface with texture optical flow.
    fit_stage("01_textured_head",headrefs,[],seconds=0)
    tree=bvh(head)
    # Final 4K texture regression is deferred until after facial part geometry.
    # Local source regions retain full-head checks to prevent outline-only success.
    partrefs=[]
    for c in refs:
        im=c["im"];h,w=im.shape[:2];roi={"head":c["mask"]}
        if c["name"]=="front":
            for nm,(x,y) in design["front_landmarks"].items():
                if nm in ("eye_L","eye_R","nose","lip","chin"):
                    rr=12 if nm in ("lip","nose") else 10
                    roi[nm]=boxmask(im,(x-rr,y-rr,x+rr,y+rr))&c["mask"]
            roi["ear_L"]=boxmask(im,(4,50,31,94))&c["mask"];roi["ear_R"]=boxmask(im,(93,50,122,94))&c["mask"]
        elif c["name"] in ("left90","right90"):
            x=.62*w if c["name"]=="left90" else .38*w
            roi["ear"]=boxmask(im,(x-.12*w,.35*h,x+.12*w,.66*h))&c["mask"]
            x=.17*w if c["name"]=="left90" else .83*w
            roi["profile_features"]=boxmask(im,(x-.17*w,.36*h,x+.17*w,.73*h))&c["mask"]
        partrefs.append(original_ref(c,roi))

    checkpoint_feedback()
    stage("registration_preview_texture")
    sc.display.shading.color_type="TEXTURE";sc.display.shading.light="FLAT"
    # Actual apertures cut into the front mesh. Eye radius and mouth width derive from measured pixel landmarks.
    eyes=[];lids={};parts=list(ears);lower=[];lipobjs=[];eyeinfo=[]
    ex0,ez0=landmarks["eye_L"];ex1,ez1=landmarks["eye_R"]
    eyehalf=design["eye_half_native_px"]/fc["ppu"];eh=eyehalf*design["eye_open_aspect"]
    for side,ex,ez in (("L",ex0,ez0),("R",ex1,ez1)):eyeinfo.append((side,ex,ez,surface(ex,ez)))
    mx,mz=landmarks["lip"];my=surface(mx,mz);mw=abs(landmarks["mouth_R"][0]-landmarks["mouth_L"][0])/2
    bm=bmesh.new();bm.from_mesh(head.data);remove=[]
    for face in bm.faces:
        x,y,z=face.calc_center_median()
        if y>surface(x,z)+.035:continue
        if any(((x-ex)/eyehalf)**2+((z-ez)/eh)**2<1 for _,ex,ez,_ in eyeinfo) or ((x-mx)/(mw*.92))**2+((z-mz)/(.012))**2<1:remove.append(face)
    removed=len(remove);check(removed>0,"no eye/mouth aperture cut")
    bmesh.ops.delete(bm,geom=remove,context="FACES");bm.to_mesh(head.data);bm.free();head.data.update()
    white=mat("natural sclera",(.64,.61,.57),.27);iris=mat("source gray iris",(.13,.19,.19),.35);black=mat("pupil",(.009,.01,.01),.3)
    for side,ex,ez,ey in eyeinfo:
        rad=eyehalf*1.15;cy=ey+rad*.98
        # Fit the globe behind the measured eyelid opening. Only the permitted corneal cap may project.
        # Evaluate lateral rim against the original face BVH and move the globe inward incrementally.
        for it in range(40):
            budget();errors=[]
            for t in np.linspace(0,2*math.pi,48,endpoint=False):
                dx=eyehalf*1.06*math.cos(t);dz=eh*1.10*math.sin(t)
                yy=cy-math.sqrt(max(0.,rad*rad-dx*dx-dz*dz))
                errors.append(surface(ex+dx,ez+dz)-yy)
            protrusion=max(errors)
            feedback["eyes"].append({"side":side,"iteration":it,"rim_protrusion":float(protrusion),"center_y":float(cy)})
            if protrusion<=.002:break
            cy+=min(.008,protrusion*.55)
        checkpoint_feedback()
        ob=sphere("eyeball_"+side,(ex,cy,ez),(rad,rad,rad),white);eyes.append(ob);parts.append(ob)
        for name,rr,dep,ma in (("iris",rad*.34,.003,iris),("pupil",rad*.15,.004,black)):
            o=sphere(name+"_"+side,(ex,cy-rad-dep,ez),(rr,.005,rr),ma);o.parent=ob;o.matrix_parent_inverse=ob.matrix_world.inverted();parts.append(o)
        # Eyelid patch outer row is constrained to the actual face surface; inner row follows eye sphere.
        for upper in (True,False):
            vv=[];ff=[];cv=[]
            for i,t in enumerate(np.linspace(0,math.pi,35)):
                sign=1 if upper else -1
                for j in range(5):
                    w=j/4;dx=eyehalf*math.cos(t)*(1+.22*w);dz=sign*eh*math.sin(t)*(1+.65*w)
                    x=ex+dx;z=ez+dz
                    sphere_y=cy-math.sqrt(max(.000001,rad*rad-dx*dx-dz*dz))-.002
                    outer=surface(x,z)-.001;vv.append((x,(1-w)*sphere_y+w*outer,z))
                    zd=ez+dz*w;sy=cy-math.sqrt(max(.000001,rad*rad-dx*dx-(zd-ez)**2))-.003
                    cv.append((x,(1-w)*sy+w*outer,zd))
                    if i and j:ff.append(((i-1)*5+j-1,(i-1)*5+j,i*5+j,i*5+j-1))
            lid=mesh(("upper" if upper else "lower")+"_lid_"+side,vv,ff,skin)
            assign_uv(lid)
            lid.shape_key_add(name="Basis");k=lid.shape_key_add(name="close")
            for q,co in zip(k.data,cv):q.co=co
            lids[lid.name]=k;parts.append(lid)
    oral=mat("oral mucosa",(.045,.009,.012),.8);enamel=mat("teeth",(.70,.66,.57),.4);tongue=mat("tongue",(.33,.09,.11),.65)
    parts.append(sphere("oral_cavity",(mx,my+.10,mz-.025),(mw*.98,.11,.08),oral))
    for row in ("upper","lower"):
        for i in range(14):
            t=(i-6.5)/6.5
            ob=sphere("tooth_"+row+str(i),(mx+t*mw*.77,my+.065+.10*t*t,mz+(.008 if row=="upper" else -.037)),(.009,.014,.016),enamel);parts.append(ob)
            if row=="lower":lower.append(ob)
    ob=sphere("tongue",(mx,my+.12,mz-.051),(mw*.56,.058,.016),tongue);parts.append(ob);lower.append(ob)
    # Move each oral component behind the measured facial skin, except the intentional mouth opening.
    for ob in parts:
        if not ob.name.startswith(("tooth_","tongue","oral_cavity")):continue
        for it in range(24):
            budget();bpy.context.view_layer.update()
            pts=[ob.matrix_world@v.co for v in ob.data.vertices]
            pen=max(surface(p.x,p.z)+.012-p.y for p in pts)
            feedback["mouth"].append({"part":ob.name,"iteration":it,"anterior_penetration":float(max(0.,pen))})
            if pen<=.001:break
            ob.location.y+=min(.012,pen*.6)
    # Second global pass after assembly: close lid-to-skin outer-rim gaps while preserving
    # eyeball contact and propagate the same correction to the blink key.
    part_steps=[]
    for it in range(24):
        budget();before=[];after=[]
        for ob in parts:
            if ob.name not in lids:continue
            v=getco(ob);ids=np.arange(4,len(v),5)
            target=np.array([surface(v[j,0],v[j,2])-.001 for j in ids])
            err=target-v[ids,1];before.extend(abs(err).tolist())
            delta=np.clip(err*.55,-.008,.008);v[ids,1]+=delta
            for j,dy in zip(ids,delta):
                for key in ob.data.shape_keys.key_blocks:key.data[int(j)].co.y+=float(dy)
            putco(ob,v);after.extend(abs(target-v[ids,1]).tolist())
        if not before:break
        part_steps.append({"iteration":it,"max_rim_gap_before":max(before),"max_rim_gap_after":max(after)})
        if max(after)<.002:break
    feedback["global_parts_recovery"]=part_steps

    # Fit independent mesh groups against fixed region crops. Nose/lip surface remains
    # on head for current morph topology; never claim independently meshed.
    def subset_cases(cases,names):
        out=[]
        for c in cases:
            roi={k:v for k,v in c["roi"].items() if k in names and np.any(v)}
            if roi:out.append(dict(c,roi=roi))
        return out
    partgroups=[
        ("eye",eyes+[o for o in parts if o.name.startswith(("iris_","pupil_"))],("eye_L","eye_R")),
        ("eyelid",[o for o in parts if o.name in lids],("eye_L","eye_R")),
        ("nose_surface",[head],("nose","profile_features")),
        ("lip_surface",[head],("lip",)),
        ("oral",[o for o in parts if o.name.startswith(("oral_cavity","tooth_","tongue"))],("lip",)),
        ("ear",ears,("ear","ear_L","ear_R"))]
    for label,objects,names in partgroups:
        cases=subset_cases(partrefs,names)
        if objects and cases:fit_stage("03_part_"+label,cases,objects,seconds=8)
    a["independent_nose_lip_mesh"]=False
    fit_stage("03_face_parts",partrefs,parts,seconds=35)
    # Keep per-part reference images with actual calibrated full-head renders.
    # Detail source crops have no measured camera; never certify their 3D match.
    detail_items=[]
    front_render=Image.open(ovroot/"03_face_parts"/"front_render.jpg").convert("RGB")
    for label,box in (("eye",(35,52,55,76)),("eyelid",(35,52,55,76)),("nose",(52,68,79,98)),("lips",(49,89,81,112)),("mouth",(49,89,81,112)),("ear",(5,50,31,94))):
        source=O/"native"/("detail_"+label+".png")
        p=ovroot/("detail_"+label+"_actual.jpg")
        front_render.crop(tuple(int(q*2) for q in box)).save(p,quality=95)
        detail_items.extend([(source,label+" source (unregistered)"),(p,label+" actual")])
    panel(detail_items,O/"04_face_detail_review.jpg",cols=2,cell=250)
    tree=bvh(head)
    checkpoint_feedback()
    bpy.ops.wm.save_as_mainfile(filepath=str(O/"parts_checkpoint.blend"),compress=True)
    stage("parts_candidate")
    # Recompute 360-degree UV texture from the actual fitted geometry, not from a flat panorama.
    head.data.update()
    skinatlas=texdir/"skin_4k_atlas.png"
    skinmetrics=build_texture(getco(head),np.array([tuple(v.normal) for v in head.data.vertices]),refs,skinatlas,budget,highres=O/"highres",prefix="bald_",objects=[head])
    feedback["texture"].append(skinmetrics)
    finaltex=bpy.data.images.load(str(skinatlas),check_existing=False);finaltex.colorspace_settings.name="sRGB";finaltex.pack()
    for material in bpy.data.materials:
        if material.use_nodes:
            for nd in material.node_tree.nodes:
                if nd.type=="TEX_IMAGE" and nd.image==tex:nd.image=finaltex
    tex=finaltex
    assign_uv(head)
    for ob in parts:
        if ob.name in lids:assign_uv(ob)
    texture_fit("02_skin_texture",headrefs,tex,seconds=30)
    # Freeze the fitted head once the final atlas exists; adjust only texture and record real overlay.
    fit_stage("04_skin_post_projection",partrefs,[],seconds=0)
    tex.filepath_raw=str(skinatlas);tex.file_format="PNG";tex.save();tex.pack()
    stage("skin_4k_atlas_uv_complete")
    a["parts"]={"cut_faces":removed,"eyes":2,"eyelids":4,"teeth":28,"ear_detail":"independent ear mesh from detail contour; depth and inner topology unverified"}
    # Separate hair. Paths traced from source hair front image; native pixel coordinates
    # mapped through measured facial anchors, then attached to the actual skull surface.
    hairimg=np.asarray(Image.open(O/"native"/"hair_front.png").convert("RGB"));hh,ww=hairimg.shape[:2]
    from p334_quality import hair_source, hairline_profile, hair_atlas, stage_evidence
    hairbase,hairrefs=hair_source(O,design)
    # No preliminary panorama: construct hair geometry first.
    feedback["hair_source"]={k:{"pixels":int(v["mask"].sum()),"size":list(v["mask"].shape)} for k,v in hairrefs.items()}
    hairm=[mat("source_hair_"+str(i),tuple(np.clip(hairbase**2.2*f,.01,.9)),.55) for i,f in enumerate((.68,.85,1.,1.18))]
    # Hair materials remain plain until geometry has been fitted.
    # Construct a scalp-conforming solid hair mass and a small number of broad
    # volumetric locks. No regular hair tubes, disconnected circular ring or donor mesh.
    he=design["hair_front_eye_centres"];hscale=(ex1-ex0)/(he[1][0]-he[0][0])
    hx0=ex0-he[0][0]*hscale;hz0=ez0+he[0][1]*hscale
    hair=[];sway=[];scalp=bvh(head)
    line_angles,line_z,line_audit=hairline_profile(design,hairrefs)
    def hairline(theta):
        # Lower at temple/back, central part has a high natural hairline.
        z=float(np.interp(theta%(2*np.pi),line_angles,line_z))
        return z-.055*np.sin(theta)**2
    def scalp_point_live(theta,z,off=0.):
        z=float(np.clip(z,.012,1.984))
        center=Vector((float(np.interp(z,base_z,base_center_x)),float(np.interp(z,base_z,base_center_y)),z))
        d=Vector((math.sin(theta),-math.cos(theta),0))
        hit,_,_,_=scalp.ray_cast(center+d*2.5,-d,3.)
        if hit is None:hit=center+d*float(np.interp(z,base_z,base_rx))
        return np.array(hit+d*off)
    # Scalp volume has continuous thickness and a soft crown, rather than a thin underlay.
    N=160;R=56;cv=[];cf=[]
    for i in range(R):
        t=i/R
        for j in range(N):
            theta=j*2*np.pi/N;z0=hairline(theta);z=z0+(1.984-z0)*t
            thick=.028+.050*math.sin(math.pi*t)**.7
            # Broad smooth lobes; the strand pattern belongs in the projected color, not the mesh.
            p=scalp_point_live(theta,z,thick)
            p[2]+=.065*t**3;cv.append(tuple(p))
    # Ray misses near the crown can create spikes. Smooth the radial shell in both directions,
    # taper the final rings to the measured crown instead of leaving a raised rim.
    grid=np.asarray(cv).reshape(R,N,3)
    center=np.mean(grid[-4:],axis=(0,1));center[2]=float(getco(head)[:,2].max()+.065)
    for axis in (0,1):
        grid=ndi.gaussian_filter1d(grid,1.6 if axis==0 else 2.2,axis=axis,mode="nearest" if axis==0 else "wrap")
    for i in range(R-10,R):
        w=((i-(R-10))/10)**1.6
        grid[i]=(1-w)*grid[i]+w*center
    cv=grid.reshape(-1,3).tolist()
    for i in range(R-1):
        for j in range(N):
            k=i*N+j;l=i*N+(j+1)%N;cf.append((k,l,l+N,k+N))
    pole=len(cv);cv.append(tuple(center))
    for j in range(N):cf.append(((R-1)*N+j,(R-1)*N+(j+1)%N,pole))
    cap=make("hair_volume_crown",cv,cf);cap.data.materials.append(hairm[1]);hair.append(cap)
    for face in cap.data.polygons:face.use_smooth=True
    def lock(name,points,widths,depths,ma,sw=False):
        # Smooth centerline plus parallel-transported cross section: no frame flips.
        from scipy.interpolate import CubicSpline
        points=np.asarray(points,float);points=ndi.gaussian_filter1d(points,3.4,axis=0,mode="nearest")
        tt=np.linspace(0,1,len(points));points=CubicSpline(tt,points,axis=0)(tt)
        vv=[];ff=[];n=13;previous=None
        for i,p in enumerate(points):
            tangent=points[min(i+1,len(points)-1)]-points[max(0,i-1)]
            tangent/=max(np.linalg.norm(tangent),1e-9)
            # Broad axis mostly tangent to the local image-facing plane; thick axis radial.
            normal=np.array([p[0],p[1]-.02,0.]);normal/=max(np.linalg.norm(normal),1e-9)
            if previous is None:
                broad=np.cross(tangent,normal)
            else:
                broad=previous-tangent*np.dot(previous,tangent)
            if np.linalg.norm(broad)<1e-5:broad=np.cross(tangent,[0,1,0])
            if np.linalg.norm(broad)<1e-5:broad=np.cross(tangent,[1,0,0])
            broad/=max(np.linalg.norm(broad),1e-9)
            if previous is not None and np.dot(broad,previous)<0:broad=-broad
            previous=broad.copy();deep=np.cross(tangent,broad)
            for j in range(n):
                u=2*j/(n-1)-1;vv.append(tuple(p+broad*widths[i]*u+deep*depths[i]*(1-u*u)))
        for i in range(len(points)-1):
            for j in range(n-1):
                k=i*n+j;l=i*n+j+1;ff.append((k,l,l+n,k+n))
        ob=make(name,vv,ff);ob.data.materials.append(ma)
        select(ob);sol=ob.modifiers.new("ribbon thickness","SOLIDIFY");sol.thickness=.008
        bpy.ops.object.modifier_apply(modifier=sol.name)
        sub=ob.modifiers.new("Continuous lock surface","SUBSURF");sub.levels=1;bpy.ops.object.modifier_apply(modifier=sub.name)
        for face in ob.data.polygons:face.use_smooth=True
        hair.append(ob)
        if sw:sway.append(ob)
        return ob
    # Front locks follow the source front design curves and continue into the actual
    # temples. Wide overlapping sections have a taper, not a collection of wires.
    for side in (-1,1):
        guide=np.array(design["hair_front_paths"]["left" if side<0 else "right"],float)
        for j in range(1):
            t=np.linspace(0,1,48);q=.5
            lock_start=(1-q)*guide[0]+q*guide[1];lock_end=(1-q)*guide[2]+q*guide[3]
            control=(lock_start+lock_end)/2+np.array([side*(13+3*q),-15.])
            xy=(1-t[:,None])**2*lock_start+2*(1-t[:,None])*t[:,None]*control+t[:,None]**2*lock_end
            pts=[]
            for u,(px,py) in zip(t,xy):
                x=hx0+hscale*px;z=hz0-hscale*py
                # Attach to anterior surface; nearest skull fallback remains explicit.
                y=surface(x,float(np.clip(z,.05,1.98)))-(.035+.022*math.sin(math.pi*u))
                pts.append((x,y,z))
            w=.012+.095*np.sin(math.pi*t)**.65;d=.006+.023*np.sin(math.pi*t)**.7
            lock("front_mass_%s_%d"%(side,j),pts,w,d,hairm[j%4])
        # Source front locks curve alongside the cheek and end around the collar.
        for j in range(1):
            t=np.linspace(0,1,60);px=92+side*(44+4*j+7*np.sin(np.pi*t)-9*t)
            z=hz0-hscale*(74+135*t);x=hx0+hscale*px
            pts=[]
            for u,xx,zz0 in zip(t,x,z):
                # Smooth release from cheek into the hanging lock, rather than an abrupt depth jump.
                blend=float(np.clip((u-.38)/.40,0,1));blend=blend*blend*(3-2*blend)
                y=(1-blend)*(surface(xx,max(.055,zz0))-.045)+blend*(-.12-.06*np.sin(np.pi*u))
                pts.append((xx,y,zz0))
            lock("face_lock_%s_%d"%(side,j),pts,.004+.049*(1-t)**.75,.004+.020*(1-t)**.7,hairm[j+1],True)
    # A continuous source-guided crown replaces rear sweeps and cylindrical braid geometry.
    # Estimate bun dimensions from the rear hair guide; a solid form carries projected braid color.
    backref=next(c for c in refs if c["name"]=="back")
    bc=design["bun_center_z"]-.04;rear=scalp_point_live(np.pi,bc,.065)
    core=sphere("braided_bun_solid",tuple(rear+[0.,.055,0.]),(.255,.16,.245),hairm[1])
    select(core);bpy.ops.object.transform_apply(location=True,rotation=True,scale=True);hair.append(core)
    # Keep a hollow, independently removable scalp shell instead of closing it
    # with a planar face through the skull and voxel-fusing it into a solid.
    select(cap)
    sub=cap.modifiers.new("Smooth sculpted crown","SUBSURF");sub.levels=1
    bpy.ops.object.modifier_apply(modifier=sub.name)
    sol=cap.modifiers.new("Scalp shell thickness","SOLIDIFY");sol.thickness=.009;sol.offset=-1
    bpy.ops.object.modifier_apply(modifier=sol.name)
    for face in cap.data.polygons:face.use_smooth=True
    for side in (-1,1):
        t=np.linspace(0,1,42);root=scalp_point_live(np.pi-side*.52,1.25,.035)
        pts=np.stack([root[0]+side*.065*np.sin(np.pi*t),root[1]-.05*t,root[2]-.60*t],axis=1)
        lock("nape_lock_%s"%side,pts,.010+.055*(1-t),.004+.012*(1-t),hairm[1],True)
    a["hair_sculpt"]={"method":"subdivided thin scalp shell, sculpted front sheets, separate bun and flexible ribbons; no planar cap through skull","source_braid_geometry_estimated":True}
    # Record crown coverage against the estimated hairline, not a ground-truth claim.
    ct=bvh(cap);regions={k:{"samples":0,"uncovered":0} for k in ("front","temple","back","nape")}
    for ia in range(180):
        theta=2*np.pi*ia/180
        for u in np.linspace(.08,.93,10):
            z=hairline(theta)+(1.97-hairline(theta))*u
            p=scalp_point_live(theta,z,0.);d=Vector((math.sin(theta),-math.cos(theta),0))
            hit,_,_,dist=ct.ray_cast(Vector(p)+d*.45,-d,.46)
            region="nape" if 60<=ia<=120 and u<.35 else "back" if 60<=ia<=120 else "front" if ia<23 or ia>157 else "temple"
            regions[region]["samples"]+=1;regions[region]["uncovered"]+=int(hit is None or dist>.449)
    count=sum(q["samples"] for q in regions.values());miss=sum(q["uncovered"] for q in regions.values())
    coverage=[{"iteration":0,"samples":count,"uncovered":miss,"coverage":1-miss/max(1,count),"regions":regions,"reference":"inferred hairline"}]
    feedback["hair_coverage"]=coverage
    feedback["source_hairline_fit"]=line_audit
    feedback["global_hair_recovery"]=[]
    feedback["crown_underlay"]={"source_design_used":True,"inferred":True,"vertices":len(cv),"source_hairline_verified":False,"solid_bun":True}
    # Blend all calibrated views at every atlas texel. No hard per-face tile switching.
    hairalign={"front":(1.20,17.,14.),"left90":(1.45,13.,4.),"back":(1.35,20.,-4.),"right90":(1.45,12.,1.),"left45":(1.45,15.,-1.),"right45":(1.43,6.,-2.)}
    hairproj=[]
    for c in refs:
        n=c["name"];k,dx,dy=hairalign[n];rr=hairrefs[n]
        hairproj.append(dict(c,cx=k*c["cx"]+dx,ppu=k*c["ppu"],top=k*(c["top"]-.5)+dy+.5,mask=rr["safe"],texture_im=rr["im"]))
    # Hair-specific references, calibrated once from visible facial landmarks.
    # Similarity transforms are approximate, not new observed angles.
    hairalign={"front":(1.20,17.,14.),"left90":(1.45,13.,4.),"back":(1.35,20.,-4.),"right90":(1.45,12.,1.),"left45":(1.45,15.,-1.),"right45":(1.43,6.,-2.)}
    haircases=[]
    for c in refs:
        n=c["name"];k,dx,dy=hairalign[n]
        def hairregions(im,n=n):
            h,w=im.shape[:2]
            mask=hairrefs[n]["mask"].copy()
            mask &= boxmask(im,(0,0,w,.80*h))
            roi={"hair":mask}
            if n=="back":
                roi["bun"]=boxmask(im,(.26*w,.24*h,.76*w,.59*h))&mask
                roi["nape"]=boxmask(im,(.18*w,.47*h,.82*w,.78*h))&mask
            if n=="front":
                roi["hairline"]=boxmask(im,(.15*w,.06*h,.85*w,.40*h))&mask
            return roi
        haircases.append(remap_ref(c,"hair_"+n,k,dx,dy,hairregions))
    # Fit observed hair silhouette with the skin hidden before baking any texture.
    geometrycases=[dict(c,roi={"head":hairrefs[c["name"].removeprefix("hair_")]["mask"]}) for c in haircases]
    hidden_geom=[(o,o.hide_render,o.hide_get()) for o in sc.objects if o.type=="MESH" and o not in hair]
    try:
        for ob,_,_ in hidden_geom:ob.hide_render=True;ob.hide_set(True)
        fit_stage("05_hair_pre_atlas_geometry",geometrycases,hair,lighting="GEOMETRY",smooth=True,seconds=35)
    finally:
        for ob,hr,hs in hidden_geom:ob.hide_render=hr;ob.hide_set(hs)
    stage("hair_geometry_before_atlas")
    vv=np.concatenate([getco(o) for o in hair]);nn=np.concatenate([np.array([tuple(v.normal) for v in o.data.vertices]) for o in hair])
    atlaspath=texdir/"hair_4k_atlas.png"
    from p334_triangle_atlas import pack_hair_uv
    hair_uv_audit=pack_hair_uv(hair,budget)
    hairtex=build_texture(vv,nn,hairproj,atlaspath,budget,highres=O/"highres",prefix="hair_",objects=hair)
    hairtex["object_uv_tiles"]=hair_uv_audit
    hairimage=bpy.data.images.load(str(atlaspath),check_existing=False);hairimage.colorspace_settings.name="sRGB";hairimage.pack()
    for ma in hairm:
        nd=ma.node_tree.nodes.new("ShaderNodeTexImage");nd.image=hairimage;nd.extension="REPEAT"
        ma.node_tree.links.new(nd.outputs["Color"],ma.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
        ma.node_tree.nodes.active=nd
    # Preserve independent packed UV islands; never overwrite with global cylindrical UV.
    feedback["hair_texture"]=hairtex
    (O/"triangle_projection_audit.json").write_text(json.dumps({"skin":skinmetrics,"hair":hairtex},indent=2))
    a["new_hair_method"]={"volumetric_locks":len(hair),"filled_bun":True,"regular_wire_tubes":False,"independent_hair":True}

    stage("hair_4k_atlas_uv_complete")
    # Region-specific regression with the rest of the head retained for occlusion.
    hairgroups=[
        ("front",[cap]+[o for o in hair if o.name.startswith("front_mass")],("front","left45","right45")),
        ("side",[o for o in hair if o.name.startswith("face_lock")],("left90","right90","front")),
        ("rear",[cap],("back","left90","right90")),
        ("nape",[cap]+[o for o in hair if o.name.startswith("nape_lock")],("back","left90","right90")),
        ("bun",[core],("back","left90","right90"))]
    for label,objects,angles in hairgroups:
        cases=[c for c in haircases if c["name"].removeprefix("hair_") in angles]
        if label in ("nape","bun"):
            back=subset_cases(cases,(label,))
            if back:cases=back
        if objects and cases:fit_stage("05_hair_"+label,cases,[],seconds=0)
    fit_stage("05_hair_geometry",haircases,[],seconds=0)
    # ROI uses source hair mask; isolate hair objects during texture-only regression.
    hidden=[(o,o.hide_render,o.hide_get()) for o in sc.objects if o.type=="MESH" and o not in hair]
    try:
        for o,_,_ in hidden:o.hide_render=True;o.hide_set(True)
        texture_fit("06_hair_texture",haircases,hairimage,seconds=30)
    finally:
        for o,hr,hs in hidden:o.hide_render=hr;o.hide_set(hs)
    hairimage.filepath_raw=str(atlaspath);hairimage.file_format="PNG";hairimage.save();hairimage.pack()
    back_render=Image.open(ovroot/"05_hair_geometry"/"hair_back_render.jpg").convert("RGB")
    h,w=back_render.height,back_render.width
    braidactual=ovroot/"braid_actual.jpg";back_render.crop((int(.26*w),int(.20*h),int(.76*w),int(.60*h))).save(braidactual,quality=95)
    panel([(O/"native"/"detail_braid.png","braid source (unregistered)"),(braidactual,"actual bun"),(O/"native"/"detail_ornament.png","ornament source"),(braidactual,"actual rear assembly")],O/"07_hair_detail_review.jpg",cols=2,cell=280)
    checkpoint_feedback()
    for ob in sway:
        ob.shape_key_add(name="Basis");k=ob.shape_key_add(name="hair_sway")
        zmax=max(v.co.z for v in ob.data.vertices);zmin=min(v.co.z for v in ob.data.vertices)
        for v,q in zip(ob.data.vertices,k.data):
            w=np.clip((zmax-v.co.z)/max(.001,zmax-zmin),0,1)**2;q.co.x+=.045*w;q.co.y+=.025*w
    bpy.ops.wm.save_as_mainfile(filepath=str(O/"hair_checkpoint.blend"),compress=True)
    stage("hair_candidate")
    # Facial shape-key movements, with source-derived regional constraints and same-track jaw components.
    specs={}
    for n,op,sp,ro,sm in [("A",.075,.0,0,0),("I",.024,.14,0,0),("U",.027,0,.18,0),("E",.055,.1,0,0),("O",.065,0,.14,0)]:specs[n]=(op,sp,ro,sm)
    for n,op,sp,ro,sm in [("joy",.015,.13,0,.045),("anger",.012,-.04,0,-.026),("sad",.012,0,0,-.04),("fun",.07,.15,0,.055)]:
        for suf,factor in (("",.35),("_mid",.65),("_strong",1.)):specs[n+suf]=tuple(v*factor for v in (op,sp,ro,sm))
    for n,op,sp,ro,sm in [("surprise",.075,0.,.11,0.),("confusion",.012,-.025,0.,-.01),("shy",.012,.04,0.,.012),("resolve",.009,-.035,0.,-.012)]:specs[n]=(op,sp,ro,sm)
    head.shape_key_add(name="Basis");keys={}
    coords=np.array([tuple(v.co) for v in head.data.vertices])
    for n,(op,sp,ro,sm) in specs.items():
        budget();k=head.shape_key_add(name=n);keys[n]=k
        for i,v in enumerate(head.data.vertices):
            x,y,z=v.co;dx=x-mx;dz=z-mz;front=float(np.clip((.03-y)/.38,0,1))
            local=math.exp(-(dx/(mw*1.3))**2-(dz/.14)**2)*front
            corner=math.exp(-((abs(dx)-mw)/.065)**2-(dz/.05)**2)*front
            jaw=math.exp(-(dx/.33)**2-((z-(mz-.16))/.23)**2)*front if z<mz else 0.
            brow=0.
            for side in ("L","R"):
                bx,bz=landmarks["brow_"+side];brow+=math.exp(-((x-bx)/.12)**2-((z-bz)/.06)**2)
            emotion=(.025 if n.startswith(("joy","fun")) else -.022 if n.startswith("anger") else .014 if n.startswith("sad") else 0.)
            k.data[i].co=v.co+Vector((dx*(sp-ro)*local,-ro*.055*local,-op*(.50*jaw+.55*local*(1 if dz<0 else .03))+sm*corner+emotion*brow*front))
    def track(owner,prop,path,n,vals):
        owner.animation_data_create();act=bpy.data.actions.new(n+"_"+owner.name);owner.animation_data.action=act
        for frame,value in vals:
            setattr(prop,path,value);prop.keyframe_insert(data_path=path,frame=frame)
        owner.animation_data.action=None;tr=owner.animation_data.nla_tracks.new();tr.name=n;tr.strips.new(n,1,act);tr.mute=True
    for n,k in keys.items():track(head.data.shape_keys,k,"value",n,[(1,0),(8,1),(16,0)])
    for ob in parts:
        if ob.name in lids:
            for n in ("blink","wink_"+ob.name[-1]):track(ob.data.shape_keys,lids[ob.name],"value",n,[(1,0),(8,1),(16,0)])
    homes={ob.name:ob.location.copy() for ob in lower}
    for n,(op,_,_,_) in specs.items():
        for ob in lower:track(ob,ob,"location",n,[(1,tuple(homes[ob.name])),(8,tuple(homes[ob.name]+Vector((0,0,-op*.65)))),(16,tuple(homes[ob.name]))])
    for eye in eyes:
        for n,rot in (("gaze_left",(0,0,-.18)),("gaze_right",(0,0,.18)),("gaze_up",(.14,0,0)),("gaze_down",(-.14,0,0))):track(eye,eye,"rotation_euler",n,[(1,(0,0,0)),(8,rot),(16,(0,0,0))])
    for ob in sway:track(ob.data.shape_keys,ob.data.shape_keys.key_blocks["hair_sway"],"value","hair_sway",[(1,0),(8,1),(16,0)])
    stage("motion_candidate")
    # Every required pose and all 60 expression/vowel combinations get evaluated on the actual mesh.
    # Local numeric regression scales excessive movements; a failed appearance cannot be certified by this metric.
    reg={"attempts":[],"combination_tests":[]}
    for n,k in keys.items():
        base=np.array([tuple(q.co) for q in head.data.shape_keys.key_blocks["Basis"].data])
        for attempt in range(5):
            d=np.linalg.norm(np.array([tuple(q.co) for q in k.data])-base,axis=1);ok=bool(d.max()<.14)
            reg["attempts"].append({"shape":n,"attempt":attempt,"max_displacement":float(d.max()),"pass":ok})
            if ok:break
            for q,v in zip(k.data,base):q.co=Vector(v)+(q.co-Vector(v))*.82
    def pose(names):
        for n,k in keys.items():k.value=(1. if len(names)==1 else .5) if n in names else 0.
        for n,k in lids.items():k.value=float("blink" in names or "wink_"+n[-1] in names)
        op=sum(specs.get(n,(0,0,0,0))[0] for n in names)/max(1,len(names))
        for ob in lower:ob.location=homes[ob.name]+Vector((0,0,-op*.65))
        for eye in eyes:
            eye.rotation_euler=(.14 if "gaze_up" in names else -.14 if "gaze_down" in names else 0,0,.18 if "gaze_right" in names else -.18 if "gaze_left" in names else 0)
        for ob in sway:ob.data.shape_keys.key_blocks["hair_sway"].value=float("hair_sway" in names)
        bpy.context.view_layer.update()

    # Refine the actual shape keys against photographed pose regions, with neutral
    # vertex coordinates untouched. Registration is fixed per original crop.
    motion_map={"joy_strong":"expr_joy","anger_strong":"expr_anger","sad_strong":"expr_sadness","fun_strong":"expr_fun",
                "surprise":"expr_surprise","confusion":"expr_confusion","shy":"expr_shy","resolve":"expr_resolve",
                **{v:"viseme_"+v for v in "AIUEO"}}
    for n,filename in motion_map.items():
        if n not in keys:continue
        pose([n])
        im=np.asarray(Image.open(O/"native"/(filename+".png")).convert("RGB"));h,w=im.shape[:2]
        # Approximate fixed eye-center alignment, not candidate-dependent fitting.
        k=.84 if filename.startswith("expr_") else 1.02
        dx=w*.5-k*(45+82)/2
        dy=(.405*h if filename.startswith("expr_") else .36*h)-k*64
        def motionregions(im,filename=filename):
            h,w=im.shape[:2];out={"mouth":boxmask(im,(.26*w,.57*h,.74*w,.86*h))}
            if filename.startswith("expr_"):out["eyes_brows"]=boxmask(im,(.15*w,.25*h,.85*w,.56*h))
            return out
        q=remap_ref(fc,filename,k,dx,dy,motionregions)
        fit_stage("08_motion_"+n,[q],[head],key=keys[n],seconds=16)
        pose([])
    pose([])
    for e in [n for n in keys if n not in "AIUEO"]:
        for vowel in "AIUEO":
            budget();pose([e,vowel]);ev=head.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
            vv=np.array([tuple(v.co) for v in me.vertices]);ev.to_mesh_clear()
            reg["combination_tests"].append({"expression":e,"vowel":vowel,"finite":bool(np.isfinite(vv).all()),"max_displacement":float(np.linalg.norm(vv-coords,axis=1).max())})
    (O/"regression.json").write_text(json.dumps(reg,indent=2))
    checkpoint_feedback()
    pose([])
    final_scores,final_frames=capture_stage("09_final_assembly",haircases,"STUDIO",True)
    write_stage("09_final_assembly_before",final_frames,final_scores)
    write_stage("09_final_assembly_after",final_frames,final_scores)
    stage_results["09_final_assembly"]={"scores":final_scores,"worst_score":scorekey(final_scores)[0],"pass_90":scorekey(final_scores)[0]>=.90,"history":[],"registration":[c["registration"] for c in haircases],"metric":"final neutral hair-region image recheck"}
    (O/"stage_image_regression.json").write_text(json.dumps(stage_results,indent=2));save()
    sc.display.shading.light="STUDIO";sc.display.shading.color_type="TEXTURE"
    def portrait(tag,c):
        budget();sc.render.resolution_x=512;sc.render.resolution_y=512
        target=np.array([0.,0.,.98]);cam.data.ortho_scale=2.65;cam.location=Vector(target+c["cam"]*6);cam.rotation_euler=(Vector(target)-cam.location).to_track_quat("-Z","Y").to_euler()
        p=rd/(tag+".png");sc.render.filepath=str(p);check("FINISHED" in bpy.ops.render.render(write_still=True),"portrait failed")
        with Image.open(p) as im:
            im=im.convert("RGBA");bg=Image.new("RGBA",im.size,(45,45,48,255));bg.alpha_composite(im);jpg=p.with_suffix(".jpg");bg.convert("RGB").save(jpg,quality=94)
        return jpg
    # Compare identical geometry under clay, unlit texture and PBR studio lighting.
    clay=[];unlit=[]
    compare_refs=[refs[0],next(c for c in refs if c["name"]=="back"),next(c for c in refs if c["name"]=="left90")]
    sc.display.shading.color_type="SINGLE";sc.display.shading.single_color=(.65,.65,.65);sc.display.shading.light="STUDIO"
    for c in compare_refs:clay.append((portrait("clay_"+c["name"],c),c["name"]+" clay"))
    panel(clay,O/"shape_only_review.jpg")
    sc.display.shading.color_type="TEXTURE";sc.display.shading.light="FLAT"
    for c in compare_refs:unlit.append((portrait("unlit_"+c["name"],c),c["name"]+" unlit"))
    panel(unlit,O/"texture_unlit_review.jpg")
    from p334_quality import studio
    studio(sc)
    integ=[(portrait("integrated_"+c["name"],c),c["name"]+" PBR") for c in refs];panel(integ,O/"integrated_review.jpg")
    panel(clay+unlit+[integ[0],next(q for q in integ if q[1].startswith("back")),next(q for q in integ if q[1].startswith("left90"))],O/"texture_before_after.jpg")
    sc.render.engine="BLENDER_WORKBENCH";sc.view_settings.view_transform="Standard";sc.view_settings.exposure=0
    sc.display.shading.color_type="TEXTURE";sc.display.shading.light="STUDIO"
    panel([(portrait("nape_back",{"cam":np.array([0.,1.,-.18])}),"rear nape"),(portrait("nape_left",{"cam":np.array([.5,.866,-.12])}),"rear oblique"),(portrait("nape_right",{"cam":np.array([-.5,.866,-.12])}),"rear oblique")],O/"nape_review.jpg")
    panel([(portrait("hair_"+c["name"],c),c["name"]) for c in compare_refs],O/"hair_review.jpg")
    feedback["stage_regression"]=stage_evidence(O,feedback,reg,coverage)
    checkpoint_feedback()
    topcam={"cam":np.array([0.,-.30,1.])}
    topjpg=portrait("crown_top",topcam);shutil.copyfile(topjpg,O/"crown_review.jpg")
    # Real assembled renders at every 15 degrees, including previously unobserved rear obliques.
    full=[]
    for k in range(0,360,15):
        th=math.radians(k);c={"cam":np.array([math.sin(th),-math.cos(th),0.])}
        full.append((portrait("assembly_%03d"%k,c),"%03d deg"%k))
    panel(full,O/"global_assembly_review.jpg",cols=6,cell=260)
    panel([q for i,q in enumerate(full) if i%3==0],O/"final_8_direction_review.jpg",cols=4,cell=360)
    e,_,_=dense_support_feedback(getco(head),aux_dirs,aux_lo,aux_hi,ap,cx,top,aux_weight,False)
    feedback["final_assembly_audit"]={"rendered_angles":24,"evaluated_auxiliary_directions":len(e),"auxiliary_support_error_px":float(e.mean()),"full_collision_verified":False}
    checkpoint_feedback();stage("global_assembly_review")
    poses=[]
    for n in list(keys)+["blink","wink_L","wink_R","gaze_left","gaze_right","gaze_up","gaze_down","hair_sway","joy_strong+A"]:
        pose(n.split("+"));poses.append((portrait("action_"+n.replace("+","_"),fc),n))
        panel(poses,O/"action_review.jpg",cols=6,cell=240)
    panel([p for p in poses if p[1] in "AIUEO"],O/"viseme_review.jpg",cols=5,cell=320)
    pose([]);stage("action_render")
    select(head)
    for ob in bpy.context.scene.objects:
        if ob.type=="MESH" and not ob.hide_render and not ob.hide_get():
            ob.select_set(True)
            for owner in (ob,ob.data.shape_keys):
                if owner and owner.animation_data:
                    for tr in owner.animation_data.nla_tracks:tr.mute=False
    # P245 is the requested dimensional reference, not a donor mesh. Never guess its dimensions.
    a["heroine_scale"]={"reference":"commander-female_P245_ACTION_REVIEW.glb","status":"blocked_reference_bytes_unavailable","verified":False,"applied":False,"candidate_units":"unscaled reconstruction units"}
    save()
    bpy.ops.wm.save_as_mainfile(filepath=str(O/"Lucia_P334_REVIEW.blend"),compress=True)
    gp=O/"Lucia_P334_REVIEW.glb";check("FINISHED" in bpy.ops.export_scene.gltf(filepath=str(gp),export_format="GLB",use_selection=True,export_morph=True,export_animation_mode="NLA_TRACKS"),"GLB export failed")
    stage("full_glb_export")
    bpy.ops.wm.read_factory_settings(use_empty=True);check("FINISHED" in bpy.ops.import_scene.gltf(filepath=str(gp)),"full GLB import failed")
    objs=[ob for ob in bpy.context.scene.objects if ob.type=="MESH"];check(len(objs)>1 and any(ob.data.shape_keys for ob in objs),"missing parts/morphs after import")
    embedded=[im for im in bpy.data.images if im.packed_file and min(im.size)>=4096]
    check(len(embedded)>=2,"skin/hair embedded images missing after GLB import")
    a["reimport_textures"]=[{"name":im.name,"size":list(im.size),"colorspace":im.colorspace_settings.name} for im in embedded]
    stage("full_glb_reimport")
    a["full_glb"]={"bytes":gp.stat().st_size,"sha256":hashlib.sha256(gp.read_bytes()).hexdigest(),"meshes":len(objs),"actions":len(bpy.data.actions)}
    a["quality_gates"]={"boundary_90":passed,"surface_roughness_improved":False,"sampled_crown_coverage":coverage[-1]["coverage"]>=.99,"sampled_nape_coverage":coverage[-1]["regions"]["nape"]["uncovered"]==0,"source_hairline_independent":False,"full_stage_rollback_verified":False,"pbr_visual_verified":False,"opposite_oblique_reference_verified":False,"native_detail":not a["review_only"],"finite_60_combinations":len(reg["combination_tests"])==5*(len(keys)-5) and all(t["finite"] for t in reg["combination_tests"]),"anatomy_independent":False,"visual_independent":False,"audio_sync_verified":False,"collision_verified":False}
    a["quality_gates"]["independent_nose_lip_mesh"]=False
    a["quality_gates"]["heroine_p245_face_size_verified"]=False
    a["stage_image_regression"]={k:{"score":v["worst_score"],"pass_90":v["pass_90"]} for k,v in stage_results.items()}
    a["quality_gates"]["textured_all_stage_90"]=len(stage_results)>=19 and all(v["pass_90"] for v in stage_results.values())
    a.update(status="full_candidate_quality_incomplete",processing_complete=True,quality_pass=all(a["quality_gates"].values()),releaseApproved=False,downstream_blocked=False)
    save()
    print("P334 full candidate exported; quality gates",a["quality_gates"],flush=True)
try:main()
except Exception as e:
    a.update(status="failure",error=str(e),quality_pass=False,releaseApproved=False);save();traceback.print_exc();raise
