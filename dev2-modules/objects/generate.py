import bpy, json, math, sys, bmesh
from pathlib import Path
from mathutils import Vector
root = Path(__file__).resolve().parent
import argparse, re
parser = argparse.ArgumentParser()
parser.add_argument('--object-id', default='CHAIR_001')
parser.add_argument('--assembly', action='store_true')
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
if not re.fullmatch(r'[A-Za-z0-9_-]+', args.object_id):
    raise ValueError('Invalid object ID')
if args.assembly:
    structure = json.loads((root/'generated'/args.object_id/'structure'/'structure.json').read_text())
    assert structure['objectId'] == args.object_id
    parts = {p['id']:p for p in structure['parts']}
    assemblies = {a['id']:a for a in structure['assemblies']}
    children = assemblies[structure['rootAssemblyId']]['children']
    if any(c['kind'] != 'PART' for c in children):
        raise ValueError('Nested assembly not supported by this generator yet')
    design = {'id':args.object_id,'parts':[dict(parts[c['refId']], id=c['instanceId'], positions=[c['position']], rotation=c['rotation']) for c in children]}
    design['material'] = {'id':design['parts'][0]['materialId']}
else:
    design = json.loads((root/'designs'/ (args.object_id+'.json')).read_text())
if design['id'] != args.object_id:
    raise ValueError('Design ID mismatch')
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
# Bake a reusable mobile wood texture and embed it in the GLB.
texture_config = mat.get('textures',{}).get('generation',{})
if texture_config.get('type') == 'procedural_wood':
    import numpy as np
    w,h = texture_config['width'],texture_config['height']
    rng = np.random.default_rng(texture_config['seed'])
    y,x = np.mgrid[0:h,0:w]
    phase = y*0.24 + 2*np.sin(x*0.018) + 0.8*np.sin(x*0.045+y*0.03)
    grain = 0.84 + 0.12*np.sin(phase) + 0.04*rng.random((h,w))
    rgba = np.ones((h,w,4),dtype=np.float32)
    rgba[:,:,:3] = grain[:,:,None]*np.array([0.53,0.36,0.22])
    image = bpy.data.images.new(mat['id']+'_mobile',width=w,height=h,alpha=False)
    image.pixels.foreach_set(rgba.ravel())
    image.update()
    image.file_format='JPEG'
    texture_dir=root/'textures'
    texture_dir.mkdir(exist_ok=True)
    image.filepath_raw=str(texture_dir/(mat['id']+'.jpg'))
    bpy.context.scene.render.image_settings.quality=texture_config.get('quality',85)
    image.save()
    image.pack()
    tex=surface.node_tree.nodes.new('ShaderNodeTexImage')
    tex.image=image
    surface.node_tree.links.new(tex.outputs['Color'],bsdf.inputs['Base Color'])

def interp(points,t):
    for (a,x),(b,y) in zip(points,points[1:]):
        if t<=b:
            u=max(0,min(1,(t-a)/(b-a)))
            return x+(y-x)*u
    return points[-1][1]

def machined(part,pos):
    m=part.get('machining',{})
    size=part['size']
    verts=[]; faces=[]
    if 'lathe' in m:
        p=m['lathe']; axis='XYZ'.index(p['axis']); others=[i for i in range(3) if i!=axis]; n=p['segments']
        for t,r in p['profile']:
            for j in range(n):
                a=2*math.pi*j/n; v=[0.,0.,0.]
                v[axis]=(t-.5)*size[axis]
                v[others[0]]=math.cos(a)*r*size[others[0]]/2
                v[others[1]]=math.sin(a)*r*size[others[1]]/2
                verts.append(v)
        rings=len(p['profile'])
        faces=[tuple(reversed(range(n)))]
        for k in range(rings-1):
            for j in range(n):
                q=(j+1)%n; faces.append((k*n+j,k*n+q,(k+1)*n+q,(k+1)*n+j))
        faces.append(tuple(range((rings-1)*n,rings*n)))
    elif 'bend' in m or 'carve' in m:
        bend=m.get('bend'); n=bend['segments'] if bend else 24
        for k in range(n+1):
            t=k/n
            if bend:
                y=interp(bend['points'],t)
                verts.extend([(x*size[0]/2,y+z*size[1]/2,(t-.5)*size[2]) for x,z in [(-1,-1),(1,-1),(1,1),(-1,1)]])
            else:
                h=interp(m['carve']['topProfile'],t)*size[2]
                verts.extend([((t-.5)*size[0],y*size[1]/2,z) for y,z in [(-1,-size[2]/2),(1,-size[2]/2),(1,h-size[2]/2),(-1,h-size[2]/2)]])
        faces=[(3,2,1,0)]
        for k in range(n):
            for j in range(4):
                q=(j+1)%4; faces.append((4*k+j,4*k+q,4*(k+1)+q,4*(k+1)+j))
        faces.append(tuple(range(4*n,4*n+4)))
    else:
        bpy.ops.mesh.primitive_cube_add(size=1,location=pos)
        obj=bpy.context.object; obj.dimensions=size
        bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
        return obj
    mesh=bpy.data.meshes.new(part['id']); mesh.from_pydata(verts,[],faces); mesh.update()
    bm=bmesh.new(); bm.from_mesh(mesh); bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces)); bm.to_mesh(mesh); bm.free()
    obj=bpy.data.objects.new(part['id'],mesh); bpy.context.collection.objects.link(obj); obj.location=pos
    bpy.ops.object.select_all(action='DESELECT'); obj.select_set(True); bpy.context.view_layer.objects.active=obj
    if 'lathe' in m:
        for poly in mesh.polygons: poly.use_smooth=len(poly.vertices)==4
    return obj

