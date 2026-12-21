"""Local checkpoint storage; single writer per request required."""
import hashlib,json,os,tempfile
from pathlib import Path
def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()).hexdigest()
def file_hash(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda:f.read(1048576),b""):h.update(chunk)
    return h.hexdigest()
def fingerprint(stage,inputs,dependencies,implementation):
    return digest({"stage":stage,"inputs":inputs,"dependencies":dependencies,"implementation":implementation})
def artifact(root,relative):
    root=Path(root).resolve(); rel=Path(relative); p=(root/rel).resolve()
    if rel.is_absolute() or not p.is_relative_to(root) or not p.is_file():raise ValueError("invalid artifact")
    return {"path":rel.as_posix(),"sha256":file_hash(p)}
def reusable(record,key,root):
    if not record or record.get("status")!="success" or record.get("fingerprint")!=key:return False
    outputs=record.get("outputs")
    if not isinstance(outputs,list) or not outputs:return False
    try:return all(artifact(root,x["path"])==x for x in outputs)
    except (OSError,ValueError,KeyError,TypeError):return False
def save(path,state):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=path.parent,prefix=".checkpoint-")
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(state,f,ensure_ascii=False,sort_keys=True,allow_nan=False);f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def load(path):
    path=Path(path)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"schemaVersion":1,"stages":{}}
