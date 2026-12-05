"""P291: trace the actual Iris orthographic reference silhouettes, build a new
Blender surface from trace control points; no prior mesh, no texture projection.
All 3D operations occur inside Blender. Trace coordinates are manually read from
the P285 512px reference sheet, not an exact calibrated 3D scan.
"""
import bpy,bmesh,math,sys,json,hashlib,zipfile
from pathlib import Path
from mathutils import Vector
from math import sin,cos,pi,exp,sqrt
zpath,out=map(lambda p:Path(p).resolve(),sys.argv[sys.argv.index("--")+1:])
out.mkdir(parents=True,exist_ok=True)
# Read six untouched original views, and retain the entire 40-cell source.
views="front front45 side90 back side270 front315".split()
with zipfile.ZipFile(zpath) as z:
    expected=[f"candidate/iris/01_bald/{n}.png" for n in views]
    assert all(p in z.namelist() for p in expected)
    for n,p in zip(views,expected):
        (out/(n+".png")).write_bytes(z.read(p))
# Trace points are in 512px reference coordinates. The side image has
# a slightly different facial vertical scale: these pairs align key landmarks.
# The observed outlines are intentionally separate from inferred ear/eye surfaces.
front_left=[(12,256),(25,208),(45,183),(65,166),(85,153),(105,147),(125,144),(145,143),(165,145),(185,151),(205,154),(225,160),(245,168),(265,178),(285,189),(305,203),(325,219),(342,236),(354,256)]
front_right=[(12,256),(25,304),(45,329),(65,345),(85,359),(105,365),(125,368),(145,368),(165,366),(185,361),(205,357),(225,350),(245,342),(265,332),(285,321),(305,307),(325,292),(342,276),(354,256)]
# Side-facing left profile, x=0 at the left edge of side90.png.
profile=[(12,278),(30,224),(55,188),(85,163),(115,149),(140,151),(158,161),(174,164),(190,156),(206,145),(224,130),(236,121),(246,127),(254,143),(262,151),(274,145),(283,143),(291,150),(300,148),(313,157),(325,160),(336,171),(344,191)]
rear=[(12,278),(30,342),(55,386),(85,419),(115,437),(140,442),(165,438),(190,429),(215,413),(240,400),(265,389),(290,383),(315,382),(340,384),(365,394),(390,407),(420,427)]
# Correspondence is inferred; keep both original images in the scene.
side_y=[(12,12),(115,120),(174,186),(236,250),(283,298),(344,354),(390,390),(420,420)]
def lerp(a,b,t):return a+(b-a)*t
def interp(points,x):
    if x<=points[0][0]:return points[0][1]
    if x>=points[-1][0]:return points[-1][1]
    for i in range(len(points)-1):
        a,b=points[i],points[i+1]
        if a[0]<=x<=b[0]:
            t=(x-a[0])/(b[0]-a[0])
            # cubic Hermite with continuous slope; monotone segment bounds
            p=points[max(i-1,0)];q=points[min(i+2,len(points)-1)]
            m0=(b[1]-p[1])/(b[0]-p[0]);m1=(q[1]-a[1])/(q[0]-a[0])
            h=b[0]-a[0]
            v=(2*t**3-3*t*t+1)*a[1]+(t**3-2*t*t+t)*h*m0+(-2*t**3+3*t*t)*b[1]+(t**3-t*t)*h*m1
            return min(max(v,min(a[1],b[1])),max(a[1],b[1]))
