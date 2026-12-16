"""Render actual candidate from ten directions, no GPU inference or API."""
import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector
q=Path(sys.argv[sys.argv.index('--')+1]).resolve()
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(q/'candidate.glb'))
pts=[o.matrix_world@v.co for o in bpy.context.scene.objects if o.type=='MESH' for v in o.data.vertices]
assert pts
lo=Vector([min(v[i] for v in pts) for i in range(3)]);hi=Vector([max(v[i] for v in pts) for i in range(3)]);center=(lo+hi)/2;span=max(hi-lo)
bpy.ops.object.camera_add();cam=bpy.context.object;scene=bpy.context.scene;scene.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=span*1.25;cam.data.clip_end=max(1000,span*10)
scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='TEXTURE';scene.display.shading.show_shadows=False;scene.display.shading.show_cavity=True
scene.render.resolution_x=512;scene.render.resolution_y=512;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG'
views={'front':(0,-1,0),'rear':(0,1,0),'left':(-1,0,0),'right':(1,0,0),'top':(0,0,1),'bottom':(0,0,-1),'front-left':(-1,-1,.2),'front-right':(1,-1,.2),'rear-left':(-1,1,.2),'rear-right':(1,1,.2)}
for name,d in views.items():
    cam.location=center+Vector(d).normalized()*span*3
    cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath=str(q/('render-'+name+'.png'));bpy.ops.render.render(write_still=True)
(q/'render-audit.json').write_text(json.dumps({'rendered':list(views),'reference_comparison':'not calibrated; manual inspection required','visual_approved':False},indent=2))
