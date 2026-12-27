"""Explicit quad control cage research generator, NOT an anatomical acceptance candidate.
No Skin modifier, voxel remesh or ellipsoid assembly. Creates a manifold torso
with extruded arm and neck branches. Legs, face and fingers are not yet built.
"""
import bpy, bmesh, json, os, sys, math
from mathutils import Vector

def generate(out):
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    bm=bmesh.new()
    bmesh.ops.create_cube(bm,size=1)
    bm.verts.ensure_lookup_table()
    # Torso: x width, y depth, z height.
    for v in bm.verts:
        v.co.x*=.54
        v.co.y*=.30
        v.co.z=.58
        v.co.z+=1.20
    bm.normal_update()
    # Face-region extrusions keep a single connected manifold control cage.
    branches=[
        ((1,0,0),[(.12,0,-.03),(.18,0,-.12),(.20,0,-.12)]),
        ((-1,0,0),[(-.12,0,-.03),(-.18,0,-.12),(-.20,0,-.12)]),
        ((0,0,1),[(0,0,.10),(0,0,.12),(0,0,.18)]),
    ]
    for direction,steps in branches:
        bm.normal_update()
        face=max(bm.faces,key=lambda f:f.normal.dot(Vector(direction)))
        # Extrude region; move only newly generated vertices.
        result=bmesh.ops.extrude_face_region(bm,geom=[face])
        newverts=[g for g in result['geom'] if isinstance(g,bmesh.types.BMVert)]
        # New vertices include rim duplicates; old torso vertices stay unchanged.
        for offset in steps:
            for v in newverts:v.co+=Vector(offset)
            # Intermediate ring is extruded from outward-facing cap.
            if offset != steps[-1]:
                bm.normal_update()
                cap=max((f for f in bm.faces if all(v in newverts for v in f.verts)),
                        key=lambda f:f.normal.dot(Vector(direction)),default=None)
                if cap is None:break
                r=bmesh.ops.extrude_face_region(bm,geom=[cap])
                newverts=[g for g in r['geom'] if isinstance(g,bmesh.types.BMVert)]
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
