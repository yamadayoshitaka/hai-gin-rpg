import bpy
from mathutils import Vector
def bounds(o):
    v=[o.matrix_world@Vector(c) for c in o.bound_box]
    return ([min(p[i] for p in v) for i in range(3)],[max(p[i] for p in v) for i in range(3)])
def overlap(a,b):
    return all(min(a[1][i],b[1][i])-max(a[0][i],b[0][i])>.025 for i in range(3))
def resolve():
    bpy.context.view_layer.update()
    meshes=[o for o in bpy.context.scene.objects if o.type=="MESH"]
    walls=[o for o in meshes if o.name.startswith(("wall_","stone_room_partition","wood_room_partition","stone_tower"))]
    stairs=[o for o in meshes if o.name.startswith(("wood_stair_step","wood_stair_handrail"))]
    fixed=[(o,bounds(o)) for o in walls+stairs]
    report={"relocated":[],"unresolved":[]}
    for o in meshes:
        if not o.name.startswith(("wood_service_counter","wood_storage_chest","wood_display_cabinet","wood_wardrobe","wood_guard_table","wood_writing_desk")):continue
        original=o.location.copy()
        for dx,dy in [(0,0)]+[(x*.25,y*.25) for x in range(-8,9) for y in range(-8,9)]:
            o.location=original+Vector((dx,dy,0));bpy.context.view_layer.update()
            box=bounds(o)
            if not any(overlap(box,q) for _,q in fixed):
                fixed.append((o,box))
                if dx or dy:report["relocated"].append({"object":o.name,"offset":[dx,dy]})
                break
        else:
            o.location=original;report["unresolved"].append(o.name)
    for o in stairs:
        for wall in walls:
            if overlap(bounds(o),bounds(wall)):report["unresolved"].append([o.name,wall.name])
    return report
