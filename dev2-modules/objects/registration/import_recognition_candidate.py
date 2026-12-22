import argparse, hashlib, json, shutil, struct
from pathlib import Path
from structure import ident, save_structure

def main():
    p=argparse.ArgumentParser()
    p.add_argument("artifact",type=Path)
    p.add_argument("object_id")
    p.add_argument("module",type=Path)
    a=p.parse_args()
    oid=ident(a.object_id)
    root=a.artifact/oid
    src=root/"candidate"
    verify=json.loads((root/"verify.json").read_text())
    graph=json.loads((src/"structure-candidate.json").read_text())
    glb=(src/"candidate.glb").read_bytes()
    if verify.get("status")!="review_required" or verify.get("publicationAllowed") is not False or verify.get("registrationReady") is not False:
        raise ValueError("unapproved verified artifact required")
    if graph.get("objectId")!=oid or hashlib.sha256(glb).hexdigest()!=verify["glbSha256"]:
        raise ValueError("identity or digest mismatch")
    if struct.unpack("<4sII",glb[:12])!=(b"glTF",2,len(glb)):
        raise ValueError("invalid GLB")
    dest=a.module/"generated"/oid
    if dest.exists(): raise FileExistsError(dest)
    bindings=json.loads((src/"action-bindings.json").read_text())
    if bindings.get("objectId")!=oid: raise ValueError("binding identity mismatch")
    save_structure(graph,a.module/"generated")
    for name in ("candidate.glb","action-bindings.json","quality-report.json"):
        shutil.copyfile(src/name,dest/name)
    shutil.copyfile(root/"verify.json",dest/"verify.json")
    (dest/"preview-status.json").write_text(json.dumps({"objectId":oid,"status":"candidate","reviewRequired":True,"registrationReady":False,"source":"image_recognition"},indent=2))
    manifest=a.module/"asset-transfer.json"
    data=json.loads(manifest.read_text())
    path=dest/"structure"/"structure.json"
    rel=path.relative_to(a.module).as_posix()
    if any(x["path"]==rel or x["id"]==oid+"_STRUCTURE" for x in data["files"]): raise ValueError("duplicate registration")
    b=path.read_bytes()
    data["files"].append({"id":oid+"_STRUCTURE","assetId":oid,"role":"registration-structure","path":rel,"sourceName":oid+" structure","mediaType":"application/json","sizeBytes":len(b),"sha256":hashlib.sha256(b).hexdigest()})
    manifest.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n")
if __name__=="__main__": main()
