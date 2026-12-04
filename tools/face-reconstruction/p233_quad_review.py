"""P233: regenerate P232 image-derived hull, quad remesh and measure source silhouette.
Review stage only: no anatomical loops or facial rig claimed.
"""
import bpy,bmesh,sys,json,math
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
source,out=map(Path,sys.argv[sys.argv.index('--')+1:])
out.mkdir(parents=True,exist_ok=True)
d=np.load(source/'candidate_geometry.npz',allow_pickle=False)
audit=json.loads((source/'geometry_audit.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
def make(name,v,f):
    m=bpy.data.meshes.new(name);m.from_pydata(v.tolist(),[],f.tolist());m.update()
    if m.validate():raise RuntimeError('invalid '+name)
    bm=bmesh.new();bm.from_mesh(m);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(m);bm.free()
    o=bpy.data.objects.new(name,m);bpy.context.collection.objects.link(o)
    return o
def topo(o):
    bm=bmesh.new();bm.from_mesh(o.data)
    r=dict(vertices=len(bm.verts),faces=len(bm.faces),quad=sum(len(f.verts)==4 for f in bm.faces),boundary=sum(e.is_boundary for e in bm.edges),nonmanifold=sum(not e.is_manifold for e in bm.edges))
    bm.free();return r
def color(o,part):
    vs=d[part+'_vertices'];cs=d[part+'_colors'].astype(float)/255
    kd=KDTree(len(vs))
    for i,v in enumerate(vs):kd.insert(Vector(v),i)
    kd.balance()
    attr=o.data.color_attributes.new(name='SourceRGB',type='FLOAT_COLOR',domain='POINT')
    arr=np.array([cs[kd.find(v.co)[1]] for v in o.data.vertices],np.float32)
    arr=np.where(arr<=.04045,arr/12.92,((arr+.055)/1.055)**2.4)
    attr.data.foreach_set('color',np.c_[arr,np.ones(len(arr),np.float32)].astype(np.float32).ravel())
    o.data.color_attributes.active_color=attr
    m=bpy.data.materials.new(o.name+'_source_color_review');m.use_nodes=True
    n=m.node_tree.nodes.new('ShaderNodeVertexColor');n.layer_name=attr.name
    bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Roughness'].default_value=.62
    m.node_tree.links.new(n.outputs['Color'],bs.inputs['Base Color'])
    o.data.materials.append(m)
    for p in o.data.polygons:p.use_smooth=True
v=d['head_vertices'];f=d['head_faces']
head=make('Head_image_quad_review',v,f)
before=topo(head)
tree=BVHTree.FromPolygons([Vector(p) for p in v],f.tolist(),all_triangles=True)
bpy.context.view_layer.objects.active=head;head.select_set(True)
# The original hull passes edge-manifold tests but QuadriFlow rejects its
# connectivity/orientation. Rebuild a watertight intermediate first.
head.data.remesh_voxel_size=.0015
head.data.use_remesh_preserve_volume=True
bpy.ops.object.voxel_remesh()
bm=bmesh.new();bm.from_mesh(head.data)
remaining=set(bm.verts);components=[]
while remaining:
    seed=remaining.pop();component=[seed];stack=[seed]
    while stack:
        a=stack.pop()
        for e in a.link_edges:
            b=e.other_vert(a)
            if b in remaining:
                remaining.remove(b);stack.append(b);component.append(b)
    components.append(component)
components.sort(key=len,reverse=True)
if len(components)>1:
    bmesh.ops.delete(bm,geom=[p for comp in components[1:] for p in comp],context='VERTS')
bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-7)
bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
prep={'components':len(components),'discarded_vertices':sum(len(c) for c in components[1:]),'nonmanifold_vertices':sum(not v.is_manifold for v in bm.verts),'nonmanifold_edges':sum(not e.is_manifold for e in bm.edges),'inconsistent_edges':sum(not e.is_contiguous for e in bm.edges)}
bm.to_mesh(head.data);bm.free();head.data.update()
print('P233_PREP',json.dumps(prep),flush=True)
if prep['nonmanifold_vertices'] or prep['nonmanifold_edges'] or prep['inconsistent_edges']:raise RuntimeError('pre-remesh topology not valid')
res=bpy.ops.object.quadriflow_remesh(use_mesh_symmetry=False,use_preserve_sharp=False,use_preserve_boundary=False,target_faces=16000,seed=11)
if 'FINISHED' not in res:raise RuntimeError('Quadriflow failed')
after=topo(head)
if after['quad']/max(after['faces'],1)<.95 or after['nonmanifold'] or after['vertices']==before['vertices']:raise RuntimeError('quad gate failed '+str(after))
# Restore source surface while retaining the new connectivity. No global inflate.
ds=[]
for p in head.data.vertices:
    co,n,idx,dist=tree.find_nearest(p.co)
    if co is None:raise RuntimeError('projection failed')
    ds.append(dist);p.co=co
head.data.update()
bm=bmesh.new();bm.from_mesh(head.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
degenerate=sum(f.calc_area()<1e-12 for f in bm.faces)
bm.to_mesh(head.data);bm.free()
after=topo(head);after['degenerate_faces']=degenerate
# Bidirectional surface deviation: all new vertices and a deterministic sample of original vertices.
qtree=BVHTree.FromPolygons([p.co.copy() for p in head.data.vertices],[list(p.vertices) for p in head.data.polygons])
rev=np.array([qtree.find_nearest(Vector(p))[3] for p in v[::3]])
dev=dict(projection_p95_mm=float(np.percentile(ds,95)*1000),source_to_quad_p95_mm=float(np.percentile(rev,95)*1000),source_to_quad_max_mm=float(rev.max()*1000))
color(head,'head')
hair=make('Hair_envelope_review_NOT_groom',d['hair_vertices'],d['hair_faces']);color(hair,'hair')
head['state']='P233_QUAD_SURFACE_REVIEW_ONLY';hair['state']='P232_SOURCE_ENVELOPE_ONLY'
# Save pixel-space projections for comparison against actual reference sheets in separate Python step.
head.data.calc_loop_triangles()
np.savez_compressed(out/'quad_geometry.npz',vertices=np.array([p.co[:] for p in head.data.vertices]),faces=np.array([list(t.vertices) for t in head.data.loop_triangles]))
scene.render.engine='BLENDER_WORKBENCH';scene.render.resolution_x=640;scene.render.resolution_y=640;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='JPEG';scene.render.image_settings.quality=94
scene.world=bpy.data.worlds.new('ReviewWorld');scene.world.color=(.10,.10,.10)
scene.view_settings.view_transform='Standard'
sh=scene.display.shading;sh.background_type='WORLD';sh.show_shadows=False
bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.type='ORTHO';scene.camera=cam
pts=np.concatenate([v,d['hair_vertices']]);center=Vector((pts.min(0)+pts.max(0))/2)
cam.data.ortho_scale=float(max(np.ptp(pts,axis=0))*1.13)
for mode in ['head_clay','head_wire','full_color']:
    hair.hide_render=mode!='full_color'
    sh.light='FLAT' if mode=='full_color' else 'STUDIO'
    sh.color_type='VERTEX' if mode=='full_color' else 'SINGLE'
    sh.single_color=(.68,.65,.61);sh.show_cavity=mode!='full_color';sh.cavity_type='BOTH'
    head.show_wire=mode=='head_wire';head.show_all_edges=mode=='head_wire'
    for a in (0,45,90,135,180,225,270,315):
        t=math.radians(a);cam.location=center+Vector((math.sin(t)*1.4,-math.cos(t)*1.4,0));cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
        scene.render.filepath=str((out/f'{mode}_{a:03d}.jpg').resolve());bpy.ops.render.render(write_still=True)
hair.hide_render=False;head.show_wire=False;sh.color_type='VERTEX';sh.light='FLAT'
bpy.ops.object.select_all(action='DESELECT');head.select_set(True);hair.select_set(True);bpy.context.view_layer.objects.active=head
bpy.ops.wm.save_as_mainfile(filepath=str((out/'commander-female_P233_QUAD_REVIEW.blend').resolve()))
glb=out/'commander-female_P233_QUAD_REVIEW.glb'
bpy.ops.export_scene.gltf(filepath=str(glb.resolve()),export_format='GLB',use_selection=True)
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(glb.resolve()))
imported=[o for o in bpy.context.scene.objects if o.type=='MESH']
if len(imported)!=2:raise RuntimeError('GLB reimport failed')
audit.update(state='P233_QUAD_SURFACE_REVIEW_ONLY',before=before,preparation=prep,after=after,deviation=dev,blender_version=bpy.app.version_string,blender_executed=True,glb_reimport_meshes=[o.name for o in imported],releaseApproved=False,quad_gate=degenerate==0 and dev['source_to_quad_p95_mm']<=.8,limitations=['quad flow is automatic, not an anatomical eye/mouth loop topology','source visual hull has unresolved concavities','hair is still an envelope, no strand groom','no eyelid integration, dentition, expressions, or visemes','source calibration provisional'])
(out/'p233_audit.json').write_text(json.dumps(audit,indent=2))
print('P233_AUDIT',json.dumps({k:audit[k] for k in ('before','after','deviation','quad_gate','glb_reimport_meshes','releaseApproved')}),flush=True)
