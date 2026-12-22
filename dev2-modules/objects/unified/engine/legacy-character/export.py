"""Blender headless export and round-trip audit. Run only via engine CLI."""
import bpy, bmesh, json, sys, hashlib
from pathlib import Path
out=Path(sys.argv[sys.argv.index('--')+1])
d=json.loads((out/'geometry.json').read_text());p=d['parts'][0]
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
base=bpy.data.meshes.new('observed-envelope');base.from_pydata(p['vertices'],[],p['quads']);base.update()
bm=bmesh.new();bm.from_mesh(base);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(base);bm.free()
attr=base.color_attributes.new(name='COLOR_0',type='FLOAT_COLOR',domain='POINT')
def linear(c):
    c=c/255.;return c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4
for v,c in zip(attr.data,p['vertex_rgb']):v.color=(*[linear(x) for x in c],1)
mat=bpy.data.materials.new('Observed color preview');mat.use_nodes=True
nodes=mat.node_tree.nodes;v=nodes.new('ShaderNodeVertexColor');v.layer_name='COLOR_0'
mat.node_tree.links.new(v.outputs['Color'],nodes.get('Principled BSDF').inputs['Base Color'])
base.materials.append(mat)
audit=[]
for level,ratio in enumerate([1,.55,.25,.1]):
    mesh=base.copy();obj=bpy.data.objects.new(f'envelope_LOD{level}',mesh);bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active=obj;obj.select_set(True)
    if ratio<1:
        mod=obj.modifiers.new('precomputed LOD','DECIMATE');mod.ratio=ratio
        bpy.ops.object.modifier_apply(modifier=mod.name)
    for poly in obj.data.polygons:poly.use_smooth=True
    obj.data.calc_loop_triangles()
    bm=bmesh.new();bm.from_mesh(obj.data)
    entry={'lod':level,'vertices':len(bm.verts),'triangles':len(obj.data.loop_triangles),'boundary_edges':sum(e.is_boundary for e in bm.edges),'nonmanifold_edges':sum(not e.is_manifold for e in bm.edges),'zero_area_faces':sum(f.calc_area()<1e-14 for f in bm.faces)}
    bm.free()
    (out/f'lod{level}_surface.json').write_text(json.dumps({'vertices':[list(v.co) for v in obj.data.vertices],'triangles':[list(t.vertices) for t in obj.data.loop_triangles]}))
    path=out/f'character_LOD{level}.glb'
    kwargs={'filepath':str(path),'export_format':'GLB','use_selection':True,'export_yup':True}
    if 'export_vertex_color' in bpy.ops.export_scene.gltf.get_rna_type().properties:kwargs['export_vertex_color']='ACTIVE'
    elif 'export_colors' in bpy.ops.export_scene.gltf.get_rna_type().properties:kwargs['export_colors']=True
    bpy.ops.export_scene.gltf(**kwargs)
    bpy.data.objects.remove(obj,do_unlink=True)
    bpy.ops.import_scene.gltf(filepath=str(path))
    imported=[o for o in bpy.context.selected_objects if o.type=='MESH']
    for o in imported:o.data.calc_loop_triangles()
    entry['roundtrip_triangles']=sum(len(o.data.loop_triangles) for o in imported)
    if entry['roundtrip_triangles']!=entry['triangles']:raise RuntimeError('GLB round-trip triangle mismatch')
    entry['bytes']=path.stat().st_size;entry['sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
    for o in imported:bpy.data.objects.remove(o,do_unlink=True)
    audit.append(entry)
(out/'mesh_audit.json').write_text(json.dumps(audit,indent=2))
