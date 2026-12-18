"""blender -b textured.blend -P export_glb.py -- input.json report.json output.glb
Export only after regression pass. Preserve geometry, UVs and skin weights.
Budgets are explicit; reject excess instead of silently degrading quality.
"""
import bpy
import json
import sys
import hashlib
from pathlib import Path

def main(source,report,target):
    data=json.loads(Path(source).read_text(encoding="utf-8"))
    audit=json.loads(Path(report).read_text(encoding="utf-8"))
    if bpy.context.scene.get("character_id")!=data["characterId"]:
        raise ValueError("Character mismatch")
    views=audit["views"]
    if audit.get("passed") is not True or not {"front","back","left","right"}.issubset({v["id"] for v in views}) or not all(v.get("passed") is True for v in views):
        raise ValueError("Regression gate failed")
    budget=data["export_budget"]
    for key in ("max_triangles","max_texture_edge","max_glb_bytes"):
        if type(budget[key]) is not int or budget[key]<=0:
            raise ValueError("Invalid budget: "+key)
    deps=bpy.context.evaluated_depsgraph_get()
    triangles=0
    for obj in bpy.context.scene.objects:
        if obj.type=="MESH":
            evaluated=obj.evaluated_get(deps)
            mesh=evaluated.to_mesh()
            try:
                mesh.calc_loop_triangles()
                triangles+=len(mesh.loop_triangles)
            finally:
                evaluated.to_mesh_clear()
    if triangles>budget["max_triangles"]:
        raise ValueError("Triangle budget exceeded")
    for im in bpy.data.images:
        if im.users and im.type!="RENDER_RESULT" and max(im.size)>budget["max_texture_edge"]:
            raise ValueError("Texture budget exceeded: "+im.name)
    target=Path(target).resolve()
    if target.suffix.lower()!=".glb":
        raise ValueError("Expected GLB target")
    target.parent.mkdir(parents=True,exist_ok=True)
    temp=target.with_name(target.stem+".pending.glb")
    try:
        result=bpy.ops.export_scene.gltf(filepath=str(temp),export_format="GLB",export_texcoords=True,export_normals=True,export_skins=True,export_animations=True)
        if "FINISHED" not in result or not temp.is_file():
            raise ValueError("Export failed")
        if temp.stat().st_size>budget["max_glb_bytes"]:
            raise ValueError("GLB size budget exceeded")
        digest=hashlib.sha256(temp.read_bytes()).hexdigest()
        temp.replace(target)
        target.with_suffix(".export.json").write_text(json.dumps({"characterId":data["characterId"],"triangles":triangles,"bytes":target.stat().st_size,"sha256":digest,"regression_report_sha256":hashlib.sha256(Path(report).read_bytes()).hexdigest()},indent=2),encoding="utf-8")
    finally:
        if temp.exists():
            temp.unlink()

if __name__=="__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
