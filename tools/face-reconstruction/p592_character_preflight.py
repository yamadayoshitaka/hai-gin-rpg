"""Require independent registered references and measured character profile."""
import argparse,hashlib,json,os
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("--character",required=True)
a=p.parse_args()
root=Path("assets/face-jobs")/a.character
base=root/"three-sheet-v1"
requirements={
 "identity":root/"source.webp",
 "native_archive":base/"p503-native",
 "hair_layout":base/"hair-source-v2/layout.json",
 "hair_registration":base/"hair-source-v2/assembly_registration.json",
}
missing=[k for k,v in requirements.items() if not v.exists()]
for key,folder in (("native_chunks",base/"p503-native"),("hair_chunks",base/"hair-source-v2")):
    if not list(folder.glob("part-*.b64")):missing.append(key)
keys={"character","identity_sha256","front_png_sha256","view_offsets","crown_chin_ratio","eye_centers","nose_center","mouth_center","eye_outlines","nose_outline","lip_outline","ears","vowel_traces"}
profiles=[]
for f in root.rglob("*.json"):
    try:
        obj=json.loads(f.read_text())
        if isinstance(obj,dict) and keys<=obj.keys() and obj["character"]==a.character:profiles.append(f)
    except (ValueError,OSError):continue
if len(profiles)!=1:missing.append("unique_measured_character_profile")
print("P592_SOURCE_INVENTORY",json.dumps({"character":a.character,"files":[str(x) for x in root.rglob("*") if x.is_file()],"profiles":[str(x) for x in profiles],"missing":missing},ensure_ascii=False),flush=True)
if missing:raise SystemExit("Missing independent source registration: "+", ".join(missing))
profile=json.loads(profiles[0].read_text())
identity=hashlib.sha256(requirements["identity"].read_bytes()).hexdigest()
assert profile["identity_sha256"]==identity
for key in ("hair_layout","hair_registration"):
    data=json.loads(requirements[key].read_text())
    assert data["character"]==a.character and data["identity_sha256"]==identity,key
voice=json.loads(requirements["hair_registration"].read_text()).get("speech_review",{})
assert voice.get("audio") and Path(voice["audio"]).is_file(),"Missing character-specific voice source"
with open(os.environ["GITHUB_ENV"],"a") as f:f.write("P529_PROFILE="+str(profiles[0])+"\n")
