"""Universal DEV2 GLB candidate repair. Never auto-approve or modify source."""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
import bmesh

def run(source, output):
    source, output = Path(source).resolve(), Path(output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    report = {"source": source.name, "status": "failed", "photorealApproved": False,
              "placementAllowed": False, "publicationAllowed": False, "objects": []}
    try:
        bpy.ops.object.select_all(action="SELECT")
        bpy.ops.object.delete(use_global=False)
        bpy.ops.import_scene.gltf(filepath=str(source))
        meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
        if not meshes:
            raise ValueError("NO_MESH")
        for obj in meshes:
            mesh = obj.data
            before = len(mesh.polygons)
            invalid = sum(1 for v in mesh.vertices if not all(math.isfinite(c) for c in v.co))
            if invalid:
                raise ValueError(f"NONFINITE_VERTICES: {obj.name}: {invalid}")
            # Correct inconsistent face winding without altering silhouette or UVs.
            bm = bmesh.new()
            bm.from_mesh(mesh)
            bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
            bm.to_mesh(mesh)
            bm.free()
            mesh.update()
            report["objects"].append({"name": obj.name, "trianglesBefore": sum(max(0,len(p.vertices)-2) for p in mesh.polygons),
                                      "facesBefore": before, "facesAfter": len(mesh.polygons),
                                      "materials": [m.name if m else None for m in mesh.materials]})
        candidate = output / "candidate.glb"
        bpy.ops.export_scene.gltf(filepath=str(candidate), export_format="GLB")
        report["candidate"] = candidate.name
        report["status"] = "candidate_needs_visual_review"
        report["nextStep"] = "Render multiple views, review PBR/UV/silhouette/LOD, then manually approve in object registry."
    except Exception as exc:
        report["error"] = str(exc)
        raise
    finally:
        (output / "quality-review.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("source")
    p.add_argument("output")
    a = p.parse_args(args)
    run(a.source, a.output)
