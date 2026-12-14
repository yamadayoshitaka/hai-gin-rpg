import argparse,json,subprocess,sys,hashlib,shutil
from pathlib import Path
from register_models import register
HERE=Path(__file__).resolve().parent
GENERATORS={"castle_design":"castle_design_blender.py","prop":"prop_blender.py","building":"building_blender.py","terrain":"terrain_blender.py","vegetation":"vegetation_blender.py"}
def main():
    p=argparse.ArgumentParser();p.add_argument("--jobs",type=Path,required=True);p.add_argument("--output",type=Path,default=Path("stage-output"));p.add_argument("--blender",default="blender");p.add_argument("--target",default="all");p.add_argument("--skip-render",action="store_true");a=p.parse_args()
    a.output=a.output.resolve();a.output.mkdir(parents=True,exist_ok=True)
    subprocess.run([sys.executable,str(HERE/"castle_damage.py")],check=True)
    jobs=json.loads(a.jobs.read_text())
    if a.target in ("all","castle-grand-hall-v1","garden-tiles"):
        specs=a.output/"garden-tile-specs";specs.mkdir(exist_ok=True)
        for material in ("grass","soil","stone","gravel","water"):
            id="garden-tile-"+material
            source=specs/(id+".json")
            source.write_text(json.dumps({"kind":"garden_tile","material":material,"footprint":[1,1],"cell_size":2},sort_keys=True))
            jobs.append({"id":id,"kind":"terrain","source":str(source),"garden_tile":True})
    jobs=[j for j in jobs if a.target=="all" or j["id"]==a.target or (a.target in ("castle-grand-hall-v1","garden-tiles") and j.get("garden_tile"))];results=[];seen=set()
    if not jobs:raise ValueError("Unknown target: "+a.target)
    def run(script,*args):
        subprocess.run([a.blender,"--background","--python-exit-code","1","--python",str(HERE/script),"--",*map(str,args)],check=True,timeout=5400 if script=="castle_render.py" else 3600 if script=="castle_design_blender.py" else 1200)
    jobs.sort(key=lambda j:j["kind"]!="castle_design")
    cache=a.output.parent/".stage-checkpoints"
    cache.mkdir(exist_ok=True)
    file_hashes={}
    def digest(paths):
        h=hashlib.sha256()
        for p in sorted(set(paths)):
            if p.is_file():
                stat=p.stat();stamp=(str(p),stat.st_size,stat.st_mtime_ns)
                if stamp not in file_hashes:
                    with p.open("rb") as f:file_hashes[stamp]=hashlib.file_digest(f,"sha256").digest()
                h.update(str(p).encode());h.update(file_hashes[stamp])
        return h.hexdigest()
    common=[HERE/n for n in ("geometry_detail.py","material_review.py","project_texture.py","garden_geometry.py","shared_geometry.py")]
    blender_version=subprocess.check_output([a.blender,"--version"],text=True)
    assets=list((HERE.parent.parent/"assets/stage-source").rglob("*"))
    for job in jobs:
        id=job["id"]
        if not id.isascii() or not id.replace("-","").replace("_","").isalnum() or id in seen:raise ValueError("Invalid or duplicate ID")
        seen.add(id);out=a.output/id
        try:
            if out.exists():raise ValueError("Output already exists; use a fresh output directory")
            key=hashlib.sha256((digest(common+[HERE/GENERATORS[job["kind"]]]+([p for p in HERE.glob("castle_*.py")]+[HERE/"lod_blender.py"] if job["kind"]=="castle_design" else [])+assets)+json.dumps(job,sort_keys=True)+str(a.skip_render)+blender_version).encode()).hexdigest()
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
            def checkpoint(label, scripts, action):
                # Snapshot only successful stages; restore immutable copies on retry.
                stagekey=hashlib.sha256((digest([source,*common,*[HERE/p for p in scripts],*assets])+json.dumps(job,sort_keys=True)+blender_version).encode()).hexdigest()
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
                checkpoint("06-navigation",chain,lambda:run("castle_navigation.py",out/"materials/material-review.blend",source,out))
            if kind=="castle_design" and job.get("render_review",True) and not a.skip_render:
                checkpoint("07-render",chain+["castle_render.py"],lambda:run("castle_render.py",out/"materials/material-review.blend",out/"renders"))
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
