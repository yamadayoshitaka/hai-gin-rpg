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
        # Source-only artwork/template trees are not part of the game payload.
        # Pin these specific authoring paths to the new revision separately;
        # all previous runtime relay routes remain on their original SHA.
        worker=stage/"pages-asset-relay-sw.js"
        if not worker.is_file():
            raise ValueError("Baseline asset relay missing")
        ws=worker.read_text(encoding="utf-8")
        ws=re.sub(r"\n// AUTHORING_RELAY_BEGIN[\s\S]*?// AUTHORING_RELAY_END\n","\n",ws)
        if "const ROOT =" not in ws or "const remote =" not in ws:
            raise ValueError("Unsupported baseline asset relay")
        marker="\n// AUTHORING_RELAY_BEGIN\nconst AUTHORING_ROOT = 'https://raw.githubusercontent.com/yamadayoshitaka/hai-gin-rpg/"+revision+"/';\nconst AUTHORING_PREFIXES = "+json.dumps(list(scope.AUTHORING_REMOTE_PREFIXES))+";\n// AUTHORING_RELAY_END\n"
        ws=ws.replace("self.addEventListener('fetch',",marker+"self.addEventListener('fetch',",1)
        old_guard="if (!OFFLOADED.has(file) && !EXTRA_PREFIXES.some((p) => file.startsWith(p))) return;"
        new_guard="const authoring = AUTHORING_PREFIXES.some((p) => file.startsWith(p));\n  if (!authoring && !OFFLOADED.has(file) && !EXTRA_PREFIXES.some((p) => file.startsWith(p))) return;"
        if old_guard in ws:ws=ws.replace(old_guard,new_guard,1)
        elif new_guard not in ws:raise ValueError("Asset relay guard incompatible")
        old_remote="const remote = ROOT + file.split"
        new_remote="const remote = (authoring ? AUTHORING_ROOT : ROOT) + file.split"
        if old_remote in ws:ws=ws.replace(old_remote,new_remote,1)
        elif new_remote not in ws:raise ValueError("Asset relay routing incompatible")
        worker.write_text(ws,encoding="utf-8")
        removed=0
        for prefix in scope.AUTHORING_REMOTE_PREFIXES:
            path=stage/prefix
            if path.is_dir():
                removed+=sum(p.stat().st_size for p in path.rglob("*") if p.is_file())
                shutil.rmtree(path)
        print("DELTA AUTHORING BYTES OFFLOADED",removed)
        # Runtime binary relay remains pinned to the verified base because no
        # offloaded binary or shared asset changes are allowed on this path.
        # Always replace the two entry pages so the common release-stamp step
        # never appends a second SHA meta or retains stale viewer URLs.
        changed=set(paths)|{"body-action-studio.html","glb-viewer.html"}
        report={}
        for name in sorted(changed):
            if name.startswith(("qa/","docs/","scripts/",".github/")) or scope.authoring_remote(name) or scope.authoring_code(name):
                continue
            src=ROOT/name
            dest=stage/name
            if not src.is_file() or src.is_symlink():
                raise ValueError("Deletion or missing source requires full assembly: "+name)
            dest.parent.mkdir(parents=True,exist_ok=True)
            if name in {"face-reconstruction-scheme.html","face-regression-viewer.html"} or name in scope.PROFILE_FILES or name in scope.AUTHORING_DOCS:
                # Standalone documentation page: no runtime asset relay needed.
                shutil.copy2(src,dest)
                if digest(src)!=digest(dest):
                    raise ValueError("Registry copy verification failed")
            elif name in PAGES:
                html=src.read_text(encoding="utf-8")
                if 'id="pages-asset-relay-bootstrap"' in html:
                    raise ValueError("Source unexpectedly contains generated relay")
                if "</head>" not in html:
                    raise ValueError("Missing HTML head: "+name)
                updated_boot=re.sub(r"const revision = '[0-9a-f]{40}';","const revision = '"+revision+"';",boot.group(0))
                html=html.replace("</head>",updated_boot+"\n</head>",1)
                html=re.sub(r'(<script\s+type=["\']module["\']\s*>)',r'\1\nawait window.__haiGinAssetRelayReady;\n',html)
                if name=="body-action-studio.html":
                    html=html.replace("<head>","<head>"+photo.group(0),1)
                dest.write_text(html,encoding="utf-8")
            else:
                if src.suffix not in (".js",".mjs") and name != "data/arena-magic-catalog-v1.json" and not name.startswith("assets/equipment-studio/"):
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
def self_test():
    global ROOT
    old=ROOT
    with tempfile.TemporaryDirectory() as tmp:
        ROOT=Path(tmp)
        try:
            (ROOT/"scripts").mkdir()
            shutil.copy2(old/"scripts/pages-studio-scope.py",ROOT/"scripts/pages-studio-scope.py")
            baseline=ROOT/"baseline"
            baseline.mkdir()
            (baseline/"assets/arena-ground").mkdir(parents=True)
            (baseline/"assets/arena-ground/manifest.json").write_text("[]")
            (baseline/"assets/generated").mkdir()
            glb=baseline/"assets/generated/neutral-face-v121.glb"
            glb.write_bytes(b"glTFunchanged")
            (baseline/"release.json").write_text(json.dumps({"sha":"a"*40}))
            (baseline/"pages-asset-relay-sw.js").write_text("const ROOT = 'old/';\nself.addEventListener('fetch', (event) => {\nif (!OFFLOADED.has(file) && !EXTRA_PREFIXES.some((p) => file.startsWith(p))) return;\nconst remote = ROOT + file.split('/').join('/');\n});")
            (baseline/"assets/face-jobs").mkdir(parents=True)
            (baseline/"assets/face-jobs/old.zip").write_bytes(b"archive")
            (baseline/"body-action-studio.html").write_text('<head><meta name="arena-photo-ground" content="leafy_grass"><script id="pages-asset-relay-bootstrap">/* baseline */</script></head>')
            for page in ("body-action-studio.html","glb-viewer.html"):
                (ROOT/page).write_text('<head></head><script type="module">const version=750;</script>')
            (ROOT/"src").mkdir()
            (ROOT/"src/arena-enemy-lod.js").write_text("export const v=750;")
            archive=ROOT/"archive.tar"
            with tarfile.open(archive,"w") as tar:
                for item in baseline.iterdir():
                    tar.add(item,arcname=item.name)
            out=ROOT/"output"
            overlay(archive,out,["src/arena-enemy-lod.js"],"a"*40,"b"*40)
            assert (out/"assets/generated/neutral-face-v121.glb").read_bytes()==glb.read_bytes()
            assert (out/"src/arena-enemy-lod.js").read_bytes()==(ROOT/"src/arena-enemy-lod.js").read_bytes()
            html=(out/"body-action-studio.html").read_text()
            assert html.count('id="pages-asset-relay-bootstrap"')==1 and "arena-photo-ground" in html and "await window.__haiGinAssetRelayReady;" in html
            assert json.loads((out/"release.json").read_text())["sha"]=="b"*40
            assert not (out/"assets/face-jobs").exists()
            assert "AUTHORING_ROOT" in (out/"pages-asset-relay-sw.js").read_text()
            assert "const ROOT = 'old/'" in (out/"pages-asset-relay-sw.js").read_text()
            try:
                overlay(archive,out,["src/game-core-flow.js"],"a"*40,"b"*40)
            except ValueError:
                pass
            else:
                raise AssertionError("Out-of-scope change was accepted")
            print("PASS delta overlay and preserved baseline bytes")
        finally:
            ROOT=old

if __name__=="__main__":
    import sys
    if "--self-test" in sys.argv:
        self_test()
        sys.exit(0)
    p=argparse.ArgumentParser()
    p.add_argument("--archive",type=Path,required=True)
    p.add_argument("--out",type=Path,default=Path("pages-dist"))
    p.add_argument("--paths",type=Path,required=True)
    p.add_argument("--previous",required=True)
    p.add_argument("--revision",required=True)
    a=p.parse_args()
    overlay(a.archive,a.out.resolve(),a.paths.read_text().splitlines(),a.previous,a.revision)
