import bpy,sys,json,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from castle_design_validate import validate
src,out=map(Path,sys.argv[sys.argv.index("--")+1:])
s=json.loads(src.read_text());errors=validate(s)
if errors:raise ValueError(errors)
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
def cube(name,c,d,g):
    bpy.ops.mesh.primitive_cube_add(size=1,location=c)
    o=bpy.context.object;o.name=name;o.dimensions=d;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.parent=g
    return o
W,D=s["footprint"];groups={}
for f in s["floors"]:
    z=f["z"];h=f["height"];g=bpy.data.objects.new("floor_"+str(len(groups)),None);bpy.context.collection.objects.link(g);groups[z]=g
    holes=f.get("voids",[])+[t["rect"] for t in s["stairs"] if t["to"]==z]
    xs=sorted({0,W,*[v for x,y,w,d in holes for v in (x,x+w)]});ys=sorted({0,D,*[v for x,y,w,d in holes for v in (y,y+d)]})
    for a,b in zip(xs,xs[1:]):
        for c,e in zip(ys,ys[1:]):
            if any(x<(a+b)/2<x+w and y<(c+e)/2<y+d for x,y,w,d in holes):continue
            cube("stone_floor",((a+b)/2,(c+e)/2,z-.2),(b-a,e-c,.4),g)
    for x in (.25,W-.25):cube("stone_outer_wall",(x,D/2,z+h/2),(.5,D,h),g)
    cube("stone_north_wall",(W/2,D-.25,z+h/2),(W,.5,h),g)
    for a,b in ((0,W/2-2.5),(W/2+2.5,W)) if z==0 else ((0,W),):
        cube("stone_south_wall",((a+b)/2,.25,z+h/2),(b-a,.5,h),g)
    if z==0:cube("stone_gate_lintel",(W/2,.25,4.5),(5,.5,1),g)
    for room in f["rooms"]:
        if room["id"]=="grand_hall":continue
        x,y,w,d=room["rect"]
        for yy in (y,y+d):cube("stone_room_wall",(x+w/2,yy,z+h/2),(w,.2,h),g)
        cube("stone_room_wall",(x+w,y+d/2,z+h/2),(.2,d,h),g)
        for a,b in ((y,y+d/2-.65),(y+d/2+.65,y+d)):
            if b>a:cube("stone_room_wall",(x,(a+b)/2,z+h/2),(.2,b-a,h),g)
for t in s["stairs"]:
    x,y,w,d=t["rect"];z=t["from"];rise=t["to"]-z;n=math.ceil(rise/.17);run=d-3
    for i in range(n):
        cube("stone_stair_step",(x+w/2,y+1.5+(i+.5)*run/n,z+(i+1)*rise/n-.09),(3,run/n,.18),groups[z])
    for xx in (x+w/2-1.45,x+w/2+1.45):
        for i in range(0,n,3):cube("stone_baluster",(xx,y+1.5+(i+.5)*run/n,z+(i+1)*rise/n+.45),(.14,.14,.9),groups[z])
g=groups[0]
for x in (12.5,35.5):
    for y in (7,13,19,25):cube("stone_grand_column",(x,y,5),(.9,.9,10),g)
cube("fabric_grand_carpet",(24,16,.025),(5,22,.05),g)
cube("stone_throne_dais",(24,27,.25),(6,3,.5),g)
cube("wood_throne_seat",(24,27,.95),(1.4,1.2,.35),g)
cube("wood_throne_back",(24,27.5,1.85),(1.4,.25,2),g)
for x in (23.3,24.7):cube("wood_throne_arm",(x,27,1.35),(.2,1.2,.2),g)
out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str((out/"castle_design-review.blend").resolve()))
bpy.ops.export_scene.gltf(filepath=str((out/"castle_design-review.glb").resolve()),export_format="GLB")
(out/"audit.json").write_text(json.dumps({"status":"review_only","layout_errors":errors,"limitations":["structural prototype","no roof or exterior towers yet","navigation and detailed furniture not validated"]}))
