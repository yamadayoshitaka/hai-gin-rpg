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
    cone("wood_trunk",(0,0,1.5),.22,.09,3)
    for i in range(7):
        a=i*2.39996;ball("leaf_cluster",(math.cos(a)*.65,math.sin(a)*.65,2.6+i*.13),(1,1,.8))
elif kind=="rock":
    ball("stone_rock",(0,0,.45),(.9,.65,.65))
elif kind=="bush":
    for i in range(5):
        a=i*2.39996;ball("leaf_bush",(math.cos(a)*.35,math.sin(a)*.35,.45),(.5,.5,.5))
else:raise ValueError(kind)
out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str((out/"prop-review.blend").resolve()))
bpy.ops.export_scene.gltf(filepath=str((out/"prop-review.glb").resolve()),export_format="GLB")
(out/"audit.json").write_text(json.dumps({"status":"review_only","kind":kind,"limitations":["provisional geometry","not measured from original","no wind or destruction animation"]}))
