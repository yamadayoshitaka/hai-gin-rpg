"""Explicit quad control cage research generator, NOT an anatomical acceptance candidate.
No Skin modifier, voxel remesh or ellipsoid assembly. Creates a manifold torso
with extruded arm and neck branches. Legs, face and fingers are not yet built.
"""
import bpy, bmesh, json, os, sys, math
from mathutils import Vector

def generate(out):
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    # Build each branch as a genuine manifold quad extrusion: remove the
    # source cap before bridging the old ring to the new ring.
    verts=[
        (-.54,-.30,.62),(.54,-.30,.62),(.54,.30,.62),(-.54,.30,.62),
        (-.54,-.30,1.78),(.54,-.30,1.78),(.54,.30,1.78),(-.54,.30,1.78)]
    faces=[[0,3,2,1],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]]
    # Research-only: one torso control cage with extruded neck and arms.
    # Face indices refer to the initial six cube faces.
    for face_index,delta in ((1,(0,0,.42)),(3,(-.50,0,0)),(4,(0,.50,0))):
        ring=faces[face_index]
        new=[]
        for i in ring:
            p=verts[i]
            new.append(len(verts))
            verts.append(tuple(p[k]+delta[k] for k in range(3)))
        faces[face_index]=new
        for j in range(4):
            k=(j+1)%4
            faces.append([ring[j],ring[k],new[k],new[j]])
    bm=bmesh.new()
    bmv=[bm.verts.new(p) for p in verts]
    for f in faces:bm.faces.new([bmv[i] for i in f])
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    mesh=bpy.data.meshes.new('ExplicitQuadResearchMesh')
    bm.to_mesh(mesh);bm.free()
    mesh.update()
    obj=bpy.data.objects.new('ANATOMICAL_V2_RESEARCH_UNAPPROVED',mesh)
    bpy.context.collection.objects.link(obj)
    obj.select_set(True);bpy.context.view_layer.objects.active=obj
    mat=bpy.data.materials.new('NeutralClay');mat.diffuse_color=(.58,.49,.43,1)
    mesh.materials.append(mat)
    for p in mesh.polygons:p.use_smooth=True
    edge_counts={tuple(sorted(e.vertices)):0 for e in mesh.edges}
    for poly in mesh.polygons:
        for key in poly.edge_keys:edge_counts[tuple(sorted(key))]+=1
    boundary=sum(c==1 for c in edge_counts.values())
    nonmanifold=sum(c!=2 for c in edge_counts.values())
    adj={i:set() for i in range(len(mesh.vertices))}
    for e in mesh.edges:
        a,b=e.vertices;adj[a].add(b);adj[b].add(a)
    seen=set();stack=[0]
    while stack:
        i=stack.pop()
        if i not in seen:seen.add(i);stack.extend(adj[i]-seen)
    os.makedirs(out,exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(out,'explicit_quad_research.glb'),export_format='GLB',use_selection=True)
    scene=bpy.context.scene
    scene.render.engine=('BLENDER_EEVEE_NEXT' if (4,2) <= bpy.app.version[:2] < (5,0) else 'BLENDER_EEVEE')
    scene.render.resolution_x=480;scene.render.resolution_y=640;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.render.film_transparent=True
    world=scene.world or bpy.data.worlds.new('World')
    scene.world=world;world.color=(.4,.4,.4)
    light_data=bpy.data.lights.new('Key','AREA')
    light=bpy.data.objects.new('Key',light_data);scene.collection.objects.link(light)
    light.location=(-3,-4,5);light_data.energy=900;light_data.size=4
    light.rotation_euler=(Vector((0,0,1.2))-light.location).to_track_quat('-Z','Y').to_euler()
    for label,pos in (('front',(0,-4,1.2)),('side',(4,0,1.2)),('back',(0,4,1.2))):
        camdata=bpy.data.cameras.new(label);cam=bpy.data.objects.new(label,camdata);scene.collection.objects.link(cam)
        cam.location=pos;cam.rotation_euler=(Vector((0,0,1.2))-cam.location).to_track_quat('-Z','Y').to_euler()
        camdata.type='ORTHO';camdata.ortho_scale=2.8;scene.camera=cam
        scene.render.filepath=os.path.join(out,label+'.png')
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(cam,do_unlink=True)
    report={'generator':'EXPLICIT_QUAD_RESEARCH','vertices':len(mesh.vertices),'faces':len(mesh.polygons),
      'quad_faces':sum(len(p.vertices)==4 for p in mesh.polygons),
      'components':1 if len(seen)==len(mesh.vertices) else 2,'boundary_edges':boundary,
      'nonmanifold_edges':nonmanifold,'anatomical_regions_complete':False,
      'rigged':False,'morphs':False,'lod_complete':False,'human_reviewed':False,
      'approved':False,'placementAllowed':False,'publicationAllowed':False}
    with open(os.path.join(out,'report.json'),'w') as f:json.dump(report,f,indent=2)
    print('ANATOMICAL_V2_RESEARCH',json.dumps(report))
    if nonmanifold or len(seen)!=len(mesh.vertices):raise RuntimeError('research cage invalid')
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    generate(args[args.index('--out')+1] if '--out' in args else '/tmp/dev2-anatomical-v2')
