import bpy, sys, json, pathlib, math
source, target, ratio = sys.argv[sys.argv.index('--')+1:]
ratio=float(ratio)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=source)
def count():
    return sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in bpy.context.scene.objects if o.type=='MESH')
before=count()
changed=0
for o in list(bpy.context.scene.objects):
    if o.type!='MESH' or o.data.shape_keys or o.animation_data or o.vertex_groups or o.constraints: continue
    if any(x.type=='ARMATURE' for x in o.modifiers): continue
    if any(k in o.name.lower() for k in ('door','hinge','stair','floor','collision','lift','portal','damage','support')): continue
    if any(k in o.keys() for k in ('damageable','interactive_door','dynamicCollision','damage_group','support_assembly')): continue
    if len(o.data.polygons)<100: continue
    o.data=o.data.copy()
    bpy.context.view_layer.objects.active=o
    m=o.modifiers.new('planar','DECIMATE')
    m.decimate_type='DISSOLVE'
    m.angle_limit=math.radians(0.5)
    m.delimit={'NORMAL','MATERIAL','SEAM','SHARP','UV'}
    bpy.ops.object.modifier_apply(modifier=m.name)
    m=o.modifiers.new('candidate','DECIMATE')
    m.ratio=ratio
    bpy.ops.object.modifier_apply(modifier=m.name)
    changed+=1
after=count()
if not 0<after<before: raise RuntimeError('No reduction')
bpy.ops.export_scene.gltf(filepath=target,export_format='GLB',export_extras=True)
print(json.dumps({'before':before,'after':after,'changedMeshes':changed}))
