"""Fail-closed photographic PBR input gate for a maximum two-pass candidate pipeline.
Never approves, registers or places a candidate. stdlib only.
"""
import argparse, hashlib, json
from pathlib import Path
from urllib.parse import urlparse

def validate(folder):
    folder=Path(folder).resolve()
    data=json.loads((folder/"manifest.json").read_text(encoding="utf-8"))
    if data.get("license")!="CC0-1.0" or data.get("captureMethod") not in ("photography","photogrammetry","photometric_stereo"):
        raise ValueError("REAL_PHOTO_CC0_REQUIRED")
    url=data.get("sourceUrl","")
    parsed=urlparse(url)
    if parsed.scheme!="https" or not parsed.netloc or not data.get("author") or not data.get("licenseUrl"):
        raise ValueError("SOURCE_PROVENANCE_REQUIRED")
    if data.get("commercialUse") is not True or data.get("redistribution") is not True:
        raise ValueError("COMMERCIAL_DISTRIBUTION_RIGHTS_REQUIRED")
    evidence={}
    for channel in ("baseColor","normal","roughness"):
        entry=data.get("maps",{}).get(channel)
        if not isinstance(entry,dict): raise ValueError("MAP_MISSING_"+channel)
        name=entry.get("file")
        if not isinstance(name,str) or Path(name).name!=name or name in (".",".."):
            raise ValueError("UNSAFE_FILENAME")
        path=(folder/name).resolve()
        if not path.is_relative_to(folder) or not path.is_file():raise ValueError("MAP_FILE_MISSING")
        if path.stat().st_size<1024:raise ValueError("MAP_TOO_SMALL")
        digest=hashlib.sha256(path.read_bytes()).hexdigest()
        if digest!=entry.get("sha256"):raise ValueError("MAP_SHA256_MISMATCH")
        evidence[channel]={"file":name,"sha256":digest,"bytes":path.stat().st_size}
    return {"sourceUrl":url,"license":"CC0-1.0","captureMethod":data["captureMethod"],"maps":evidence,"verifiedMetadataOnly":True,"photorealApproved":False}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--input",required=True);p.add_argument("--output",required=True);a=p.parse_args()
    result=validate(a.input)
    out=Path(a.output);out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print("PHOTO_PBR_HASH_AND_METADATA_GATE_PASS; VISUAL_AND_LICENSE_SOURCE_REVIEW_PENDING")
