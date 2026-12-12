"""Build independently measured anatomical parts in Blender."""
import bpy
import bmesh
import numpy as np
from geometry import carve, surface

REQUIRED=("head","neck","ear_left","ear_right","eye_left","eye_right",
          "lid_left","lid_right","nose","lips","mouth","brow_left","brow_right",
          "lash_left","lash_right")

def build_parts(measurements, resolution=128):
    missing=set(REQUIRED)-set(measurements)
    if missing:
        raise ValueError("Missing anatomical measurements: "+", ".join(sorted(missing)))
    objects={}
    for name in REQUIRED:
        item=measurements[name]
        views=item["views"]
        if len(views)<2:
            raise ValueError("Insufficient calibrated views: "+name)
        matrices=[np.asarray(v["projection"],dtype=np.float32) for v in views]
        if any(m.shape!=(2,4) for m in matrices):
            raise ValueError("Invalid projection: "+name)
        if np.linalg.matrix_rank(np.concatenate([m[:,:3] for m in matrices]))<3:
            raise ValueError("Degenerate view calibration: "+name)
        occupancy,axes=carve([(v["mask"],m) for v,m in zip(views,matrices)],
                             item["bounds"],resolution)
        objects[name]=surface(name,occupancy,axes)
    return objects

def weld_and_check(obj, tolerance=0.00001):
    bm=bmesh.new()
    try:
        bm.from_mesh(obj.data)
        before=len(bm.verts)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=tolerance)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        result={"merged":before-len(bm.verts),
                "boundary_edges":sum(e.is_boundary for e in bm.edges),
                "nonmanifold_edges":sum(not e.is_manifold for e in bm.edges)}
        bm.to_mesh(obj.data)
        obj.data.update()
        return result
    finally:
        bm.free()

def join_head_neck(head,neck,tolerance=0.00001):
    # Boolean union rather than leaving overlapping closed shells.
    bpy.context.view_layer.objects.active=head
    modifier=head.modifiers.new("Neck union","BOOLEAN")
    modifier.operation="UNION"
    modifier.solver="EXACT"
    modifier.object=neck
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    audit=weld_and_check(head,tolerance)
    if audit["nonmanifold_edges"]:
        raise ValueError("Head-neck union is not manifold")
    bpy.data.objects.remove(neck,do_unlink=True)
    return audit