def side_row(y):return interp([(b,a) for a,b in side_y],y)
# Broad underlying profile excludes the nose and mouth bumps. The differences
# between the traced profile and this baseline are placed ONLY at the center.
base_front=[(12,278),(30,224),(55,188),(85,163),(115,149),(140,151),(158,161),(174,164),(190,163),(206,162),(224,159),(246,154),(262,152),(283,157),(300,156),(325,160),(344,191),(370,233),(405,223)]
width_trace=[(12,1),(25,48),(45,73),(65,90),(85,103),(105,109),(125,112),(145,113),(165,112),(185,105),(205,102),(225,95),(245,87),(265,77),(285,67),(305,55),(325,40),(342,24),(354,1)]
# Each latitude is warped in height at the lower head. This prevents a
# horizontal jaw/chin ring being copied all the way around the neck.
scale=.00065;origin=278;bottom=420
def zcoord(y):return (bottom-y)*scale
def xy(x,y):return (x*scale,(y-origin)*scale)
def gauss(x,s):return exp(-(x/s)**2)
def surface(v,t):
    c=cos(t);s=sin(t);fr=max(c,0);ba=max(-c,0)
    # lower skull: chin at 354, sides under jaw at 302, occiput at 266.
    low=300+54*fr**3-34*ba**2
    y=12+(low-12)*v
    sy=side_row(y)
    # The silhouette width near the chin is not a neck radius. Use the
    # angularly warped jaw surface, then join to a separately designed neck.
    rw=interp(width_trace,min(y,325))
    x=rw*s
    f=interp(base_front,sy);b=interp(rear,sy)
    mid=(f+b)/2;dep=max(1,(b-f)/2)
    d=mid-dep*c
    # Widen the frontal facial plane slightly; keep temples continuous.
    face=gauss(y-223,93)*fr**3
    d-=12*face*gauss(abs(x)-49,48)
    # Local nasal relief, lips and chin from the traced profile.
    diff=interp(profile,min(sy,344))-f
    locality=9+9*gauss(y-240,28)+3*gauss(y-295,20)
    d+=diff*fr**locality
    d+=9*gauss(y-186,16)*gauss(abs(x)-53,24)*fr**3
    d-=7*gauss(y-226,29)*gauss(abs(x)-67,32)*fr**2
    # Avoid a hollow at the crown: collapse to the single traced apex.
    if v<.025:
        w=min(1,v/.025)
        x*=w;d=lerp(origin,d,w)
    return (x*scale,(d-origin)*scale,zcoord(y))
# Native reference curves record the exact traced outlines in the scene.
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
refs=bpy.data.collections.new("P291_TRACED_REFERENCES");sc.collection.children.link(refs)
def trace(name,pts,side=False):
    curve=bpy.data.curves.new(name,"CURVE");curve.dimensions="3D";curve.bevel_depth=.00035
    sp=curve.splines.new("BEZIER");sp.bezier_points.add(len(pts)-1)
    for bp,(y,x) in zip(sp.bezier_points,pts):
        bp.co=(0,(x-origin)*scale,zcoord(interp(side_y,y))) if side else ((x-256)*scale,0,zcoord(y))
        bp.handle_left_type="AUTO";bp.handle_right_type="AUTO"
    ob=bpy.data.objects.new(name,curve);refs.objects.link(ob);ob.hide_render=True
    return ob
for n,p,s in [("Front left",front_left,False),("Front right",front_right,False),("Left profile",profile,True),("Back profile",rear,True)]:trace(n,p,s)
for i,n in enumerate(views):
    img=bpy.data.images.load(str(out/(n+".png")));img.pack()
    ob=bpy.data.objects.new("Source_"+n,None);refs.objects.link(ob);ob.empty_display_type="IMAGE";ob.data=img
    ob.empty_display_size=512*scale;ob.hide_render=True;ob.hide_set(True)
    ang=math.radians((0,45,90,180,270,315)[i])
    ob.location=(sin(ang)*.24,-cos(ang)*.24,zcoord(256))
    ob.rotation_euler=(pi/2,0,ang)
# Native BMesh control cage and Catmull-Clark surface.
W=128;H=112;K=28
verts=[];faces=[]
for j in range(1,H+1):
    v=j/H
    for i in range(W):verts.append(surface(v,2*pi*i/W))
# Continue the same surface from the warped jaw loop down to the neck base.
# Neck profile is independently traced: front x=233 at y370, back x=394.
jaw=verts[-W:]
for j in range(1,K+1):
    a=j/K
    for i,p in enumerate(jaw):
        t=2*pi*i/W;c=cos(t);s=sin(t)
        y0=bottom-p[2]/scale
        y=lerp(y0,bottom,a)
        # Smooth shoulder flare only at the base; no horizontal jaw ridge.
        rad=interp([(0,55),(.55,53),(.82,63),(1,79)],a)
        f=interp([(0,230),(.6,232),(1,216)],a);b=interp([(0,378),(.6,395),(1,410)],a)
        end=(rad*s*scale,((f+b)/2-(b-f)/2*c-origin)*scale,zcoord(y))
        # Smooth transition with matching position; z advances continuously.
        blend=a*a*(3-2*a)
        verts.append((lerp(p[0],end[0],blend),lerp(p[1],end[1],blend),end[2]))
rings=H+K
for j in range(rings-1):
    for i in range(W):
        a=j*W+i;b=j*W+(i+1)%W;faces.append((a,b,b+W,a+W))
