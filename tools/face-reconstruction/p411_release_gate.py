"""Fail closed; optimize GLB without altering any referenced bytes."""
import hashlib,json,struct,sys
from pathlib import Path
def require(v,msg):
    if not v:raise ValueError(msg)
def read_glb(p):
    raw=p.read_bytes()
    require(len(raw)>=28 and struct.unpack_from("<4sII",raw)==(b"glTF",2,len(raw)),"invalid GLB header")
    n,t=struct.unpack_from("<I4s",raw,12)
    require(t==b"JSON","no JSON chunk")
    doc=json.loads(raw[20:20+n]);off=20+n
    size,t=struct.unpack_from("<I4s",raw,off)
    require(t==b"BIN\x00" and off+8+size==len(raw),"unsupported GLB chunks")
    data=raw[off+8:]
    require(len(doc["buffers"])==1 and not doc["buffers"][0].get("uri"),"external buffers")
    return doc,data
def payload(v,data):
    require(v.get("buffer",0)==0,"external buffer view")
    start=v.get("byteOffset",0);end=start+v["byteLength"]
    require(0<=start<=end<=len(data),"invalid buffer view")
    return data[start:end]
def optimize(src,dst):
    d,b=read_glb(src)
    # Preserve compressed extension offsets; do not repack unsupported layouts.
    if "EXT_meshopt_compression" in d.get("extensionsUsed",[]):
        dst.write_bytes(src.read_bytes());return
    orig=[payload(v,b) for v in d["bufferViews"]]
    out=bytearray();seen={}
    for v,p in zip(d["bufferViews"],orig):
        k=hashlib.sha256(p).digest()
        old=seen.get(k)
        if old is not None and out[old:old+len(p)]==p:v["byteOffset"]=old
        else:
            out.extend(b"\0"*((-len(out))%4));v["byteOffset"]=len(out);seen[k]=len(out);out.extend(p)
    d["buffers"][0]["byteLength"]=len(out);out.extend(b"\0"*((-len(out))%4))
    j=json.dumps(d,separators=(",",":"),ensure_ascii=False).encode();j+=b" "*((-len(j))%4)
    dst.write_bytes(struct.pack("<4sII",b"glTF",2,28+len(j)+len(out))+struct.pack("<I4s",len(j),b"JSON")+j+struct.pack("<I4s",len(out),b"BIN\0")+out)
    e,z=read_glb(dst)
    require(all(payload(v,z)==p for v,p in zip(e["bufferViews"],orig)),"optimization changed buffer content")
    if dst.stat().st_size>src.stat().st_size:dst.write_bytes(src.read_bytes())
def check_quality(a):
    require(a.get("quality_pass") is True,"upstream quality is not PASS")
    require(a.get("hair_geometry_gate") is True,"hair contact gate not PASS")
    require(not a.get("not_validated"),"unvalidated items remain")
    require(a.get("releaseApproved") is False,"review publication contract")
    require(a.get("source_quality_pass") is True,"source quality not PASS")
    require(a.get("all_actions_verified") is True,"all actions not verified")
    require(a.get("visual_quality_pass") is True,"visual quality not PASS")
if __name__=="__main__":
    mode=sys.argv[1]
    if mode=="upstream":
        check_quality(json.loads(Path(sys.argv[2]).read_text()))
    elif mode=="optimize":
        src,dst,frames=map(Path,sys.argv[2:5])
        spec=json.loads(frames.read_text())
        d,_=read_glb(src)
        anim={a.get("name"):a for a in d.get("animations",[])}
        for name in spec["clips"]:
            require(name in anim,"missing exported named clip "+name)
            require(any(c["target"].get("path")=="weights" for c in anim[name]["channels"]),"no morph channel "+name)
        require("hair_sway_original" in anim,"hair animation absent")
        optimize(src,dst)
        d,_=read_glb(dst)
        require(dst.stat().st_size<100000000,"registry 100MB size cap")
        print(json.dumps({"before":src.stat().st_size,"after":dst.stat().st_size,"meshes":len(d["meshes"]),"animations":len(d["animations"]),"sha256":hashlib.sha256(dst.read_bytes()).hexdigest()}))
    else:raise ValueError("unknown mode")
