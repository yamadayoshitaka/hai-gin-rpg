"""Fit an EXISTING cage from authorized, segmented reference views.
No automatic identity reconstruction. Alpha cutouts + supplied landmarks are required.
"""
import argparse, json, math
from pathlib import Path
from PIL import Image
from quad_cage_v3 import Params
from dataclasses import asdict

def fit(doc):
    """Landmarks are image pixel coordinates from front full-body A-pose and crop."""
    points=doc["landmarks"]
    def xy(n):
        a=points[n]
        if len(a)!=2 or not all(math.isfinite(float(v)) for v in a):raise ValueError(n)
        return tuple(map(float,a))
    def ds(a,b):return math.dist(xy(a),xy(b))
    H=ds("crown","sole");head=ds("crown","chin")
    if H<50 or head<10:raise ValueError("insufficient landmark resolution")
    values={
        "height":float(doc["height_m"]),
        "shoulder":ds("shoulder_L","shoulder_R")/H/.215,
        "hip":ds("hip_L","hip_R")/H/.20,
        "waist":ds("waist_L","waist_R")/H/.15,
        "leg":ds("hip_center","sole")/H/.51,
        "arm":(ds("shoulder_L","elbow_L")+ds("elbow_L","wrist_L"))/H/.30,
        "head_width":ds("head_L","head_R")/H/.115,
        "eye_spacing":ds("eye_L","eye_R")/head/.36,
        "mouth_width":ds("mouth_L","mouth_R")/head/.29,
        "nose_width":ds("nose_L","nose_R")/head/.16,
        "jaw":ds("jaw_L","jaw_R")/head/.75}
    # Report out-of-range controls; never silently force an invalid anatomy.
    try:p=Params(**values).validate()
    except ValueError as e:raise ValueError("reference proportions outside current cage: "+str(e)) from e
    return p

def make_atlas(doc,out):
    # User supplies explicitly licensed, isolated skin-only front/back views.
    # Panel framing must match the generator's orthographic UV convention.
    size=1024;tile=size//2; im=Image.new("RGB",(size,size),(145,145,145))
    for key,offset in {"head_front":(0,0),"head_back":(tile,0),"body_front":(0,tile),"body_back":(tile,tile)}.items():
        src=Image.open(doc["skin_panels"][key]).convert("RGBA")
        if src.width<128 or src.height<128:raise ValueError(key+" insufficient texture resolution")
        src=src.resize((tile,tile),Image.Resampling.LANCZOS)
        bg=Image.new("RGB",(tile,tile),(145,145,145));bg.paste(src,mask=src.getchannel("A"));im.paste(bg,offset)
    im.save(out)

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--reference-manifest",required=True);ap.add_argument("--out",required=True)
    a=ap.parse_args();doc=json.loads(Path(a.reference_manifest).read_text());out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    if doc.get("authorized_original") is not True:raise ValueError("authorized original or licensed reference required")
    p=fit(doc);(out/"params.json").write_text(json.dumps(asdict(p),indent=2))
    if "skin_panels" in doc:
        if doc.get("skin_only_panels") is not True:raise ValueError("equipment/garment/background must be removed before texture fitting")
        make_atlas(doc,out/"skin_atlas.png")
    (out/"fit_report.json").write_text(json.dumps({"mode":"landmark-assisted parametric fit","automatic_landmark_detection":False,"approved":False,"placementAllowed":False,"publicationAllowed":False,"estimated_parameters":asdict(p)},indent=2))
if __name__=="__main__":main()
