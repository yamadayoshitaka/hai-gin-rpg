import hashlib,json,struct,sys
from pathlib import Path
def digest(p):
    h=hashlib.sha256()
    with Path(p).open("rb") as f:
        for b in iter(lambda:f.read(1048576),b""): h.update(b)
    return h.hexdigest()
def signature(paths):
    return {str(p):digest(p) for p in sorted(map(Path,paths))}
def checkpoint(path,inputs,outputs):
    p=Path(path)
    record={"inputs":signature(inputs),"outputs":signature(outputs)}
    tmp=p.with_suffix(".tmp")
    tmp.write_text(json.dumps(record,indent=2))
    tmp.replace(p)
def reusable(path,inputs,outputs):
    try: return json.loads(Path(path).read_text())=={"inputs":signature(inputs),"outputs":signature(outputs)}
    except (OSError,ValueError): return False
def glb(path):
    with Path(path).open("rb") as f:
        magic,ver,total=struct.unpack("<4sII",f.read(12))
        n,t=struct.unpack("<II",f.read(8))
        if magic!=b"glTF" or ver!=2 or t!=0x4e4f534a: raise ValueError("Invalid GLB")
        return json.loads(f.read(n))
def rig(doc):
    nodes=doc.get("nodes",[])
    def name(i): return nodes[i].get("name",str(i))
    return {"skins":sorted(tuple(name(i) for i in s["joints"]) for s in doc.get("skins",[])),
    "animations":sorted((a.get("name",""),sorted((name(c["target"]["node"]),c["target"]["path"]) for c in a["channels"] if "node" in c["target"])) for a in doc.get("animations",[])),
    "morphs":sorted((m.get("name",""),tuple(m.get("extras",{}).get("targetNames",[])),tuple(len(p.get("targets",[])) for p in m["primitives"])) for m in doc.get("meshes",[]) if any(p.get("targets") for p in m["primitives"]))}
if __name__=="__main__":
    before,after,out=sys.argv[1:4]
    a,b=rig(glb(before)),rig(glb(after))
    result={"structural_pass":a==b,"before":a,"after":b,"numeric_animation_verified":False}
    Path(out).write_text(json.dumps(result,indent=2))
    if a!=b: raise RuntimeError("Rig or morph structure changed")
