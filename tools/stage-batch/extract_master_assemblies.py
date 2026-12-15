"""Extract static furniture assemblies as an independently editable shared GLB pack.
Preserve original node-local geometry and lifecycle metadata; never delete source nodes.
The pack uses a single binary payload and shared textures, not one copy per placement.
"""
import argparse,copy,hashlib,json,re,struct
from pathlib import Path

def read_glb(p):
    raw=p.read_bytes()
    magic,version,total=struct.unpack_from("<4sII",raw)
    if (magic,version,total)!=(b"glTF",2,len(raw)):raise ValueError("Invalid GLB")
    n,k=struct.unpack_from("<I4s",raw,12)
    if k!=b"JSON":raise ValueError("Missing JSON")
    doc=json.loads(raw[20:20+n]);pos=20+n
    n,k=struct.unpack_from("<I4s",raw,pos)
    if k!=b"BIN\x00":raise ValueError("Missing BIN")
    return doc,raw[pos+8:pos+8+n]

def write_glb(p,doc,blob):
    raw=json.dumps(doc,ensure_ascii=False,separators=(",",":")).encode()
    raw+=b" "*(-len(raw)%4);blob+=b"\0"*(-len(blob)%4)
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes(struct.pack("<4sII",b"glTF",2,28+len(raw)+len(blob))+struct.pack("<I4s",len(raw),b"JSON")+raw+struct.pack("<I4s",len(blob),b"BIN\x00")+blob)

def extract(source,output):
    doc,blob=read_glb(source)
    groups={}
    for i,n in enumerate(doc.get("nodes",[])):
        e=n.get("extras") or {}
        key=e.get("furniture_assembly")
        if key is None or "mesh" not in n:continue
        if "skin" in n or n.get("children") or "extensions" in n:continue
        groups.setdefault(str(key),[]).append(i)
    if not groups:raise ValueError("No tagged furniture assemblies")
    # Keep only dependencies of selected static meshes. Accessor/buffer view
    # compaction shares each texture and vertex buffer across the entire pack.
    out={"asset":{"version":"2.0","generator":"SILVER REIGN furniture master"},"scene":0,"scenes":[{"nodes":[]}],"nodes":[]}
    for k in ("extensionsUsed","extensionsRequired"):
        if k in doc:out[k]=[x for x in doc[k] if x!="KHR_lights_punctual"]
    mappings={};binary=bytearray()
    def take(kind,index):
        m=mappings.setdefault(kind,{})
        if index in m:return m[index]
        src=copy.deepcopy(doc[kind][index]);dst=out.setdefault(kind,[]);new=len(dst);m[index]=new;dst.append(src)
        if kind=="bufferViews":
            if src.get("buffer",0)!=0 or src.get("extensions"):raise ValueError("Unsupported buffer view")
            old=src.get("byteOffset",0);binary.extend(b"\0"*(-len(binary)%4));src["byteOffset"]=len(binary)
            binary.extend(blob[old:old+src["byteLength"]]);src["buffer"]=0
        elif kind=="accessors":
            if "bufferView" in src:src["bufferView"]=take("bufferViews",src["bufferView"])
            for part in ("indices","values"):
                if part in src.get("sparse",{}):
                    p=src["sparse"][part];p["bufferView"]=take("bufferViews",p["bufferView"])
        elif kind=="meshes":
            for prim in src["primitives"]:
                if prim.get("extensions"):raise ValueError("Unsupported compressed primitive")
                prim["attributes"]={k:take("accessors",v) for k,v in prim["attributes"].items()}
                if "indices" in prim:prim["indices"]=take("accessors",prim["indices"])
                if "material" in prim:prim["material"]=take("materials",prim["material"])
                if "targets" in prim:prim["targets"]=[{k:take("accessors",v) for k,v in t.items()} for t in prim["targets"]]
        elif kind=="materials":
            def visit(x):
                if isinstance(x,dict):
                    for k,v in x.items():
                        if k.endswith("Texture") and isinstance(v,dict) and "index" in v:v["index"]=take("textures",v["index"])
                        else:visit(v)
                elif isinstance(x,list):
                    for v in x:visit(v)
            visit(src)
        elif kind=="textures":
            if "source" in src:src["source"]=take("images",src["source"])
            if "sampler" in src:src["sampler"]=take("samplers",src["sampler"])
            for ext in src.get("extensions",{}).values():
                if "source" in ext:ext["source"]=take("images",ext["source"])
        elif kind=="images":
            if "bufferView" not in src:raise ValueError("External furniture texture")
            src["bufferView"]=take("bufferViews",src["bufferView"])
        return new
    records=[];names=set()
    for key,ids in sorted(groups.items()):
        gid="furniture-"+hashlib.sha256(key.encode()).hexdigest()[:16]
        children=[];parts=[]
        rootidx=len(out["nodes"]);out["nodes"].append({"name":gid,"children":children,"extras":{"master_id":gid,"assembly":key}})
        out["scenes"][0]["nodes"].append(rootidx)
        for i in ids:
            n=doc["nodes"][i];name=n.get("name")
            if not name or name in names:raise ValueError("Furniture part name not unique")
            names.add(name);part=copy.deepcopy(n);part["mesh"]=take("meshes",n["mesh"])
            # Existing placements remain authoritative. Standalone pack nodes
            # retain the original relative transform for lossless reassembly.
            part.setdefault("extras",{})["master_id"]=gid
            part["extras"]["master_source_node"]=name
            children.append(len(out["nodes"]));out["nodes"].append(part)
            parts.append({"node":name,"damage_group":n.get("extras",{}).get("damage_group"),"source_node":i})
        records.append({"id":gid,"assembly":key,"node":gid,"parts":parts,"category":"furniture","backend":"glb_pack"})
    out["buffers"]=[{"byteLength":len(binary)}]
    write_glb(output,out,bytes(binary))
    return {"source":source.name,"source_sha256":hashlib.sha256(source.read_bytes()).hexdigest(),"pack":output.name,"assemblies":records,"parts":len(names),"bytes":output.stat().st_size}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("source",type=Path);p.add_argument("output",type=Path);a=p.parse_args()
    report=extract(a.source,a.output);a.output.with_suffix(".json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print("Furniture master:",len(report["assemblies"]),"assemblies",report["parts"],"parts",report["bytes"],"bytes")
