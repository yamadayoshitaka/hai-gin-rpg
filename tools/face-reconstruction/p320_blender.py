"""P320 trial geometry and morphs. Execute only inside Blender."""
import bpy, math, json, sys
from pathlib import Path
from mathutils import Vector

OUT=Path("work/p320").resolve()
AUDIT=OUT/"audit.json"
a=json.loads(AUDIT.read_text())
def save():
    AUDIT.write_text(json.dumps(a,indent=2),encoding="utf-8")
def stage(name):
    a["stages"][name]="done"
    save()
def require(ok,msg):
    if not ok: raise RuntimeError(msg)

try:
    require(a["stages"].get("split")=="done","split not completed")
    a["blender_version"]=bpy.app.version_string
    a["blender_method"]="six native silhouette profiles; approximate visual hull; procedural trial morphs (not calibrated expression reconstruction)"
    save()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    views=[("front",0),("left45",45),("left90",90),("back",180),
           ("right90",-90),("right45",-45)]
    profiles=[]
    for n,angle in views:
        c=a["cells"]["bald_"+n]
        rows=c["silhouette_rows"]; lo,hi=c["silhouette_y"]
        valid=[r for r in rows if r is not None]
        center=(min(r[0] for r in valid)+max(r[1] for r in valid))/2
        t=math.radians(angle)
        profiles.append((math.cos(t),math.sin(t),rows,lo,hi,center))
        # Load all 6 actual split references into the BLEND.
        img=bpy.data.images.load(str(OUT/"split"/("bald_"+n+".png")),check_existing=False)
        img.pack()
    stage("six_view_input")
    def interval(p,u):
        _,_,rows,lo,hi,c=p
        y=round(lo+(hi-lo)*(1-u))
        indices=sorted(range(lo,hi+1),key=lambda k:abs(k-y))
        r=next(rows[k] for k in indices if rows[k] is not None)
        s=2.0/(hi-lo)
        return ((r[0]-c)*s,(r[1]-c)*s)

    # Ring sections constrained by each orthographic silhouette.
    # Midpoint fit estimates cross-section center; intersection clips all 6 views.
    N=96; R=100; verts=[]; faces=[]
    for j in range(R):
        u=(j+.5)/R
        limits=[interval(p,u) for p in profiles]
        xx=sum(p[0]*p[0] for p in profiles); xy=sum(p[0]*p[1] for p in profiles)
        yy=sum(p[1]*p[1] for p in profiles)
        bx=sum(p[0]*(l+h)/2 for p,(l,h) in zip(profiles,limits))
        by=sum(p[1]*(l+h)/2 for p,(l,h) in zip(profiles,limits))
        det=xx*yy-xy*xy
        cx=(yy*bx-xy*by)/det; cy=(xx*by-xy*bx)/det
        # Project center back into each interval; inconsistent rows remain approximate.
        for _ in range(12):
            for p,(l,h) in zip(profiles,limits):
                q=p[0]*cx+p[1]*cy; target=min(h-.002,max(l+.002,q))
                cx+=(target-q)*p[0]; cy+=(target-q)*p[1]
        for i in range(N):
            th=2*math.pi*i/N; dx=math.cos(th); dy=math.sin(th)
            radius=10.0
            for p,(l,h) in zip(profiles,limits):
                q=p[0]*cx+p[1]*cy; v=p[0]*dx+p[1]*dy
                if v>1e-7: radius=min(radius,(h-q)/v)
                if v<-1e-7: radius=min(radius,(l-q)/v)
            radius=max(.006,radius)*.985
            verts.append((cx+radius*dx,cy+radius*dy,2*u))
    for j in range(R-1):
        for i in range(N):
            k=j*N+i; n=j*N+(i+1)%N
            faces.append((k,n,n+N,k+N))
    faces.append(tuple(reversed(range(N))))
    faces.append(tuple((R-1)*N+i for i in range(N)))
    mesh=bpy.data.meshes.new("Lucia_six_view_trial_mesh")
    mesh.from_pydata(verts,[],faces); mesh.update()
    require(len(mesh.vertices)==N*R and len(mesh.polygons)>0,"empty mesh")
    obj=bpy.data.objects.new("Lucia_P320_INCOMPLETE",mesh)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active=obj; obj.select_set(True)
    for poly in mesh.polygons: poly.use_smooth=True
    # Mild smoothing of stair steps, executed in Blender before morphs.
    mod=obj.modifiers.new("native-profile smoothing","SMOOTH")
    mod.factor=.45; mod.iterations=5
    require("FINISHED" in bpy.ops.object.modifier_apply(modifier=mod.name),"smoothing failed")
    mat=bpy.data.materials.new("trial_skin"); mat.diffuse_color=(.64,.43,.34,1)
    mesh.materials.append(mat)
    a["vertices"]=len(mesh.vertices); a["faces"]=len(mesh.polygons)
    stage("head_geometry")

    # Provisional local geometric deformations; not a facial rig.
    # The expression cells are packed for direct visual comparison.
    morphs={
        "joy":(.050,.020,.015,.018), "anger":(-.036,.006,.012,-.042),
        "sadness":(-.047,.008,.008,.025), "fun":(.036,.070,.028,.035),
        "A":(.0,.082,.012,0), "I":(.040,.020,-.010,0),
        "U":(-.042,.031,.040,0), "E":(.023,.053,.004,0),
        "O":(-.023,.064,.037,0)}
    obj.shape_key_add(name="Basis")
    a["morphs"]={}
    for n,(wide,opening,pucker,brow) in morphs.items():
        ref=("viseme_" if n in "AIUEO" else "expr_")+n
        img=bpy.data.images.load(str(OUT/"split"/(ref+".png")),check_existing=False); img.pack()
        key=obj.shape_key_add(name=n)
        changed=0
        for i,v in enumerate(mesh.vertices):
            x,y,z=v.co
            front=max(0,min(1,(-y+.02)/.35))
            mouth=math.exp(-((z-.84)/.19)**2-(x/.32)**2)*front
            jaw=math.exp(-((z-.70)/.24)**2-(x/.45)**2)*front
            eyebrow=math.exp(-((z-1.30)/.13)**2-((abs(x)-.22)/.21)**2)*front
            sign=1 if x>=0 else -1
            delta=Vector((wide*sign*mouth,-pucker*mouth,
                          -opening*jaw + wide*.45*mouth*(abs(x)/.32)+brow*eyebrow))
            key.data[i].co=v.co+delta
            if delta.length>1e-5: changed+=1
        require(changed>20,"empty morph "+n)
        a["morphs"][n]={"changed_vertices":changed,"reference":ref,"method":"procedural trial"}
    require(len(obj.data.shape_keys.key_blocks)==10,"missing morphs")
    stage("trial_morphs")

    scene=bpy.context.scene
    scene.render.engine="BLENDER_WORKBENCH"
    scene.display.shading.light="STUDIO"
    scene.display.shading.color_type="MATERIAL"
    scene.display.shading.show_shadows=True
    scene.display.shading.show_cavity=True
    scene.render.resolution_x=320; scene.render.resolution_y=320
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="JPEG"
    scene.render.image_settings.quality=92
    camdata=bpy.data.cameras.new("review_camera")
    cam=bpy.data.objects.new("review_camera",camdata); scene.collection.objects.link(cam)
    scene.camera=cam; camdata.type="ORTHO"; camdata.ortho_scale=2.35
    frames=OUT/"renders"; frames.mkdir(exist_ok=True)
    def render(name,angle):
        t=math.radians(angle)
        cam.location=(5*math.sin(t),-5*math.cos(t),1)
        cam.rotation_euler=(Vector((0,0,1))-cam.location).to_track_quat("-Z","Y").to_euler()
        dest=frames/(name+".jpg")
        scene.render.filepath=str(dest)
        require("FINISHED" in bpy.ops.render.render(write_still=True),"render failed "+name)
        require(dest.is_file() and dest.stat().st_size>0,"missing render "+name)
    for n,t in views: render("neutral_"+n,t)
    for n in morphs:
        obj.data.shape_keys.key_blocks[n].value=1
        render("morph_"+n,0)
        obj.data.shape_keys.key_blocks[n].value=0
    a["render_count"]=len(list(frames.glob("*.jpg")))
    require(a["render_count"]==15,"missing review render")
    stage("blender_render")

    bpy.ops.object.select_all(action="DESELECT"); obj.select_set(True)
    bpy.context.view_layer.objects.active=obj
    require("FINISHED" in bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"INCOMPLETE.blend"),compress=False),"blend save failed")
    require((OUT/"INCOMPLETE.blend").stat().st_size>0,"empty blend")
    stage("blend_save")
    require("FINISHED" in bpy.ops.export_scene.gltf(filepath=str(OUT/"INCOMPLETE.glb"),
        export_format="GLB",use_selection=True,export_morph=True),"glb export failed")
    require((OUT/"INCOMPLETE.glb").stat().st_size>0,"empty glb")
    stage("glb_export")
except Exception as exc:
    a["error"]=str(exc); a["status"]="failure"; save()
    raise
