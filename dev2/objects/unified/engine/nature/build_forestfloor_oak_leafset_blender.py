"""Fifth and FINAL research attempt: photographed CC0 individual oak-leaf alpha
on curved lightweight 3D leaf patches over verified photographed forest soil.
Never registers, approves, or places any object. Images are manual QA only.
Run blender -b -t 2 --python builder.py -- GROUND_DIR LEAF_DIR OUT_DIR
"""
import bpy,hashlib,json,math,random,sys
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from validate_photoreal_pbr import validate
from photo_research_gate import assert_can_generate
args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
if len(args)!=3:raise SystemExit("GROUND_DIR LEAF_DIR OUTPUT_DIR required")
ground,leaf,out=map(Path,args)
assert_can_generate("forestfloor",1)
proof=validate(ground)
gmeta=json.loads((ground/"manifest.json").read_text())
meta=json.loads((leaf/"leaf-atlas-preflight.json").read_text())
verified=json.loads((leaf/"leaf-verified.json").read_text())
ledger=json.loads((HERE/"photo_research_reviews.json").read_text())
assert meta["assetId"]=="LeafSet030" and meta["license"]=="CC0-1.0"
assert meta["sourceArchiveSha256"]=="8a1930f98e3888ac6f8ec3e45da1a04adab0a397c74cb6e59cf044009a7a1854"
assert len(meta["regions"])==16 and meta["photoSilhouettesVerified"] is True
assert ledger["fifthSourceReady"] is True
assert ledger["fifthSourceEvidence"]["alphaSha256"]==verified["opacitySha256"]
assert verified["atlasRgbaSha256"]=="b43bd3a21f92d2786614d51bfefed32cb16b986cb354aaf5e0c383734bb6d299"
for key in ("color","opacity","normal","roughness"):
    asset=leaf/(key+".jpg")
    if hashlib.sha256(asset.read_bytes()).hexdigest()!=meta["maps"][key]["sha256"]:
        raise ValueError("LEAF_SOURCE_SHA256_MISMATCH:"+key)
assert hashlib.sha256((leaf/"photographed-oak-leaves-alpha.png").read_bytes()).hexdigest()==verified["atlasRgbaSha256"]
out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)

def texturenode(material,base,file,non_color=False):
    image=bpy.data.images.load(str(base/file))
    if non_color:image.colorspace_settings.name="Non-Color"
    image.pack()
    node=material.node_tree.nodes.new("ShaderNodeTexImage")
    node.image=image
    return node

soil=bpy.data.materials.new("CC0 Ground053 photo PBR soil")
soil.use_nodes=True
sb=soil.node_tree.nodes.get("Principled BSDF")
for role,socket in (("baseColor","Base Color"),("roughness","Roughness")):
    tex=texturenode(soil,ground,gmeta["maps"][role]["file"],role=="roughness")
    soil.node_tree.links.new(tex.outputs["Color"],sb.inputs[socket])
n=texturenode(soil,ground,gmeta["maps"]["normal"]["file"],True)
no=soil.node_tree.nodes.new("ShaderNodeNormalMap")
no.inputs["Strength"].default_value=.50
soil.node_tree.links.new(n.outputs["Color"],no.inputs["Color"])
soil.node_tree.links.new(no.outputs["Normal"],sb.inputs["Normal"])

foliage=bpy.data.materials.new("CC0 LeafSet030 photographed individual oak leaves alpha")
foliage.use_nodes=True
foliage.use_backface_culling=False
if hasattr(foliage,"blend_method"):
    foliage.blend_method="CLIP"
if hasattr(foliage,"alpha_threshold"):foliage.alpha_threshold=.40
fs=foliage.node_tree.nodes.get("Principled BSDF")
fs.inputs["Metallic"].default_value=0
fs.inputs["Roughness"].default_value=.8
tex=texturenode(foliage,leaf,"photographed-oak-leaves-alpha.png")
foliage.node_tree.links.new(tex.outputs["Color"],fs.inputs["Base Color"])
foliage.node_tree.links.new(tex.outputs["Alpha"],fs.inputs["Alpha"])
rough=texturenode(foliage,leaf,"roughness.jpg",True)
foliage.node_tree.links.new(rough.outputs["Color"],fs.inputs["Roughness"])
normal=texturenode(foliage,leaf,"normal.jpg",True)
normal_map=foliage.node_tree.nodes.new("ShaderNodeNormalMap")
normal_map.inputs["Strength"].default_value=.40
foliage.node_tree.links.new(normal.outputs["Color"],normal_map.inputs["Color"])
foliage.node_tree.links.new(normal_map.outputs["Normal"],fs.inputs["Normal"])

def height(x,y):
    edge=max(0,1-(abs(x)/4)**6)*max(0,1-(abs(y)/4)**6)
    return (math.sin(x*1.2+y*.3)*.045+
            math.sin(y*2.1-x*.8)*.025+
            math.sin(x*3.3+y*.9)*.009)*edge

