import bpy,sys,json,math,shutil
from pathlib import Path
from mathutils import Vector
import numpy as np
p,q=map(Path,sys.argv[sys.argv.index('--')+1:]);p=p.resolve();q=q.resolve()
req=json.loads((p/'request.json').read_text())
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
def imp(file):
    prior=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(file));return [o for o in bpy.data.objects if o not in prior]
def export(obs,file):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:o.select_set(True)
    bpy.context.view_layer.objects.active=obs[0];bpy.ops.export_scene.gltf(filepath=str(file),export_format='GLB',use_selection=True,export_animations=True,export_morph=True)
def meshobs(obs):return [o for o in obs if o.type=='MESH']
head=imp(p/'head.glb') if (p/'head.glb').exists() else []
hair=[]
if (q/'hair.glb').exists():hair=imp(q/'hair.glb');method='P620 independent hair fit'
elif req['type']=='seed' and (p/'legacy-hair.glb').exists():hair=imp(p/'legacy-hair.glb');method='P623 registered historical hair baseline; no new hair reconstruction'
else:
    data=np.load(q/'hull.npz'); mesh=bpy.data.meshes.new('four-view-proposal');mesh.from_pydata(data['vertices'].tolist(),[],data['faces'].tolist());mesh.update()
    ob=bpy.data.objects.new(mesh.name,mesh);bpy.context.collection.objects.link(ob);hair=[ob];method='unrigged four-view silhouette research candidate'
    for poly in mesh.polygons:poly.use_smooth=True
    # sample original directional color on the hull; not a UV-reconstructed identity texture
    attr=mesh.color_attributes.new(name='ReferenceColor',type='FLOAT_COLOR',domain='POINT')
    stats=json.loads((p/'views.json').read_text());ims={}
    for k in ('front','rear','left','right'):
        im=bpy.data.images.load(str(p/(k+'-color.png')));a=np.empty(72*72*4,dtype=np.float32);im.pixels.foreach_get(a);ims[k]=a.reshape(72,72,4)[::-1]
    for i,v in enumerate(mesh.vertices):
        x,y,z=v.co;k='front' if y<=0 else 'rear';u=x/stats['front']['aspect']+.5
        if k=='rear':u=1-u
        attr.data[i].color=tuple(ims[k][max(0,min(71,int((1-z)*72))),max(0,min(71,int(u*72)))])
    mat=bpy.data.materials.new('Directional reference color');mat.use_nodes=True;n=mat.node_tree.nodes.new('ShaderNodeVertexColor');n.layer_name='ReferenceColor';mat.node_tree.links.new(n.outputs['Color'],mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color']);mesh.materials.append(mat)
    if head: # don't overlap an uncalibrated hull with registered head
        for o in head:bpy.data.objects.remove(o,do_unlink=True)
        head=[]
obs=head+hair;assert meshobs(obs)
# Preserve genuine imported shapes; do not create dummy keys.
keys={}
for o in meshobs(obs):
    if o.data.shape_keys:
        basis=o.data.shape_keys.key_blocks[0]
        for key in list(o.data.shape_keys.key_blocks)[1:]:
            move=max(((a.co-b.co).length for a,b in zip(key.data,basis.data)),default=0)
            if move>1e-6:keys[key.name]=max(keys.get(key.name,0),move)
export(obs,q/'candidate.glb')
tris=sum(sum(len(f.vertices)-2 for f in o.data.polygons) for o in meshobs(obs))
# Independent head and original hair parts remain available; existing source is copied byte-for-byte.
if (p/'head.glb').exists() and not (q/'head.glb').exists():shutil.copyfile(p/'head.glb',q/'head.glb')
parts=[o.name for o in meshobs(head)]
audit={'method':method,'nonzero_morph_targets':sorted(keys),'morph_count':len(keys),'target':52,'triangles':tris,'size_bytes':(q/'candidate.glb').stat().st_size,'armature_count':sum(o.type=='ARMATURE' for o in obs),'head_meshes':parts,'candidate_only':True,'game_release_approved':False,'unmet':['identity-accurate independent face reconstruction','52 anatomical expressions unless verified','full-body rig/retargeting','ten-direction ground truth','Pixel 8a measured FPS','Lucia combat-action compatibility','hair physics','gaze/blink/lip-sync animation verification','local LLM']}
assert tris>0 and all(math.isfinite(x) for o in meshobs(obs) for v in o.data.vertices for x in v.co)
(q/'character-audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)); print('P621',audit)
