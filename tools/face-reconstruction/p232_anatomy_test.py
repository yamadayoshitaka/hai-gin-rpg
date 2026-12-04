"""Synthetic Blender component fixture. Not any game character."""
import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).parent))
from p232_anatomy import material,build_eye,build_teeth
out=Path(sys.argv[sys.argv.index('--')+1]);out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
skin=material('fixture_skin',(.55,.29,.22),.48)
white=material('sclera',(.84,.82,.77),.24)
iris=material('iris',(.09,.13,.16),.3)
pupil=material('pupil',(.009,.008,.007),.25)
enamel=material('enamel',(.82,.77,.65),.29)
eyes=[]
for label,x in [('L',-.024),('R',.024)]:
    globe,lids,audit=build_eye(label,(x,0,.052),.012,.0105,.32,-.24,skin,white,iris,pupil,.0055)
    eyes.append((label,globe,lids,audit))
dims=[(.0075,.006,.010),(.0065,.006,.009),(.007,.007,.010),(.007,.008,.007),(.007,.008,.007),(.0085,.010,.006),(.0085,.010,.006)]
upper,ut=build_teeth('upper',(0,.016),.039,.037,-.006,True,dims,enamel)
lower,lt=build_teeth('lower',(0,.019),.036,.036,-.010,False,[(w*.95,d,h*.88) for w,d,h in dims],enamel)
assert len(ut)==len(lt)==14 and len(set(o.name for o in ut+lt))==28
# Pivot separate lower dental root about the condyle axis while keeping its local geometry.
pivot=Vector((0,.035,.016))
lower.location=pivot
for o in lt:
    o.location=-pivot
bpy.context.view_layer.update()
before=[o.matrix_world.copy() for o in ut]
initial=lt[0].matrix_world @ lt[0].data.vertices[0].co
lower.rotation_euler.x=.22
bpy.context.view_layer.update()
moved=(lt[0].matrix_world @ lt[0].data.vertices[0].co-initial).length
assert moved>.001 and all(o.matrix_world==a for o,a in zip(ut,before))
scene=bpy.context.scene
scene.render.engine='BLENDER_EEVEE'
scene.render.resolution_x=960;scene.render.resolution_y=820;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='JPEG'
scene.world=bpy.data.worlds.new('Fixture world');scene.world.color=(.22,.22,.22)
scene.view_settings.view_transform='Standard'
bpy.ops.object.camera_add(location=(0,-.32,.14))
cam=bpy.context.object;scene.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=.155
cam.rotation_euler=(Vector((0,-.001,.022))-cam.location).to_track_quat('-Z','Y').to_euler()
for loc,energy,size in [((-.13,-.18,.2),8,.12),((.15,-.10,.12),4,.12)]:
    bpy.ops.object.light_add(type='AREA',location=loc);o=bpy.context.object;o.data.energy=energy;o.data.shape='DISK';o.data.size=size;o.rotation_euler=(Vector((0,0,.02))-o.location).to_track_quat('-Z','Y').to_euler()
for label,closed,jaw in [('open',False,0),('closed_lids_open_jaw',True,.22)]:
    lower.rotation_euler.x=jaw
    for side,globe,lids,audit in eyes:
        for lid in lids:lid.data.shape_keys.key_blocks['blink_'+side].value=float(closed)
    scene.render.filepath=str((out/(label+'.jpg')).resolve());bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=str((out/'P232_COMPONENT_TEST.blend').resolve()))
report={'synthetic_fixture':True,'production_character':False,'blender_version':bpy.app.version_string,'eye_checks':[x[3] for x in eyes],'upper_teeth':len(ut),'lower_teeth':len(lt),'lower_dental_motion_m':moved,'upper_fixed':True,'limitations':['no real character reference landmarks','no eyelid-to-face join','no gum/tongue/oral cavity integration','no corneal optical model','no full face/hair reconstruction','no aesthetic approval'],'releaseApproved':False}
(out/'audit.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report))
