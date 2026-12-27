"""Merge primitive mannequin parts into one continuous anatomical proxy surface.
This is a smooth engineering proxy, not a photoreal human scan.
Blender-only module; retain a canonical humanoid rig for interchangeable shapes.
"""
import bpy
from mathutils import Vector

def smooth_connected_body(rig,lod):
    parts=[o for o in bpy.context.scene.objects if o.type=="MESH" and o.parent==rig]
    if not parts:raise ValueError("no mannequin body parts")
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        o.select_set(True)
        for mod in list(o.modifiers):
            if mod.type=="ARMATURE":o.modifiers.remove(mod)
        o.parent=None
    bpy.context.view_layer.objects.active=parts[0]
    bpy.ops.object.join()
    body=bpy.context.object
    body.name="ContinuousHumanoidSkin"
    # Voxel remesh merges overlapping anatomical masses and removes disconnected
    # intersections. This is deliberately an LOD-dependent engineering surface.
    body.data.remesh_voxel_size={0:.016,1:.026,2:.043}[lod]
    bpy.ops.object.voxel_remesh()
    if len(body.data.vertices)<100:raise ValueError("voxel remesh unexpectedly empty")
    bones=[b for b in rig.data.bones if b.name not in ("root",)]
    groups={b.name:body.vertex_groups.new(name=b.name) for b in bones}
    # Smooth influence from the nearest bone segments. Use 4 influences maximum
    # to limit mobile skinning costs. Bone coordinates are in rig-local space.
    segments=[]
    for b in bones:
        segments.append((b.name,b.head_local.copy(),b.tail_local.copy()))
    for v in body.data.vertices:
        p=v.co
        nearest=[]
        for name,a,z in segments:
            ab=z-a
            t=max(0.0,min(1.0,(p-a).dot(ab)/max(ab.length_squared,1e-9)))
            distance=(p-(a+t*ab)).length
            nearest.append((distance,name))
        nearest.sort()
        selected=nearest[:4]
        weights=[1.0/max(d,.015)**4 for d,_ in selected]
        total=sum(weights)
        for (d,name),w in zip(selected,weights):
            groups[name].add([v.index],w/total,"REPLACE")
    for poly in body.data.polygons:poly.use_smooth=True
    mod=body.modifiers.new("HumanoidArmature","ARMATURE")
    mod.object=rig
    body.parent=rig
    return {"surface":"continuous_voxel_proxy","vertices":len(body.data.vertices),
            "triangles":sum(len(p.vertices)-2 for p in body.data.polygons),
            "skin_influences_max":4,"photoreal_approved":False}
