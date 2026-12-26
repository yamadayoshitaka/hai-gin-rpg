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
blade_bs.inputs["Base Color"].default_value=(.23,.34,.11,1)
blade_bs.inputs["Roughness"].default_value=.8
blade_bs.inputs["Metallic"].default_value=0
blade_bs.inputs["Alpha"].default_value=1.0

def terrain_height(x,y):
    # All tile borders taper to the same zero plane; displacement remains inside.
    # Smoothstep on each border factor makes both height and normal continuous
    # against a flat neighbor; this does not certify arbitrary terrain joins.
    def border_factor(v):
        t=max(0.0,min(1.0,1-(abs(v)/4)**6))
        return t*t*(3-2*t)
    edge=border_factor(x)*border_factor(y)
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
    if number<=0 or category not in ("grassland","road"):
        return
    rng=random.Random(seed)
    verts=[];faces=[]
    for i in range(number):
        x=rng.uniform(-3.78,3.78);y=rng.uniform(-3.78,3.78)
        if category=="road" and abs(x-.35*math.sin(y*.45))<1.48:
            continue
        h=terrain_height(x,y)
        height=(rng.uniform(.065,.20) if category=="grassland" else
                rng.uniform(.035,.105) if category=="road" else rng.uniform(.025,.08))
        width=height*rng.uniform(.18,.34)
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

def add_forest_litter(lod):
    """Add low-profile leaf/twig geometry with the actual verified CC0 photographed PBR.
    Near and mid remain actual 3D surfaces; far uses the baked photo surface only.
    """
    if category!="forestfloor" or lod=="far":
        return
    from forestfloor_geometry import generate_leaf_litter, generate_twig_litter
    counts={"near":(1200,24),"mid":(220,6)}
    leaves,twigs=counts[lod]
    color_name=manifest["maps"]["baseColor"]["file"]
    node=next((node for node in mat.node_tree.nodes
               if node.type=="TEX_IMAGE" and node.image
               and node.image.filepath.endswith(color_name)),None)
    if node is None:raise ValueError("VERIFIED_CC0_FOREST_COLOR_IMAGE_REQUIRED")
    photo=node.image
    width,height=photo.size
    channels=photo.channels
    if width<128 or height<128 or channels<3:raise ValueError("INVALID_FOREST_PHOTO_PIXELS")
    def photo_leaf_uv(u,v):
        # Prefer warm brown photographed regions, not gray mineral-like photo fragments.
        x=min(width-1,max(0,int(u*(width-1))))
        y=min(height-1,max(0,int(v*(height-1))))
        offset=(y*width+x)*channels
        pixels=photo.pixels
        red,green,blue=pixels[offset],pixels[offset+1],pixels[offset+2]
        return red>.12 and red>green*1.07 and red>blue*1.12
    for name,geometry in (
        ("curled_fallen_leaves",generate_leaf_litter(leaves,20261226+passno,terrain_height,photo_leaf_uv)),
        ("irregular_fallen_twigs",generate_twig_litter(twigs,20261226+passno*9,terrain_height))
    ):
        vertices,faces,uvs=geometry
        mesh=bpy.data.meshes.new(name+"_photographic_UV")
        mesh.from_pydata(vertices,[],faces)
        mesh.update()
        texcoords=mesh.uv_layers.new(name="PhotoPBRUV")
        for polygon in mesh.polygons:
            for loop_index in polygon.loop_indices:
                vertex_index=mesh.loops[loop_index].vertex_index
                texcoords.data[loop_index].uv=uvs[vertex_index]
        obj=bpy.data.objects.new(name+"_"+lod,mesh)
        bpy.context.collection.objects.link(obj)
        obj.data.materials.append(mat)
        if name=="curled_fallen_leaves":
            for polygon in mesh.polygons:
                polygon.use_smooth=True


