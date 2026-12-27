"""Round-trip exported GLB and independently inspect cage, weights and pose."""
import argparse,json,sys
from pathlib import Path
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def intersections(obj):
    v=[v.co.copy() for v in obj.data.vertices];p=[tuple(f.vertices) for f in obj.data.polygons]
    tree=BVHTree.FromPolygons(v,p,all_triangles=False)
    pairs={(min(a,b),max(a,b)) for a,b in tree.overlap(tree) if a!=b and not set(p[a]).intersection(p[b])}
    return len(pairs)

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--out",required=True);a=ap.parse_args(sys.argv[sys.argv.index("--")+1:])
    d=Path(a.out).resolve();r={"approved":False,"placementAllowed":False,"publicationAllowed":False}
    bpy.ops.wm.open_mainfile(filepath=str(d/"mannequin_source.blend"))
    body=next(o for o in bpy.data.objects if o.type=="MESH" and o.name.startswith("ContinuousBody"))
    r["source_nonadjacent_overlap_pairs"]=intersections(body)
    r["source_min_polygon_area"]=min(p.area for p in body.data.polygons)
    for lod in range(3):
        bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
        bpy.ops.import_scene.gltf(filepath=str(d/f"mannequin_lod{lod}.glb"))
        body=next(o for o in bpy.data.objects if o.type=="MESH" and o.name.startswith("ContinuousBody"))
        rig=next(o for o in bpy.data.objects if o.type=="ARMATURE")
        err=max(abs(sum(g.weight for g in v.groups)-1) for v in body.data.vertices)
        influences=max(len(v.groups) for v in body.data.vertices)
        assert len(rig.data.bones)==53 and influences<=4 and err<.0001
        keys=list(body.data.shape_keys.key_blocks.keys()) if body.data.shape_keys else []
        if lod<2:assert "corrective_elbow.L" in keys and "shape_nose" in keys
        else:assert not keys
        def evalverts():
            bpy.context.view_layer.update()
            dg=bpy.context.evaluated_depsgraph_get();ev=body.evaluated_get(dg);m=ev.to_mesh()
            coords=[v.co.copy() for v in m.vertices];ev.to_mesh_clear();return coords
        before=evalverts()
        for n,angle in (("forearm.L",-.9),("shin.R",1.05),("upper_arm.R",.35)):
            bone=rig.pose.bones[n];bone.rotation_mode="XYZ";bone.rotation_euler.x=angle
        if keys:body.data.shape_keys.key_blocks["corrective_elbow.L"].value=.65
        after=evalverts();maxdelta=max((p-q).length for p,q in zip(before,after));assert maxdelta>.02
        r[str(lod)]={"roundtrip_bones":len(rig.data.bones),"weight_max_error":err,"max_influences":influences,"morph_targets":max(0,len(keys)-1),"pose_max_displacement_m":maxdelta}
    (d/"roundtrip.json").write_text(json.dumps(r,indent=2));print("ROUNDTRIP",r)
if __name__=="__main__":main()
