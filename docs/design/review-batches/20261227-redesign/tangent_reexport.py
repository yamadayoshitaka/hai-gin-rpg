import bpy,sys,hashlib,json,struct
from pathlib import Path
kind,src,out=sys.argv[sys.argv.index('--')+1:];src=Path(src).resolve();out=Path(out).resolve();assert kind in ('vegetation','guardrail');out.mkdir(parents=True,exist_ok=True);assert not any(out.iterdir())
for level in ('near','mid','far'):
 bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(src/(level+'.glb')));path=out/(level+'.glb');bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',export_image_format='AUTO',export_apply=True,export_tangents=True);print('TANGENT_EXPORT',kind,level,path.stat().st_size,flush=True)
