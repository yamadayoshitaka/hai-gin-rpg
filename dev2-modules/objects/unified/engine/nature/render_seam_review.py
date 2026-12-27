"""Read-only actual GLB seam evidence; manual quality and device QA remain required."""
import argparse, hashlib, json, math, sys
from pathlib import Path
import bpy
from mathutils import Vector

p=argparse.ArgumentParser()
p.add_argument('--root',type=Path,required=True)
p.add_argument('--asset',required=True)
p.add_argument('--output',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
root=a.root.resolve();a.output.mkdir(parents=True,exist_ok=True)
row=next(r for r in json.loads((root/'registry.json').read_text())['items'] if r['id']==a.asset)
assert row['status']=='candidate' and row['approved'] is False and row['visualReview']=='seam_review_pending'
assert row['categoryId']=='map_tile'
bpy.ops.wm.read_factory_settings(use_empty=True)
report={'asset':a.asset,'candidateRevision':row['candidateRevision'],'approved':False,'mobileDeviceTested':False,'instances':[]}
for level,x,y in [('near',0,0),('near',4,0),('mid',0,4),('far',4,4)]:
    rec=row['candidateLodModels'][level]
    path=(root/rec['repoPath'].removeprefix('dev2-modules/objects/')).resolve()
    assert path.is_relative_to(root) and hashlib.sha256(path.read_bytes()).hexdigest()==rec['sha256']
    old=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    imported=set(bpy.data.objects)-old
    meshes=[o for o in imported if o.type=='MESH']
    base=[o for o in meshes if o.name.startswith('PhotogrammetricRelief')]
    assert len(base)==1,[(o.name,o.type) for o in imported]
    verts=[base[0].matrix_world@v.co for v in base[0].data.vertices]
    for axis in (0,1):
        assert abs(min(v[axis] for v in verts)+2)<1e-5 and abs(max(v[axis] for v in verts)-2)<1e-5
    edges=[v for v in verts if abs(abs(v.x)-2)<1e-5 or abs(abs(v.y)-2)<1e-5]
    assert len(edges)>8 and max(abs(v.z) for v in edges)<1e-5, 'elevated tile perimeter'
    for o in imported:
        if o.parent not in imported:o.location+=Vector((x,y,0))
    tris=sum(len(f.vertices)-2 for o in meshes for f in o.data.polygons)
    report['instances'].append({'level':level,'position':[x,y],'triangleCount':tris,'perimeterVertices':len(edges),'maxEdgeHeight':max(abs(v.z) for v in edges),'sha256':rec['sha256']})
    assert tris<=({'near':40000,'mid':20000,'far':4000}[level])
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=32;scene.cycles.use_denoising=True
scene.render.resolution_x=960;scene.render.resolution_y=720;scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new('ReviewWorld');scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.32,.36,.42,1)
scene.world.node_tree.nodes['Background'].inputs[1].default_value=.65
bpy.ops.object.light_add(type='AREA',location=(0,-4,7));bpy.context.object.data.energy=1800;bpy.context.object.data.shape='DISK';bpy.context.object.data.size=5
bpy.context.object.rotation_euler=(Vector((2,2,0))-bpy.context.object.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add();cam=bpy.context.object;scene.camera=cam
for name,loc,target,scale in [('overview',(9,-8,11),(2,2,0),12),('seam-close',(5,-4,2.3),(2,2,0),5.2),('top',(2,2,15),(2,2,0),9.5)]:
    cam.location=loc;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO';cam.data.ortho_scale=scale
    scene.render.filepath=str(a.output/(name+'.png'));bpy.ops.render.render(write_still=True)
report['totalTriangles']=sum(x['triangleCount'] for x in report['instances'])
report['status']='RENDERED_UNAPPROVED_SEAM_EVIDENCE'
(a.output/'report.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report))
