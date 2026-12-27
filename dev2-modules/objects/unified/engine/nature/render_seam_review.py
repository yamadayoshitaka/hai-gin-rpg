"""Read-only actual GLB seam evidence; manual quality and device QA remain required."""
import argparse, hashlib, json, math, sys, subprocess
from pathlib import Path
import bpy
from mathutils import Vector

p=argparse.ArgumentParser()
p.add_argument('--root',type=Path,required=True)
p.add_argument('--asset',required=True)
p.add_argument('--output',type=Path,required=True)
p.add_argument('--canonical-runtime',action='store_true')
p.add_argument('--allow-pending',action='store_true',help='Review evidence only, never grants approval')
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
root=a.root.resolve();a.output.mkdir(parents=True,exist_ok=True)
row=next(r for r in json.loads((root/'registry.json').read_text())['items'] if r['id']==a.asset)
assert row['status']=='candidate' and row['approved'] is False and row['visualReview'] in (('seam_review_pending','pending') if a.allow_pending else ('seam_review_pending',))
assert row['categoryId']=='map_tile'
bpy.ops.wm.read_factory_settings(use_empty=True)
report={'asset':a.asset,'candidateRevision':row['candidateRevision'],'approved':False,'mobileDeviceTested':False,'instances':[]}
canonical_material=None
if a.canonical_runtime:
    # Pure helper shared with the real 2D compiler; no registry approval/placement.
    helper=root/'map-studio'/'terrain-relief.mjs'
    js="""const {registeredRuntimeRelief,reliefSteps,reliefVertex,reliefGradient}=await import(process.argv[1]);const {heights:p,uvRepeat}=registeredRuntimeRelief(JSON.parse(process.argv[2]));const steps=reliefSteps(p),verts=[],normals=[];for(let z=0;z<=steps;z++)for(let x=0;x<=steps;x++){verts.push([x*4/steps,z*4/steps,reliefVertex([0,0,0,0],p,x,z)]);const [gx,gz]=reliefGradient(p,x,z,4);normals.push([-gx,-gz,1]);}console.log(JSON.stringify({verts,normals,steps,uvRepeat}));"""
    patch=json.loads(subprocess.check_output(['node','--input-type=module','-e',js,helper.as_uri(),json.dumps(row)],text=True))
    steps=patch['steps'];report['runtimeSurface']=f'shared near-derived {steps}x{steps} canonical mesh, same near PBR material at every distance';report['uvRepeatPer4m']=patch['uvRepeat']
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
    tris=sum(len(f.vertices)-2 for o in meshes for f in o.data.polygons)
    edgeheight=max(abs(v.z) for v in edges)
    if a.canonical_runtime:
        if canonical_material is None:canonical_material=base[0].data.materials[0]
        for o in imported:bpy.data.objects.remove(o,do_unlink=True)
        verts=[(x+vx-2,y+vy-2,h) for vx,vy,h in patch['verts']]
        faces=[]
        for iz in range(steps):
            for ix in range(steps):
                i=iz*(steps+1)+ix
                faces.extend([(i,i+1,i+steps+2),(i,i+steps+2,i+steps+1)])
        mesh=bpy.data.meshes.new('CanonicalRuntimeSurface')
        mesh.from_pydata(verts,[],faces);mesh.update()
        obj=bpy.data.objects.new('CanonicalRuntimeSurface',mesh);bpy.context.collection.objects.link(obj)
        mesh.materials.append(canonical_material)
        uv=mesh.uv_layers.new()
        for poly in mesh.polygons:
            poly.use_smooth=True
            for li in poly.loop_indices:
                v=mesh.vertices[mesh.loops[li].vertex_index].co
                uv.data[li].uv=((v.x+2)*patch['uvRepeat']/4,1-(v.y+2)*patch['uvRepeat']/4)
        if hasattr(mesh,'normals_split_custom_set_from_vertices'):
            mesh.normals_split_custom_set_from_vertices([Vector(v).normalized() for v in patch['normals']])
    else:
        for o in imported:
            if o.parent not in imported:o.location+=Vector((x,y,0))
    report['instances'].append({'level':level,'position':[x,y],'triangleCount':tris,'perimeterVertices':len(edges),'maxEdgeHeight':edgeheight,'sha256':rec['sha256']})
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
if a.canonical_runtime:report['runtimeTriangleCount']=8*steps*steps
report['status']='RENDERED_UNAPPROVED_SEAM_EVIDENCE'
(a.output/'report.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report))
