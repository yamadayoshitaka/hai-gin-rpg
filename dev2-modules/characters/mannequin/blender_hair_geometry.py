"""Generate independently adjustable hair-strand ribbon geometry from shared part IR.
Requires Blender. Creates actual curl/length/width/taper geometry, not metadata alone.
"""
import math
import bpy
from mathutils import Vector
from blender_part_converter import apply_part

def make_hair_ribbon(part,steps=24):
    if part["kind"]!="hair":raise ValueError("hair part required")
    if steps<4:raise ValueError("steps must be >=4")
    length=.20*part["scale"][2]
    width=.035*part["scale"][0]
    curl=part["curl"]
    taper=part["taper"]
    sweep=math.radians(part["rotation"][2])
    curvature=part["curvature"]
    verts=[];faces=[];uv=[]
    # Mesh vertices are in local coordinates. The anchor is applied by converter.
    for i in range(steps+1):
        t=i/steps
        angle=sweep+curl*t*math.pi*3
        radius=curl*.026*t
        x=radius*math.sin(angle)+curvature[0]*t*t*.08
        y=radius*(1-math.cos(angle))+curvature[1]*t*t*.08
        z=-length*t+curvature[2]*t*t*.06
        w=width*.5*(1-taper*t)
        verts.extend([(x-w,y,z),(x+w,y,z)])
        if i:
            j=2*i
            faces.append((j-2,j-1,j+1,j))
    mesh=bpy.data.meshes.new("hair_mesh_"+part["id"])
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    obj=bpy.data.objects.new("hair_"+part["id"],mesh)
    bpy.context.collection.objects.link(obj)
    apply_part(obj,part)
    # Width and length already incorporated in vertices: avoid double scaling.
    obj.scale=(1,1,1)
    uv_layer=mesh.uv_layers.new(name="RootTipUV")
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            vi=mesh.loops[li].vertex_index
            uv_layer.data[li].uv=((vi%2), (vi//2)/steps)
    mat=obj.data.materials[0]
    nodes=mat.node_tree.nodes
    p=nodes.get("Principled BSDF")
    tex=nodes.new("ShaderNodeTexCoord")
    sep=nodes.new("ShaderNodeSeparateXYZ")
    mix=nodes.new("ShaderNodeValToRGB")
    mix.color_ramp.elements[0].color=tuple(p.inputs["Base Color"].default_value)
    from blender_part_converter import rgba
    mix.color_ramp.elements[1].color=rgba(part["color_tip"])
    mat.node_tree.links.new(tex.outputs["UV"],sep.inputs["Vector"])
    mat.node_tree.links.new(sep.outputs["Y"],mix.inputs["Fac"])
    mat.node_tree.links.new(mix.outputs["Color"],p.inputs["Base Color"])
    obj["dev2_geometry_generated"]=True
    return obj

def create_hair_from_ir(ir):
    if ir.get("schema")!="dev2.image_mesh_fit.v1":raise ValueError("unsupported schema")
    return [make_hair_ribbon(p) for p in ir["parts"] if p["kind"]=="hair" and p["geometry_profile"] in ("strand_ribbon","strand_cards")]
