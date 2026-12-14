"""Sample evaluated hair and head meshes during expression and sway playback."""
import bpy,json
from pathlib import Path
from mathutils.bvhtree import BVHTree

def inspect(head,parts,root):
    scene=bpy.context.scene; original=(scene.frame_current,scene.frame_subframe)
    parts=list(parts)
    frames=[i/4 for i in range(scene.frame_start*4,scene.frame_end*4+1)]; records=[]
    if not parts: raise ValueError('No hair parts for animated collision audit')
    try:
        for frame in frames:
            scene.frame_set(int(frame),subframe=frame-int(frame))
            deps=bpy.context.evaluated_depsgraph_get()
            tree=BVHTree.FromObject(head,deps)
            for obj in parts:
                ev=obj.evaluated_get(deps); mesh=ev.to_mesh()
                try:
                    transform=head.evaluated_get(deps).matrix_world.inverted()@ev.matrix_world
                    count=0; worst=0.
                    for v in mesh.vertices:
                        p=transform@v.co
                        hit,n,_,_=tree.find_nearest(p)
                        if hit is None: raise ValueError('Head collision surface unavailable')
                        depth=-(p-hit).dot(n)
                        if depth>.0005: count+=1; worst=max(worst,depth)
                    records.append({"frame":frame,"part":obj.name,"penetrating_vertices":count,"max_depth":worst,"vertices":len(mesh.vertices)})
                finally: ev.to_mesh_clear()
    finally: scene.frame_set(original[0],subframe=original[1])
    result={"frames":list(frames),"records":records,"sampled_pass":bool(records) and not any(r["penetrating_vertices"] for r in records),"all_integer_frames_checked":True,"subframe_step":0.25,"continuous_collision_verified":False}
    out=Path(root)/"hair_measurement"; out.mkdir(parents=True,exist_ok=True)
    (out/"animated_collision.json").write_text(json.dumps(result,indent=2))
    return result
