import argparse, hashlib, json, pathlib, re, zipfile, shutil
p=argparse.ArgumentParser()
p.add_argument("archive",type=pathlib.Path)
p.add_argument("manifest",type=pathlib.Path)
p.add_argument("output",type=pathlib.Path)
a=p.parse_args()
m=json.loads(a.manifest.read_text())
if not all(m.get(k) is True for k in ("licenseVerified","commercialUse","redistributionAllowed")) or not m.get("licenseEvidenceUrl"):
    raise ValueError("Verified license required")
with a.archive.open("rb") as f:
    if hashlib.file_digest(f,"sha256").hexdigest()!=m["sha256"]:
        raise ValueError("Archive checksum mismatch")
a.output.mkdir(parents=True,exist_ok=True)
seen=set()
with zipfile.ZipFile(a.archive) as z:
    for item in m["files"]:
        ident=item["id"]
        if not re.fullmatch(r"[A-Za-z0-9_-]+",ident) or ident in seen:
            raise ValueError("Invalid or duplicate asset ID")
        seen.add(ident)
        info=z.getinfo(item["member"])
        suffix=pathlib.PurePosixPath(info.filename).suffix.lower()
        if suffix not in {".ogg",".wav",".mp3",".flac",".m4a"} or info.is_dir() or info.file_size>50*1024*1024:
            raise ValueError("Unsupported archive member")
        target=a.output/(ident+suffix)
        with z.open(info) as src,target.open("xb") as dst:
            shutil.copyfileobj(src,dst)
print("Extracted",len(seen),"audio files")
