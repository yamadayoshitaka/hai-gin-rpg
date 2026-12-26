"""Universal DEV2 GLB candidate repair. Never auto-approve or modify source."""
import argparse
import json
import math
import sys
import struct
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

def glb_structure(path):
    """Read glTF JSON metadata without mutating or re-importing geometry."""
    with Path(path).open("rb") as handle:
        header = handle.read(12)
        if len(header) != 12:
            raise ValueError("GLB_HEADER_TRUNCATED")
        magic, version, length = struct.unpack("<4sII", header)
        if magic != b"glTF" or version != 2 or length != Path(path).stat().st_size:
            raise ValueError("INVALID_GLB_HEADER")
        chunk = handle.read(8)
        if len(chunk) != 8:
            raise ValueError("GLB_JSON_CHUNK_MISSING")
        size, kind = struct.unpack("<I4s", chunk)
        if kind != b"JSON":
            raise ValueError("GLB_JSON_CHUNK_INVALID")
        if size < 2 or size > length - 20 or size % 4:
            raise ValueError("GLB_JSON_CHUNK_LENGTH_INVALID")
        raw = handle.read(size)
        if len(raw) != size:
            raise ValueError("GLB_JSON_CHUNK_TRUNCATED")
        data = json.loads(raw.decode("utf-8"))
        if not isinstance(data, dict):
            raise ValueError("GLB_JSON_ROOT_INVALID")
    summary = {key: len(data.get(key, [])) for key in
               ("meshes", "skins", "animations", "materials")}
    summary["jointCounts"] = sorted(len(skin.get("joints", []))
                                    for skin in data.get("skins", []))
    summary["animationChannelCounts"] = sorted(
        len(animation.get("channels", []))
        for animation in data.get("animations", []))
    summary["morphTargetCounts"] = sorted(
        len(primitive.get("targets", []))
        for mesh in data.get("meshes", [])
        for primitive in mesh.get("primitives", []))
    # glTF channels may retain their count but silently lose target paths
    # (translation/rotation/scale/weights) or sampler references.
    summary["animationTargets"] = sorted(
        sorted((channel.get("target", {}).get("path", ""),
                "node" in channel.get("target", {}))
               for channel in animation.get("channels", []))
        for animation in data.get("animations", []))
    summary["skinJointTotals"] = sum(summary["jointCounts"])
    return summary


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
            # Preserve authored normals and rigged meshes; diagnose topology.
            bm = bmesh.new()
            bm.from_mesh(mesh)
            loose = sum(1 for e in bm.edges if not e.link_faces)
            nonmanifold = sum(1 for e in bm.edges if len(e.link_faces) > 2)
            degenerate = sum(1 for face in bm.faces if face.calc_area() <= 1e-12)
            bm.free()
            report["objects"].append({"name": obj.name, "trianglesBefore": sum(max(0,len(p.vertices)-2) for p in mesh.polygons),
                                      "facesBefore": before, "facesAfter": len(mesh.polygons),
                                      "looseEdges": loose, "nonmanifoldEdges": nonmanifold,
                                      "degenerateFaces": degenerate,
                                      "materials": [m.name if m else None for m in mesh.materials]})

        report["armatures"] = [o.name for o in bpy.context.scene.objects if o.type == "ARMATURE"]
        report["animations"] = [a.name for a in bpy.data.actions]
        report["missingMaterials"] = sum(len(obj.data.materials) == 0 for obj in meshes)
        report["uvlessMeshes"] = sum(len(obj.data.uv_layers) == 0 for obj in meshes)
        report["triangleTotal"] = sum(x["trianglesBefore"] for x in report["objects"])
        report["issues"] = (["MISSING_MATERIAL"] if report["missingMaterials"] else []) + (["MISSING_UV"] if report["uvlessMeshes"] else [])
        if any(o["nonmanifoldEdges"] for o in report["objects"]):
            report["issues"].append("NONMANIFOLD_GEOMETRY")
        if any(o["degenerateFaces"] for o in report["objects"]):
            report["issues"].append("DEGENERATE_FACES")
        report["repairPolicy"] = "preserve source geometry, normals, UV, rig and animations"
        candidate = output / "candidate.glb"
        bpy.ops.export_scene.gltf(filepath=str(candidate), export_format="GLB")
        report["candidate"] = candidate.name
        report["sourceBytes"] = source.stat().st_size
        report["candidateBytes"] = candidate.stat().st_size
        report["sizeRatio"] = round(report["candidateBytes"] / max(1, report["sourceBytes"]), 4)
        report["sourceStructure"] = glb_structure(source)
        report["candidateStructure"] = glb_structure(candidate)
        report["structurePreserved"] = all(
            report["candidateStructure"][key] >= report["sourceStructure"][key]
            for key in ("meshes", "skins", "animations"))
        report["rigAndAnimationPreserved"] = (
            report["sourceStructure"]["jointCounts"] ==
            report["candidateStructure"]["jointCounts"] and
            report["sourceStructure"]["animationChannelCounts"] ==
            report["candidateStructure"]["animationChannelCounts"] and
            report["sourceStructure"]["morphTargetCounts"] ==
            report["candidateStructure"]["morphTargetCounts"] and
            report["sourceStructure"]["animationTargets"] ==
            report["candidateStructure"]["animationTargets"])
        if not report["structurePreserved"] or not report["rigAndAnimationPreserved"]:
            raise RuntimeError("GLB_ROUNDTRIP_STRUCTURE_LOSS")


        corners = [obj.matrix_world @ Vector(c) for obj in meshes for c in obj.bound_box]
        minimum = Vector(tuple(min(v[i] for v in corners) for i in range(3)))
        maximum = Vector(tuple(max(v[i] for v in corners) for i in range(3)))
        center = (minimum + maximum) * 0.5
        extent = max(maximum[i] - minimum[i] for i in range(3))
        if not math.isfinite(extent) or extent <= 1e-8:
            raise ValueError("INVALID_BOUNDS")
        camera_data = bpy.data.cameras.new("DEV2_review_camera")
        camera = bpy.data.objects.new("DEV2_review_camera", camera_data)
        bpy.context.collection.objects.link(camera)
        bpy.context.scene.camera = camera
        camera_data.type = "ORTHO"
        camera_data.ortho_scale = extent * 1.65
        world = bpy.context.scene.world or bpy.data.worlds.new("DEV2_review_world")
        bpy.context.scene.world = world
        world.use_nodes = True
        background = world.node_tree.nodes.get("Background")
        if background:
            background.inputs["Color"].default_value = (0.23, 0.23, 0.23, 1)
            background.inputs["Strength"].default_value = 0.8
        light_data = bpy.data.lights.new("DEV2_review_light", "AREA")
        light = bpy.data.objects.new("DEV2_review_light", light_data)
        bpy.context.collection.objects.link(light)
        light.location = center + Vector((extent * 2, -extent * 3, extent * 4))
        light_data.energy = 600
        light_data.shape = "DISK"
        light_data.size = extent * 2
        scene = bpy.context.scene
        scene.render.engine = "BLENDER_EEVEE_NEXT"
        scene.render.resolution_x = 512
        scene.render.resolution_y = 512
        scene.render.resolution_percentage = 100
        scene.render.image_settings.file_format = "PNG"
        for label, direction in (("front", (0, -1, 0.35)), ("back", (0, 1, 0.35)),
                                 ("left", (-1, 0, 0.35)), ("right", (1, 0, 0.35))):
            camera.location = center + Vector(direction).normalized() * extent * 2.5
            camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
            scene.render.filepath = str(output / (label + ".png"))
            bpy.ops.render.render(write_still=True)
        report["views"] = ["front.png", "back.png", "left.png", "right.png"]
        report["bounds"] = {"min": list(minimum), "max": list(maximum),
                            "extent": extent}
        report["qualityGates"] = {
            "finiteVertices": True,
            "nonemptyGeometry": True,
            "renderedFourViews": all((output / name).is_file() for name in report["views"]),
            "materialsPresent": report["missingMaterials"] == 0,
            "uvPresent": report["uvlessMeshes"] == 0,
            "topologyReviewRequired": any(o["nonmanifoldEdges"] or o["degenerateFaces"]
                                          for o in report["objects"]),
            "photorealVisualReview": False
        }
        if not report["qualityGates"]["renderedFourViews"]:
            raise RuntimeError("FOUR_VIEW_RENDER_INCOMPLETE")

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
