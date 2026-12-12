import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from building_parts import animate
src,out=map(Path,sys.argv[sys.argv.index("--")+1:])
s=json.loads(src.read_text());w,d=s["footprint"];u=float(s["cell_size"])
if not all(isinstance(x,int) and 1<=x<=256 for x in (w,d)) or u<=0:raise ValueError("invalid footprint")
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
def mesh(name,verts,faces):
    m=bpy.data.meshes.new(name);m.from_pydata(verts,[],faces);m.update();o=bpy.data.objects.new(name,m);bpy.context.collection.objects.link(o);return o
kind=s["kind"]
if kind=="road":
    verts=[(x*u,y*u,0) for y in range(d+1) for x in range(w+1)]
    faces=[(y*(w+1)+x,y*(w+1)+x+1,(y+1)*(w+1)+x+1,(y+1)*(w+1)+x) for y in range(d) for x in range(w)]
    o=mesh("continuous_road",verts,faces);o.shape_key_add(name="Basis");k=o.shape_key_add(name="crater")
    cx,cy=s["crater_center"];radius=float(s["crater_radius"]);depth=float(s["crater_depth"])
    if min(radius,depth)<=0:raise ValueError("invalid crater")
    for v in k.data:
        r=math.hypot(v.co.x-cx,v.co.y-cy)/radius
        if r<1:v.co.z-=depth*(1-r*r)**2
    k.value=0;k.keyframe_insert(data_path="value",frame=1);k.value=1;k.keyframe_insert(data_path="value",frame=45);k.value=0
    o.data.shape_keys.animation_data.action.name="road_crater"
elif kind=="bridge":
    broken=set(s["collapse_segments"])
    if not broken or not broken<=set(range(d)):raise ValueError("invalid collapse segments")
    for i in range(d):
        bpy.ops.mesh.primitive_cube_add(size=1,location=(w*u/2,(i+.5)*u,0))
        o=bpy.context.object;o.name=f"deck_{i:03}";o.dimensions=(w*u,u,float(s["deck_thickness"]));bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
        if i in broken:
            p=o.location.copy();animate(o,"bridge_collapse",[(1,p,(0,0,0)),(45,p+Vector((0,0,-float(s["drop_depth"]))),(0.6,0,0))])
else:raise ValueError("unknown terrain kind")
out.mkdir(parents=True,exist_ok=True)
bpy.context.scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str((out/"terrain-review.blend").resolve()))
bpy.ops.export_scene.gltf(filepath=str((out/"terrain-review.glb").resolve()),export_format="GLB",export_animations=True)
(out/"audit.json").write_text(json.dumps({"status":"review_only","kind":kind,"footprint":[w,d],"limitations":["no texture","no runtime collision integration","bridge deck only","animation export unverified"]}))
