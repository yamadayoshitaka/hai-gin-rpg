import bpy, json, math, sys, bmesh
from pathlib import Path
from mathutils import Vector
root = Path(__file__).resolve().parent
design = json.loads((root/'designs/CHAIR_001.json').read_text())
materials = json.loads((root/'materials.json').read_text())
mat = next(m for m in materials['items'] if m['id']==design['material']['id'])
density = mat['physical']['density']
bpy.ops.wm.read_factory_settings(use_empty=True)
surface = bpy.data.materials.new(mat['id'])
surface.use_nodes = True
bsdf = surface.node_tree.nodes.get('Principled BSDF')
bsdf.inputs['Base Color'].default_value = mat['pbr']['baseColor']
bsdf.inputs['Roughness'].default_value = mat['pbr']['roughness']
bsdf.inputs['Metallic'].default_value = mat['pbr']['metallic']
records = []
for part in design['parts']:
    for i, pos in enumerate(part['positions']):
        bpy.ops.mesh.primitive_cube_add(size=1, location=pos)
        obj = bpy.context.object
        obj.name = part['id']+'_'+str(i)
        obj.dimensions = part['size']
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        obj.rotation_euler = [math.radians(a) for a in part.get('rotation',[0,0,0])]
        if 'bevel' in part['process']:
            mod = obj.modifiers.new('Bevel','BEVEL')
            mod.width = min(.003,min(part['size'])/5)
            mod.segments = 3
            bpy.ops.object.modifier_apply(modifier=mod.name)
        obj.data.materials.append(surface)
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        volume = abs(bm.calc_volume())
        bm.free()
        records.append(dict(id=obj.name,volumeM3=volume,massKg=volume*density,centerM=list(obj.location),unimplementedOperations=[p for p in part['process'] if p not in ('cut','bevel')]))
mass = sum(r['massKg'] for r in records)
center = [sum(r['massKg']*r['centerM'][i] for r in records)/mass for i in range(3)]
out = root/'generated'/design['id']
out.mkdir(parents=True,exist_ok=True)
bpy.ops.export_scene.gltf(filepath=str(out/'candidate.glb'),export_format='GLB')
(out/'physics.json').write_text(json.dumps(dict(status='prototype',massKg=mass,centerM=center,parts=records,gravityMps2=9.80665),indent=2))
