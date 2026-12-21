import json,pathlib,hashlib,subprocess,tempfile,zipfile
base=pathlib.Path(__file__).resolve().parents[1]
root=base/"generated/audio-discovery"

def register(manifest_path):
    m=json.loads(pathlib.Path(manifest_path).read_text())
    archive=root/(m["packageId"]+".zip")
    with archive.open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!=m["sha256"]:
            raise ValueError("Archive differs from approved checksum")
    m["files"]=m.pop("members")
    with zipfile.ZipFile(archive) as z:
        missing=[x["member"] for x in m["files"] if x["member"] not in z.namelist()]
        if missing:raise ValueError("Unmatched classified members: "+str(missing))
    out=base/"assets"
    out.mkdir(parents=True,exist_ok=True)
    index=out/"audio-assets.json"
    registry=json.loads(index.read_text()) if index.exists() else {}
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        tmp=pathlib.Path(tmp)
        manifest=tmp/"manifest.json"
        manifest.write_text(json.dumps(m))
        subprocess.run(["python3",str(base/"tools/extract-audio-package.py"),str(archive),str(manifest),str(tmp/"raw")],check=True)
        subprocess.run(["python3",str(base/"tools/normalize-audio-package.py"),str(manifest),str(tmp/"raw"),str(tmp/"normalized")],check=True)
        new=json.loads((tmp/"normalized/audio-assets.json").read_text())
        if registry.keys() & new.keys():raise ValueError("Duplicate asset IDs")
        for item in m["files"]:
            ident=item["id"]
            target=out/(ident+".ogg")
            if target.exists():raise ValueError("Existing audio file: "+str(target))
        for item in m["files"]:
            ident=item["id"]
            target=out/(ident+".ogg")
            (tmp/"normalized"/target.name).replace(target)
            new[ident]["url"]=target.relative_to(base).as_posix()
        registry.update(new)
        staged=tmp/"registry.json"
        staged.write_text(json.dumps(registry,ensure_ascii=False,indent=2))
        staged.replace(index)
    print("Registered",len(new),m["packageId"],"effects")

if __name__ == '__main__':
    for manifest_path in (base/'manifests/kenney-rpg-audio-members.json',base/'manifests/kenney-impact-audio-members.json'):
        register(manifest_path)
