import json, pathlib, subprocess, tempfile, urllib.request, hashlib, re
root=pathlib.Path("generated/audio")
root.mkdir(parents=True,exist_ok=True)
manifest=json.loads(pathlib.Path("data/audio-source-manifest.json").read_text())
registry={}
for item in manifest:
    if item.get('package'):
        continue
    if not (item.get("licenseVerified") is True and item.get("commercialUse") is True and item.get("redistributionAllowed") is True):
        continue
    ident=item["id"]
    if not re.fullmatch(r"[a-zA-Z0-9_-]+",ident) or ident in registry:
        raise ValueError("Invalid or duplicate audio ID")
    if not item.get("licenseEvidenceUrl") or not item.get("license") or not item.get("sourceUrl"):
        raise ValueError("License evidence required")
    if not item["downloadUrl"].startswith("https://"):
        raise ValueError("HTTPS required")
    with tempfile.TemporaryDirectory() as tmp:
        source=pathlib.Path(tmp)/"source"
        with urllib.request.urlopen(item["downloadUrl"],timeout=60) as response:
            data=response.read(50*1024*1024+1)
        if len(data)>50*1024*1024:
            raise ValueError("Source too large")
        if hashlib.sha256(data).hexdigest()!=item["sha256"]:
            raise ValueError("Source checksum mismatch")
        source.write_bytes(data)
        target=root/(ident+".ogg")
        subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-i",str(source),"-vn","-c:a","libvorbis","-q:a","4",str(target)],check=True)
        registry[ident]={k:v for k,v in item.items() if k not in ("id","downloadUrl","sha256")}
        registry[ident]["url"]=str(target)
(root/"audio-assets.json").write_text(json.dumps(registry,ensure_ascii=False,indent=2))
print("Imported",len(registry),"assets")
