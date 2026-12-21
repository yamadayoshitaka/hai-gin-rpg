import bpy
import tempfile
from pathlib import Path

def main():
    with tempfile.TemporaryDirectory(prefix="dev2-smoke-") as tmp:
        path = Path(tmp) / "cube.glb"
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.mesh.primitive_cube_add(size=1)
        bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB")
        assert path.stat().st_size > 20, "GLB export empty"
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(path))
        meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
        assert len(meshes) == 1, "GLB round-trip mesh count mismatch"
        assert all(abs(x - 1.0) < 1e-5 for x in meshes[0].dimensions), "GLB dimensions mismatch"
        print("DEV2_SMOKE_GLB_OK")

if __name__ == "__main__":
    main()
