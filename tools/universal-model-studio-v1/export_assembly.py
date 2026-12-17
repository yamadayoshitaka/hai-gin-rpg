"""Blender headless assembly exporter. Inputs must be independent, local-origin GLBs in Z-up master coordinates after import."""
import bpy,json,sys,math
from pathlib import Path
from mathutils import Matrix
def main():
    plan_path,asset_root,out=map(Path,sys.argv[sys.argv.index("--")+1:])
    plan=json.loads(plan_path.read_text())
    if not plan.get("complete") or plan.get("unresolved"): raise ValueError("unresolved assembly")
    root=asset_root.resolve()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for p in plan["plans"]:
        asset=(root/(p["masterId"]+".glb")).resolve()
        if not asset.is_relative_to(root) or not asset.is_file(): raise ValueError("missing master asset")
        if p.get("unobserved"): raise ValueError("unobserved dimensions require review")
        if p["rotation"]!=[0,0,0]: raise ValueError("rotation not supported")
        before=set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(asset))
        imported=set(bpy.data.objects)-before
        if not imported: raise ValueError("empty asset")
        s,t=p["scale"],p["translation"]
        if len(s)!=3 or len(t)!=3 or not all(math.isfinite(v) for v in s+t) or min(s)<=0: raise ValueError("invalid transform")
        transform=Matrix.Translation(t)@Matrix.Diagonal((*s,1))
        for obj in imported:
            if obj.parent not in imported: obj.matrix_world=transform@obj.matrix_world
    out.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(out),export_format="GLB")
if __name__=="__main__":main()
