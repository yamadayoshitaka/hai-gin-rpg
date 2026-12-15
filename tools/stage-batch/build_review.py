import argparse,json,subprocess,sys,hashlib,shutil,time
from pathlib import Path
from register_models import register
HERE=Path(__file__).resolve().parent
GENERATORS={"castle_design":"castle_design_blender.py","prop":"prop_blender.py","building":"building_blender.py","terrain":"terrain_blender.py","vegetation":"vegetation_blender.py"}
def main():
    p=argparse.ArgumentParser();p.add_argument("--jobs",type=Path,required=True);p.add_argument("--output",type=Path,default=Path("stage-output"));p.add_argument("--blender",default="blender");p.add_argument("--target",default="all");p.add_argument("--skip-render",action="store_true");p.add_argument("--material-only",action="store_true");p.add_argument("--navigation-scope",choices=("all","first_floor"),default="all");a=p.parse_args()
    a.output=a.output.resolve();a.output.mkdir(parents=True,exist_ok=True)
    subprocess.run([sys.executable,str(HERE/"castle_damage.py")],check=True)
    jobs=json.loads(a.jobs.read_text());results=[];seen=set()
    if a.target.startswith("concept-"):
        from concept_library import prepare
        jobs=prepare(a.target)
    elif a.target!="all":
        jobs=[j for j in jobs if j["id"]==a.target]
        if not jobs:raise ValueError("Unknown stage target: "+a.target)
    def run(script,*args):
        script_path=HERE/script
        if not script_path.is_file():
            raise FileNotFoundError(f"Required stage generator missing: {script_path}; cannot complete stage or publish replacement assets")
        subprocess.run([a.blender,"--background","--python-exit-code","1","--python",str(HERE/script),"--",*map(str,args)],check=True,timeout=5400 if script=="castle_render.py" else 2400 if script=="castle_navigation.py" else 1200)
    jobs.sort(key=lambda j:j["kind"]!="castle_design")
    cache=a.output.parent/".stage-checkpoints"
    cache.mkdir(exist_ok=True)
    version=subprocess.check_output([a.blender,"--version"],text=True)
    fingerprints={}
    perf={"source_hash_reads":0,"source_hash_hits":0,"steps":[]}
    def digest(paths):
        h=hashlib.sha256()
        for p in sorted(set(paths)):
            if p.is_file():
                stat=p.stat();stamp=(stat.st_size,stat.st_mtime_ns,stat.st_ctime_ns)
                item=fingerprints.get(p)
                if item and item[0]==stamp:
                    value=item[1];perf["source_hash_hits"]+=1
                else:
                    with p.open("rb") as fd:value=hashlib.file_digest(fd,"sha256").digest()
                    fingerprints[p]=(stamp,value);perf["source_hash_reads"]+=1
                h.update(str(p).encode());h.update(value)
        return h.hexdigest()
    def manifest(root):
        result={}
        for p in sorted(root.rglob("*")):
            if p.is_file() and p.name not in (".complete",".manifest.json"):
                with p.open("rb") as fd:result[str(p.relative_to(root))]=hashlib.file_digest(fd,"sha256").hexdigest()
        return result
    def verified(folder,key):
        try:
            return (folder/".complete").read_text()==key and manifest(folder)==json.loads((folder/".manifest.json").read_text())
        except (OSError,ValueError):return False
    common=[p for p in HERE.glob("*.py") if not p.name.startswith("test_") and p.name!="pages_stage_guard.py"]
    assets=list((HERE.parent.parent/"assets/stage-source").rglob("*"))
    for job in jobs:
        id=job["id"]
        if not id.isascii() or not id.replace("-","").replace("_","").isalnum() or id in seen:raise ValueError("Invalid or duplicate ID")
        seen.add(id);out=a.output/id
        try:
            if out.exists():raise ValueError("Output already exists; use a fresh output directory")
            key=hashlib.sha256((digest([p for p in common if job["kind"]=="castle_design" or not p.name.startswith("castle_")]+assets)+json.dumps(job,sort_keys=True)+str(a.skip_render)+a.navigation_scope+version).encode()).hexdigest()
            saved=cache/id/key
            if verified(saved,key) and all((saved/"materials"/f).is_file() for f in ("material-review.glb","lod-1.glb","lod-2.glb")) and (job["kind"]!="castle_design" or (saved/"navigation-metrics.json").is_file()):
                shutil.copytree(saved,out,ignore=shutil.ignore_patterns(".complete",".manifest.json"))
                if job["kind"]=="castle_design":
                    if json.loads((out/"navigation-metrics.json").read_text()).get("scope")!=a.navigation_scope:raise RuntimeError("Cached navigation scope mismatch")
                perf["steps"].append({"id":id,"step":"complete","reused":True});results.append({"id":id,"status":"review_only","reused":True})
                print("REUSED",id,flush=True)
                continue
            source=(a.jobs.parent/job["source"]).resolve()
            kind=job["kind"]
            if kind=="castle_design":
                subprocess.run([sys.executable,str(HERE/"castle_source.py"),str(HERE.parent.parent/"assets/stage-source/sheets/castle-grand-hall-originals.zip"),str(a.output/"castle-source")],check=True)
            def checkpoint(label, scripts, action):
                # Snapshot only successful stages; restore immutable copies on retry.
                stagekey=hashlib.sha256((digest([source,*[HERE/p for p in scripts],*assets])+json.dumps(job,sort_keys=True)+version+(a.navigation_scope if label in ("06-navigation","07-render") else "")).encode()).hexdigest()
                folder=cache/id/"steps"/label/stagekey
                start=time.monotonic();valid=verified(folder,stagekey)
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
                perf["steps"].append({"id":id,"step":label,"reused":valid,"seconds":round(time.monotonic()-start,3)})
            chain=[GENERATORS[kind],"concept_library.py"]+(["castle_design_validate.py"] if kind=="castle_design" else [])
            checkpoint("01-geometry",chain,lambda:run(GENERATORS[kind],source,out))
            chain=chain+["geometry_detail.py"]
            checkpoint("02-detail",chain,lambda:run("geometry_detail.py",out/(kind+"-review.blend")))
            chain=chain+["material_review.py","shared_surface.py"]
            checkpoint("03-material",chain,lambda:run("material_review.py",out/(kind+"-review.blend"),out/"materials"))
            if kind=="castle_design":
                chain=chain+["castle_supports.py","castle_damage.py"]
                checkpoint("04-support",chain,lambda:run("castle_supports.py",out/"materials/material-review.blend",out))
                chain=chain+["lod_blender.py"]
                checkpoint("05-lod",chain,lambda:run("lod_blender.py",out/"materials/material-review.blend",out/"materials"))
                chain=chain+["castle_navigation.py"]
                def navigation_review():
                    try:
                        run("castle_navigation.py",out/"materials/material-review.blend",source,out,a.navigation_scope)
                    except subprocess.CalledProcessError:
                        report=out/"doorway-blockers.json"
                        if report.exists():
                            data=json.loads(report.read_text())
                            print("NAVIGATION BLOCKERS",json.dumps(data.get("blocked_objects",[])),flush=True)
                        raise
                checkpoint("06-navigation",chain,navigation_review)
            if kind!="castle_design":
                chain=chain+["lod_blender.py"]
                checkpoint("05-lod",chain,lambda:run("lod_blender.py",out/"materials/material-review.blend",out/"materials"))
            if kind=="castle_design" and job.get("render_review",True) and not a.skip_render:
                checkpoint("07-render",chain+["castle_render.py"],lambda:run("castle_render.py",out/"materials/material-review.blend",out/"renders"))
            if job.get("projection"):
                run("project_texture.py",out/(kind+"-review.blend"),(a.jobs.parent/job["projection"]).resolve(),out/"projected")
            if kind=="castle_design":
                metrics=json.loads((out/"navigation-metrics.json").read_text())
                if metrics.get("scope")!=a.navigation_scope:raise RuntimeError("Navigation scope mismatch")
                checks=metrics["checks"]
                if not checks or any(v["total"]<=0 or v["passed"]!=v["total"] for v in checks.values()):
                    raise RuntimeError("Castle navigation quality gate failed")
                (out/"quality-summary.json").write_text(json.dumps({"navigation":checks,"navigation_scope":a.navigation_scope,"all_floors_sampled":a.navigation_scope=="all","visual_quality_percent":None,"runtime_verified":False,"render_requested":not a.skip_render and job.get("render_review",True)},indent=2))
            saved.parent.mkdir(parents=True,exist_ok=True)
            if saved.exists():shutil.rmtree(saved)
            shutil.copytree(out,saved)
            (saved/".manifest.json").write_text(json.dumps(manifest(saved),sort_keys=True))
            (saved/".complete").write_text(key)
            results.append({"id":id,"status":"review_only","artifacts":[str(p.relative_to(out)) for p in sorted(out.rglob("*")) if p.is_file() and p.suffix in (".glb",".json",".jpg",".blend")]})
        except Exception as e:
            print(f"BLOCKED {id}: {e}",flush=True)
            results.append({"id":id,"status":"blocked","error":str(e)})
    subprocess.run([sys.executable,str(HERE/"visual_compare.py"),str(a.output)],check=True)
    errors=register(a.output)
    (a.output/"build-performance.json").write_text(json.dumps(perf,indent=2))
    (a.output/"build-audit.json").write_text(json.dumps(results,ensure_ascii=False,indent=2))
    if errors or not results or any(r["status"]=="blocked" for r in results):raise SystemExit(2)
if __name__=="__main__":main()
