"""Blender background candidate generator: real CC0 photo PBR, two passes maximum.
blender -b -t 2 --python build_photoreal_terrain_blender.py -- INPUT_DIR OUTPUT_DIR CATEGORY PASS
No registry/2D/approval mutation.
"""
import bpy, json, math, random, sys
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
mat=bpy.data.materials.new("verified-input-photo-PBR-candidate")
mat.use_nodes=True
bs=mat.node_tree.nodes.get("Principled BSDF")
for channel,socket in (('baseColor','Base Color'),('roughness','Roughness')):
    im=bpy.data.images.load(str(src/manifest['maps'][channel]['file']))
    if channel!='baseColor':im.colorspace_settings.name='Non-Color'
    im.pack()
    node=mat.node_tree.nodes.new('ShaderNodeTexImage');node.image=im
    mat.node_tree.links.new(node.outputs['Color'],bs.inputs[socket])
im=bpy.data.images.load(str(src/manifest['maps']['normal']['file']))
im.colorspace_settings.name='Non-Color';im.pack()
node=mat.node_tree.nodes.new('ShaderNodeTexImage');node.image=im
normal=mat.node_tree.nodes.new('ShaderNodeNormalMap');normal.inputs['Strength'].default_value=.55
mat.node_tree.links.new(node.outputs['Color'],normal.inputs['Color'])
mat.node_tree.links.new(normal.outputs['Normal'],bs.inputs['Normal'])
bpy.ops.mesh.primitive_grid_add(x_subdivisions=65 if passno==1 else 97,y_subdivisions=65 if passno==1 else 97,size=8)
obj=bpy.context.object;obj.name='UNAPPROVED_'+category+'_pass_'+str(passno)
for v in obj.data.vertices:
    x,y=v.co.x,v.co.y
    noise=math.sin(x*1.2+y*.3)*.065+math.sin(y*2.1-x*.8)*.028
    if category=='road':
        # road is a depressed corridor within the surrounding terrain, not an isolated slab
        corridor=math.exp(-((x-.35*math.sin(y*.45))/1.2)**4)
        v.co.z=noise-.12*corridor
    elif category=='rock':
        v.co.z=noise+.9*math.exp(-(x*x+y*y)/5)+.11*math.sin(x*3+y*2)
    else:v.co.z=noise
obj.data.materials.append(mat)
# mesh only for game GLB; Cycles lighting/camera added after export
bpy.ops.export_scene.gltf(filepath=str(out/'candidate.glb'),export_format='GLB',use_selection=False)
sun=bpy.data.lights.new('Sun','SUN');sun.energy=2.5
light=bpy.data.objects.new('Sun',sun);bpy.context.collection.objects.link(light);light.rotation_euler=(.4,-.5,-.5)
camdata=bpy.data.cameras.new('QA');cam=bpy.data.objects.new('QA',camdata);bpy.context.collection.objects.link(cam);bpy.context.scene.camera=cam
bpy.context.scene.render.engine='CYCLES'
bpy.context.scene.cycles.samples=24
bpy.context.scene.render.resolution_x=640;bpy.context.scene.render.resolution_y=480;bpy.context.scene.render.resolution_percentage=100
for label,position in [('near',(4,-5,3)),('mid',(7,-9,6)),('far',(10,-13,10))]:
    cam.location=position;direction=Vector((0,0,0))-cam.location;cam.rotation_euler=direction.to_track_quat('-Z','Y').to_euler()
    bpy.context.scene.render.filepath=str(out/(label+'.png'));bpy.ops.render.render(write_still=True)
(out/'candidate-review.json').write_text(json.dumps({'category':category,'pass':passno,'approved':False,'placementAllowed':False,'requiresHumanVisualReview':True,'requiresPixel8aBenchmark':True,'photoInputGate':evidence},indent=2)+'\n')
print('CANDIDATE_ONLY_3D_AND_3_CYCLES_IMAGES_GENERATED')
