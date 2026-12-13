import bpy,sys,json,math
from pathlib import Path
src,out=map(Path,sys.argv[sys.argv.index("--")+1:])
s=json.loads(src.read_text());kind=s["kind"]
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
def cube(name,p,d):
    bpy.ops.mesh.primitive_cube_add(size=1,location=p);o=bpy.context.object;o.name=name;o.dimensions=d;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
def cone(name,p,r1,r2,h):
    bpy.ops.mesh.primitive_cone_add(vertices=24,radius1=r1,radius2=r2,depth=h,location=p);bpy.context.object.name=name
def ball(name,p,d):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1,location=p);o=bpy.context.object;o.name=name;o.scale=d
if kind=="crate":
    cube("wood_box",(0,0,.5),(1,1,1))
    for x in (-.46,.46):
        for y in (-.46,.46):cube("wood_brace",(x,y,.5),(.12,.12,1.05))
elif kind=="barrel":
    cone("wood_barrel",(0,0,.5),.42,.42,1)
    for z in (.15,.85):cone("metal_band",(0,0,z),.44,.44,.08)
elif kind=="tree":
    cone("wood_stump",(0,0,.18),.24,.21,.36)
    cone("wood_trunk",(0,0,1.68),.21,.09,2.64)
    for i in range(7):
        a=i*2.39996;ball("leaf_cluster",(math.cos(a)*.65,math.sin(a)*.65,2.6+i*.13),(1,1,.8))
elif kind=="rock":
    ball("stone_rock",(0,0,.45),(.9,.65,.65))
elif kind=="bush":
    for i in range(5):
        a=i*2.39996;ball("leaf_bush",(math.cos(a)*.35,math.sin(a)*.35,.45),(.5,.5,.5))
else:raise ValueError(kind)
# Preview destruction as a named animation, retaining a stationary stump.
from mathutils import Matrix
if kind=="tree":
    pivot=bpy.data.objects.new("tree_fall_pivot",None);bpy.context.collection.objects.link(pivot);pivot.location=(0,0,.36)
    bpy.context.view_layer.update()
    for o in list(bpy.context.scene.objects):
        if o.name.startswith(("wood_trunk","leaf_cluster")):
            world=o.matrix_world.copy();o.parent=pivot;o.matrix_world=world
    pivot["damage_target"]="trunk";pivot["collision_update"]="fallen"
    for frame,angle in ((1,0),(12,0),(45,math.pi/2),(55,math.pi/2)):
        pivot.rotation_euler.y=angle;pivot.keyframe_insert(data_path="rotation_euler",frame=frame)
    pivot.animation_data.action.name="tree_fall"
    bpy.context.scene.frame_set(1)
elif kind in ("crate","barrel","rock","bush"):
    for i,o in enumerate(list(bpy.context.scene.objects)):
        if o.type!="MESH":continue
        origin=o.location.copy()
        for frame,factor in ((1,0),(12,0),(35,1)):
            a=i*2.39996;o.location=origin+__import__("mathutils").Vector((math.cos(a)*factor*.7,math.sin(a)*factor*.7,-origin.z*factor*.65))
            o.keyframe_insert(data_path="location",frame=frame)
        o.animation_data.action.name="damage_preview_"+str(i)
    bpy.context.scene.frame_set(1)
out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str((out/"prop-review.blend").resolve()))
bpy.ops.export_scene.gltf(filepath=str((out/"prop-review.glb").resolve()),export_format="GLB")
(out/"audit.json").write_text(json.dumps({"status":"review_only","kind":kind,"limitations":["provisional geometry","not measured from original","destruction preview only; runtime collision not integrated"]}))
