"""Layout-driven architectural blockout, not a finished textured asset."""
import bpy,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from building_layout import validate
from building_parts import add_parts
src,out=map(Path,sys.argv[sys.argv.index("--")+1:])
spec=json.loads(src.read_text());validate(spec)
w,d=spec["footprint"];unit=float(spec["cell_size"]);th=float(spec["wall_thickness"])
if not 0<th<unit or unit<=0: raise ValueError("invalid wall dimensions")
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
def cube(name,center,size,parent):
    if min(size)<=0:return
    bpy.ops.mesh.primitive_cube_add(size=1,location=center)
    o=bpy.context.object;o.name=name;o.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.parent=parent
    return o
groups={}
for floor in spec["floors"]:
    level=floor["level"];z=float(floor["elevation"]);h=float(floor["height"])
    if h<=th:raise ValueError("invalid floor height")
    group=bpy.data.objects.new(f"floor_{level}",None);bpy.context.collection.objects.link(group);groups[level]=group
    cube("floor_slab",(w*unit/2,d*unit/2,z-th/2),(w*unit,d*unit,th),group)
    for side in ("north","south","east","west"):
        horizontal=side in ("north","south");length=(w if horizontal else d)*unit
        openings=[]
        for o in floor.get("exterior_openings",[]):
            if o["side"]!=side:continue
            a=o["offset"]*unit;b=a+o["width"]*unit;low=float(o.get("sill",0));high=low+float(o["height"])
            if not 0<=low<high<=h:raise ValueError("opening height outside wall")
            openings.append((a,b,low,high))
        cuts=sorted({0,length,*[v for o in openings for v in o[:2]]})
        for a,b in zip(cuts,cuts[1:]):
            holes=sorted((lo,hi) for x,y,lo,hi in openings if x<(a+b)/2<y)
            intervals=[];cursor=0
            for lo,hi in holes:
                if lo>cursor:intervals.append((cursor,lo))
                cursor=max(cursor,hi)
            if cursor<h:intervals.append((cursor,h))
            for lo,hi in intervals:
                along=(a+b)/2;cross=th/2 if side in ("south","west") else (d if horizontal else w)*unit-th/2
                cube("wall_"+side,(along,cross,z+(lo+hi)/2) if horizontal else (cross,along,z+(lo+hi)/2),(b-a,th,hi-lo) if horizontal else (th,b-a,hi-lo),group)
    for room in floor["rooms"]:
        x,y,rw,rd=room["rect"]
        cube("room_floor_"+room["id"],((x+rw/2)*unit,(y+rd/2)*unit,z+.005),(rw*unit,rd*unit,.01),group)
add_parts(spec,groups,cube)
out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str((out/"building-review.blend").resolve()))
bpy.ops.export_scene.gltf(filepath=str((out/"building-review.glb").resolve()),export_format="GLB",export_animations=True,export_animation_mode="NLA_TRACKS")
(out/"audit.json").write_text(json.dumps({"status":"review_only","limitations":["parts require measured layout entries","blockout geometry only","animation export unverified","no materials or visual regression"]}))
