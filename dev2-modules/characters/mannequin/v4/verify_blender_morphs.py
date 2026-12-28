"""Verify saved numeric morph weights actually reach Blender shape keys."""
import json,struct,sys
from pathlib import Path

def verify(path,out):
    import bpy
    with Path(path).open("rb") as f:
        if f.read(4)!=b"glTF":raise ValueError("Not GLB")
        f.seek(12);size,kind=struct.unpack("<I4s",f.read(8))
        if kind!=b"JSON":raise ValueError("Missing GLB JSON")
        doc=json.loads(f.read(size))
    count=0;active=0;maxerr=0.;missing=[]
    for node in doc["nodes"]:
        if "mesh" not in node:continue
        mesh=doc["meshes"][node["mesh"]];names=mesh.get("extras",{}).get("targetNames",[])
        if not names:continue
        weights=node.get("weights",mesh.get("weights",[0.]*len(names)))
        if len(weights)!=len(names):raise ValueError("Morph weight count mismatch")
        ob=bpy.data.objects.get(node["name"])
        keys=ob.data.shape_keys.key_blocks if ob and ob.type=="MESH" and ob.data.shape_keys else {}
        for name,weight in zip(names,weights):
            key=keys.get(name)
            if key is None:missing.append([node["name"],name]);continue
            count+=1;active+=int(abs(weight)>1e-8);maxerr=max(maxerr,abs(key.value-weight))
    result={"checked_shape_keys":count,"active_shape_keys":active,"max_weight_error":maxerr,
            "missing":missing,"passed":bool(count and not missing and maxerr<1e-6)}
    Path(out).write_text(json.dumps(result,indent=2))
    if not result["passed"]:raise ValueError("GLB/Blender morph weight mismatch")
    return result

if __name__=="__main__":
    import bpy
    source,report=sys.argv[sys.argv.index("--")+1:]
    bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(Path(source).resolve()))
    print(verify(source,report))
