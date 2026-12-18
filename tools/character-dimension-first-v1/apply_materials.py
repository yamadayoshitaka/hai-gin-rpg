"""blender -b fitted.blend -P apply_materials.py -- input.json textured.blend
materials: [{id,base_color,roughness,metallic,textures:{base_color,normal,roughness,metallic}}]
surfaces: [{object,material,uv_loops:[[u,v],...]}]
Texture paths are relative to input JSON. UVs follow Blender polygon loop order.
"""
import bpy
import json
import math
import sys
from pathlib import Path

def scalar(v):
    if type(v) not in (int,float) or not math.isfinite(v) or not 0<=v<=1:
        raise ValueError("Invalid material scalar")
    return v

def apply(data,root):
    if bpy.context.scene.get("character_id")!=data["characterId"]:
        raise ValueError("Character mismatch")
    materials={}
    for spec in data["materials"]:
        key=spec["id"]
        if key in materials:
            raise ValueError("Duplicate material")
        color=spec["base_color"]
        if len(color)!=4:
            raise ValueError("Expected RGBA")
        mat=bpy.data.materials.new(key)
        mat.use_nodes=True
        nodes=mat.node_tree.nodes
        links=mat.node_tree.links
        shader=nodes.get("Principled BSDF")
        shader.inputs["Base Color"].default_value=[scalar(v) for v in color]
        shader.inputs["Roughness"].default_value=scalar(spec["roughness"])
        shader.inputs["Metallic"].default_value=scalar(spec["metallic"])
        for kind,rel in spec.get("textures",{}).items():
            if kind not in ("base_color","normal","roughness","metallic"):
                raise ValueError("Unknown texture channel")
            path=(root/rel).resolve()
            if not path.is_relative_to(root) or not path.is_file():
                raise ValueError("Missing or invalid texture path")
            image=bpy.data.images.load(str(path),check_existing=False)
            image.colorspace_settings.name="sRGB" if kind=="base_color" else "Non-Color"
            image.pack()
            node=nodes.new("ShaderNodeTexImage")
            node.image=image
            if kind=="normal":
                normal=nodes.new("ShaderNodeNormalMap")
                links.new(node.outputs["Color"],normal.inputs["Color"])
                links.new(normal.outputs["Normal"],shader.inputs["Normal"])
            else:
                socket={"base_color":"Base Color","roughness":"Roughness","metallic":"Metallic"}[kind]
                links.new(node.outputs["Color"],shader.inputs[socket])
        materials[key]=mat
    seen=set()
    for surface in data["surfaces"]:
        name=surface["object"]
        obj=bpy.data.objects[name]
        if name in seen or obj.type!="MESH":
            raise ValueError("Invalid surface")
        seen.add(name)
        uv=surface["uv_loops"]
        if len(uv)!=len(obj.data.loops):
            raise ValueError("UV loop count mismatch: "+name)
        layer=obj.data.uv_layers.new(name="DesignUV")
        obj.data.uv_layers.active=layer
        layer.active_render=True
        for i,p in enumerate(uv):
            if len(p)!=2 or any(type(v) not in (int,float) or not math.isfinite(v) for v in p):
                raise ValueError("Invalid UV")
            layer.data[i].uv=p
        obj.data.materials.clear()
        obj.data.materials.append(materials[surface["material"]])
        for poly in obj.data.polygons:
            poly.material_index=0
    expected={o.name for o in bpy.context.scene.objects if o.type=="MESH"}
    if seen!=expected:
        raise ValueError("Incomplete material coverage")

if __name__=="__main__":
    source,target=sys.argv[sys.argv.index("--")+1:]
    source=Path(source).resolve()
    apply(json.loads(source.read_text(encoding="utf-8")),source.parent)
    Path(target).parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(target).resolve()))
