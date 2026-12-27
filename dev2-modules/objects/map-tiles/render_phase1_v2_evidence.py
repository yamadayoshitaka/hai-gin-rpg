#!/usr/bin/env python3
"""Render V2 near-LOD GLBs for actual human visual review; never grant approval."""
import json, math, os
from pathlib import Path
import bpy
from mathutils import Vector

source = Path(os.environ["V2_INPUT"])
target = Path(os.environ["V2_OUTPUT"])
lane = os.environ["V2_LANE"]
render_attempt = int(os.environ.get("V2_RENDER_ATTEMPT", "1"))
assert 1 <= render_attempt <= 5
manifest = json.loads((source / "manifest.json").read_text())
assert manifest["lane"] == lane and manifest["approved"] is False
assert manifest["placementAllowed"] is False and manifest["photorealApproved"] is False
target.mkdir(parents=True, exist_ok=True)
results = []

for item in manifest["outputs"]:
    if item["lod"] != "near":
        continue
    assert not item["approved"] and not item["placementAllowed"] and not item["photorealApproved"]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(source / item["file"]))
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    assert meshes, item["candidateId"]
    bounds = [o.matrix_world @ Vector(corner) for o in meshes for corner in o.bound_box]
    low = Vector(tuple(min(v[i] for v in bounds) for i in range(3)))
    high = Vector(tuple(max(v[i] for v in bounds) for i in range(3)))
    center = (low + high) / 2
    extent = max((high - low).length, 1.0)
    bpy.ops.object.camera_add(location=center + Vector((extent * 1.15, -extent * 1.5, extent * 1.05)))
    camera = bpy.context.object
    direction = center - camera.location
    camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = extent * 1.65
    bpy.context.scene.camera = camera
    for location, energy, size in [((4, -5, 9), 1100, 6), ((-5, 3, 7), 650, 5)]:
        bpy.ops.object.light_add(type="AREA", location=center + Vector(location))
        light = bpy.context.object
        light.data.energy = energy
        light.data.shape = "DISK"
        light.data.size = size
        light.rotation_euler = (center - light.location).to_track_quat("-Z", "Y").to_euler()
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 12
    scene.cycles.use_denoising = False
    for view_layer in scene.view_layers:
        if hasattr(view_layer, "cycles"):
            view_layer.cycles.use_denoising = False
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.exposure = (render_attempt - 1) * 0.25
    scene.render.resolution_x = 768
    scene.render.resolution_y = 576
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    if scene.world is None:
        scene.world = bpy.data.worlds.new('V2_review_world')
    scene.world.use_nodes = True
    scene.world.node_tree.nodes.get('Background').inputs['Color'].default_value = (0.28, 0.28, 0.28, 1.0)
    png = target / (item["candidateId"] + "_near.png")
    scene.render.filepath = str(png)
    bpy.ops.render.render(write_still=True)
    assert png.stat().st_size > 1000
    results.append({"candidateId": item["candidateId"], "lod": "near", "image": png.name,
                    "bytes": png.stat().st_size, "photorealApproved": False,
                    "humanVisualReview": "pending", "placementAllowed": False,
                    "technicalRenderAttempt": render_attempt})

expected = sum(x["lod"] == "near" for x in manifest["outputs"])
assert len(results) == expected
(target / "render-evidence-manifest.json").write_text(
    json.dumps({"lane": lane, "count": len(results), "results": results,
                "approved": False, "humanVisualReview": "pending"}, indent=2) + "\n"
)
print("V2_NEAR_VISUAL_EVIDENCE_RENDERED", lane, len(results))