def add_road_surface(lod):
    """Curved photographic dirt track on continuous grass ground; avoid step-shaped road faces."""
    if category!="road":return
    steps={"near":144,"mid":82,"far":40}[lod]
    verts=[];faces=[]
    for j in range(steps+1):
        y=-4+8*j/steps
        center=.35*math.sin(y*.45)
        width=1.29+.08*math.sin(y*2.1)+.05*math.sin(y*5.7)
        left=center-width-.045*math.sin(y*11.3+.7)
        right=center+width+.048*math.sin(y*10.7+1.2)
        verts.extend([(x,y,terrain_height(x,y)+.012) for x in (left,right)])
        if j:
            k=2*j
            faces.extend([(k-2,k-1,k+1),(k-2,k+1,k)])
    mesh=bpy.data.meshes.new("continuous_road_surface_"+lod)
    mesh.from_pydata(verts,[],faces);mesh.update()
    uv=mesh.uv_layers.new(name="PhotoUV")
    for polygon in mesh.polygons:
        for loop_index in polygon.loop_indices:
            v=verts[mesh.loops[loop_index].vertex_index]
            uv.data[loop_index].uv=((v[0]+4)/8,(v[1]+4)/8)
    ob=bpy.data.objects.new("photographed_dirt_track_"+lod,mesh)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(mat)


def add_rock_meshes(lod):
    """Separated squat, irregularly angular rocks using real photographed material."""
    if category!="rock" or lod=="far":return
    count=7 if lod=="near" else 4
    rng=random.Random(2026+passno)
    placed=[]
    for i in range(count):
        for attempt in range(90):
            radius=rng.uniform(.34,.79)
            x,y=rng.uniform(-3.15,3.15),rng.uniform(-3.15,3.15)
            if all(math.hypot(x-px,y-py)>(radius+pr)*1.13 for px,py,pr in placed):
                placed.append((x,y,radius));break
    for i,(x,y,radius) in enumerate(placed):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=18 if lod=="near" else 12,
                                            ring_count=11 if lod=="near" else 8,
                                            location=(x,y,terrain_height(x,y)+radius*.14))
        ob=bpy.context.object
        ob.name="angular_embedded_photographed_stone_"+str(i)
        phase=rng.random()*math.tau
        ob.rotation_euler[2]=rng.random()*math.tau
        for v in ob.data.vertices:
            a,b,c=v.co
            theta=math.atan2(b,a)
            radial=1+.17*math.sin(3*theta+phase)+.085*math.cos(5*theta-phase)
            vertical=1+.13*math.sin(theta*2+phase)*max(0,c)
            v.co=(a*radius*1.18*radial,
                  b*radius*.92*radial,
                  c*radius*.49*vertical)
        ob.data.materials.append(mat)
        for polygon in ob.data.polygons:polygon.use_smooth=False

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
    # Photo grass base with overlaid continuous photographed dirt-ribbon.
    obj.data.materials.append(verge_mat if verge_mat is not None else mat)
    if verge_mat is not None:
        add_road_surface(lod)
    grass_count=(grass[lod] if category=="grassland" else
                 grass[lod]//3 if category=="road" else 0)
    add_grass_mesh(grass_count,seed=1000+passno*10+len(lod))
    add_forest_litter(lod)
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
    if category=="forestfloor" and lod=="near":
        # Real close-up Cycles evidence: a full-tile render cannot verify leaf forms.
        original_lens=camdata.lens
        camdata.lens=55
        cam.location=(1.05,-1.62,1.12)
        target=Vector((0,0,.025))
        cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
        bpy.context.scene.render.filepath=str(out/"detail.png")
        bpy.ops.render.render(write_still=True)
        camdata.lens=original_lens
    stats[lod]={"meshes":len(meshes),"triangles":sum(len(p.vertices)-2 for o in meshes for p in o.data.polygons),"bytes":glb.stat().st_size}
(out/"candidate-review.json").write_text(json.dumps({
    "category":category,"pass":passno,"approved":False,
    "placementAllowed":False,"registrationReady":False,
    "requiresHumanVisualReview":True,"requiresPixel8aBenchmark":True,
    "terrainEdges":"height_and_first_derivative_tapered_to_zero","lod":stats,
    "photoInputGate":evidence,
    "knownLimitations":["Procedural grass blades are not photoscanned",
      "Forest-floor near/mid leaf and twig microgeometry samples CC0 photo PBR UVs, but no leaf silhouette scan is asserted",
      "Some boulder shapes are procedural and require visual review",
      "Bend-taper ribbon grasses are procedural not photo scanned",
      "Road and verge use distinct verified CC0 photos with hard-ish mesh transitions","Seam and photographic realism need visual verification",
      "No mobile hardware benchmark; no object registry modification"]
},indent=2)+"\n")
print("CANDIDATE_ONLY_3_LOD_GLB_AND_3_CYCLES_IMAGES_GENERATED",stats)
