"""P366 eye assembly on P365 base. Blender only, one eye then its lids, then other eye.
Original native landmarks are manually read, not calibrated 3D. No release approval."""
import bpy, bmesh, math, json, runpy, traceback, os, subprocess, tempfile
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image,ImageDraw,ImageOps
import numpy as np
from scipy.interpolate import PchipInterpolator
O=Path("work/p361"); E=O/"p366"; E.mkdir(parents=True,exist_ok=True)
A={"revision":"P368","status":"failure","quality_pass":False,"releaseApproved":False,"parts":[]}
def save(): (E/"audit.json").write_text(json.dumps(A,indent=2))
def material(name,color):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
    b=m.node_tree.nodes.get("Principled BSDF");b.inputs["Base Color"].default_value=(*color,1);b.inputs["Roughness"].default_value=.48
    return m
def mesh(name,verts,faces,mats):
    m=bpy.data.meshes.new(name);m.from_pydata(verts,[],faces);m.update()
    o=bpy.data.objects.new(name,m);bpy.context.collection.objects.link(o)
    for mat in mats:m.materials.append(mat)
    bm=bmesh.new();bm.from_mesh(m);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(m);bm.free()
    for f in m.polygons:f.use_smooth=True
    return o
def montage(items,path,cols=4,cell=400):
    im=Image.new("RGB",(cols*cell,math.ceil(len(items)/cols)*(cell+24)),(32,32,35));d=ImageDraw.Draw(im)
    for i,(pic,label) in enumerate(items):
        pic=ImageOps.contain(pic.convert("RGB"),(cell,cell));x=i%cols*cell;y=i//cols*(cell+24)
        im.paste(pic,(x+(cell-pic.width)//2,y+(cell-pic.height)//2));d.text((x+5,y+cell+3),label,fill="white")
    im.save(path,quality=95)
def main():
    base=json.loads((O/"audit.json").read_text())
    assert base["revision"]=="P365" and base["dimension_test"]["passed"]
    assert all(v["rendered_mask_iou"]>=.90 and v["jaw_region_iou"]>=.90 for v in base["actual_render_overlay"]["views"].values())
    bpy.ops.wm.open_mainfile(filepath=str((O/"head_base_INCOMPLETE.blend").resolve()))
    head=bpy.data.objects["Lucia_head_base_ONLY"]
    A["base_gate"]=True;A["base_dimension_test"]=base["dimension_test"];save()
    p=runpy.run_path("tools/face-reconstruction/p360_image_strip.py",run_name="p366_source")
    native=Path("work/p360/native")
    src=Image.open(native/"bald_front.png").convert("RGB"); q=p["prepare"](src,"bald")
    h=q["bottom"]-q["top"];cx=float(np.median(q["center"][145:365])); assert src.size==(123,154)
    # Points in actual front native crop, image left/right (not anatomical side).
    raw={"L":{"upper":[(35,65),(39,62),(44,61),(49,62),(54,65)],"lower":[(35,65),(39,67),(44,68),(49,67),(54,65)],"iris":[45,64]},"R":{"upper":[(75,65),(79,62),(84,61),(89,62),(94,65)],"lower":[(75,65),(79,67),(84,68),(89,67),(94,65)],"iris":[84,64]}}
    # L/R names here correspond to the viewer image; explicitly recorded.
    A["landmarks_native"]=raw;A["coordinate_convention"]="L/R are image sides; physical depths inferred";A["native_reference_height_px"]=int(h)
    ref=src.resize((492,616),Image.Resampling.NEAREST);dr=ImageDraw.Draw(ref)
    for side,lm in raw.items():
        for key,col in (("upper",(255,190,70)),("lower",(60,230,200))):
            dr.line([(x*4,y*4) for x,y in lm[key]],fill=col,width=2)
        x,y=lm["iris"];dr.ellipse((x*4-4,y*4-4,x*4+4,y*4+4),outline="white",width=2)
    montage([(ref,"front native manually traced landmarks"),(Image.open(native/"detail_eye.png"),"iris detail"),(Image.open(native/"detail_eyelid.png"),"lid detail")],E/"eye_parts_source_review.jpg",cols=3)
    verts=[v.co.copy() for v in head.data.vertices]; polys=[tuple(f.vertices) for f in head.data.polygons]
    tree=BVHTree.FromPolygons(verts,polys,all_triangles=False)
    def surface(x,z):
        hit=tree.ray_cast(Vector((float(x),-3,float(z))),Vector((0,1,0)),6)[0]
        if hit is None:raise ValueError("head ray missed")
        return float(hit.y)
    def world(px,py):return ((px-cx)/h,1-(py-q["top"])/h)
    skin=head.data.materials[0]
    sclera=material("Sclera",(.77,.72,.68));iris=material("Iris grey green",(.17,.23,.23));pupil=material("Pupil",(.018,.021,.025));limbal=material("Iris rim",(.055,.075,.075))
    scene=bpy.context.scene;cam=scene.camera;scene.render.engine="BLENDER_WORKBENCH";scene.render.resolution_x=512;scene.render.resolution_y=512;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="JPEG";scene.render.image_settings.quality=95
    def render(a,e,name,zoom=1.24,center=(0,0,.5)):
        aa=math.radians(a);ee=math.radians(e);c=Vector(center)
        cam.location=c+Vector((math.sin(aa)*math.cos(ee),-math.cos(aa)*math.cos(ee),math.sin(ee)))*3
        cam.rotation_euler=(c-cam.location).to_track_quat("-Z","Y").to_euler();cam.data.type="ORTHO";cam.data.ortho_scale=zoom
        # Isolate each Workbench render in a fresh Blender process.
        # A native GPU/driver crash must not destroy the assembled model.
        output=(E/name).resolve()
        scene.render.filepath=str(output)
        scene.render.threads_mode="FIXED";scene.render.threads=2
        A["render_in_progress"]=name;save()
        with tempfile.TemporaryDirectory(prefix="p367_render_") as td:
            checkpoint=Path(td)/"view.blend"
            bpy.ops.wm.save_as_mainfile(filepath=str(checkpoint),copy=True,relative_remap=False,compress=True)
            env=os.environ.copy()
            env.update(LIBGL_ALWAYS_SOFTWARE="1",LP_NUM_THREADS="2",OMP_NUM_THREADS="2",MESA_SHADER_CACHE_DISABLE="true")
            attempts=[]
            for attempt in range(1,4):
                if output.exists():output.unlink()
                expr="import bpy; bpy.context.scene.render.filepath="+repr(str(output))+"; bpy.ops.render.render(write_still=True)"
                try:
                    r=subprocess.run([bpy.app.binary_path,"-b",str(checkpoint),"-t","2","--python-exit-code","1","--python-expr",expr],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=90)
                    rc=r.returncode;log=r.stdout.decode("utf-8",errors="replace")
                except subprocess.TimeoutExpired as exc:
                    rc=124;log=str(exc)
                (E/("render_"+Path(name).stem+"_attempt"+str(attempt)+".log")).write_text(log)
                valid=False
                if rc==0 and output.is_file():
                    try:
                        with Image.open(output) as im:im.verify()
                        valid=True
                    except Exception:pass
                attempts.append({"attempt":attempt,"returncode":rc,"valid_image":valid})
                A.setdefault("render_attempts",{})[name]=attempts;save()
                if valid:break
            else:raise RuntimeError("render failed after isolated retries: "+name)
        A["render_in_progress"]=None;save()
    allparts=[];eye_info={};original_count=len(head.data.vertices)
    for side,lm in raw.items():
        xx=np.linspace(lm["upper"][0][0],lm["upper"][-1][0],97)
        up=PchipInterpolator(*np.array(lm["upper"]).T)(xx)
        low=PchipInterpolator(*np.array(lm["lower"]).T)(xx)
        centerx,centerz=world(*lm["iris"]);width=(xx[-1]-xx[0])/h;radius=width*.57
        # Fit globe depth using the entire surrounding orbital skin, not
        # the center ray alone. Positive Y is inward in the front view.
        upper=PchipInterpolator(xx,up);lower=PchipInterpolator(xx,low)
        edge0,edge1=float(xx[0]),float(xx[-1])
        constraints=[]
        for dx in np.linspace(-.995*radius,.995*radius,57):
            for dz in np.linspace(-.995*radius,.995*radius,57):
                rr=dx*dx+dz*dz
                if rr>=radius*radius:continue
                x=centerx+dx;zz=centerz+dz
                px=cx+x*h;py=q["top"]+(1-zz)*h
                # Eye opening is a separate mask; globe must be behind the
                # original skin at all other points. Small margin for raster.
                inside=edge0<=px<=edge1 and float(upper(px))<=py<=float(lower(px))
                if inside:continue
                try:hy=surface(x,zz)
                except ValueError:continue
                constraints.append(hy+math.sqrt(radius*radius-rr)+.0018)
        assert constraints,"no surrounding orbital constraints"
        old_y=surface(centerx,centerz)+radius-.012
        yc=max(old_y,max(constraints))
        A.setdefault("orbital_depth_fit",{})[side]={"old_center_y":old_y,"new_center_y":yc,"inward_shift":yc-old_y,"outside_opening_samples":len(constraints),"max_allowed_outside_protrusion":0.0,"depth_is_inferred":True}
        save()
        # Globe: spherical mesh oriented towards -Y, iris and pupil as regions
        # of actual globe geometry (not separate decals or extra eyeballs).
        bpy.ops.mesh.primitive_uv_sphere_add(segments=96,ring_count=64,radius=radius,location=(centerx,yc,centerz))
        eye=bpy.context.object;eye.name="Lucia_eye_"+side;eye.rotation_euler=(math.pi/2,0,0)
        for m in (sclera,iris,pupil,limbal):eye.data.materials.append(m)
        for face in eye.data.polygons:
            face.use_smooth=True
            local=face.center;ang=math.acos(max(-1,min(1,local.z/radius)))
            face.material_index=2 if ang<.14 else 1 if ang<.36 else 3 if ang<.40 else 0
        allparts.append(eye)
        # Aperture cutter uses the traced upper/lower contour; no whole-face cut.
        ring=[world(x,y) for x,y in zip(xx,up)]+[world(x,y) for x,y in zip(xx[-2:0:-1],low[-2:0:-1])]
        M=len(ring);cv=[(x,y,z) for y in (-2,yc+radius+.012) for x,z in ring]
        cf=[tuple(reversed(range(M))),tuple(range(M,2*M))]
        cf.extend((i,(i+1)%M,(i+1)%M+M,i+M) for i in range(M))
        cutter=mesh("temporary socket cutter",cv,cf,[])
        bpy.ops.object.select_all(action="DESELECT");head.select_set(True);bpy.context.view_layer.objects.active=head
        mod=head.modifiers.new("Socket_"+side,"BOOLEAN");mod.operation="DIFFERENCE";mod.solver="EXACT";mod.object=cutter
        before=len(head.data.vertices);bpy.ops.object.modifier_apply(modifier=mod.name);bpy.data.objects.remove(cutter,do_unlink=True)
        assert len(head.data.vertices)!=before,"socket did not change mesh"
        lids=[]
        for label,curve,sign in (("upper",up,1),("lower",low,-1)):
            vv=[];ff=[];uv=[]; clearance=[]
            for k,(px,py) in enumerate(zip(xx,curve)):
                x,z=world(px,py)
                # Taper outer skin bridge near canthi. Inner lid hugs globe.
                taper=max(.15,math.sin(math.pi*k/(len(xx)-1))**.6)
                for j in range(8):
                    s=j/7;zz=z+sign*.022*taper*s
                    rr=(x-centerx)**2+(zz-centerz)**2
                    sy=yc-math.sqrt(max(0,radius**2-rr))-.0015 if rr<radius**2 else yc-.0015
                    hy=surface(x,zz)-.0008
                    # Outer edge must actually meet the head skin. Inner edge
                    # rests on the globe, and intermediate points clear it.
                    # Beyond the globe footprint there is no reason to pull
                    # a lid vertex forward to the globe center plane.
                    if rr>=radius**2:sy=hy
                    blend=s*s*(3-2*s)
                    yy=(1-blend)*sy+blend*hy
                    if rr<radius**2:yy=min(yy,sy)
                    vv.append((float(x),float(yy),float(zz)))
                    uv.append((float((cx+x*h)/(src.width-1)),float(1-(q["top"]+(1-zz)*h)/(src.height-1))))
                    clearance.append(float(np.linalg.norm(np.array([x-centerx,yy-yc,zz-centerz]))-radius))
            for i in range(len(xx)-1):
                for j in range(7):a=i*8+j;ff.append((a,a+8,a+9,a+1))
            # Skin from the original front image, independent upper/lower meshes.
            lm_mat=material("Lid skin "+side+" "+label,(.57,.38,.32))
            ns=lm_mat.node_tree.nodes;nt=ns.new("ShaderNodeTexImage");nt.image=bpy.data.images.load(str((native/"bald_front.png").resolve()),check_existing=True);nt.image.pack();ns.active=nt
            lm_mat.node_tree.links.new(nt.outputs["Color"],ns.get("Principled BSDF").inputs["Base Color"])
            lid=mesh("Lucia_lid_"+side+"_"+label,vv,ff,[lm_mat]);ul=lid.data.uv_layers.new(name="Front source")
            for f in lid.data.polygons:
                for li in f.loop_indices:ul.data[li].uv=uv[lid.data.loops[li].vertex_index]
            lids.append(lid);allparts.append(lid)
            A["parts"].append({"name":lid.name,"vertices":len(vv),"min_sampled_globe_clearance":min(clearance),"closed_solid":False,"surface_patch":True})
        A["parts"].append({"name":eye.name,"vertices":len(eye.data.vertices),"radius":radius,"center":[centerx,yc,centerz]})
        eye_info[side]={"source_width":width,"source_height":float(max(low-up)/h),"center":[centerx,yc,centerz],"radius":radius}
        save()
        # Keep the actual partial model even if the next image cannot render.
        bpy.ops.wm.save_as_mainfile(filepath=str((E/("eye_"+side+"_checkpoint.blend")).resolve()),copy=True,relative_remap=False,compress=True)
        scene.display.shading.color_type="TEXTURE";render(0,0,"eye_"+side+"_stage.jpg",.30,(centerx,yc,centerz))
    A["eye_measurements"]=eye_info;A["head_vertices_before_socket"]=original_count;A["head_vertices_after_socket"]=len(head.data.vertices)
    bpy.ops.object.select_all(action="DESELECT")
    for o in [head]+allparts:o.select_set(True)
    bpy.context.view_layer.objects.active=head
    bpy.ops.wm.save_as_mainfile(filepath=str((E/"head_with_eyes_INCOMPLETE.blend").resolve()),copy=True,relative_remap=False,compress=True)
    bpy.ops.export_scene.gltf(filepath=str((E/"head_with_eyes_INCOMPLETE.glb").resolve()),export_format="GLB",use_selection=True)
    A["assembly_checkpoint_saved"]=True;save()
    # Same eight-direction review as previous batch.
    directions=[("front",0,0),("left45",45,0),("left90",90,0),("back",180,0),("right90",270,0),("right45",315,0),("top",0,89),("bottom",0,-89)]
    for kind in ("clay","texture"):
        scene.display.shading.color_type="SINGLE" if kind=="clay" else "TEXTURE"
        scene.display.shading.single_color=(.65,.50,.42)
        items=[]
        for n,a,e in directions:
            file=kind+"_"+n+".jpg";render(a,e,file);items.append((Image.open(E/file),n))
        montage(items,E/("head_with_eyes_"+kind+"_review.jpg"))
    # Actual front rendering: assign white to globes, black to head/lids.
    # Mask visible eye opening (occlusion included), not projected vertices.
    mats={o.name:list(o.data.materials) for o in [head]+allparts}
    black=material("diagnostic black",(0,0,0));white=material("diagnostic white",(1,1,1))
    for o in [head]+allparts:
        for i in range(len(o.data.materials)):o.data.materials[i]=white if o.name.startswith("Lucia_eye_") else black
    scene.display.shading.light="FLAT";scene.display.shading.color_type="MATERIAL";scene.display.shading.show_shadows=False;scene.display.shading.show_cavity=False;scene.world.color=(0,0,0)
    scene.render.image_settings.file_format="PNG";render(0,0,"visible_eye_mask.png")
    gm=np.asarray(Image.open(E/"visible_eye_mask.png").convert("RGB")).max(axis=2)>127
    S=512;k=1.24*h/S;transform=(k,0,cx-k*S/2,0,k,q["top"]+h/2-k*S/2)
    registered=src.transform((S,S),Image.Transform.AFFINE,transform,Image.Resampling.BICUBIC)
    rawmask=Image.new("L",src.size);d=ImageDraw.Draw(rawmask)
    for lm in raw.values():d.polygon(lm["upper"]+list(reversed(lm["lower"])),fill=255)
    rm_native=np.asarray(rawmask.transform((S,S),Image.Transform.AFFINE,transform,Image.Resampling.NEAREST))>127
    # Evaluate the continuous traced aperture on the render pixel grid.
    # Also retain original nearest-pixel metric for comparison to P367.
    precise=Image.new("L",(S*4,S*4));draw=ImageDraw.Draw(precise)
    for lm in raw.values():
        ax=np.linspace(lm["upper"][0][0],lm["upper"][-1][0],193)
        au=PchipInterpolator(*np.array(lm["upper"]).T)(ax)
        al=PchipInterpolator(*np.array(lm["lower"]).T)(ax)
        def pp(px,py):return ((px-transform[2])/k*4,(py-transform[5])/k*4)
        draw.polygon([pp(x,y) for x,y in zip(ax,au)]+[pp(x,y) for x,y in zip(ax[::-1],al[::-1])],fill=255)
    rm=np.asarray(precise.resize((S,S),Image.Resampling.LANCZOS))>127
    rgb=np.asarray(registered).copy();rgb[rm&~gm]=[255,70,70];rgb[gm&~rm]=[60,160,255];rgb[rm&gm]=[60,220,140]
    over=Image.fromarray(rgb);over.save(E/"eye_parts_overlay_review.jpg",quality=95)
    measurements={}
    for side,sl in (("L",slice(0,256)),("R",slice(256,512))):
        r=rm[:,sl];g=gm[:,sl];yy,xx=np.where(g);ry,rx=np.where(r)
        iou=float((r&g).sum()/max(1,(r|g).sum()))
        def ext(x):return int(x.max()-x.min()+1) if len(x) else 0
        rn=rm_native[:,sl]
        native_iou=float((rn&g).sum()/max(1,(rn|g).sum()))
        measurements[side]={"native_raster_iou_p367_comparison":native_iou,"visible_eye_iou":iou,"width_error":abs(ext(xx)-ext(rx))/max(1,ext(rx)),"height_error":abs(ext(yy)-ext(ry))/max(1,ext(ry)),"center_error_render_px":float(math.hypot(xx.mean()-rx.mean(),yy.mean()-ry.mean())) if len(xx) and len(rx) else None}
    for o in [head]+allparts:
        for i,m in enumerate(mats[o.name]):o.data.materials[i]=m
    scene.render.image_settings.file_format="JPEG";scene.display.shading.light="STUDIO";scene.display.shading.color_type="TEXTURE"
    scene.world.color=(.1,.1,.1);scene.display.shading.show_shadows=True;scene.display.shading.show_cavity=True
    items=[]
    for side,info in eye_info.items():
        for a in (0,35 if side=="R" else -35):
            file="fit_"+side+"_"+str(a)+".jpg";render(a,0,file,.30,tuple(info["center"]));items.append((Image.open(E/file),side+" "+str(a)))
    montage(items,E/"eyelid_fit_review.jpg")
    chart=Image.new("RGB",(900,190),(32,32,35));dr=ImageDraw.Draw(chart);dr.text((10,10),"P368 actual visible-eye mask vs native trace",fill="white")
    for i,(s,m) in enumerate(measurements.items()):dr.text((10,45+i*40),"%s IoU %.1f%%  width error %.1f%%  height error %.1f%%"%(s,100*m["visible_eye_iou"],100*m["width_error"],100*m["height_error"]),fill="white")
    chart.save(E/"eye_dimension_review.jpg",quality=95)
    A["actual_visible_eye_test"]=measurements;A["eye_gate"]=all(m["visible_eye_iou"]>=.90 and m["width_error"]<=.10 and m["height_error"]<=.10 for m in measurements.values())
    A["limitations"]=["Manual pixel traces on 123x154 source","Globe depth and radius inferred","Lid surface clearance is sampled vertices only, not full collision certification","Back/top/bottom lack references","No blink or face anatomy approval"]
    bpy.ops.object.select_all(action="DESELECT")
    for o in [head]+allparts:o.select_set(True)
    bpy.context.view_layer.objects.active=head
    bpy.ops.wm.save_as_mainfile(filepath=str((E/"head_with_eyes_INCOMPLETE.blend").resolve()),compress=True)
    bpy.ops.export_scene.gltf(filepath=str((E/"head_with_eyes_INCOMPLETE.glb").resolve()),export_format="GLB",use_selection=True)
    A["status"]="review_only";save()
try:main()
except Exception as e:
    A["error"]=str(e);save();traceback.print_exc();raise
