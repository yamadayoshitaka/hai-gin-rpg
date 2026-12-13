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
    def block(name,loc,dim):
        bpy.ops.mesh.primitive_cube_add(size=1,location=loc)
        o=bpy.context.object;o.name=name;o.dimensions=dim;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);return o
    for i in range(d):
        y=(i+.5)*u
        for x in (.15,w*u-.15):
            block("stone_bridge_parapet",(x,y,.55),(.3,u,1.0))
            if i%2==0:block("stone_bridge_pillar",(x,y,.65),(.48,.48,1.3))
        if i%3==0:
            block("stone_bridge_pier",(w*u/2,y,-1.5),(w*u*.8,.65,2.8))
    for x in (.25,w*u-.25):
        for i in range(d):
            y=(i+.5)*u
            block("stone_bridge_arch_rim",(x,y,-.35-.65*abs(math.cos(math.pi*(i+.5)/3))),(.45,u,.45))
elif kind=="tile":
    pattern=s["pattern"]
    for y in range(d):
        for x in range(w):
            road=(pattern=="straight" and x==w//2) or (pattern=="corner" and ((x==w//2 and y<=d//2) or (y==d//2 and x>=w//2))) or (pattern=="cross" and (x==w//2 or y==d//2)) or (pattern=="junction" and (x==w//2 or (y==d//2 and x>=w//2)))
            key="gravel" if road else "soil" if pattern=="soil" else "leaf"
            mesh(key+"_tile",[(x*u,y*u,0),((x+1)*u,y*u,0),((x+1)*u,(y+1)*u,0),(x*u,(y+1)*u,0)],[(0,1,2,3)])
            if pattern=="grass" or (pattern!="soil" and not road):
                for j in range(3):
                    xx=(x+.2+j*.25)*u;yy=(y+.25+(j%2)*.4)*u
                    mesh("leaf_grass",[(xx-.06,yy,0),(xx+.06,yy,0),(xx+.025,yy,.23),(xx,yy-.06,0),(xx,yy+.06,0),(xx,yy+.025,.2)],[(0,1,2),(3,4,5)])
else:raise ValueError("unknown terrain kind")
out.mkdir(parents=True,exist_ok=True)
bpy.context.scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str((out/"terrain-review.blend").resolve()))
bpy.ops.export_scene.gltf(filepath=str((out/"terrain-review.glb").resolve()),export_format="GLB",export_animations=True)
(out/"audit.json").write_text(json.dumps({"status":"review_only","kind":kind,"footprint":[w,d],"limitations":["no texture","no runtime collision integration","animation export unverified"]}))
