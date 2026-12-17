"""Structural GLB candidate audit. Blender headless; no likeness or collision claims."""
import bpy,bmesh,json,sys,math
from pathlib import Path
def audit(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path))
    counts={"meshes":0,"triangles":0,"nonfinite_vertices":0,"degenerate_faces":0,"boundary_edges":0,"nonmanifold_edges":0}
    for obj in bpy.context.scene.objects:
        if obj.type!="MESH": continue
        counts["meshes"]+=1
        mesh=obj.data;mesh.calc_loop_triangles();counts["triangles"]+=len(mesh.loop_triangles)
        counts["nonfinite_vertices"]+=sum(not all(math.isfinite(x) for x in obj.matrix_world@v.co) for v in mesh.vertices)
        bm=bmesh.new()
        try:
            bm.from_mesh(mesh)
            counts["degenerate_faces"]+=sum(f.calc_area()<=1e-12 for f in bm.faces)
            counts["boundary_edges"]+=sum(e.is_boundary for e in bm.edges)
            counts["nonmanifold_edges"]+=sum(len(e.link_faces)>2 or len(e.link_faces)==0 for e in bm.edges)
        finally: bm.free()
    passed=counts["triangles"]>0 and not any(counts[k] for k in ("nonfinite_vertices","degenerate_faces","nonmanifold_edges"))
    return {"status":"candidate" if passed else "rejected","structural_pass":passed,"counts":counts,"boundary_review_required":counts["boundary_edges"]>0,"likeness_verified":False,"collision_verified":False,"device_verified":False,"auto_approve":False}
if __name__=="__main__":
    src,out=map(Path,sys.argv[sys.argv.index("--")+1:]);result=audit(src);out.write_text(json.dumps(result,indent=2))
    if not result["structural_pass"]: raise RuntimeError("structural gate failed")
