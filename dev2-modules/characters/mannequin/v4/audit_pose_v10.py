"""Read actual compact exported GLB in Blender, exercise rig with synthetic poses.
No animation clips are created or approved. Compare triangle collapse/nonfinite
under static small-angle diagnostic poses; no global collision claim.
"""
import bpy, argparse, json, sys, math
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('report');a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(Path(a.source).resolve()))
rig=next(o for o in bpy.data.objects if o.type=='ARMATURE')
objects=[o for o in bpy.data.objects if o.type=='MESH']
def snapshot():
    dg=bpy.context.evaluated_depsgraph_get();result={}
    for o in objects:
        e=o.evaluated_get(dg);m=e.to_mesh();m.calc_loop_triangles()
        v=np.empty(len(m.vertices)*3,np.float32);m.vertices.foreach_get('co',v);v=v.reshape(-1,3)
        t=np.array([list(q.vertices) for q in m.loop_triangles])
        e.to_mesh_clear()
        q=v[t];areas=np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1)
        result[o.name]=(v,areas)
    return result
base=snapshot();poses={
 'head_neck':{'neck':(7,0,0),'head':(0,12,5)},
 'face_jaw_eyes':{'jaw':(5,0,0),'eye.L':(0,5,0),'eye.R':(0,5,0)},
 'upper_lower_limb':{'upper_arm.L':(0,0,18),'upper_arm.R':(0,0,-18),'forearm.L':(0,12,0),'thigh.L':(12,0,0),'shin.L':(-12,0,0)}}
out={}
for name,bones in poses.items():
    for b in rig.pose.bones:
        b.rotation_mode='XYZ';b.rotation_euler=(0,0,0)
    for k,d in bones.items():
        if k not in rig.pose.bones:raise ValueError(k)
        rig.pose.bones[k].rotation_euler=tuple(math.radians(x) for x in d)
    bpy.context.view_layer.update();new=snapshot()
    rows={};nonfinite=0;collapsed=0
    for n,(v,area) in new.items():
        old,area0=base[n]
        assert v.shape==old.shape and area.shape==area0.shape
        invalid=int(np.count_nonzero(~np.isfinite(v)));ok=area0>5e-11
        ratio=float(np.min(area[ok]/area0[ok])) if ok.any() else 1.
        c=int(np.count_nonzero((area<5e-11)&ok));nonfinite+=invalid;collapsed+=c
        motion=float(np.linalg.norm(v-old,axis=1).max()*1000)
        if motion>.0001:rows[n]={'movement_max_mm':motion,'min_area_ratio':ratio,'new_collapsed_triangles':c,'nonfinite_coordinates':invalid}
    out[name]={'bones_degrees':bones,'nonfinite_coordinates':nonfinite,'new_collapsed_triangles':collapsed,'affected_meshes':rows}
r={'source':Path(a.source).name,'bones':len(rig.pose.bones),'meshes':len(objects),'poses':out,'approved':False,
   'scope':'Blender import and synthetic pose only; not action master playback, animation, contact or Pixel 8a runtime'}
Path(a.report).write_text(json.dumps(r,indent=2));print(json.dumps({k:{'new_collapsed':v['new_collapsed_triangles'],'nonfinite':v['nonfinite_coordinates']} for k,v in out.items()}))
