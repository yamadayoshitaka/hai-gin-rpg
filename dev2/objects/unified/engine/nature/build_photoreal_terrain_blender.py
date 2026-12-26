"""Blender background candidate generator: real CC0 photo PBR, two passes maximum.
blender -b -t 2 --python build_photoreal_terrain_blender.py -- INPUT_DIR OUTPUT_DIR CATEGORY PASS
No registry/2D/approval mutation.
"""
import bpy, json, math, random, sys
sys.path.insert(0,str(__import__('pathlib').Path(__file__).resolve().parent))
from pathlib import Path
from mathutils import Vector
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
if len(args)!=4:raise SystemExit("INPUT_DIR OUTPUT_DIR CATEGORY PASS required")
src,out,category,passno=Path(args[0]),Path(args[1]),args[2],int(args[3])
if category not in ('grassland','road','rock','forestfloor','sand','mud','cobblestone'):raise ValueError("UNSUPPORTED_CATEGORY")
if passno not in (1,2):raise ValueError("ONLY_TWO_PASSES")
out.mkdir(parents=True,exist_ok=True)
from validate_photoreal_pbr import validate
evidence=validate(src)
manifest=json.loads((src/'manifest.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
random.seed(1000+passno)
def photo_material(folder, meta, name):
    """Use only verified photograph PBR image channels, embedded in the GLB."""
    material=bpy.data.materials.new(name)
    material.use_nodes=True
    bs=material.node_tree.nodes.get("Principled BSDF")
    for channel,socket in (('baseColor','Base Color'),('roughness','Roughness')):
        image=bpy.data.images.load(str(folder/meta['maps'][channel]['file']))
        if channel!='baseColor':image.colorspace_settings.name='Non-Color'
        image.pack()
        tex=material.node_tree.nodes.new('ShaderNodeTexImage');tex.image=image
        material.node_tree.links.new(tex.outputs['Color'],bs.inputs[socket])
    image=bpy.data.images.load(str(folder/meta['maps']['normal']['file']))
    image.colorspace_settings.name='Non-Color';image.pack()
    tex=material.node_tree.nodes.new('ShaderNodeTexImage');tex.image=image
    normal=material.node_tree.nodes.new('ShaderNodeNormalMap')
    normal.inputs['Strength'].default_value=.55
    material.node_tree.links.new(tex.outputs['Color'],normal.inputs['Color'])
    material.node_tree.links.new(normal.outputs['Normal'],bs.inputs['Normal'])
    return material

mat=photo_material(src,manifest,"verified-photographed-photo-PBR")
verge_mat=None
if category=="road":
    verge_rel=manifest.get('vergePbrDir')
    if verge_rel!="verge-pbr":raise ValueError("ROAD_VERGE_CC0_SOURCE_REQUIRED")
    verge_src=src/verge_rel
    validate(verge_src)
    verge_manifest=json.loads((verge_src/'manifest.json').read_text())
    if verge_manifest.get('category')!="grassland":raise ValueError("ROAD_VERGE_GRASSLAND_REQUIRED")
    verge_mat=photo_material(verge_src,verge_manifest,"verified-photo-grass-verge")

# Export three actual GLB LODs. The unchanged photo ground keeps the UV atlas
# while near/mid geometry density and optional 3D grass are reduced.
stone_material=bpy.data.materials.new("rough_stone_photogrammetry")
stone_material.use_nodes=True
stone_material.node_tree.nodes.get("Principled BSDF").inputs["Roughness"].default_value=.9
# This standalone color is NOT photographic: boulders reuse photo ground material below.
blade_material=bpy.data.materials.new("grass_blades_procedural_unverified")
blade_material.use_nodes=True
blade_bs=blade_material.node_tree.nodes.get("Principled BSDF")
blade_bs.inputs["Base Color"].default_value=(.11,.22,.065,1)
blade_bs.inputs["Roughness"].default_value=.8
blade_bs.inputs["Metallic"].default_value=0
blade_bs.inputs["Alpha"].default_value=1.0

def terrain_height(x,y):
    # All tile borders taper to the same zero plane; displacement remains inside.
    edge=(max(0,1-(abs(x)/4)**6)*max(0,1-(abs(y)/4)**6))
    h=(math.sin(x*1.2+y*.3)*.045+math.sin(y*2.1-x*.8)*.025+math.sin(x*3.3+y*.9)*.009)*edge
    if category=="road":
        center=.35*math.sin(y*.45)
        road=math.exp(-((x-center)/1.30)**6)
        rut=(math.exp(-((x-center-.55)/.17)**2)+math.exp(-((x-center+.55)/.17)**2))
        h-=edge*(.105*road+.022*rut)
    elif category=="rock":
        h+=edge*(.70*math.exp(-(x*x+y*y)/5)+.08*math.sin(x*2.8+y*1.7))
    return h

def add_grass_mesh(number,seed):
    """Bent, tapered 3D leaf ribbons: no triangular spike impostors."""
    if number<=0 or category not in ("grassland","road","forestfloor"):
        return
    rng=random.Random(seed)
    verts=[];faces=[]
    for i in range(number):
        x=rng.uniform(-3.78,3.78);y=rng.uniform(-3.78,3.78)
        if category=="road" and abs(x-.35*math.sin(y*.45))<1.48:
            continue
        h=terrain_height(x,y)
        height=rng.uniform(.09,.25) if category=="grassland" else rng.uniform(.055,.15)
        width=height*rng.uniform(.12,.21)
        angle=rng.random()*math.tau
        nx,ny=-math.sin(angle),math.cos(angle)
        bend_angle=angle+rng.uniform(-1.2,1.2)
        bx,by=math.cos(bend_angle),math.sin(bend_angle)
        bend=height*rng.uniform(.22,.61)
        start=len(verts)
        stations=(0.0,.27,.54,.78,1.0)
        for t in stations:
            curl=bend*t*t
            cx=x+bx*curl
            cy=y+by*curl
            span=.5*width*max(.025,(1-t*t)**1.4)
            z=h+height*t
            verts.extend([(cx-nx*span,cy-ny*span,z),(cx+nx*span,cy+ny*span,z)])
        for k in range(len(stations)-1):
            a=start+2*k
            faces.extend([(a,a+1,a+3),(a,a+3,a+2)])
    if verts:
        mesh=bpy.data.meshes.new("bent-grass-ribbons-combined")
        mesh.from_pydata(verts,[],faces);mesh.update()
        ob=bpy.data.objects.new("3D_bent_grass_LOD_"+str(number),mesh)
        bpy.context.collection.objects.link(ob);ob.data.materials.append(blade_material)

def add_rock_meshes(lod):
    """Low-frequency weathered rock masses, partly embedded into terrain."""
    if category!="rock" or lod=="far":return
    count=6 if lod=="near" else 3
    rng=random.Random(2026+passno)
    for i in range(count):
        x,y=rng.uniform(-2.9,2.9),rng.uniform(-2.9,2.9)
        radius=rng.uniform(.40,.95)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24 if lod=="near" else 14,
                                            ring_count=14 if lod=="near" else 8,
                                            location=(x,y,terrain_height(x,y)+radius*.23))
        ob=bpy.context.object
        ob.name="weathered_embedded_boulder_"+str(i)
        phase=rng.random()*math.tau
        for v in ob.data.vertices:
            a,b,c=v.co
            scale=1+.10*math.sin(a*2.7+b*1.5+phase)+.075*math.cos(b*2.2-c*2.1+phase)
            v.co=(a*radius*1.12*scale,b*radius*.94*scale,c*radius*.55*scale)
        ob.data.materials.append(mat)
        for polygon in ob.data.polygons:polygon.use_smooth=True

bpy.context.scene.render.engine="CYCLES"
bpy.context.scene.cycles.samples=20
bpy.context.scene.render.resolution_x=640
bpy.context.scene.render.resolution_y=480
bpy.context.scene.render.resolution_percentage=100
bpy.context.scene.render.image_settings.file_format="PNG"
world=bpy.context.scene.world
if world is None:
    world=bpy.data.worlds.new('DEV2 natural outdoor world')
    bpy.context.scene.world=world
world.use_nodes=True
world.node_tree.nodes.get("Background").inputs["Color"].default_value=(.65,.75,.9,1)
world.node_tree.nodes.get("Background").inputs["Strength"].default_value=.55
sun=bpy.data.lights.new("Sun","SUN");sun.energy=2.8
light=bpy.data.objects.new("Sun",sun)
bpy.context.collection.objects.link(light);light.rotation_euler=(.4,-.5,-.5)
camdata=bpy.data.cameras.new("QA")
cam=bpy.data.objects.new("QA",camdata);bpy.context.collection.objects.link(cam)
bpy.context.scene.camera=cam
camdata.type="PERSP";camdata.lens=38
samples={"near":65 if passno==1 else 97,"mid":33,"far":17}
grass={"near":1350 if passno==1 else 1900,"mid":240,"far":0}
locations={"near":(3.8,-5,3.7),"mid":(7,-9,6.4),"far":(10,-13,10.5)}
stats={}
for lod,segments in samples.items():
    for ob in list(bpy.data.objects):
        if ob.type=="MESH":bpy.data.objects.remove(ob,do_unlink=True)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=segments,y_subdivisions=segments,size=8)
    obj=bpy.context.object;obj.name="UNAPPROVED_"+category+"_LOD_"+lod
    for v in obj.data.vertices:
        x,y=v.co.x,v.co.y
        v.co.z=terrain_height(x,y)
    obj.data.materials.append(mat)
    if verge_mat is not None:
        # The same contiguous mesh uses two independently validated CC0 photo materials.
        # Meandering, nonuniform boundary; no fake uniform tint for road/verge.
        obj.data.materials.append(verge_mat)
        for polygon in obj.data.polygons:
            center_x=sum(obj.data.vertices[i].co.x for i in polygon.vertices)/len(polygon.vertices)
            center_y=sum(obj.data.vertices[i].co.y for i in polygon.vertices)/len(polygon.vertices)
            axis=.35*math.sin(center_y*.45)
            margin=1.29+.085*math.sin(center_y*4.7)+.045*math.sin(center_y*9.1+center_x*2)
            polygon.material_index=0 if abs(center_x-axis)<=margin else 1
    add_grass_mesh(grass[lod],seed=1000+passno*10+len(lod))
    add_rock_meshes(lod)
    meshes=[o for o in bpy.context.scene.objects if o.type=="MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for ob in meshes:ob.select_set(True)
    bpy.context.view_layer.objects.active=obj
    glb=out/(lod+".glb")
    bpy.ops.export_scene.gltf(filepath=str(glb),export_format="GLB",use_selection=True)
    if lod=="near":
        (out/"candidate.glb").write_bytes(glb.read_bytes())
    cam.location=locations[lod]
    direction=Vector((0,0,0))-cam.location
    cam.rotation_euler=direction.to_track_quat("-Z","Y").to_euler()
    bpy.context.scene.render.filepath=str(out/(lod+".png"))
    bpy.ops.render.render(write_still=True)
    stats[lod]={"meshes":len(meshes),"triangles":sum(len(p.vertices)-2 for o in meshes for p in o.data.polygons),"bytes":glb.stat().st_size}
(out/"candidate-review.json").write_text(json.dumps({
    "category":category,"pass":passno,"approved":False,
    "placementAllowed":False,"registrationReady":False,
    "requiresHumanVisualReview":True,"requiresPixel8aBenchmark":True,
    "terrainEdges":"height_tapered_to_zero","lod":stats,
    "photoInputGate":evidence,
    "knownLimitations":["Procedural grass blades are not photoscanned",
      "Some boulder shapes are procedural and require visual review",
      "Bend-taper ribbon grasses are procedural not photo scanned",
      "Road and verge use distinct verified CC0 photos with hard-ish mesh transitions","Seam and photographic realism need visual verification",
      "No mobile hardware benchmark; no object registry modification"]
},indent=2)+"\n")
print("CANDIDATE_ONLY_3_LOD_GLB_AND_3_CYCLES_IMAGES_GENERATED",stats)
