"""Completed hair scene snapshots keyed by upstream head and source content."""
import hashlib,json,shutil
from pathlib import Path

def key(cells,root):
    import bpy
    root=Path(root); h=hashlib.sha256()
    h.update(bpy.app.version_string.encode())
    for c in cells:
        h.update(c["id"].encode()); h.update(Path(c["processed_file"]).read_bytes())
    for p in sorted(Path(__file__).parent.glob("*.py")):
        if p.stem not in ("full_review","speech_timeline","expression_measure"):
            h.update(p.read_bytes())
    return root.parent/"p581-hair-cache"/h.hexdigest()

def restore(cells,root,head,components):
    import bpy
    dest=key(cells,root)
    if not all((dest/n).is_file() for n in ("complete.json","scene.blend")): return None
    if not (dest/"provisional_hair"/"hair_hull_diagnostic.glb").is_file(): return None
    meta=json.loads((dest/"complete.json").read_text())
    bpy.ops.wm.open_mainfile(filepath=str(dest/"scene.blend"))
    for name in ("provisional_hair","hair_measurement"):
        shutil.copytree(dest/name,Path(root)/name,dirs_exist_ok=True)
    return bpy.data.objects[meta["head"]],[bpy.data.objects[n] for n in meta["components"]],meta["report"]

def save(cells,root,head,components,report):
    import bpy
    root=Path(root); dest=key(cells,root)
    if (dest/"complete.json").exists(): return
    if not all((root/"provisional_hair"/n).is_file() for n in ("hair_only.glb","head_hair_review_only.glb","hair_hull_diagnostic.glb")): return
    tmp=dest.with_name(dest.name+".tmp")
    shutil.rmtree(tmp,ignore_errors=True); tmp.mkdir(parents=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp/"scene.blend"),copy=True)
    for name in ("provisional_hair","hair_measurement"):
        shutil.copytree(root/name,tmp/name)
    (tmp/"complete.json").write_text(json.dumps({"head":head.name,"components":[o.name for o in components],"report":report}))
    if dest.exists(): shutil.rmtree(dest)
    tmp.rename(dest)
