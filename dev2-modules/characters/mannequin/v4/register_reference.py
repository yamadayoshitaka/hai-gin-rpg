#!/usr/bin/env python3
"""Register a rights-cleared character reference without modifying the V4 base mannequin.
Stdlib-only; registration is never an approval or an automated image fit.
"""
import argparse, hashlib, json, re
from pathlib import Path

BASE_ID="dev2-anatomical-mannequin-v4-baseline"
EXT={".png",".jpg",".jpeg",".webp"}
def register(image, identity, out, rights, landmarks=None, textures=None):
    image=Path(image).resolve();out=Path(out).resolve()
    if not re.fullmatch(r"[a-z][a-z0-9_-]{2,63}",identity):raise ValueError("Invalid character ID")
    if not image.is_file() or image.suffix.lower() not in EXT:raise ValueError("PNG/JPEG/WebP image required")
    if not rights:raise ValueError("Explicit rights confirmation required")
    raw=image.read_bytes()
    if not raw or len(raw)>60_000_000:raise ValueError("Empty or oversized image")
    if raw[:8]!=b"\x89PNG\r\n\x1a\n" and raw[:3]!=b"\xff\xd8\xff" and raw[:4]!=b"RIFF":
        raise ValueError("Invalid image header")
    if out.exists():raise FileExistsError("Candidate already exists; preserve revision history")
    lm={}
    if landmarks:
        lm=json.loads(Path(landmarks).read_text(encoding="utf-8"))
        if not isinstance(lm,dict):raise ValueError("Landmarks must be JSON object")
    tex={}
    for key,path in (textures or {}).items():
        p=Path(path).resolve()
        if not p.is_file() or p.suffix.lower() not in EXT:raise ValueError("Invalid texture "+key)
        tex[key]={"source_path":str(p),"sha256":hashlib.sha256(p.read_bytes()).hexdigest()}
    manifest={"schema":"dev2.character.reference.v1","character_id":identity,
      "baseline_id":BASE_ID,"baseline_version":"V4","source_image":{"path":str(image),
      "sha256":hashlib.sha256(raw).hexdigest(),"bytes":len(raw)},
      "rights_confirmed":True,"landmarks":lm,"textures":tex,
      "parameter_preset":None,"fitting_status":"awaiting_parameter_fit",
      "quality":{"approved":False,"human_reviewed":False,"reference_match_approved":False},
      "placementAllowed":False,"publicationAllowed":False,
      "review":{"max_revisions":5,"revisions":[]},
      "next_steps":["Fit V4 preset from verified facial/body/hair landmarks",
      "Project authorized skin/eye/hair textures to stable UV",
      "Generate three-view and face-closeup renders; human QA each revision",
      "Validate joint deformations, LOD, mobile performance"]}
    out.mkdir(parents=True)
    (out/"reference_manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    return manifest
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--image",required=True);p.add_argument("--character-id",required=True)
    p.add_argument("--out",required=True);p.add_argument("--rights-confirmed",action="store_true")
    p.add_argument("--landmarks");p.add_argument("--skin");p.add_argument("--eyes");p.add_argument("--hair")
    a=p.parse_args()
    tex={k:getattr(a,k) for k in ("skin","eyes","hair") if getattr(a,k)}
    print(json.dumps(register(a.image,a.character_id,a.out,a.rights_confirmed,a.landmarks,tex),ensure_ascii=False,indent=2))
if __name__=="__main__":main()
