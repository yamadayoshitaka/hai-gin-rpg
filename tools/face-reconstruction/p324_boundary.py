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
O=Path("work/p321").resolve()
A=O/"audit.json"; a=json.loads(A.read_text())
a.update(experiment="P324",status="running",quality_pass=False,releaseApproved=False,prior_glb_imported=False)
start=time.monotonic()
views=[("front",0,446),("left90",90,678),("back",180,795),("right90",-90,907),("left45",45,563),("right45",-45,1020)]
def save():
    A.write_text(json.dumps(a,indent=2,ensure_ascii=False,default=lambda x:x.item() if isinstance(x,np.generic) else x.tolist()))
def check(ok,msg):
    if not ok:raise RuntimeError(msg)
def stage(n):
    a["stages"][n]="done";save()
def budget():
    check(time.monotonic()-start<1450,"neutral production time budget exceeded")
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
def main():
    check(a["stages"].get("split")=="done","missing source split")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    a["blender_version"]=bpy.app.version_string
    a["method"]="Direct traced native-image polygons, extruded in Blender along orthographic viewing axes, exact Boolean intersection"
    a["limits"]=["camera scale and crown anchors estimated from the source sheet","native bald crops are low resolution; interpolation does not create new detail","silhouette hull cannot determine eye sockets, cheeks, nose cross sections or unseen anatomy uniquely","neutral geometry only; no skin texture, hair or actions; no final quality or deployment approval"]
    refs=[];trace=[];trace_dir=O/"traces";trace_dir.mkdir(exist_ok=True)
    for n,ang,crown in views:
        p=O/"native"/("bald_"+n+".png");im=np.asarray(Image.open(p).convert("RGB"));h,w=im.shape[:2];rgb=im.astype(float)
        mask=(rgb[:,:,0]-rgb[:,:,2]>15)&(rgb[:,:,0]-rgb[:,:,1]>4)&(rgb[:,:,0]>83)
        mask=ndi.binary_fill_holes(ndi.binary_closing(mask,iterations=1))
        lab,num=ndi.label(mask);cnt=np.bincount(lab.ravel());cnt[0]=0;check(cnt.max()>h*w*.15,"bad mask "+n)
        mask=lab==cnt.argmax();ys,xs=np.where(mask);top=float(ys.min());bottom=float(ys.max())
        ppu=(bottom-top+1)/2.;cx=float(crown-a["cells"]["bald_"+n]["box"][0])
        theta=math.radians(ang);right=np.array([math.cos(theta),math.sin(theta),0.]);cam=np.array([math.sin(theta),-math.cos(theta),0.])
        # Trace the actual border at half-pixel precision, including a closed bottom edge.
        curves=find_contours(np.pad(mask.astype(float),1),.5);check(bool(curves),"no traced contour "+n)
        contour=max(curves,key=len)-1
        contour=approximate_polygon(contour,tolerance=.35)
        if np.linalg.norm(contour[0]-contour[-1])<1e-6:contour=contour[:-1]
        check(len(contour)>=12,"too few border vertices "+n)
        pts=np.c_[contour[:,1],contour[:,0]]
        world=(pts[:,0,None]-cx)/ppu*right[None,:]+np.c_[np.zeros(len(pts)),np.zeros(len(pts)),2-(pts[:,1]-top+.5)/ppu]
        # Import the source image in the actual scene as a calibrated Blender image empty.
        ref=bpy.data.objects.new("SOURCE_"+n,None);bpy.context.collection.objects.link(ref);ref.empty_display_type="IMAGE";ref.data=bpy.data.images.load(str(p),check_existing=False);ref.data.pack()
        ref.empty_display_size=max(w,h)/ppu;ref.empty_image_depth="BACK"
        target=right*((w-1)/2-cx)/ppu+np.array([0.,0.,2-((h-1)/2-top+.5)/ppu])
        ref.location=Vector(target-cam*2.8);ref.rotation_euler=Vector(cam).to_track_quat("Z","Y").to_euler();ref.hide_render=True
        # Trace object remains editable in Blender. Extrusion uses exactly the same boundary.
        cr=bpy.data.curves.new("TRACE_"+n,"CURVE");cr.dimensions="3D";sp=cr.splines.new("POLY");sp.points.add(len(world)-1)
        for q,co in zip(sp.points,world):q.co=(*co,1)
        sp.use_cyclic_u=True;tr=bpy.data.objects.new("TRACE_"+n,cr);bpy.context.collection.objects.link(tr);tr.hide_render=True;tr.hide_set(True)
        nv=len(world);verts=np.concatenate([world-cam*3.,world+cam*3.],axis=0).tolist()
        faces=[tuple(range(nv-1,-1,-1)),tuple(range(nv,2*nv))]+[(i,(i+1)%nv,(i+1)%nv+nv,i+nv) for i in range(nv)]
        ob=make("EXTRUSION_"+n,verts,faces);bad,vol=closed(ob);check(bad==0 and vol>0,"invalid closed extrusion "+n)
        pic=Image.fromarray(im.copy());d=ImageDraw.Draw(pic);d.line([tuple(q) for q in np.r_[pts,pts[:1]]],fill=(0,255,95),width=1)
        jpg=trace_dir/(n+".jpg");pic.resize((w*4,h*4),Image.Resampling.NEAREST).save(jpg,quality=95);trace.append((jpg,n))
        Image.fromarray(mask.astype(np.uint8)*255).save(trace_dir/(n+"_mask.png"))
        refs.append(dict(name=n,angle=ang,im=im,mask=mask,top=top,ppu=ppu,cx=cx,right=right,cam=cam,object=ob))
    panel(trace,O/"boundary_trace_review.jpg")
    a["contours"]=[dict(name=c["name"],angle=c["angle"],ppu=c["ppu"],cx=c["cx"],vertices=len(c["object"].data.vertices)//2) for c in refs];stage("boundary_trace")
    # Preserve the editable extrusion objects, while computing the intersection on a copy.
    head=refs[0]["object"].copy();head.data=refs[0]["object"].data.copy();bpy.context.collection.objects.link(head);head.name="P324_four_view_hull"
    intersections=[]
    def intersect(ob,c):
        budget();select(ob);mod=ob.modifiers.new("INTERSECT_"+c["name"],"BOOLEAN");mod.operation="INTERSECT";mod.solver="EXACT";mod.object=c["object"]
        check("FINISHED" in bpy.ops.object.modifier_apply(modifier=mod.name),"Boolean failed "+c["name"])
        bad,vol=closed(ob);check(len(ob.data.polygons)>0 and bad==0 and vol>1e-6,"empty or open Boolean result "+c["name"])
        intersections.append(dict(view=c["name"],vertices=len(ob.data.vertices),faces=len(ob.data.polygons),volume=vol));a["intersections"]=intersections;save()
    for c in refs[1:4]:intersect(head,c)
    four=head;four.hide_render=True;four.hide_set(True)
    six=four.copy();six.data=four.data.copy();bpy.context.collection.objects.link(six);six.name="P324_six_view_hull";six.hide_render=False;six.hide_set(False)
    for c in refs[4:]:intersect(six,c)
    for c in refs:c["object"].hide_render=True;c["object"].hide_set(True)
    stage("four_and_six_view_intersection")
    # Independent smoothing candidate, derived solely from the traced intersection.
    soft=six.copy();soft.data=six.data.copy();bpy.context.collection.objects.link(soft);soft.name="P324_surface_finish"
    select(soft)
    re=soft.modifiers.new("Voxel surface regularization","REMESH");re.mode="VOXEL";re.voxel_size=.012
    check("FINISHED" in bpy.ops.object.modifier_apply(modifier=re.name),"remesh failed")
    sm=soft.modifiers.new("Gentle boundary finishing","SMOOTH");sm.factor=.35;sm.iterations=4
    check("FINISHED" in bpy.ops.object.modifier_apply(modifier=sm.name),"smooth failed")
    bad,vol=closed(soft);check(bad==0 and vol>0,"invalid finished surface")
    candidates=[("four",four),("six",six),("smooth",soft)]
    for _,ob in candidates:
        ob.hide_set(False)
        for f in ob.data.polygons:f.use_smooth=True
        mat=bpy.data.materials.new("Neutral clay");mat.diffuse_color=(.58,.55,.51,1);ob.data.materials.clear();ob.data.materials.append(mat)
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
    bpy.ops.wm.read_factory_settings(use_empty=True);check("FINISHED" in bpy.ops.import_scene.gltf(filepath=str(gp)),"GLB import failed")
    check(any(o.type=="MESH" and len(o.data.polygons)>0 for o in bpy.context.scene.objects),"GLB empty")
    stage("glb_reimport")
    passed=all(m["f1"]>=.9 and m["iou"]>=.9 for m in best["metrics"])
    a.update(status="neutral_review_ready" if passed else "neutral_review_boundary_below_threshold",selected_candidate=tag,neutral_processing_complete=True,boundary_pass=passed,quality_pass=False,releaseApproved=False,downstream_blocked=True,processing_complete=False)
    save()
    print("P324 neutral stage complete",tag,"boundary_pass",passed,flush=True)
try:main()
except Exception as e:
    a.update(status="failure",error=str(e),quality_pass=False,releaseApproved=False);save();traceback.print_exc();raise
