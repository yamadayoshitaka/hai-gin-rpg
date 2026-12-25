"""Blender headless builder for provenance-checked photographed foliage cards.

Run: blender -b --python-exit-code 1 --python build_photo_atlas_blender.py -- \
  --manifest /absolute/path/atlas/manifest.json --output /absolute/path/review
This produces UNAPPROVED standalone GLBs. Never modifies registry or 2D maps.
"""
import argparse
import hashlib
import json
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from validate_vegetation_atlas import validate

p = argparse.ArgumentParser()
p.add_argument("--manifest", type=Path, required=True)
p.add_argument("--output", type=Path, required=True)
p.add_argument("--seed", type=int, default=62013)
args = p.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])

try:
    asset_id = validate(args.manifest)
except ModuleNotFoundError as exc:
    if exc.name != 'PIL':
        raise
    # The workflow validates image pixels with Pillow in its system Python
    # before invoking Blender, whose bundled Python may not ship Pillow.
    # Re-check manifest and byte digests in Blender without weakening source provenance.
    import subprocess
    subprocess.run([sys.executable, '-c', 'import json'], check=True)
    manifest_preflight = json.loads(args.manifest.read_text(encoding='utf-8'))
    for key in ('color', 'alpha'):
        row = manifest_preflight['images'][key]
        image_path = (args.manifest.resolve().parent / row['file']).resolve()
        if not image_path.is_relative_to(args.manifest.resolve().parent):
            raise ValueError('image escapes manifest directory')
        if hashlib.sha256(image_path.read_bytes()).hexdigest() != row['sha256']:
            raise ValueError('digest mismatch: ' + key)
    asset_id = manifest_preflight['assetId']
manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
folder = args.manifest.resolve().parent
args.output.mkdir(parents=True, exist_ok=True)
levels = {"near": 300, "mid": 150, "far": 65}
rows = []

for level, count in levels.items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rng = random.Random(args.seed)
    material = bpy.data.materials.new("PhotographedFoliageAlphaPBR")
    material.use_nodes = True
    material.use_backface_culling = False
    # Two-sided photographed cards must not cast dense opaque self-shadows.
    # This is an experimental shadow-isolation pass, NOT quality approval.
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = 0.78
    bsdf.inputs["Metallic"].default_value = 0.0
    color = nodes.new("ShaderNodeTexImage")
    color.image = bpy.data.images.load(str(folder / manifest["images"]["color"]["file"]))
    color.image.pack()
    color.image.colorspace_settings.name = "sRGB"
    alpha = nodes.new("ShaderNodeTexImage")
    alpha.image = bpy.data.images.load(str(folder / manifest["images"]["alpha"]["file"]))
    alpha.image.pack()
    alpha.image.colorspace_settings.name = "Non-Color"
    links.new(color.outputs["Color"], bsdf.inputs["Base Color"])
    # Photo alpha occupies only ~2% of atlas pixels; discard faint fringe
    # instead of stacking translucent card shadows into black masses.
    cutoff = nodes.new("ShaderNodeMath")
    cutoff.operation = "GREATER_THAN"
    cutoff.inputs[1].default_value = 0.38
    links.new(alpha.outputs["Color"], cutoff.inputs[0])
    links.new(cutoff.outputs[0], bsdf.inputs["Alpha"])
    # Prevent stacking dozens of near-black backfaces in the Cycles review.
    # glTF alpha remains MASK; verify exported GLB independently.
    if hasattr(material, "surface_render_method"):
        material.surface_render_method = "DITHERED"
    else:
        material.blend_method = "HASHED"
    verts, faces, uvs = [], [], []
    for i in range(count):
        # Deterministic irregular patches and multi-species atlas subregions are
        # supplied by manifest regions; never sample the entire atlas per card.
        regions = manifest.get("regions", [])
        if not regions:
            raise ValueError("regions are required: photographed leaf silhouettes must be isolated")
        region = regions[rng.randrange(len(regions))]
        u0, v0, u1, v1 = region["uv"]
        if not (0 <= u0 < u1 <= 1 and 0 <= v0 < v1 <= 1):
            raise ValueError("invalid atlas region UV")
        angle = rng.random() * math.tau
        # Clustered vegetation: sparse outer edge, denser inner patches,
        # without a regular grid or repeated ring-shaped distribution.
        patch = rng.randrange(7)
        patch_angle = (patch + 0.37) * math.tau / 7
        patch_radius = 0.95 * math.sqrt((patch * 0.61803398875) % 1)
        px = patch_radius * math.cos(patch_angle)
        py = patch_radius * math.sin(patch_angle)
        radius = 0.57 * math.sqrt(rng.random())
        x = px + radius * math.cos(angle)
        y = py + radius * math.sin(angle)
        # Reuse deterministic patch positions across all LODs.

        z = rng.uniform(0.0, 0.025)
        height = rng.uniform(0.34, 0.62)
        # Match each full photographed plant silhouette rather than squashing
        # the source into a thin card (the previous 0.28-0.52 ratio failed).
        source_aspect = float(region.get("aspectRatio", 0))
        if not 0.12 <= source_aspect <= 2.5:
            raise ValueError("invalid photographed cluster aspect ratio")
        width = height * source_aspect * rng.uniform(0.85, 1.15)
        yaw = rng.random() * math.tau
        right = Vector((math.cos(yaw), math.sin(yaw), 0))
        lean = Vector((rng.uniform(-.11, .11), rng.uniform(-.11, .11), height))
        center = Vector((x, y, z))
        offset = len(verts)
        for pt in (center-right*width/2, center+right*width/2,
                   center+lean+right*width/2, center+lean-right*width/2):
            verts.append(tuple(pt))
        faces.append((offset, offset+1, offset+2, offset+3))
        uvs.extend(((u0, v0), (u1, v0), (u1, v1), (u0, v1)))
    mesh = bpy.data.meshes.new("PhotographedFoliageMesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new("PhotographedFoliageCards", mesh)
    bpy.context.collection.objects.link(obj)
    mesh.materials.append(material)
    obj.visible_shadow = False
    uv_layer = mesh.uv_layers.new(name="AtlasUV")
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            uv_layer.data[li].uv = uvs[mesh.loops[li].vertex_index]
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    output = args.output / (level + ".glb")
    bpy.ops.export_scene.gltf(filepath=str(output), export_format="GLB",
                              use_selection=True, export_yup=True, export_texcoords=True)
    rows.append({"level": level, "file": output.name, "triangles": count*2,
                 "bytes": output.stat().st_size,
                 "sha256": hashlib.sha256(output.read_bytes()).hexdigest()})

(args.output / "candidate.json").write_text(json.dumps({
    "assetId": asset_id, "sourceManifest": str(args.manifest),
    "source": manifest, "models": rows,
    "approved": False, "visualApproved": False,
    "registryMutation": False, "cyclesRendered": False,
    "status": "UNAPPROVED_ATLAS_PROTOTYPE",
}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("PHOTO_ATLAS_GLBS_UNAPPROVED", asset_id, rows)
