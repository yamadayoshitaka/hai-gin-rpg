import hashlib,subprocess,shutil,zipfile
from pathlib import Path,PurePosixPath
import tempfile,os,urllib.request,urllib.error,json,base64
out=Path("work/p586/input")
name="lucia_P535_silver_hair.glb"
expected="6d4325c9641cfc51c6b24e977985222c9b8fbb129876e0ae1270166730892905"
def git(*args): return subprocess.check_output(["git",*args])
def hashfile(p):
    with p.open("rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()
def extract(ref,path,dst):
    with dst.open("wb") as f: subprocess.run(["git","show",ref+":"+path],stdout=f,check=True)
def verified(p):
    return p.is_file() and hashfile(p)==expected
dest=out/name
if verified(dest):
    print("Verified existing original")
    raise SystemExit(0)
for ref in ("HEAD","refs/remotes/origin/main"):
    paths=git("ls-tree","-r","--name-only",ref).decode().splitlines()
    hits=[p for p in paths if "p535" in p.lower() and ("glb" in p.lower() or p.lower().endswith(".zip"))]
    print(ref,"candidate files:",hits,flush=True)
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)/name
        for p in hits:
            if PurePosixPath(p).name.lower()==name.lower():
                extract(ref,p,tmp)
                if verified(tmp):
                    shutil.copyfile(tmp,dest); print("Verified",ref,p); raise SystemExit(0)
            elif p.lower().endswith(".zip"):
                z=Path(td)/"source.zip"
                extract(ref,p,z)
                try:
                    with zipfile.ZipFile(z) as archive:
                        for member in archive.namelist():
                            if PurePosixPath(member).name.lower()==name.lower():
                                with archive.open(member) as source,tmp.open("wb") as target: shutil.copyfileobj(source,target)
                                if verified(tmp):
                                    shutil.copyfile(tmp,dest); print("Verified ZIP",ref,p); raise SystemExit(0)
                except zipfile.BadZipFile: continue
        for p in hits:
            if not p.lower().endswith(".part00"): continue
            prefix=p[:-2]
            chunks=[prefix+str(i).zfill(2) for i in range(3)]
            if not all(c in paths for c in chunks): continue
            with tmp.open("wb") as target:
                for c in chunks: subprocess.run(["git","show",ref+":"+c],stdout=target,check=True)
            if verified(tmp):
                shutil.copyfile(tmp,dest); print("Verified chunks",ref,chunks); raise SystemExit(0)
# Git object lookup works independently of branch and upload folder.
token=os.getenv("GH_TOKEN")
repo=os.getenv("GITHUB_REPOSITORY")
def download_blob(sha,path):
    url=f"https://api.github.com/repos/{repo}/git/blobs/{sha}"
    req=urllib.request.Request(url,headers={"Authorization":"Bearer "+token,"Accept":"application/vnd.github.raw+json","X-GitHub-Api-Version":"2022-11-28"})
    try:
        with urllib.request.urlopen(req,timeout=90) as response,path.open("wb") as target:
            if "json" in response.headers.get("Content-Type",""):
                doc=json.load(response)
                target.write(base64.b64decode(doc["content"]))
            else: shutil.copyfileobj(response,target)
        return True
    except (urllib.error.URLError,KeyError,ValueError) as exc:
        print("Blob unavailable",sha,str(exc),flush=True); return False
if token and repo:
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)/name
        if download_blob("a9965f5f1bc317b62628cfb19ddf984a86639a13",tmp) and verified(tmp):
            shutil.copyfile(tmp,dest); print("Verified direct Git blob"); raise SystemExit(0)
        shas=["fa40893a08acb74421cc0351f3956acc136db174","8432640b79049bad212c20c90044a990452a792c","38e0edeff35b4688ac76c747c25fccf82d486e17"]
        chunks=[Path(td)/str(i) for i in range(3)]
        if all([download_blob(sha,p) for sha,p in zip(shas,chunks)]):
            with tmp.open("wb") as target:
                for p in chunks:
                    with p.open("rb") as source: shutil.copyfileobj(source,target)
            if verified(tmp):
                shutil.copyfile(tmp,dest); print("Verified Git blob chunks"); raise SystemExit(0)
raise SystemExit("Exact P535 original not found in branches or Git objects; no substitute selected")
