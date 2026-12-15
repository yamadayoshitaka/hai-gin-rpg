"""Canonical stage object catalog and safe texture sampling upgrade."""
import argparse, collections, hashlib, json, os, posixpath, re, shutil, struct, tempfile
from pathlib import Path
from urllib.parse import urlsplit, unquote

CATALOGS=("stage-output/review-catalog.json","assets/stage-models/review-catalog.json","assets/stage-models/manifest.json")
MASTER="stage-output/object-master.json"
def glb_quality(path, improve=True):
    with path.open("rb") as f:
        magic,version,total=struct.unpack("<4sII",f.read(12))
        length,kind=struct.unpack("<I4s",f.read(8))
        if magic!=b"glTF" or version!=2 or total!=path.stat().st_size or kind!=b"JSON":raise ValueError(str(path))
        doc=json.loads(f.read(length));tail=f.tell()
    textures=doc.get("textures",[]);materials=doc.get("materials",[]);samplers=doc.get("samplers",[])
    changed=False
    if textures and improve:
        for t in textures:
            if "sampler" not in t:
                if not changed:doc.setdefault("samplers",samplers)
                if not samplers or samplers[-1]!={"magFilter":9729,"minFilter":9987}:
                    samplers.append({"magFilter":9729,"minFilter":9987})
                t["sampler"]=len(samplers)-1;changed=True
        for s in samplers:
            # Preserve explicitly nearest/pixel-art sampling.
            if s.get("magFilter")==9728 or s.get("minFilter") in (9728,9984,9986):continue
            if s.get("minFilter")!=9987:
                s["minFilter"]=9987;changed=True
            if "magFilter" not in s:s["magFilter"]=9729;changed=True
    if changed:
        raw=json.dumps(doc,separators=(",",":"),ensure_ascii=False).encode();raw+=b" "*(-len(raw)%4)
        tmp=path.with_suffix(".master.tmp")
        try:
            with path.open("rb") as old,tmp.open("wb") as out:
                out.write(struct.pack("<4sII",b"glTF",2,20+len(raw)+total-tail))
                out.write(struct.pack("<I4s",len(raw),b"JSON"));out.write(raw)
                old.seek(tail);shutil.copyfileobj(old,out,1024*1024)
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)
    return {"texture_count":len(textures),"normal_map_count":sum("normalTexture" in m for m in materials),"pbr_roughness_count":sum("metallicRoughnessTexture" in m.get("pbrMetallicRoughness",{}) for m in materials),"material_count":len(materials),"mesh_count":len(doc.get("meshes",[])),"embedded_named_nodes":sum(bool(n.get("name")) for n in doc.get("nodes",[])),"bytes":path.stat().st_size,"sampling_upgraded":changed}
def category(e):
    raw=str(e.get("id") or e.get("name") or e.get("url") or "").lower()
    if re.search(r"tree|bush|rock|flower|grass",raw) and "tile-" not in raw:return "nature"
    if re.search(r"tile-|road|bridge|terrain",raw):return "terrain"
    if re.search(r"castle|house|church|inn-|shop|manor|building|architecture",raw):return "building"
    if re.search(r"crate|barrel|furniture|chair|table|prop|lamp|book|vase",raw):return "prop"
    return e.get("category") or e.get("kind") or "other"
def resolve(root,base,url):
    u=urlsplit(url)
    if u.scheme or u.netloc:raise ValueError("External object URL: "+url)
    p=(base/unquote(u.path)).resolve()
    if not p.is_relative_to(root):raise ValueError("Path escape: "+url)
    return p
def publish(root,improve=True):
    root=root.resolve();master=root/MASTER;base=master.parent
    rows={};files={};missing=[]
    for cat in CATALOGS:
        path=root/cat
        if not path.is_file():continue
        data=json.loads(path.read_text())
        for source in data.get("models",data.get("assets",[])):
            url=source.get("url") or source.get("glb")
            if not url:continue
            e=dict(source);ident=e.get("id") or url
            if ident in rows:continue
            e["id"]=ident;e["category"]=category(e);e["source_catalog"]=cat
            asset=resolve(root,path.parent,url)
            e["url"]=os.path.relpath(asset,base).replace(os.sep,"/")
            for key in ("state_variants","lod_variants"):
                e[key]={k:os.path.relpath(resolve(root,path.parent,v),base).replace(os.sep,"/") for k,v in (e.get(key) or {}).items()}
            for rel in [e["url"],*e["state_variants"].values(),*e["lod_variants"].values()]:
                p=resolve(root,base,rel)
                if not p.is_file():missing.append({"id":ident,"path":rel});continue
                if p.suffix.lower()==".glb" and p not in files:files[p]=glb_quality(p,improve)
            e["available"]=asset.is_file()
            if asset in files:
                q=files[asset];e.update({k:v for k,v in q.items() if k!="sampling_upgraded"})
                if e.get("sha256"):e["sha256"]=hashlib.sha256(asset.read_bytes()).hexdigest()
            rows[ident]=e
    if not rows:raise RuntimeError("Empty object master")
    # Keep the generation catalog fingerprint valid after sampler-only changes.
    for cat in CATALOGS:
        path=root/cat
        if not path.is_file():continue
        data=json.loads(path.read_text());dirty=False
        for e in data.get("models",data.get("assets",[])):
            url=e.get("url") or e.get("glb")
            if not url:continue
            asset=resolve(root,path.parent,url)
            if asset in files and files[asset]["sampling_upgraded"]:
                e["bytes"]=files[asset]["bytes"]
                if e.get("sha256"):e["sha256"]=hashlib.sha256(asset.read_bytes()).hexdigest()
                dirty=True
        if dirty:path.write_text(json.dumps(data,ensure_ascii=False,indent=2))
    models=list(rows.values())
    summary={"registered":len(models),"available":sum(e["available"] for e in models),"missing_references":missing,"categories":dict(collections.Counter(e["category"] for e in models)),"unique_glb_files":len(files),"sampling_upgraded":sum(x["sampling_upgraded"] for x in files.values()),"without_textures":[e["id"] for e in models if not e.get("texture_count")],"without_normal_maps":[e["id"] for e in models if not e.get("normal_map_count")],"shared_mapchips":sum(bool(e.get("shared_mapchip")) and not e.get("alias_of") for e in models)}
    master.write_text(json.dumps({"schema_version":1,"models":models,"summary":summary},ensure_ascii=False,indent=2))
    # Canonical URL lives beside the stage catalog; old catalog remains for build tools.
    old="'./stage-output/review-catalog.json','./assets/stage-models/review-catalog.json','./assets/stage-models/manifest.json'"
    for name in ("stage-asset-viewer.html","silver-reign-field.html"):
        p=root/name
        if p.is_file():
            s=p.read_text();s=s.replace(old,"'./stage-output/object-master.json'")
            if "object-master.json" not in s:raise RuntimeError("Missing master consumer: "+name)
            p.write_text(s)
    for name in ("world-mapchips.mjs","world-tree-detail.mjs"):
        p=root/"world-preview/src"/name
        if p.is_file():p.write_text(p.read_text().replace("stage-output/review-catalog.json","stage-output/object-master.json"))
    if missing:print("OBJECT MASTER missing references:",len(missing))
    print("OBJECT MASTER",json.dumps(summary,ensure_ascii=False))
    return summary
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("root",type=Path);p.add_argument("--audit-only",action="store_true");a=p.parse_args();publish(a.root,not a.audit_only)