records = []
for part in design['parts']:
    for i, pos in enumerate(part['positions']):
        obj = machined(part,pos)
        obj.name = part['id']+'_'+str(i)
        obj.rotation_euler = [math.radians(a) for a in part.get('rotation',[0,0,0])]
        if 'bevel' in part.get('machining',{}) and 'lathe' not in part['machining']:
            mod = obj.modifiers.new('Bevel','BEVEL')
            mod.width = min(part['machining']['bevel']['widthM'],min(part['size'])/5)
            mod.segments = part['machining']['bevel']['segments']
            bpy.ops.object.modifier_apply(modifier=mod.name)
        if part.get('materialId', mat['id']) != mat['id']:
            raise ValueError('Mixed materials require per-part material support')
        if texture_config.get('type') == 'procedural_wood':
            uv = obj.data.uv_layers.active or obj.data.uv_layers.new(name='WoodUV')
            axis = 'XYZ'.index(part.get('grainAxis','X'))
            for poly in obj.data.polygons:
                normal_axis=max(range(3),key=lambda j:abs(poly.normal[j]))
                u=axis if axis!=normal_axis else next(j for j in range(3) if j!=normal_axis)
                v=next(j for j in range(3) if j not in (u,normal_axis))
                for li in poly.loop_indices:
                    co=obj.data.vertices[obj.data.loops[li].vertex_index].co
                    uv.data[li].uv=(co[u]/0.75,co[v]/0.25)
        obj.data.materials.append(surface)
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        volume = abs(bm.calc_volume())
        bm.free()
        records.append(dict(id=obj.name,volumeM3=volume,massKg=volume*density,centerM=list(obj.location),unimplementedOperations=[p for p in part['process'] if p not in ('cut','bevel','lathe','shape')]))
mass = sum(r['massKg'] for r in records)
center = [sum(r['massKg']*r['centerM'][i] for r in records)/mass for i in range(3)]
out = root/'generated'/design['id']
out.mkdir(parents=True,exist_ok=True)
bpy.ops.export_scene.gltf(filepath=str(out/'candidate.glb'),export_format='GLB')
(out/'physics.json').write_text(json.dumps(dict(status='prototype',massKg=mass,centerM=center,parts=records,gravityMps2=9.80665),indent=2))

# Preview cameras are added after GLB export, so they never enter the model.
scene = bpy.context.scene
bpy.context.view_layer.update()
corners = [o.matrix_world @ Vector(c) for o in scene.objects if o.type == 'MESH' for c in o.bound_box]
lo = Vector([min(v[i] for v in corners) for i in range(3)])
hi = Vector([max(v[i] for v in corners) for i in range(3)])
target = (lo + hi) / 2
span = max((hi-lo).length, 0.1)
scene.render.engine = 'CYCLES'
scene.cycles.samples = 32
# Ubuntu Blender is built without OpenImageDenoiser.
scene.cycles.use_denoising = False
scene.render.resolution_x = scene.render.resolution_y = 512
scene.render.resolution_percentage = 100
scene.render.film_transparent = True
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
for offset in [(2,-3,4),(-3,1,3),(1,3,2)]:
    bpy.ops.object.light_add(type='AREA', location=target+Vector(offset)*span)
    light=bpy.context.object
    light.rotation_euler=(target-light.location).to_track_quat('-Z','Y').to_euler()
    light.data.energy=350*span**2
    light.data.shape='DISK'
    light.data.size=span*2
bpy.ops.object.camera_add()
cam=bpy.context.object
cam.data.type='ORTHO'
cam.data.ortho_scale=span*1.2
scene.camera=cam
for name, direction in [('front',(0,-1,0)),('right',(1,0,0)),('back',(0,1,0)),('left',(-1,0,0))]:
    cam.location=target+Vector(direction)*span*3
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath=str(out/(name+'.png'))
    bpy.ops.render.render(write_still=True)
