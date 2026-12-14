"""Sample evaluated hair and head meshes during expression and sway playback."""
import bpy,json
from pathlib import Path
from mathutils.bvhtree import BVHTree

def inspect(head,parts,root):
    scene=bpy.context.scene; original=scene.frame_current
    frames=[1,6,12,18,24,25]; records=[]
    try:
        for frame in frames:
            scene.frame_set(frame)
            deps=bpy.context.evaluated_depsgraph_get()
            tree=BVHTree.FromObject(head,deps)
            for obj in parts:
                ev=obj.evaluated_get(deps); mesh=ev.to_mesh()
                try:
                    transform=head.matrix_world.inverted()@obj.matrix_world
                    count=0; worst=0.
                    for v in mesh.vertices:
                        p=transform@v.co
                        hit,n,_,_=tree.find_nearest(p)
                        if hit is None: continue
                        depth=-(p-hit).dot(n)
                        if depth>.0005: count+=1; worst=max(worst,depth)
                    records.append({"frame":frame,"part":obj.name,"penetrating_vertices":count,"max_depth":worst,"vertices":len(mesh.vertices)})
                finally: ev.to_mesh_clear()
    finally: scene.frame_set(original)
    result={"frames":frames,"records":records,"sampled_pass":bool(records) and not any(r["penetrating_vertices"] for r in records),"continuous_collision_verified":False}
    out=Path(root)/"hair_measurement"; out.mkdir(exist_ok=True)
    (out/"animated_collision.json").write_text(json.dumps(result,indent=2))
    return result
