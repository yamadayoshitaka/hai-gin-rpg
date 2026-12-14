"""Assembly validation using evaluated Blender geometry in world coordinates."""
import bpy
from mathutils.bvhtree import BVHTree

def tree(obj):
    deps=bpy.context.evaluated_depsgraph_get()
    evaluated=obj.evaluated_get(deps)
    mesh=evaluated.to_mesh()
    try:
        vertices=[evaluated.matrix_world@v.co for v in mesh.vertices]
        polygons=[tuple(p.vertices) for p in mesh.polygons]
        return BVHTree.FromPolygons(vertices,polygons)
    finally:
        evaluated.to_mesh_clear()

def collision(a,b):
    return len(tree(a).overlap(tree(b)))

def inspect(objects, allowed_pairs=()):
    allowed={frozenset(p) for p in allowed_pairs}
    names=sorted(objects)
    trees={n:tree(objects[n]) for n in names}
    report=[]
    for i,a in enumerate(names):
        for b in names[i+1:]:
            count=len(trees[a].overlap(trees[b]))
            if count:
                report.append({"a":a,"b":b,"triangle_pairs":count,
                               "allowed_contact":frozenset((a,b)) in allowed})
    return report

def clear_hair(hair, head, movable_indices, clearance=0.0005,
               max_shift=0.003, iterations=12):
    """Move only explicitly unlocked hair vertices; preserve measured roots."""
    if iterations<1 or not 0<clearance<=max_shift:
        raise ValueError("Invalid clearance")
    hull=tree(head)
    original={i:hair.data.vertices[i].co.copy() for i in movable_indices}
    world=hair.matrix_world
    inverse=world.inverted()
    def penetration():
        depths=[]
        for i in original:
            point=world@hair.data.vertices[i].co
            nearest,normal,_,_=hull.find_nearest(point)
            if nearest is None:
                raise ValueError('Missing head collision surface')
            depths.append(max(0.,-(point-nearest).dot(normal)))
        return {'count':sum(d>1e-6 for d in depths),'max_depth':max(depths,default=0.),'total_depth':sum(depths)}
    before=collision(hair,head)
    depth_before=penetration()
    for iteration in range(iterations):
        moved=0
        for i,start in original.items():
            v=hair.data.vertices[i]
            p=world@v.co
            nearest,normal,_,distance=hull.find_nearest(p)
            if nearest is None:
                continue
            signed=(p-nearest).dot(normal)
            if signed>=clearance:
                continue
            target=nearest+normal*clearance
            origin=world@start
            delta=target-origin
            if delta.length>max_shift:
                target=origin+delta.normalized()*max_shift
            local=inverse@target
            if (local-v.co).length>1e-8:
                v.co=local
                moved+=1
        hair.data.update()
        bpy.context.view_layer.update()
        if not moved:
            break
    after=collision(hair,head)
    depth_after=penetration()
    if after>before or depth_after['max_depth']>depth_before['max_depth']+1e-8 or depth_after['total_depth']>depth_before['total_depth']+1e-8:
        for i,start in original.items():
            hair.data.vertices[i].co=start
        hair.data.update()
        bpy.context.view_layer.update()
        after=collision(hair,head)
        depth_after=penetration()
    return {"before":before,"after":after,"iterations":iteration+1,
            "clearance":clearance,"max_shift":max_shift,"penetration_before":depth_before,"penetration_after":depth_after}

def assemble(objects, hair_names, movable, allowed_pairs=()):
    bpy.context.view_layer.update()
    before=inspect(objects,allowed_pairs)
    corrections={}
    for name in hair_names:
        corrections[name]=clear_hair(objects[name],objects["head"],movable[name])
    after=inspect(objects,allowed_pairs)
    return {"before":before,"after":after,"corrections":corrections,
            "intersection_gate":not any(not r["allowed_contact"] for r in after) and all(r["penetration_after"]["count"]==0 for r in corrections.values())}
