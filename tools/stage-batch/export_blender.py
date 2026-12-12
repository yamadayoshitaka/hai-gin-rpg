"""Run with Blender --background --python export_blender.py -- input.blend output.glb contract.json."""
import bpy,sys,json
from pathlib import Path
args=sys.argv[sys.argv.index("--")+1:]
source,out,contract=map(Path,args)
spec=json.loads(contract.read_text())
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
meshes=[o for o in bpy.context.scene.objects if o.type=="MESH"]
if not meshes: raise RuntimeError("No geometry")
if any(not o.data.uv_layers for o in meshes): raise RuntimeError("Missing UV")
actions={a.name for a in bpy.data.actions}
missing=set(spec.get("required_clips",[]))-actions
if missing: raise RuntimeError("Missing animation actions: "+str(sorted(missing)))
if spec.get("interior") and not any(o.name.lower().startswith("floor_") for o in bpy.context.scene.objects): raise RuntimeError("Missing floor groups")
out.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.export_scene.gltf(filepath=str(out.resolve()),export_format="GLB",export_animations=True,export_animation_mode="ACTIONS")
if not out.is_file() or out.stat().st_size<20: raise RuntimeError("Export failed")
audit={"source":str(source),"glb":str(out),"mesh_count":len(meshes),"triangles":sum(sum(max(0,len(p.vertices)-2) for p in o.data.polygons) for o in meshes),"actions":sorted(actions),"status":"exported_unverified"}
out.with_suffix(".audit.json").write_text(json.dumps(audit,indent=2))