def photo_leaves(count,lod):
    rng=random.Random(509332)
    verts=[];faces=[];uv=[]
    for i in range(count):
        region=meta["regions"][rng.randrange(len(meta["regions"]))]
        u0,v0,u1,v1=region["uv"]
        aspect=region["aspectRatio"]
        if not (0<u1-u0<.26 and 0<v1-v0<.26 and .6<aspect<3.0):
            raise ValueError("PHOTOGRAPHIC_OAK_LEAF_REGION_INVALID")
        center_x=rng.uniform(-3.68,3.68)
        center_y=rng.uniform(-3.68,3.68)
        angle=rng.random()*math.tau
        axis=(math.cos(angle),math.sin(angle))
        side=(-axis[1],axis[0])
        span=rng.uniform(.085,.23)
        depth=span/aspect
        curl=rng.uniform(.003,.019)
        ridge=rng.uniform(.003,.012)
        lean=rng.uniform(-.02,.02)
        lift=rng.uniform(.001,.009)
        start=len(verts)
        for row in range(3):
            yfrac=row/2
            vy=(yfrac-.5)*depth
            for col in range(4):
                t=col/3
                vx=(t-.5)*span
                px=center_x+axis[0]*vx+side[0]*vy
                py=center_y+axis[1]*vx+side[1]*vy
                top=(curl*(math.sin(math.pi*t)**2)+
                     ridge*math.sin(math.pi*yfrac)+
                     lean*(t-.5)+lift)
                verts.append((px,py,height(px,py)+max(.002,top)))
                uv.append((u0+(u1-u0)*t,v0+(v1-v0)*yfrac))
        for row in range(2):
            for col in range(3):
                a=start+row*4+col
                faces.extend([(a,a+1,a+5),(a,a+5,a+4)])
    mesh=bpy.data.meshes.new("photographic_leaf_atlas_geometry_"+lod)
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    layer=mesh.uv_layers.new(name="CC0OriginalAtlasUV")
    for poly in mesh.polygons:
        for loopid in poly.loop_indices:
            layer.data[loopid].uv=uv[mesh.loops[loopid].vertex_index]
        poly.use_smooth=True
    obj=bpy.data.objects.new("CC0 Photographed Fallen Leaves "+lod,mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(foliage)
    return len(faces)

scene=bpy.context.scene
scene.render.engine="CYCLES"
scene.cycles.samples=24
scene.cycles.use_denoising=True
scene.render.resolution_x=720
scene.render.resolution_y=540
scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"
world=bpy.data.worlds.new("Sunlit forest world")
scene.world=world
world.use_nodes=True
world.node_tree.nodes.get("Background").inputs["Color"].default_value=(.68,.74,.79,1)
world.node_tree.nodes.get("Background").inputs["Strength"].default_value=.65
sun_data=bpy.data.lights.new("Diffuse sun","SUN")
sun_data.energy=2.1
sun=bpy.data.objects.new("Diffuse sun",sun_data)
scene.collection.objects.link(sun)
sun.rotation_euler=(.5,-.55,-.3)
cam_data=bpy.data.cameras.new("Photographic leaf QA")
camera=bpy.data.objects.new("Photographic leaf QA",cam_data)
scene.collection.objects.link(camera)
scene.camera=camera
cam_data.lens=38
stats={}
counts={"near":900,"mid":260,"far":30}
grid={"near":65,"mid":33,"far":17}
locations={"near":(3.8,-5,3.7),"mid":(7,-9,6.4),"far":(10,-13,10.5)}
for lod in ("near","mid","far"):
    for ob in list(bpy.data.objects):
        if ob.type=="MESH":bpy.data.objects.remove(ob,do_unlink=True)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=grid[lod],y_subdivisions=grid[lod],size=8)
    surface=bpy.context.object
    surface.name="CC0 Photo Soil LOD "+lod
    for v in surface.data.vertices:
        v.co.z=height(v.co.x,v.co.y)
    surface.data.materials.append(soil)
    leaf_tris=photo_leaves(counts[lod],lod)
    meshes=[x for x in scene.objects if x.type=="MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for x in meshes:x.select_set(True)
    bpy.context.view_layer.objects.active=surface
    file=out/(lod+".glb")
    bpy.ops.export_scene.gltf(filepath=str(file),export_format="GLB",use_selection=True,
                              export_texcoords=True,export_yup=True)
    if lod=="near":(out/"candidate.glb").write_bytes(file.read_bytes())
    camera.location=locations[lod]
    camera.rotation_euler=(Vector((0,0,0))-camera.location).to_track_quat("-Z","Y").to_euler()
    scene.render.filepath=str(out/(lod+".png"))
    bpy.ops.render.render(write_still=True)
    if lod=="near":
        orig_lens=cam_data.lens
        cam_data.lens=50
        camera.location=(1.15,-1.55,1.2)
        camera.rotation_euler=(Vector((0,0,.05))-camera.location).to_track_quat("-Z","Y").to_euler()
        scene.render.filepath=str(out/"detail.png")
        bpy.ops.render.render(write_still=True)
        cam_data.lens=orig_lens
    triangles=sum(len(poly.vertices)-2 for ob in meshes for poly in ob.data.polygons)
    stats[lod]={"meshes":len(meshes),"triangles":triangles,"bytes":file.stat().st_size,
                "photographedLeaves":counts[lod],"leafTriangles":leaf_tris}
(out/"candidate-review.json").write_text(json.dumps({
  "category":"forestfloor","pass":1,"approved":False,"placementAllowed":False,
  "registrationReady":False,"requiresHumanVisualReview":True,
  "requiresPixel8aBenchmark":True,"renderer":"Cycles",
  "source":{"soilPhotoPbr":proof,"leafPhotoAtlas":meta,"leafVerified":verified},
  "lod":stats,
  "knownLimitations":["Organic curvature is procedural; leaf silhouettes/textures are genuinely photographed",
   "No independent mobile FPS benchmark, landscape tile seams or game 3D preview verified",
   "No automated artistic approval; forest-floor fifth and FINAL manual photo review required"]
},indent=2,ensure_ascii=False)+"\n")
print("PHOTO_REAL_OAK_LEAF_FIFTH_CANDIDATE_UNAPPROVED",stats)
