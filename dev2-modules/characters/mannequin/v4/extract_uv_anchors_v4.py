"""Extract anatomically calibrated UV anchors from the ACTUAL exported GLB.

Input landmark vertices are named -> body mesh vertex index, selected by a
human or a verified topology registry. No guessed face/UV correspondence.
A vertex on a UV seam can have multiple UVs: refuse ambiguous indices.
Blender 4.x: blender -b -P extract_uv_anchors_v4.py -- GLB indices.json out.json
"""
import bpy,sys,json
from pathlib import Path
import numpy as np

def main():
    args=sys.argv[sys.argv.index('--')+1:]
    if len(args)!=3:raise ValueError("Expected GLB, vertex-index JSON, output JSON")
    source,indices_path,out=map(Path,args)
    if not source.is_file():raise FileNotFoundError(source)
    indices=json.loads(indices_path.read_text())
    if not isinstance(indices,dict) or len(indices)<3:
        raise ValueError("At least three named topology anchors required")
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(source))
    body=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('ContinuousBody')]
    if len(body)!=1:raise ValueError("Expected one exported ContinuousBody mesh")
    mesh=body[0].data
    layer=mesh.uv_layers.active
    if layer is None:raise ValueError("Exported body has no UV layer")
    result={}
    for name,idx in indices.items():
        if not isinstance(name,str) or not isinstance(idx,int) or isinstance(idx,bool):
            raise ValueError("Invalid named vertex anchor")
        if idx<0 or idx>=len(mesh.vertices):raise ValueError("Anchor index out of range: "+name)
        found=[]
        for polygon in mesh.polygons:
            for li in polygon.loop_indices:
                if mesh.loops[li].vertex_index==idx:
                    found.append(tuple(float(v) for v in layer.data[li].uv))
        if not found:raise ValueError("Unused vertex anchor: "+name)
        uv=np.asarray(found,dtype=float)
        if not np.isfinite(uv).all() or np.any((uv<0)|(uv>1)):
            raise ValueError("Invalid UV at "+name)
        if np.max(np.linalg.norm(uv-uv[0],axis=1))>1e-5:
            raise ValueError("UV seam ambiguity at "+name+"; select another vertex")
        result[name]=list(map(float,uv[0]))
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps({"uv_anchors":result,"approved":False,
        "source_glb":source.name,
        "limitations":["Vertex indices must be calibrated against this exported GLB",
                       "LOD and exporter may reorder or split vertices",
                       "Provide verified named triangle topology separately"]},indent=2))
    print("UV anchors extracted from real GLB; topology not automatically validated")

if __name__=='__main__':main()
