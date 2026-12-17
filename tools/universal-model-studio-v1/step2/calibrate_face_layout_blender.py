"""Derive provisional calibration from imported master geometry, without editing assets."""
import bpy,sys,json,math,hashlib
from pathlib import Path
def main():
    model,reference,out=map(Path,sys.argv[sys.argv.index("--")+1:])
    if out.exists(): raise ValueError("output already exists")
    ref=json.loads(reference.read_text())
    if ref.get("unit")!="iris_spacing_ratio": raise ValueError("invalid reference")
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(model))
    meshes={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    def points(o): return [tuple(o.matrix_world@v.co) for v in o.data.vertices]
    def center(name):
        p=points(meshes[name])
        return [(min(v[i] for v in p)+max(v[i] for v in p))/2 for i in range(3)]
    a,b=center("iris_pupil_left"),center("iris_pupil_right")
    spacing=abs(a[0]-b[0])
    if not math.isfinite(spacing) or spacing<=0: raise ValueError("invalid iris spacing")
    origin=[(a[i]+b[i])/2 for i in (0,2)]
    skin=points(meshes["skin_continuous"])
    ymin,ymax=min(v[1] for v in skin),max(v[1] for v in skin)
    if ymax<=ymin: raise ValueError("invalid head depth")
    # Master convention: front +Y. Refuse incompatible orientation.
    if (a[1]+b[1])/2 <= (ymin+ymax)/2: raise ValueError("unsupported orientation")
    weights={}
    for name,o in meshes.items():
        if not (name=="skin_continuous" or name.startswith(("sclera_","iris_pupil_","upper_lid_","lower_lid_","lash_","brow_","lip_","mouth_seam","nostril_"))): continue
        vals=[]
        for x,y,z in points(o):
            q=max(0.,min(1.,(y-(ymin+ymax)/2)/((ymax-ymin)*.35)))
            neck=max(0.,min(1.,(z-origin[1]+1.8*spacing)/(.4*spacing)))
            vals.append(q*q*(3-2*q)*neck)
        weights[name]=vals
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps({"model_sha256":hashlib.sha256(model.read_bytes()).hexdigest(),
        "reference_sha256":ref["source_sha256"],"origin_xz":origin,"iris_spacing":spacing,
        "mesh_weights":weights,"front_axis":"+Y","calibration_verified":False,
        "method":"iris mesh bounds and smooth frontal depth mask; provisional"},separators=(",",":")))
if __name__=="__main__": main()
