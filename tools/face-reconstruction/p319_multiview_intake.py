"""P319 strict multiview input gate; does not generate or certify 3D."""
import argparse,hashlib,json,re
from pathlib import Path
from PIL import Image,ImageOps,ImageStat
ANGLES={"front":0,"oblique_left":45,"side_left":90,"back":180,"side_right":270,"oblique_right":315}
REQUIRED={f"{kind}_{view}":angle for kind in ("hair","bald") for view,angle in ANGLES.items()}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    ap=argparse.ArgumentParser();ap.add_argument("character");ap.add_argument("output",type=Path);args=ap.parse_args()
    assert re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}",args.character)
    root=Path(__file__).resolve().parents[2]/"assets"/"face-jobs"/args.character
    out=args.output;out.mkdir(parents=True,exist_ok=True)
    a={"schema":"P319","character":args.character,"required_views":REQUIRED,"valid_files":{},"issues":[],"quality_pass":False,"releaseApproved":False,"blender_executed":False,"generation_allowed":False}
    def save():
        (out/"intake_audit.json").write_text(json.dumps(a,indent=2),encoding="utf-8");print(json.dumps(a,indent=2))
    sources=[root/("source."+e) for e in ("png","jpg","jpeg","webp") if (root/("source."+e)).is_file()]
    if len(sources)!=1:a["issues"].append("Exactly one identity source required")
    else:a["source_sha256"]=sha(sources[0])
    folder=root/"references";mp=folder/"p319_manifest.json"
    m={}
    if mp.is_file():
        try:m=json.loads(mp.read_text())
        except Exception:a["issues"].append("Invalid reference manifest")
    else:a["issues"].append("Missing reference manifest")
    if m.get("source_sha256")!=a.get("source_sha256") or m.get("character")!=args.character:a["issues"].append("Reference source identity binding absent or invalid")
    seen=set();pixels=set();missing=[]
    for name,angle in REQUIRED.items():
        e=m.get("views",{}).get(name,{})
        files=[folder/(name+"."+ext) for ext in ("png","jpg","jpeg","webp") if (folder/(name+"."+ext)).is_file()]
        if len(files)!=1:missing.append(name);continue
        p=files[0]
        try:
            if p.is_symlink():raise ValueError("symlink")
            h=sha(p)
            with Image.open(p) as im:
                if getattr(im,"n_frames",1)!=1:raise ValueError("not a still image")
                im=ImageOps.exif_transpose(im).convert("RGB")
                if min(im.size)<512:raise ValueError("native resolution below 512 px")
                if max(ImageStat.Stat(im).stddev)<8:raise ValueError("blank image")
                ph=hashlib.sha256(im.tobytes()).hexdigest()
            if h in seen or ph in pixels:raise ValueError("duplicate image")
            seen.add(h);pixels.add(ph)
            a["valid_files"][name]={"sha256":h,"size":list(im.size),"declared_angle":angle}
            if e.get("sha256")!=h or e.get("angle_deg")!=angle:raise ValueError("missing or mismatched manifest evidence")
            if e.get("origin") not in ("generated_reference","artist_reference","measured_reference"):raise ValueError("invalid reference origin")
            if not all(e.get(k) is True for k in ("identity_reviewed","pose_reviewed","framing_reviewed","scale_reviewed")):raise ValueError("content review not passed")
        except Exception as ex:a["issues"].append(name+": "+str(ex))
    a["missing_views"]=missing
    a["format_count"]=len(a["valid_files"])
    a["reference_gate_pass"]=not missing and not a["issues"] and len(a["valid_files"])==len(REQUIRED)
    # This gate does not yet connect a multiview anatomical reconstruction engine.
    a["status"]="REFERENCES_READY_ENGINE_NOT_CONNECTED" if a["reference_gate_pass"] else "INPUT_HOLD"
    a["next_stage"]="multi-view anatomical reconstruction; no single-source fallback"
    save()
    return 0 if a["reference_gate_pass"] else 2
if __name__=="__main__":raise SystemExit(main())
