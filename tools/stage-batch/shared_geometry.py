"""Shared Blender geometry and architectural finishing helpers."""
import math
import bpy

def sculpt_ellipsoid(name,loc,scale,g,group):
    import bmesh
    mesh=bpy.data.meshes.new(name)
    bm=bmesh.new()
    bmesh.ops.create_uvsphere(bm,u_segments=16,v_segments=10,radius=1)
    bm.to_mesh(mesh);bm.free()
    o=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(o)
    o.parent=g;o.location=loc;o.scale=scale;o["damage_group"]=group
    for p in o.data.polygons:p.use_smooth=True
    return o
def curved_petal(name,x,y,z,a,g,group):
    verts=[]
    for t in (0,.25,.5,.75,1):
        width=.039*math.sin(math.pi*t)+.003
        for u in (-1,0,1):
            radial=.025+.105*t
            verts.append((radial*math.cos(a)-u*width*math.sin(a),radial*math.sin(a)+u*width*math.cos(a),.035*t*t+.012*u*u))
    faces=[(j*3+k,j*3+k+1,(j+1)*3+k+1,(j+1)*3+k) for j in range(4) for k in range(2)]
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.update()
    ob=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(ob);ob.parent=g;ob.location=(x,y,z);ob["damage_group"]=group
    for p in mesh.polygons:p.use_smooth=True
    mod=ob.modifiers.new("Petal thickness","SOLIDIFY");mod.thickness=.003
    return ob

def finish_architecture(objects):
    for ob in objects:
        if ob.type!="MESH":continue
        if not ob.name.startswith(("stone_facade","stone_column","stone_grand_arch","stone_gate","stone_bench","stone_roof_planter")):continue
        if len(ob.data.polygons)>2000:continue
        mod=ob.modifiers.new("Architectural edge finish","BEVEL");mod.width=.035;mod.segments=2;mod.limit_method="ANGLE"
        ob.modifiers.new("Architectural normals","WEIGHTED_NORMAL")


def finish_furniture(objects):
    for ob in objects:
        if ob.type!="MESH":continue
        if ob.name.startswith(("wood_table","wood_throne","wood_chair","wood_armchair","wood_drawer","wood_storage_chest","wood_royal_bed","wood_guest_bed","wood_bookcase","wood_wardrobe")):
            mod=ob.modifiers.new("Furniture edge craftsmanship","BEVEL")
            mod.width=.025;mod.segments=2;mod.limit_method="ANGLE"
            norm=ob.modifiers.new("Furniture weighted normals","WEIGHTED_NORMAL")
            ob["collision_shape"]="mesh"
