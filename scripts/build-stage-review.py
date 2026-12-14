import bpy, math, json, random
import numpy as np
from mathutils import Vector
from pathlib import Path
out=Path("assets/stage-models");out.mkdir(parents=True,exist_ok=True)
rows=[]
materials={}
def material(kind,color):
    key=(kind,tuple(color))
    if key in materials:return materials[key]
    m=bpy.data.materials.new(kind);m.use_nodes=True;m.diffuse_color=(*color,1)
    nodes=m.node_tree.nodes;links=m.node_tree.links;bs=nodes.get('Principled BSDF');bs.inputs['Roughness'].default_value=.83
    n=512; y,x=np.mgrid[0:n,0:n].astype(np.float32)/n
    rng=np.random.default_rng(42);noise=rng.random((n,n),dtype=np.float32)
    if kind=='wood': h=.5+.17*np.sin(2*np.pi*(x*18+.35*np.sin(y*12)))+.12*noise+.08*np.sin(x*220+y*3)
    elif kind=='roof': h=.5+.15*np.sin(x*35)*np.sin(y*29)+.16*noise
    elif kind=='leaf': h=.5+.2*np.sin(x*16+y*20)+.12*noise
    else: h=.5+.12*np.sin(x*39)*np.sin(y*31)+.22*noise
    def image(name,arr,linear=False):
        im=bpy.data.images.new(name,width=n,height=n,alpha=True);im.colorspace_settings.name='Non-Color' if linear else 'sRGB';im.pixels.foreach_set(np.ascontiguousarray(arr,dtype=np.float32).ravel());im.pack();return im
    rgba=np.ones((n,n,4),np.float32);rgba[:,:,:3]=np.clip(np.array(color)[None,None,:]*(.65+.65*h[:,:,None]),0,1)
    tex=nodes.new('ShaderNodeTexImage');tex.image=image(kind+'_albedo',rgba);links.new(tex.outputs['Color'],bs.inputs['Base Color'])
    dy,dx=np.gradient(h);v=np.stack([-dx*2,-dy*2,np.ones_like(h)],axis=-1);v/=np.linalg.norm(v,axis=-1,keepdims=True);rgba[:,:,:3]=v*.5+.5
    tex=nodes.new('ShaderNodeTexImage');tex.image=image(kind+'_normal',rgba,True);normal=nodes.new('ShaderNodeNormalMap');links.new(tex.outputs['Color'],normal.inputs['Color']);links.new(normal.outputs['Normal'],bs.inputs['Normal'])
    materials[key]=m;return m
def cube(name,loc,size,color):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    kind='wood' if color[0]>color[1]*1.45 else 'stone'
    if 'roof' in name:kind='roof'
    o.data.materials.append(material(kind,color))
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
    bpy.ops.wm.read_factory_settings(use_empty=True);materials.clear()
def save(id,name):
    p=out/(id+".glb");bpy.ops.export_scene.gltf(filepath=str(p.resolve()),export_format="GLB",export_animations=True,export_apply=True)
    import struct
    raw=p.read_bytes();n=struct.unpack_from("<I",raw,12)[0];g=json.loads(raw[20:20+n]);assert g.get("meshes")
    rows.append({"id":id,"name":name,"url":p.name,"animations":[a.get("name","") for a in g.get("animations",[])],"status":"review_only"})
stone=(.38,.34,.29);wood=(.28,.15,.07);grass=(.15,.35,.08)
start()
cube("floor",(0,0,-.15),(6,5,.3),stone)
for x in [-3,3]:cube("wall",(x,0,1.5),(.2,5,3),stone)
cube("rear",(0,2.5,1.5),(6,.2,3),stone)
for x in [-2,2]:
    cube("front_lower",(x,-2.5,.55),(2,.2,1.1),stone)
    cube("front_upper",(x,-2.5,2.65),(2,.2,.7),stone)
    for dx in [-.73,.73]:cube("front_jamb",(x+dx,-2.5,1.7),(.54,.2,1.2),stone)
cube("door_lintel",(0,-2.5,2.55),(2,.22,.9),stone)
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
    for dx in [-.43,.43]:cube("window_frame",(x+dx,-2.64,1.7),(.09,.13,1.1),wood)
    for z in [1.18,1.7,2.22]:cube("window_frame",(x,-2.64,z),(.95,.13,.09),wood)
    cube("window_glass",(x,-2.72,1.85),(.64,.04,.72),(.19,.32,.37))
for i in range(12):cube("floor_board",(0,-2.3+i*.42,.025),(5.7,.4,.05),(.32,.22,.13))
cube("bed_frame",(-1.9,1.4,.35),(1.2,1.8,.35),wood)
cube("bed_linen",(-1.9,1.4,.58),(1.12,1.72,.22),(.62,.58,.46))
cube("hearth",(2.3,1.8,.35),(1.1,.9,.7),stone)
cube("chimney",(2.3,1.8,2.6),(.65,.65,4.5),stone)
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
def branch(a,b,r1,r2):
    a,b=Vector(a),Vector(b);d=b-a
    bpy.ops.mesh.primitive_cone_add(vertices=10,radius1=r1,radius2=r2,depth=d.length,location=(a+b)/2)
    o=bpy.context.object;o.rotation_euler=d.to_track_quat('Z','Y').to_euler();o.data.materials.append(material('wood',wood));return o
branch((0,0,0),(.12,.04,3.7),.24,.055)
rng=random.Random(18)
for i in range(9):
    a=i*2.399;z=2+i*.16;end=(math.cos(a)*1.35,math.sin(a)*1.35,z+1.1)
    branch((.06,0,z),end,.09,.018)
    verts=[];faces=[]
    for j in range(95):
        c=Vector(end)+Vector((rng.uniform(-.7,.7),rng.uniform(-.7,.7),rng.uniform(-.45,.65)))
        u=Vector((rng.uniform(-1,1),rng.uniform(-1,1),rng.uniform(-.6,.6))).normalized()*.16
        v=Vector((0,0,1)).cross(u).normalized()*.075
        k=len(verts);verts.extend([c-u,c+v,c+u,c-v]);faces.append((k,k+1,k+2,k+3))
    mesh=bpy.data.meshes.new('leaf_cards');mesh.from_pydata(verts,[],faces);mesh.update();o=bpy.data.objects.new('leaf_cluster',mesh);bpy.context.collection.objects.link(o);o.data.materials.append(material('leaf',grass))
    uv=mesh.uv_layers.new()
    for p in mesh.polygons:
        for li,co in zip(p.loop_indices,[(0,0),(0,1),(1,1),(1,0)]):uv.data[li].uv=co
    if i==0:clip(o,"wind",.08,.035)
save("tree_review","樹木・風揺れ試作")
(out/"review-catalog.json").write_text(json.dumps({"models":rows},ensure_ascii=False,indent=2))
