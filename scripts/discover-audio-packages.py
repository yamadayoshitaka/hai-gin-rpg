import hashlib,json,pathlib,urllib.request,zipfile,io
sources=json.loads(pathlib.Path("data/audio-source-manifest.json").read_text())
out=pathlib.Path("generated/audio-discovery")
out.mkdir(parents=True,exist_ok=True)
report=[]
for item in sources:
    if not item.get("package") or not all(item.get(k) is True for k in ("licenseVerified","commercialUse","redistributionAllowed")):
        continue
    try:
        url=item["downloadUrl"]
        if not url.startswith("https://"):raise ValueError("HTTPS required")
        with urllib.request.urlopen(url,timeout=60) as r:
            data=r.read(200*1024*1024+1)
        if len(data)>200*1024*1024:raise ValueError("Package too large")
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            files=[{"member":v.filename,"bytes":v.file_size} for v in z.infolist() if not v.is_dir() and pathlib.PurePosixPath(v.filename).suffix.lower() in {".ogg",".wav",".mp3",".flac",".m4a"}]
        report.append({"id":item["id"],"sha256":hashlib.sha256(data).hexdigest(),"downloadUrl":url,"files":files,"status":"pending_member_mapping"})
    except Exception as e:
        report.append({"id":item["id"],"status":"error","error":str(e)})
(out/"package-inventory.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
print(json.dumps(report,ensure_ascii=False,indent=2))
if not report or any(x["status"]=="error" for x in report):raise SystemExit(1)