# Apex triangle fan rather than a collapsed duplicate ring.
apex=len(verts);verts.append((0,0,zcoord(12)))
for i in range(W):faces.append((apex,(i+1)%W,i))
faces.append(tuple(range((rings-1)*W,rings*W)))
me=bpy.data.meshes.new("Iris_P291_contour_control_cage");me.from_pydata(verts,[],faces);me.update()
bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
bad=sum(not e.is_manifold for e in bm.edges);bm.to_mesh(me);bm.free();assert bad==0
ob=bpy.data.objects.new("Iris_P291_neutral_TRACE_REVIEW",me);sc.collection.objects.link(ob)
for p in me.polygons:p.use_smooth=True
sub=ob.modifiers.new("Continuous Catmull-Clark surface","SUBSURF");sub.levels=2;sub.render_levels=2
mat=bpy.data.materials.new("Untextured anatomy review");mat.use_nodes=True
bs=mat.node_tree.nodes.get("Principled BSDF");bs.inputs["Base Color"].default_value=(.48,.46,.44,1);bs.inputs["Roughness"].default_value=.8;me.materials.append(mat)
bpy.context.view_layer.objects.active=ob;ob.select_set(True)
# Save both editable cage and subdivided evaluated surface. No textures yet.
bpy.ops.wm.save_as_mainfile(filepath=str(out/"iris_P291_trace_checkpoint.blend"))
bpy.ops.object.modifier_apply(modifier=sub.name)
bm=bmesh.new();bm.from_mesh(ob.data)
bad2=sum(not e.is_manifold for e in bm.edges);bm.free();assert bad2==0
sc.render.engine="CYCLES";sc.cycles.use_denoising=False;sc.cycles.samples=24
sc.render.resolution_x=600;sc.render.resolution_y=600;sc.render.resolution_percentage=100
sc.render.image_settings.file_format="JPEG";sc.render.image_settings.quality=94
sc.world=bpy.data.worlds.new("Gray");sc.world.use_nodes=True
sc.world.node_tree.nodes.get("Background").inputs[0].default_value=(.16,.16,.16,1)
sc.world.node_tree.nodes.get("Background").inputs[1].default_value=.45
sc.view_settings.view_transform="Standard"
target=Vector((0,0,.135))
for n,p,power in [("Key",(-.35,-.55,.5),4.0),("Fill",(.45,-.35,.3),2.5),("Rim",(.1,.45,.4),3.0)]:
    l=bpy.data.lights.new(n,"AREA");l.energy=power;l.shape="DISK";l.size=.5
    o=bpy.data.objects.new(n,l);sc.collection.objects.link(o);o.location=p;o.rotation_euler=(target-o.location).to_track_quat("-Z","Y").to_euler()
camera=bpy.data.cameras.new("Review");camera.type="ORTHO";camera.ortho_scale=.35
cam=bpy.data.objects.new("Review",camera);sc.collection.objects.link(cam);sc.camera=cam
for a in (0,45,90,180,270,315):
    t=math.radians(a);cam.location=(sin(t)*.85,-cos(t)*.85,.135);cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
    sc.render.filepath=str(out/f"trace_{a:03}.jpg");bpy.ops.render.render(write_still=True)
blend=out/"iris_P291_TRACE_REVIEW.blend";bpy.ops.wm.save_as_mainfile(filepath=str(blend))
bpy.ops.object.select_all(action="DESELECT");ob.select_set(True);bpy.context.view_layer.objects.active=ob
g=out/"iris_P291_TRACE_INCOMPLETE.glb"
bpy.ops.export_scene.gltf(filepath=str(g),export_format="GLB",use_selection=True)
counts=(len(ob.data.vertices),len(ob.data.polygons))
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(g))
assert len([o for o in bpy.data.objects if o.type=="MESH"])==1
bpy.ops.wm.open_mainfile(filepath=str(blend))
audit={"character":"iris","blender":bpy.app.version_string,"method":"manually traced reference curves + native mesh/subdivision","source_zip_sha256":hashlib.sha256(zpath.read_bytes()).hexdigest(),"vertices":counts[0],"polygons":counts[1],"nonmanifold_edges":bad2,"render_count":6,"glb_reimported":True,"glb_sha256":hashlib.sha256(g.read_bytes()).hexdigest(),"texture_applied":False,"content_gate":False,"releaseApproved":False,"limitations":["manual approximate trace and camera correspondence","unobserved depth inferred","ear eye mouth anatomy not integrated","no hair/actions","visual approval pending"]}
(out/"audit.json").write_text(json.dumps(audit,indent=2));print("P291 AUDIT",json.dumps(audit))
