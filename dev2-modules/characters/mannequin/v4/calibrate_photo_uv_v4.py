"""Calibrate portrait photo to actual exported GLB UV without vertex IDs.

The rendered landmarks are detected from the exact frontal GLB image;
Blender raycasts them to the body surface. Triangle connectivity is an
explicit reviewed input, not inferred from arbitrary UV Delaunay triangles.
No GLB, approval or publication is generated here.
"""
import argparse,json,subprocess,sys
from pathlib import Path
from landmarks_v4 import detect
from photo_uv_mapping_v4 import build

def calibrate(root,glb,render,photo,triangles,out,blender="blender"):
    root=Path(root);out=Path(out);out.mkdir(parents=True,exist_ok=True)
    rendered=detect(render)
    reference=detect(photo)
    # Exclude iris and contour points: they can intersect the eye mesh or
    # background instead of the skin, making projected UVs unreliable.
    allowed={"nose_bridge","nose_tip","nose_left","nose_right",
             "mouth_left","mouth_right","lip_upper","lip_lower",
             "mouth_center","cheek_left","cheek_right"}
    selected={k:rendered[k] for tri in triangles for k in tri if k in allowed}
    if any(k not in allowed for tri in triangles for k in tri):
        raise ValueError("Triangles must use face-surface landmarks only")
    if len(selected)<3:raise ValueError("At least three facial landmarks required")
    for k,point in selected.items():
        if any(not 0<=float(v)<=1 for v in point):
            raise ValueError("Render landmark outside camera image: "+k)
    rendered_path=out/"render_landmarks.json"
    rendered_path.write_text(json.dumps(selected,indent=2))
    anchors_path=out/"projected_uv_anchors.json"
    cmd=[blender,"-b","--python-exit-code","1","-P",
         str(root/"project_face_uv_v4.py"),"--",
         str(glb),str(rendered_path),str(anchors_path)]
    subprocess.run(cmd,check=True)
    projected=json.loads(anchors_path.read_text())
    anchors=projected["uv_anchors"]
    mapping=build(reference,anchors,triangles)
    mapping["source_glb"]=str(Path(glb).name)
    mapping["source_render"]=str(Path(render).name)
    mapping["calibration_status"]="automatic projection; manual anatomical review pending"
    target=out/"photo_uv_mapping.json"
    target.write_text(json.dumps(mapping,indent=2))
    return target

def main():
    p=argparse.ArgumentParser()
    for name in ("root","glb","render","photo","triangles","out"):
        p.add_argument("--"+name,required=True)
    p.add_argument("--blender",default="blender")
    a=p.parse_args()
    topology=json.loads(Path(a.triangles).read_text())
    triangles=topology["triangles"]
    print(calibrate(a.root,a.glb,a.render,a.photo,triangles,a.out,a.blender))

if __name__=="__main__":main()
