"""Fetch an explicitly selected Poly Haven model and preserve provenance.
No registration, approval, or assumption of photogrammetry.
"""
import argparse, hashlib, json, urllib.request
from pathlib import Path
from urllib.parse import urlparse

def get(url, limit):
    request=urllib.request.Request(url, headers={"User-Agent":"SILVER-REIGN-DEV2/1.0 (github.com/yamadayoshitaka/hai-gin-rpg; asset research)"})
    with urllib.request.urlopen(request, timeout=60) as response:
        if urlparse(response.geturl()).scheme != "https":
            raise ValueError("HTTPS_REQUIRED")
        raw=response.read(limit+1)
    if len(raw)>limit: raise ValueError("SOURCE_TOO_LARGE")
    return raw

def fetch(asset, output):
    if not asset or not all(c.isascii() and (c.isalnum() or c in "_-") for c in asset):
        raise ValueError("INVALID_ASSET_ID")
    base="https://api.polyhaven.com/"
    info=json.loads(get(base+"info/"+asset, 2_000_000))
    catalog=json.loads(get(base+"assets?t=models", 10_000_000))
    if asset not in catalog: raise ValueError("NOT_IN_MODEL_CATALOG: "+asset)
    print("SOURCE_METADATA_TYPE", repr(info.get("type")), "ASSET", asset, flush=True)
    # Validate the actual model bundle below rather than assuming the info endpoint exposes a numeric type.
    if not isinstance(info, dict) or not info: raise ValueError("MISSING_SOURCE_METADATA")
    files=json.loads(get(base+"files/"+asset, 5_000_000))
    if "gltf" not in files: raise ValueError("MODEL_REQUIRED: no glTF bundle")
    entry=files["gltf"]["1k"]["gltf"]
    # Preserve the complete glTF bundle, including external dependencies.
    entries={asset+".gltf":entry, **entry.get("include",{})}
    output=Path(output); output.mkdir(parents=True,exist_ok=True)
    evidence=[]
    for name, item in entries.items():
        dest=(output/name).resolve()
        if not dest.is_relative_to(output.resolve()): raise ValueError("UNSAFE_PATH")
        url=item["url"]
        if urlparse(url).scheme!="https" or urlparse(url).hostname not in ("dl.polyhaven.org","dl.polyhaven.com"):
            raise ValueError("UNTRUSTED_SOURCE")
        if not isinstance(item.get('size'), int) or not 0 < item['size'] <= 500_000_000: raise ValueError('SOURCE_FILE_BUDGET_EXCEEDED')
        raw=get(url,item['size'])
        if len(raw)!=item["size"]: raise ValueError("SIZE_MISMATCH")
        if item.get("md5") and hashlib.md5(raw).hexdigest()!=item["md5"]: raise ValueError("CHECKSUM_MISMATCH")
        dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(raw)
        evidence.append({"path":name,"url":url,"sha256":hashlib.sha256(raw).hexdigest()})
    (output/"source-evidence.json").write_text(json.dumps({"asset":asset,"source":"https://polyhaven.com/a/"+asset,"licenseReference":"https://polyhaven.com/license","metadata":info,"files":evidence,"captureMethodVerified":False,"approved":False,"placementAllowed":False},indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--asset",required=True);p.add_argument("--output",required=True);a=p.parse_args();fetch(a.asset,a.output)
