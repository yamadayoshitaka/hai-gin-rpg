import bpy,bmesh,json,sys
from pathlib import Path
out=Path(sys.argv[sys.argv.index('--')+1]); data=json.loads((out/'legacy_geometry.json').read_text())
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
audit=[]
for p in data['parts']:
    mesh=bpy.data.meshes.new(p['id']);mesh.from_pydata(p['vertices'],[],p['faces']);mesh.update()
    bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh)
    audit.append({'id':p['id'],'nonmanifold_edges':sum(not e.is_manifold for e in bm.edges)});bm.free()
    obj=bpy.data.objects.new(p['id'],mesh);bpy.context.collection.objects.link(obj)
    mat=bpy.data.materials.new(p['id']+'_material');mat.use_nodes=True
    bsdf=mat.node_tree.nodes.get('Principled BSDF');rgb=bytes.fromhex(p['material'].get('base_color','#888888')[1:])
    srgb=lambda c:c/255/12.92 if c/255<=.04045 else ((c/255+.055)/1.055)**2.4
    bsdf.inputs['Base Color'].default_value=(*[srgb(c) for c in rgb],1);bsdf.inputs['Metallic'].default_value=p['material'].get('metallic',0);bsdf.inputs['Roughness'].default_value=p['material'].get('roughness',.5);mesh.materials.append(mat)
    for poly in mesh.polygons:poly.use_smooth=True
    mesh.calc_loop_triangles();audit[-1]['triangles']=len(mesh.loop_triangles)
bpy.ops.export_scene.gltf(filepath=str(out/'legacy_candidate.glb'),export_format='GLB')
(out/'legacy_mesh_audit.json').write_text(json.dumps(audit,indent=2))
