"""Incremental Pages assembly; GitHub Pages still requires one complete artifact."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tarfile
import tempfile

ROOT=Path.cwd()
PAGES={"body-action-studio.html","glb-viewer.html","equipment-studio.html","object-list.html"}
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def overlay(archive,out,paths,previous,revision):
    from importlib.machinery import SourceFileLoader
    scope=SourceFileLoader("pages_scope",str(ROOT/"scripts/pages-studio-scope.py")).load_module()
    if not scope.studio_only(paths):
        raise ValueError("Unrecognized delta path")
    if not re.fullmatch(r"[0-9a-f]{40}",previous) or not re.fullmatch(r"[0-9a-f]{40}",revision):
        raise ValueError("Invalid release SHA")
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        stage=Path(tmp)/"site"
        stage.mkdir()
        with tarfile.open(archive,"r:*") as tar:
            for member in tar:
                if not (member.isfile() or member.isdir()):
                    raise ValueError("Unexpected nonregular member: "+member.name)
                tar.extract(member,stage,filter="data")
        release=json.loads((stage/"release.json").read_text())
        if release.get("sha")!=previous:
            raise ValueError("Archive release SHA mismatch")
        original=(stage/"body-action-studio.html").read_text(encoding="utf-8")
        boot=re.search(r'<script id="pages-asset-relay-bootstrap">[\s\S]*?</script>',original)
        if not boot:
            raise ValueError("Missing baseline relay bootstrap")
        photo=re.search(r'<meta name="arena-photo-ground"[^>]*>',original)
        if not photo or not (stage/"assets/arena-ground/manifest.json").is_file():
            raise ValueError("Baseline ground-photo manifest missing")
        # Runtime binary relay remains pinned to the verified base because no
        # offloaded binary or shared asset changes are allowed on this path.
        # Always replace the two entry pages so the common release-stamp step
        # never appends a second SHA meta or retains stale viewer URLs.
        changed=set(paths)|{"body-action-studio.html","glb-viewer.html"}
        report={}
        for name in sorted(changed):
            if name.startswith(("qa/","docs/","scripts/",".github/")):
                continue
            src=ROOT/name
            dest=stage/name
            if not src.is_file() or src.is_symlink():
                raise ValueError("Deletion or missing source requires full assembly: "+name)
            dest.parent.mkdir(parents=True,exist_ok=True)
            if name in PAGES:
                html=src.read_text(encoding="utf-8")
                if 'id="pages-asset-relay-bootstrap"' in html:
                    raise ValueError("Source unexpectedly contains generated relay")
                if "</head>" not in html:
                    raise ValueError("Missing HTML head: "+name)
                html=html.replace("</head>",boot.group(0)+"\n</head>",1)
                html=re.sub(r'(<script\s+type=["\']module["\']\s*>)',r'\1\nawait window.__haiGinAssetRelayReady;\n',html)
                if name=="body-action-studio.html":
                    html=html.replace("<head>","<head>"+photo.group(0),1)
                dest.write_text(html,encoding="utf-8")
            else:
                if src.suffix not in (".js",".mjs") and not name.startswith("assets/equipment-studio/"):
                    raise ValueError("Unexpected public delta file: "+name)
                # Equipment GLBs are always local and unchanged by assembly.
                shutil.copy2(src,dest)
                if digest(src)!=digest(dest):
                    raise ValueError("Copy verification failed: "+name)
            report[name]=digest(dest)
        release.update(sha=revision,assembly="delta",previous_release=previous,
                       asset_base_sha=release.get("asset_base_sha",previous))
        (stage/"release.json").write_text(json.dumps(release,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        if out.exists():
            shutil.rmtree(out)
        shutil.move(stage,out)
        print("DELTA OVERLAY",json.dumps(report,ensure_ascii=False))
        print("Preserved generated assets from",release["asset_base_sha"])
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--archive",type=Path,required=True)
    p.add_argument("--out",type=Path,default=Path("pages-dist"))
    p.add_argument("--paths",type=Path,required=True)
    p.add_argument("--previous",required=True)
    p.add_argument("--revision",required=True)
    a=p.parse_args()
    overlay(a.archive,a.out.resolve(),a.paths.read_text().splitlines(),a.previous,a.revision)
