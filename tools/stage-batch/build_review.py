import argparse,json,subprocess,sys,hashlib,shutil
from pathlib import Path
from register_models import register
HERE=Path(__file__).resolve().parent
GENERATORS={"castle_design":"castle_design_blender.py","prop":"prop_blender.py","building":"building_blender.py","terrain":"terrain_blender.py","vegetation":"vegetation_blender.py"}
def main():
    p=argparse.ArgumentParser();p.add_argument("--jobs",type=Path,required=True);p.add_argument("--output",type=Path,default=Path("stage-output"));p.add_argument("--blender",default="blender");a=p.parse_args()
    a.output=a.output.resolve();a.output.mkdir(parents=True,exist_ok=True)
    subprocess.run([sys.executable,str(HERE/"castle_damage.py")],check=True)
    jobs=json.loads(a.jobs.read_text());results=[];seen=set()
    def run(script,*args):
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
            key=hashlib.sha256((digest([p for p in common if job["kind"]=="castle_design" or not p.name.startswith("castle_")]+assets)+json.dumps(job,sort_keys=True)+subprocess.check_output([a.blender,"--version"],text=True)).encode()).hexdigest()
            saved=cache/id/key
            if (saved/".complete").is_file() and (saved/"materials/material-review.glb").is_file():
                shutil.copytree(saved,out,ignore=shutil.ignore_patterns(".complete"))
                results.append({"id":id,"status":"review_only","reused":True})
                print("REUSED",id,flush=True)
                continue
            source=(a.jobs.parent/job["source"]).resolve()
            kind=job["kind"]
            if kind=="castle_design":
                subprocess.run([sys.executable,str(HERE/"castle_source.py"),str(HERE.parent.parent/"assets/stage-source/sheets/castle-grand-hall-originals.zip"),str(a.output/"castle-source")],check=True)
            run(GENERATORS[kind],source,out)
            run("geometry_detail.py",out/(kind+"-review.blend"))
            run("material_review.py",out/(kind+"-review.blend"),out/"materials")
            if kind=="castle_design":
                run("castle_supports.py",out/"materials/material-review.blend",out)
                run("lod_blender.py",out/"materials/material-review.blend",out/"materials")
                run("castle_navigation.py",out/"materials/material-review.blend",source,out)
            if kind=="castle_design" and job.get("render_review",True):
                run("castle_render.py",out/"materials/material-review.blend",out/"renders")
            if job.get("projection"):
                run("project_texture.py",out/(kind+"-review.blend"),(a.jobs.parent/job["projection"]).resolve(),out/"projected")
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
