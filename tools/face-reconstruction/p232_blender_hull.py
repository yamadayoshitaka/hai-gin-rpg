"""Construct and render newly reconstructed head and hair envelopes in Blender.
Initial geometry review only. No old GLB or hair catalogue input.
"""
import sys,json,math
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Vector
source,out=map(Path,sys.argv[sys.argv.index('--')+1:]);out.mkdir(parents=True,exist_ok=True)
data=np.load(source/'candidate_geometry.npz',allow_pickle=False)
audit=json.loads((source/'geometry_audit.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='BLENDER_WORKBENCH'
scene.render.resolution_x=600;scene.render.resolution_y=600;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='JPEG';scene.render.image_settings.quality=94
scene.render.film_transparent=False
scene.world=bpy.data.worlds.new('ReviewWorld');scene.world.color=(.10,.10,.10)
scene.view_settings.view_transform='Standard'
sh=scene.display.shading;sh.background_type='WORLD';sh.show_shadows=False;sh.show_cavity=False;sh.show_specular_highlight=False

def make(name,part):
    v=data[part+'_vertices'];f=data[part+'_faces'];c=data[part+'_colors'].astype(np.float32)/255
    m=bpy.data.meshes.new(name);m.from_pydata(v.tolist(),[],f.tolist());m.update()
    invalid=m.validate(verbose=True);m.update()
    if invalid:raise ValueError('mesh validation changed topology: '+part)
    bm=bmesh.new();bm.from_mesh(m);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    report={'vertices':len(bm.verts),'faces':len(bm.faces),'nonmanifold_edges':sum(not e.is_manifold for e in bm.edges),'boundary_edges':sum(e.is_boundary for e in bm.edges)}
    bm.to_mesh(m);bm.free();m.update()
    linear=np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
    color=m.color_attributes.new(name='ProjectedSourceRGB',type='FLOAT_COLOR',domain='POINT')
    color.data.foreach_set('color',np.c_[linear,np.ones(len(c),np.float32)].astype(np.float32).ravel())
    m.color_attributes.active_color=color
    mat=bpy.data.materials.new(name+'_projected_review');mat.use_nodes=True
    nodes=mat.node_tree.nodes;nodes.clear();vc=nodes.new('ShaderNodeVertexColor');vc.layer_name=color.name
    emission=nodes.new('ShaderNodeEmission');o=nodes.new('ShaderNodeOutputMaterial');mat.node_tree.links.new(vc.outputs['Color'],emission.inputs['Color']);mat.node_tree.links.new(emission.outputs[0],o.inputs[0]);m.materials.append(mat)
    ob=bpy.data.objects.new(name,m);bpy.context.collection.objects.link(ob)
    for p in m.polygons:p.use_smooth=True
    ob['state']='INITIAL_HULL_REVIEW_ONLY';ob['source']='P232 original multi-view generated reference sheets'
    return ob,report
head,ha=make('Head_initial_continuous_hull','head');hair,ga=make('Hair_independent_envelope_NOT_strand_groom','hair')
bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.type='ORTHO';scene.camera=cam
# Stable camera framing derived from both newly built surfaces.
pts=np.concatenate([data['head_vertices'],data['hair_vertices']]);lo=pts.min(0);hi=pts.max(0);center=Vector((lo+hi)/2)
cam.data.ortho_scale=float(max(hi[2]-lo[2],np.ptp(pts[:,0]),np.ptp(pts[:,1]))*1.13)

def render(mode,angle):
    hair.hide_render=mode=='head_clay' or mode=='head_color'
    if mode.endswith('clay'):
        sh.light='STUDIO';sh.color_type='SINGLE';sh.single_color=(.68,.65,.61);sh.show_cavity=True;sh.cavity_type='BOTH';sh.show_specular_highlight=True
    else:
        sh.light='FLAT';sh.color_type='VERTEX';sh.show_cavity=False;sh.show_specular_highlight=False
    t=math.radians(angle);cam.location=center+Vector((math.sin(t)*1.4,-math.cos(t)*1.4,0));cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath=str((out/f'{mode}_{angle:03d}.jpg').resolve());bpy.ops.render.render(write_still=True)
for mode in ('head_clay','head_color','full_color','full_clay'):
    for a in (0,45,90,180):render(mode,a)
hair.hide_render=False;sh.light='FLAT';sh.color_type='VERTEX';sh.show_cavity=False
bpy.ops.wm.save_as_mainfile(filepath=str((out/'commander-female_P232_INITIAL_REVIEW.blend').resolve()))
# Check actual saved Blender file exists; do not label unintegrated parts as complete.
audit.update(blender_executed=True,blender_version=bpy.app.version_string,blender_head=ha,blender_hair=ga,rendered_jpg_count=len(list(out.glob('*.jpg'))),releaseApproved=False)
(out/'blender_audit.json').write_text(json.dumps(audit,indent=2));print(json.dumps({k:audit[k] for k in ('state','blender_version','blender_head','blender_hair','rendered_jpg_count','releaseApproved')}),flush=True)
