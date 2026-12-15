import argparse,json,subprocess,sys,hashlib,shutil
from pathlib import Path
from register_models import register
HERE=Path(__file__).resolve().parent
GENERATORS={"castle_design":"castle_design_blender.py","prop":"prop_blender.py","building":"building_blender.py","terrain":"terrain_blender.py","vegetation":"vegetation_blender.py"}
def main():
    p=argparse.ArgumentParser();p.add_argument("--jobs",type=Path,required=True);p.add_argument("--output",type=Path,default=Path("stage-output"));p.add_argument("--blender",default="blender");p.add_argument("--target",default="all");p.add_argument("--skip-render",action="store_true");p.add_argument("--material-only",action="store_true");a=p.parse_args()
    a.output=a.output.resolve();a.output.mkdir(parents=True,exist_ok=True)
    subprocess.run([sys.executable,str(HERE/"castle_damage.py")],check=True)
    jobs=json.loads(a.jobs.read_text());results=[];seen=set()
    if a.target!="all":
        jobs=[j for j in jobs if j["id"]==a.target]
        if not jobs:raise ValueError("Unknown stage target: "+a.target)
    def run(script,*args):
        script_path=HERE/script
        if not script_path.is_file():
            raise FileNotFoundError(f"Required stage generator missing: {script_path}; cannot complete stage or publish replacement assets")
        subprocess.run([a.blender,"--background","--python-exit-code","1","--python",str(HERE/script),"--",*map(str,args)],check=True,timeout=5400 if script=="castle_render.py" else 1200)
    jobs.sort(key=lambda j:j["kind"]!="castle_design")
    cache=a.output.parent/".stage-checkpoints"
    cache.mkdir(exist_ok=True)
    def digest(paths):
        h=hashlib.sha256()
        for p in sorted(set(paths)):
            if p.is_file():
                h.update(str(p).encode());h.update(hashlib.sha256(p.read_bytes()).digest())
        return h.hexdigest()
    common=list(HERE.glob("*.py"))
    assets=list((HERE.parent.parent/"assets/stage-source").rglob("*"))
    for job in jobs:
        id=job["id"]
        if not id.isascii() or not id.replace("-","").replace("_","").isalnum() or id in seen:raise ValueError("Invalid or duplicate ID")
        seen.add(id);out=a.output/id
        try:
            if out.exists():raise ValueError("Output already exists; use a fresh output directory")
            key=hashlib.sha256((digest([p for p in common if job["kind"]=="castle_design" or not p.name.startswith("castle_")]+assets)+json.dumps(job,sort_keys=True)+str(a.skip_render)+subprocess.check_output([a.blender,"--version"],text=True)).encode()).hexdigest()
            saved=cache/id/key
            if (saved/".complete").is_file() and (saved/"materials/material-review.glb").is_file() and (job["kind"]!="castle_design" or (saved/"navigation-metrics.json").is_file()):
                shutil.copytree(saved,out,ignore=shutil.ignore_patterns(".complete"))
                results.append({"id":id,"status":"review_only","reused":True})
                print("REUSED",id,flush=True)
                continue
            source=(a.jobs.parent/job["source"]).resolve()
            kind=job["kind"]
            if kind=="castle_design":
                subprocess.run([sys.executable,str(HERE/"castle_source.py"),str(HERE.parent.parent/"assets/stage-source/sheets/castle-grand-hall-originals.zip"),str(a.output/"castle-source")],check=True)
            def checkpoint(label, scripts, action):
                # Snapshot only successful stages; restore immutable copies on retry.
                stagekey=hashlib.sha256((digest([source,*[HERE/p for p in scripts],*assets])+json.dumps(job,sort_keys=True)+subprocess.check_output([a.blender,"--version"],text=True)).encode()).hexdigest()
                folder=cache/id/"steps"/label/stagekey
                def manifest(root):
                    return {str(p.relative_to(root)):hashlib.file_digest(p.open("rb"),"sha256").hexdigest() for p in root.rglob("*") if p.is_file() and p.name not in (".complete",".manifest.json")}
                valid=False
                if (folder/".complete").is_file() and (folder/".manifest.json").is_file():
                    valid=(folder/".complete").read_text()==stagekey and manifest(folder)==json.loads((folder/".manifest.json").read_text())
                if valid:
                    shutil.copytree(folder,out,dirs_exist_ok=True,ignore=shutil.ignore_patterns(".complete",".manifest.json"))
                    expected=json.loads((folder/".manifest.json").read_text())
                    actual=manifest(out)
                    if any(actual.get(p)!=h for p,h in expected.items()):raise RuntimeError("Checkpoint restore verification failed: "+label)
                    print("REUSED STEP",id,label,flush=True)
                else:
                    if a.material_only and label in ("01-geometry","02-detail"):
                        raise RuntimeError("Material-only requires verified geometry checkpoint: "+label+"; run build_review explicitly")
                    action()
                    tmp=folder.with_name(folder.name+".tmp")
                    if tmp.exists():shutil.rmtree(tmp)
                    tmp.parent.mkdir(parents=True,exist_ok=True)
                    shutil.copytree(out,tmp)
                    (tmp/".manifest.json").write_text(json.dumps(manifest(tmp),sort_keys=True))
                    (tmp/".complete").write_text(stagekey)
                    if folder.exists():shutil.rmtree(folder)
                    tmp.rename(folder)
            chain=[GENERATORS[kind]]
            checkpoint("01-geometry",chain,lambda:run(GENERATORS[kind],source,out))
            chain=chain+["geometry_detail.py"]
            checkpoint("02-detail",chain,lambda:run("geometry_detail.py",out/(kind+"-review.blend")))
            chain=chain+["material_review.py"]
            checkpoint("03-material",chain,lambda:run("material_review.py",out/(kind+"-review.blend"),out/"materials"))
            if kind=="castle_design":
                chain=chain+["castle_supports.py"]
                checkpoint("04-support",chain,lambda:run("castle_supports.py",out/"materials/material-review.blend",out))
                chain=chain+["lod_blender.py"]
                checkpoint("05-lod",chain,lambda:run("lod_blender.py",out/"materials/material-review.blend",out/"materials"))
                chain=chain+["castle_navigation.py"]
                def navigation_review():
                    try:
                        run("castle_navigation.py",out/"materials/material-review.blend",source,out)
                    except subprocess.CalledProcessError:
                        report=out/"doorway-blockers.json"
                        if report.exists():
                            data=json.loads(report.read_text())
                            print("NAVIGATION BLOCKERS",json.dumps(data.get("blocked_objects",[])),flush=True)
                        raise
                checkpoint("06-navigation",chain,navigation_review)
            if kind=="castle_design" and job.get("render_review",True) and not a.skip_render:
                checkpoint("07-render",chain+["castle_render.py"],lambda:run("castle_render.py",out/"materials/material-review.blend",out/"renders"))
            if job.get("projection"):
                run("project_texture.py",out/(kind+"-review.blend"),(a.jobs.parent/job["projection"]).resolve(),out/"projected")
            if kind=="castle_design":
                metrics=json.loads((out/"navigation-metrics.json").read_text())
                checks=metrics["checks"]
                if not checks or any(v["total"]<=0 or v["passed"]!=v["total"] for v in checks.values()):
                    raise RuntimeError("Castle navigation quality gate failed")
                (out/"quality-summary.json").write_text(json.dumps({"navigation":checks,"visual_quality_percent":None,"runtime_verified":False,"render_requested":not a.skip_render and job.get("render_review",True)},indent=2))
            saved.parent.mkdir(parents=True,exist_ok=True)
            if saved.exists():shutil.rmtree(saved)
            shutil.copytree(out,saved)
            (saved/".complete").write_text(key)
            results.append({"id":id,"status":"review_only","artifacts":[str(p.relative_to(out)) for p in sorted(out.rglob("*")) if p.is_file() and p.suffix in (".glb",".json",".jpg",".blend")]})
        except Exception as e:
            print(f"BLOCKED {id}: {e}",flush=True)
            results.append({"id":id,"status":"blocked","error":str(e)})
    subprocess.run([sys.executable,str(HERE/"visual_compare.py"),str(a.output)],check=True)
    errors=register(a.output)
    (a.output/"build-audit.json").write_text(json.dumps(results,ensure_ascii=False,indent=2))
    if errors or not results or any(r["status"]=="blocked" for r in results):raise SystemExit(2)
if __name__=="__main__":main()
