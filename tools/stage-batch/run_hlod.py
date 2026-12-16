"""Standalone HLOD generation and manifest validation entry point."""
import argparse,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("source",type=Path)
p.add_argument("output",type=Path)
p.add_argument("--blender",default="blender")
a=p.parse_args()
if not a.source.is_file():raise SystemExit("Source blend missing")
a.output.mkdir(parents=True,exist_ok=True)
subprocess.run([a.blender,"-b","--python-exit-code","1","-P",str(Path(__file__).with_name("hlod_blender.py")),"--",str(a.source.resolve()),str(a.output.resolve())],check=True)
manifest=json.loads((a.output/"hlod-manifest.json").read_text())
for c in manifest["clusters"]:
    f=a.output/c["file"]
    if not f.is_file() or f.stat().st_size!=c["bytes"] or c["after"]<=0 or not c["visual_only"]:raise SystemExit("Invalid HLOD cluster: "+str(c))
    with f.open("rb") as stream:
        if stream.read(4)!=b"glTF":raise SystemExit("Invalid GLB: "+str(f))
print(json.dumps({"clusters":len(manifest["clusters"]),"bytes":sum(c["bytes"] for c in manifest["clusters"])}))
