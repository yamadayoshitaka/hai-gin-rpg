"""Actual Blender CPU geometry review. Never claims reference color/texture match."""
import bpy,json,sys,math
from pathlib import Path
from mathutils import Vector
out=Path(sys.argv[sys.argv.index('--')+1]);d=json.loads((out/'geometry.json').read_text())
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(out/'character_LOD0.glb'))
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=8;scene.cycles.use_denoising=False
scene.render.resolution_x=256;scene.render.resolution_y=256;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG';scene.world.color=(.4,.4,.4)
scene.render.film_transparent=False
scene.view_settings.view_transform='Standard'
h=d['height_m'];n=json.loads((out/'input.json').read_text()).get('settings',{}).get('resolution',160)
span=n-1-2*max(4,round(n*.04));viewspan=h*n/span
center=Vector((0,0,h/2))
cam_data=bpy.data.cameras.new('orthographic review');cam_data.type='ORTHO';cam_data.ortho_scale=viewspan
cam=bpy.data.objects.new('review camera',cam_data);scene.collection.objects.link(cam);scene.camera=cam
for name,pos,power,size in [('key',(2,-3,4),350,4),('fill',(-2,3,3),250,4)]:
    ld=bpy.data.lights.new(name,'AREA');ld.energy=power;ld.shape='DISK';ld.size=size
    ob=bpy.data.objects.new(name,ld);scene.collection.objects.link(ob);ob.location=pos;ob.rotation_euler=(center-ob.location).to_track_quat('-Z','Y').to_euler()
directory=out/'rendered_review';directory.mkdir(exist_ok=True)
views={'front':(0,1,0),'right':(1,0,0),'back':(0,-1,0),'left':(-1,0,0),'diagonal_fr':(1,1,0),'diagonal_br':(1,-1,0),'diagonal_bl':(-1,-1,0),'diagonal_fl':(-1,1,0),'top':(0,0,1),'bottom':(0,0,-1)}
for name,axis in views.items():
    cam.location=center+Vector(axis).normalized()*h*3;cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath=str(directory/f'{name}.png');bpy.ops.render.render(write_still=True)
