"""Sample static hair/head interpenetration on the actual saved Blender master."""
import bpy,sys,json
from mathutils.bvhtree import BVHTree
from pathlib import Path
out=Path(sys.argv[sys.argv.index('--')+1]);bpy.ops.wm.open_mainfile(filepath=str(out/'head_master.blend'))
head=bpy.data.objects['skin_continuous'];dg=bpy.context.evaluated_depsgraph_get()
tree=BVHTree.FromObject(head,dg);groups={}
for o in bpy.data.objects:
    k=o.get('master_group','')
    if k not in ['crown','fringe','temple_right','temple_left','side_right','side_left','back_hair','nape','braid_right','braid_left']:continue
    val=groups.setdefault(k,{'samples':0,'inside_over_1mm':0,'max_penetration_m':0.})
    for i in range(0,len(o.data.vertices),max(1,len(o.data.vertices)//100)):
        v=o.data.vertices[i]
        loc,n,idx,dist=tree.find_nearest(v.co)
        if loc is None:continue
        depth=max(0.,-(v.co-loc).dot(n));val['samples']+=1
        if depth>.001:val['inside_over_1mm']+=1
        val['max_penetration_m']=max(val['max_penetration_m'],depth)
(out/'collision_review.json').write_text(json.dumps({'method':'nearest-surface signed normal sample; roots can intentionally intersect; not exact mesh intersection or dynamic validation','groups':groups,'status':'candidate_only'},indent=2))
