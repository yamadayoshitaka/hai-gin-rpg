"""Turn recorded native-image landmarks into relative dimensions in baseline GLB units.
No real-world scale is inferred; unobserved dimensions stay null.
"""
import argparse, hashlib, json, struct
from pathlib import Path
from PIL import Image

def mesh_bounds(g, name):
    node=next(n for n in g["nodes"] if n.get("name")==name)
    if any(k in node for k in ("translation","rotation","scale","matrix")):
        raise ValueError("expected baked coordinates")
    acc=[g["accessors"][p["attributes"]["POSITION"]] for p in g["meshes"][node["mesh"]]["primitives"]]
    return min(a["min"][0] for a in acc), max(a["max"][0] for a in acc)

def measure(image, model, landmarks):
    data=image.read_bytes()
    if hashlib.sha256(data).hexdigest()!=landmarks["sha256"]:raise ValueError("wrong source image")
    with Image.open(image) as im:
        if list(im.size)!=landmarks["image_size"]:raise ValueError("wrong source size")
    with model.open("rb") as f:
        if f.read(4)!=b"glTF":raise ValueError("not GLB")
        f.read(8); length,kind=struct.unpack("<II",f.read(8))
        if kind!=0x4e4f534a:raise ValueError("no JSON chunk")
        g=json.loads(f.read(length))
    if landmarks.get("method")=="mediapipe_face_landmarker_v1_native_pixels" and not landmarks.get("fit_ready"):
        raise ValueError("automated face landmarks not eligible for fit")
    pts=landmarks["native_pixels"]
    iris=[mesh_bounds(g,"iris_pupil_"+side) for side in ("left","right")]
    spacing=abs(sum(iris[0])/2-sum(iris[1])/2)
    spacing_px=abs(pts["iris_image_right"][0]-pts["iris_image_left"][0])
    lip_px=abs(pts["mouth_image_right"][0]-pts["mouth_image_left"][0])
    lip=mesh_bounds(g,"lip_upper"); baseline_width=lip[1]-lip[0]
    factor=spacing/spacing_px; target_width=lip_px*factor
    target={"lip_upper":{"dimensions_xyz_m":[target_width,None,None]}}
    baseline={"lip_upper":{"dimensions_xyz_m":[baseline_width,None,None]}}
    audit={"source":landmarks,"baseline_glb_sha256":hashlib.sha256(model.read_bytes()).hexdigest(),
           "iris_spacing_px":spacing_px,"mouth_width_px":lip_px,
           "baseline_iris_spacing_model_m":spacing,"baseline_lip_width_model_m":baseline_width,
           "model_equivalent_m_per_native_px":factor,"target_lip_width_model_m":target_width,
           "ratio":target_width/baseline_width,"not_physical_measurement":True,
           "unobserved":["head_width","head_depth","head_height","neck_width","eye_width","eye_height","hair_length","eye_spacing","nose_projection","lip_volume","hair_volume"],
           "method":landmarks.get("method","manual native pixel landmarks") + "; horizontal iris-spacing normalization; relative only"}
    return target,baseline,audit

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("image",type=Path);p.add_argument("baseline_glb",type=Path);p.add_argument("landmarks",type=Path);p.add_argument("out",type=Path);a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    for n,d in zip(("target","baseline","image_measurements"),measure(a.image,a.baseline_glb,json.loads(a.landmarks.read_text()))):
        (a.out/(n+".json")).write_text(json.dumps(d,indent=2)+"\n")

