"""Blender CPU candidate export. Explicit calibration required; no auto approval."""
import bpy,sys,json,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from face_layout_deform import deform
def main():
    args=sys.argv[sys.argv.index("--")+1:]
    model,ref,target,cal,out=map(Path,args)
    if out.exists() or out.resolve()==model.resolve(): raise ValueError("output must be new")
    read=lambda p:json.loads(p.read_text())
    r,t,c=map(read,(ref,target,cal))
    import hashlib
    if c["model_sha256"]!=hashlib.sha256(model.read_bytes()).hexdigest() or c["reference_sha256"]!=r["source_sha256"]:
        raise ValueError("calibration mismatch")
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(model))
    objects={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    audit={}
    for name,weights in c["mesh_weights"].items():
        o=objects[name]
        if o.data.users>1: o.data=o.data.copy()
        matrix=o.matrix_world.copy()
        inverse=matrix.inverted()
        vertices=[tuple(matrix@v.co) for v in o.data.vertices]
        result,report=deform(vertices,r,t,c["origin_xz"],c["iris_spacing"],weights)
        from mathutils import Vector
        for v,p in zip(o.data.vertices,result): v.co=inverse@Vector(p)
        o.data.update()
        audit[name]=report
    if not audit: raise ValueError("no calibrated meshes")
    out.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(out),export_format="GLB")
    out.with_suffix(".audit.json").write_text(json.dumps({"meshes":audit,"candidate_only":True,"geometry_fit_verified":False,"auto_approve":False},indent=2))
if __name__=="__main__":
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    main()
