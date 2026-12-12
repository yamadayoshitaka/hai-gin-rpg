import bpy, math, json
from pathlib import Path
out=Path("assets/stage-models");out.mkdir(parents=True,exist_ok=True)
rows=[]
def cube(name,loc,size,color):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
    bs=m.node_tree.nodes.get("Principled BSDF");bs.inputs["Base Color"].default_value=(*color,1);bs.inputs["Roughness"].default_value=.82
    o.data.materials.append(m)
    bevel=o.modifiers.new("edge wear","BEVEL");bevel.width=min(size)*.08;bevel.segments=2
    if hasattr(o.data,"use_auto_smooth"): o.data.use_auto_smooth=True
    o.modifiers.new("weighted normals","WEIGHTED_NORMAL")
    return o
def clip(o,name,delta,rot=0):
    p=o.location.copy();r=o.rotation_euler.copy()
    o.keyframe_insert("location",frame=1);o.keyframe_insert("rotation_euler",frame=1)
    o.location.z+=delta;o.rotation_euler.y+=rot
    o.keyframe_insert("location",frame=30);o.keyframe_insert("rotation_euler",frame=30)
    a=o.animation_data.action;a.name=name;o.animation_data.action=None
    t=o.animation_data.nla_tracks.new();t.name=name;t.strips.new(name,1,a);o.location=p;o.rotation_euler=r
def start():
    bpy.ops.wm.read_factory_settings(use_empty=True)
def save(id,name):
    p=out/(id+".glb");bpy.ops.export_scene.gltf(filepath=str(p.resolve()),export_format="GLB",export_animations=True)
    import struct
    raw=p.read_bytes();n=struct.unpack_from("<I",raw,12)[0];g=json.loads(raw[20:20+n]);assert g.get("meshes")
    rows.append({"id":id,"name":name,"url":p.name,"animations":[a.get("name","") for a in g.get("animations",[])],"status":"review_only"})
stone=(.38,.34,.29);wood=(.28,.15,.07);grass=(.15,.35,.08)
start()
cube("floor",(0,0,-.15),(6,5,.3),stone)
for x in [-3,3]:cube("wall",(x,0,1.5),(.2,5,3),stone)
cube("rear",(0,2.5,1.5),(6,.2,3),stone)
for x in [-2,2]:cube("front",(x,-2.5,1.5),(2,.2,3),stone)
door=cube("door",(0,-2.5,1),(1.8,.15,2),wood);clip(door,"door_collapse",-.5,1.4)
cube("table",(0,0,.8),(1.5,.8,.15),wood)
for x in [-.6,.6]:
    for y in [-.3,.3]:cube("table_leg",(x,y,.35),(.12,.12,.7),wood)
for x in [-3,3]:
    for y in [-2.5,0,2.5]:cube("oak_post",(x,y,1.5),(.23,.23,3.2),wood)
for y in [-2.5,2.5]:
    for z in [.2,2.9]:cube("oak_beam",(0,y,z),(6.3,.25,.24),wood)
for side in [-1,1]:
    for i in range(12):
        x=side*(i+.5)*.27
        roof=cube("roof_shingle_course",(x,0,4.45-abs(x)*.48),(.36,5.8,.13),(.28,.09,.055));roof.rotation_euler.y=side*math.atan(.48)
for x in [-2,2]:
    cube("window_frame",(x,-2.64,1.85),(.85,.13,.95),wood)
    cube("window_glass",(x,-2.72,1.85),(.64,.04,.72),(.19,.32,.37))
for i in range(12):cube("floor_board",(0,-2.3+i*.42,.025),(5.7,.4,.05),(.32,.22,.13))
save("house_review","民家・内外装試作")
start()
for i in range(9):
    o=cube("deck_"+str(i),(0,i-4,1),(3,.95,.3),wood)
    if i==4:clip(o,"deck_break",-2,1.2)
for y in [-3,3]:cube("pier",(0,y,0),(2,.7,2),stone)
for x in [-1.4,1.4]:
    for y in range(-4,5,2):cube("rail_post",(x,y,1.65),(.16,.16,1.3),wood)
    for z in [1.65,2.15]:cube("handrail",(x,0,z),(.13,8.9,.13),wood)
for x in [-1,1]:cube("longitudinal_beam",(x,0,.65),(.3,9,.4),wood)
save("bridge_review","木橋・崩落試作")
start()
for x in range(-2,3):
    for y in range(-3,4):
        o=cube("road_tile",(x+(y%2)*.12,y,0),(.94,.94,.2),tuple(c*(.88+((x*17+y*13)%7)*.035) for c in stone))
        if x==0 and y==0:clip(o,"crater",-1,.4)
for x in [-2.7,2.7]:
    for y in range(-3,4):cube("curb",(x,y,.08),(.35,.96,.36),(.45,.43,.38))
save("road_review","石畳・陥没試作")
start()
cube("trunk",(0,0,1.5),(.35,.35,3),wood)
for i in range(5):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=.9,location=(math.cos(i*1.26)*.6,math.sin(i*1.26)*.6,3.2))
    o=bpy.context.object;m=bpy.data.materials.new("leaf");m.diffuse_color=(*grass,1);o.data.materials.append(m)
    if i==0:clip(o,"wind",.08,.15)
save("tree_review","樹木・風揺れ試作")
(out/"review-catalog.json").write_text(json.dumps({"models":rows},ensure_ascii=False,indent=2))
