"""Independent GLB round-trip check; does not confer quality/placement approval."""
import bpy,sys,json,math
from pathlib import Path
import numpy as np
args=sys.argv[sys.argv.index('--')+1:];p=Path(args[0]);out=Path(args[1])
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False);bpy.ops.import_scene.gltf(filepath=str(p))
arm=[x for x in bpy.data.objects if x.type=='ARMATURE'];assert len(arm)==1 and len(arm[0].data.bones)==163
body=next(x for x in bpy.data.objects if x.type=='MESH' and x.name.startswith('ContinuousBody'))
assert len(body.data.vertices)>0
skinned=[o for o in bpy.data.objects if o.type=='MESH' and any(m.type=='ARMATURE' for m in o.modifiers)]
assert skinned
err=max(abs(sum(g.weight for g in v.groups)-1) for o in skinned for v in o.data.vertices);mx=max(len(v.groups) for o in skinned for v in o.data.vertices);assert err<1e-5 and mx<=4
keys=body.data.shape_keys.key_blocks if body.data.shape_keys else []
morph_names=[x.name for x in keys if x.name!='Basis']
checks={}
if morph_names:
 basis=np.array([x.co[:] for x in keys[0].data])
 for tag in ('nose-','mouth-','l-eye-','r-eye-','l-ear-','r-ear-','cheek','expr-'):
  cand=next(n for n in morph_names if tag in n);diff=np.array([x.co[:] for x in keys[cand].data])-basis;maximum=float(np.linalg.norm(diff,axis=1).max());assert maximum>1e-6;checks[cand]=maximum
print(json.dumps({'passed':True,'bones':len(arm[0].data.bones),'skinned_meshes':len(skinned),'max_influences':mx,'weight_error':err,'morph_count':len(morph_names),'nonzero_tested_morph_displacement_m':checks,'approved':False},indent=2))
out.write_text(json.dumps({'passed':True,'bones':163,'skinned_meshes':len(skinned),'max_influences':mx,'weight_error':err,'morph_count':len(morph_names),'nonzero_tested_morph_displacement_m':checks,'approved':False},indent=2))
