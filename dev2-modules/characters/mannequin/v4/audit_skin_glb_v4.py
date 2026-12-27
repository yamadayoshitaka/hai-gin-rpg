"""Inspect exported GLB skin material and UV/normal integrity.

Blender 4.x: blender -b --python-exit-code 1 -P audit_skin_glb_v4.py -- input.glb report.json
Diagnostic only: never automatically approves photorealism.
"""
import bpy,sys,json,math
from pathlib import Path

def main():
    args=sys.argv[sys.argv.index("--")+1:]
    if len(args)!=2:raise ValueError("Expected GLB and JSON output")
    source,out=map(Path,args)
    if not source.is_file():raise FileNotFoundError(source)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(source))
    bodies=[o for o in bpy.data.objects if o.type=="MESH" and o.name.startswith("ContinuousBody")]
    if len(bodies)!=1:raise ValueError("Expected exactly one ContinuousBody")
    body=bodies[0];mesh=body.data
    if not mesh.uv_layers:raise ValueError("Body has no UV layer")
    if not mesh.materials:raise ValueError("Body has no material")
    uv=mesh.uv_layers.active.data
    bad_uv=sum(1 for item in uv if not all(math.isfinite(float(x)) and -.0001<=x<=1.0001 for x in item.uv))
    bad_normals=sum(1 for poly in mesh.polygons if not all(math.isfinite(float(x)) for x in poly.normal))
    zero_area=sum(1 for poly in mesh.polygons if poly.area<=1e-12)
    materials=[]
    for mat in mesh.materials:
        if mat is None:raise ValueError("Null body material")
        if not mat.use_nodes:raise ValueError("Body material missing PBR nodes")
        textures=[]
        for node in mat.node_tree.nodes:
            if node.type=="TEX_IMAGE":
                im=node.image
                textures.append({"node":node.name,"image":im.name if im else None,
                                 "size":list(im.size) if im else None,
                                 "packed":bool(im and im.packed_file)})
        materials.append({"name":mat.name,"textures":textures,
                          "principled":any(n.type=="BSDF_PRINCIPLED" for n in mat.node_tree.nodes)})
    issues=[]
    if bad_uv:issues.append("Nonfinite or out-of-range UV loops")
    if bad_normals:issues.append("Nonfinite face normals")
    if zero_area:issues.append("Zero-area faces")
    if not any(t["image"] for m in materials for t in m["textures"]):
        issues.append("No skin image texture detected")
    if any(not m["principled"] for m in materials):issues.append("Material without Principled PBR shader")
    report={"source_glb":source.name,"approved":False,"mesh":body.name,
            "vertices":len(mesh.vertices),"polygons":len(mesh.polygons),
            "uv_loops":len(uv),"invalid_uv_loops":bad_uv,
            "invalid_normals":bad_normals,"zero_area_faces":zero_area,
            "materials":materials,"issues":issues,
            "limitations":["Material and UV audit cannot establish whether cheek shading is visually correct",
                           "Manual hair-on/off and albedo-only comparison still required"]}
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(report,indent=2))
    if issues:raise ValueError("GLB skin audit issues: "+", ".join(issues))
    print("GLB skin structural audit PASS; visual realism NOT approved")

if __name__=="__main__":main()
