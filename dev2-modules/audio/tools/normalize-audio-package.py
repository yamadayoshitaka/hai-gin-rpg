import argparse,json,pathlib,re,subprocess,math,tempfile
p=argparse.ArgumentParser()
p.add_argument("manifest",type=pathlib.Path)
p.add_argument("input",type=pathlib.Path)
p.add_argument("output",type=pathlib.Path)
a=p.parse_args()
m=json.loads(a.manifest.read_text())
if not all(m.get(k) is True for k in ("licenseVerified","commercialUse","redistributionAllowed")) or not all(m.get(k) for k in ("license","sourceUrl","licenseEvidenceUrl")):
    raise ValueError("Verified license metadata required")
a.output.mkdir(parents=True,exist_ok=True)
registry={}
for item in m["files"]:
    ident=item["id"]
    if not re.fullmatch(r"[A-Za-z0-9_-]+",ident) or ident in registry:
        raise ValueError("Invalid or duplicate asset ID")
    category=item["category"]
    if category not in ("bgm","effect","voice","ambience"):
        raise ValueError("Invalid category")
    suffix=pathlib.PurePosixPath(item["member"]).suffix.lower()
    if suffix not in {".ogg",".wav",".mp3",".flac",".m4a"}:
        raise ValueError("Unsupported audio format")
    source=a.input/(ident+suffix)
    target=a.output/(ident+".ogg")
    with tempfile.TemporaryDirectory(dir=a.output) as tmp:
        out=pathlib.Path(tmp)/"normalized.ogg"
        loudness=-18 if category in ("bgm","ambience") else -16
        subprocess.run(["ffmpeg","-nostdin","-v","error","-i",str(source),"-vn","-af",f"loudnorm=I={loudness}:TP=-1.5:LRA=11","-ar","44100","-ac","1" if category in ("effect","voice") else "2","-c:a","libvorbis","-q:a","4",str(out)],check=True)
        duration=float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",str(out)],text=True))
        start=item.get("loopStart",0)
        end=item.get("loopEnd",duration)
        if not all(math.isfinite(x) for x in (duration,start,end)) or not 0<=start<end<=duration:
            raise ValueError("Invalid loop range: "+ident)
        out.replace(target)
    registry[ident]={k:m[k] for k in ("license","sourceUrl","licenseEvidenceUrl","licenseVerified","commercialUse","redistributionAllowed")}
    registry[ident].update({"url":str(target),"category":category,"duration":duration,"loop":item.get("loop",category=="bgm"),"loopStart":start,"loopEnd":end,"volume":1})
    for k in ("author","attribution"):
        if k in m:registry[ident][k]=m[k]
(a.output/"audio-assets.json").write_text(json.dumps(registry,ensure_ascii=False,indent=2))
print("Normalized",len(registry),"assets")
