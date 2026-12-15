import hashlib,subprocess,shutil,zipfile
from pathlib import Path,PurePosixPath
import tempfile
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
raise SystemExit("Exact P535 original not found in current branch or main; no substitute selected")
