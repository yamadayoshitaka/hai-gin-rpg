"""Set an absolute R3 control offset from baked neutral on every affected node.
Use in Blender: blender -b candidate.blend -P ... -- schema.json params.json output.glb
Parameter values are millimeters, not shape-key weights. No image dependency.
"""
import bpy,sys,json,math
from pathlib import Path

def apply(schema,params):
    controls=schema["controls"]
    if set(params)-set(controls):raise ValueError("unknown controls: "+str(set(params)-set(controls)))
    for name,s in controls.items():
        v=float(params.get(name,0));lo,hi=s["min_mm"],s["max_mm"]
        if not math.isfinite(v) or not lo<=v<=hi:raise ValueError(f"{name}: outside [{lo},{hi}]mm")
        pos,neg=max(0,v/hi),max(0,v/lo)
        for n in s["nodes"]:
            ob=bpy.data.objects.get(n)
            if not ob or not ob.data.shape_keys:raise ValueError("missing morph node "+n)
            for t,w in zip(s["targets"],(pos,neg)):
                if t not in ob.data.shape_keys.key_blocks:raise ValueError("missing morph "+t)
                ob.data.shape_keys.key_blocks[t].value=w
    return {k:float(params[k]) for k in params}

if __name__=="__main__":
    a,b,c=sys.argv[sys.argv.index("--")+1:]
    schema=json.loads(Path(a).read_text());params=json.loads(Path(b).read_text())
    print("Applied millimeter offsets",apply(schema,params),flush=True)
    bpy.ops.export_scene.gltf(filepath=str(Path(c).resolve()),export_format="GLB",export_skins=True,
      export_animations=False,export_morph=True,export_morph_normal=False,export_morph_tangent=False,
      export_try_sparse_sk=True,export_try_omit_sparse_sk=True)
