"""Independent byte-level R3 GLB morph/skin audit. Python 3 + numpy."""
import sys,struct,json,hashlib
from pathlib import Path
import numpy as np

def glb(path):
    blob=Path(path).read_bytes()
    magic,version,total=struct.unpack_from("<4sII",blob)
    assert magic==b"glTF" and version==2 and total==len(blob)
    n,typ=struct.unpack_from("<I4s",blob,12);assert typ==b"JSON"
    doc=json.loads(blob[20:20+n]);off=20+n
    nb,typ=struct.unpack_from("<I4s",blob,off);assert typ==b"BIN\0"
    return doc,memoryview(blob)[off+8:off+8+nb]
def read(doc,buf,ai):
    a=doc["accessors"][ai];width={"SCALAR":1,"VEC2":2,"VEC3":3,"VEC4":4,"MAT4":16}[a["type"]]
    dtype={5120:"i1",5121:"u1",5122:"<i2",5123:"<u2",5125:"<u4",5126:"<f4"}[a["componentType"]]
    def view(bv,offset,n,w,dt):
        v=doc["bufferViews"][bv];d=np.dtype(dt);stride=v.get("byteStride",w*d.itemsize)
        return np.ndarray((n,w),dtype=d,buffer=buf,offset=v.get("byteOffset",0)+offset,strides=(stride,d.itemsize)).copy()
    data=view(a["bufferView"],a.get("byteOffset",0),a["count"],width,dtype) if "bufferView" in a else np.zeros((a["count"],width),dtype=dtype)
    if "sparse" in a:
        s=a["sparse"];i=s["indices"];v=s["values"]
        si=view(i["bufferView"],i.get("byteOffset",0),s["count"],1,{5121:"u1",5123:"<u2",5125:"<u4"}[i["componentType"]]).ravel()
        data[si]=view(v["bufferView"],v.get("byteOffset",0),s["count"],width,dtype)
    if a.get("normalized") and data.dtype.kind in ("u","i"):data=data.astype(float)/np.iinfo(data.dtype).max
    return data

def main(old_path,new_path,schema_path,output):
    old,_=glb(old_path);new,b=glb(new_path);schema=json.loads(Path(schema_path).read_text())
    def mapping(doc):return {n["name"]:doc["meshes"][n["mesh"]] for n in doc["nodes"] if "mesh" in n}
    a,c=mapping(old),mapping(new)
    def targets(m):return m.get("extras",{}).get("targetNames",[])
    assert set(a)==set(c)
    for name in a:assert set(targets(a[name])).issubset(targets(c[name])),name
    assert len(new["skins"])==1 and len(new["skins"][0]["joints"])==163
    count=0;maxerr=0.;maxinfluences=0;tri=0;checks={}
    for name,m in c.items():
        for pr in m["primitives"]:
            attr=pr["attributes"];p=read(new,b,attr["POSITION"]);tri+=new["accessors"][pr["indices"]]["count"]//3
            assert np.isfinite(p).all()
            if "WEIGHTS_0" in attr:
                w=read(new,b,attr["WEIGHTS_0"]);maxerr=max(maxerr,float(np.abs(w.sum(1)-1).max()))
                maxinfluences=max(maxinfluences,int((w>0).sum(1).max()))
    assert maxerr<1.e-5 and maxinfluences<=4
    for k,v in schema["controls"].items():
        for name in v["nodes"]:
            m=c[name];names=targets(m);assert all(t in names for t in v["targets"]), (name,k)
            idx=[names.index(t) for t in v["targets"]]
            for pr in m["primitives"]:
                d,e=[read(new,b,pr["targets"][i]["POSITION"]) for i in idx]
                assert np.isfinite(d).all() and np.isfinite(e).all()
                maxd=float(np.linalg.norm(d,axis=1).max());maxe=float(np.linalg.norm(e,axis=1).max())
                assert maxd>1.e-7 and maxe>1.e-7,(name,k,maxd,maxe)
                assert np.max(np.abs(d+e))<1.e-6,(name,k)
                count+=2
            checks[k]=v["nodes"]
    report={"passed":True,"approved":False,"source_meshes":len(a),"meshes":len(c),"triangles":tri,"bones":163,
      "old_body_morphs":len(targets(a["ContinuousBody"])),"new_body_morphs":len(targets(c["ContinuousBody"])),
      "new_anatomy_controls":len(checks),"morph_target_node_pairs_verified":count,"max_skin_weight_error":maxerr,"max_skin_influences":maxinfluences,
      "sha256":hashlib.sha256(Path(new_path).read_bytes()).hexdigest(),"size_bytes":Path(new_path).stat().st_size}
    Path(output).write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
if __name__=="__main__":main(*sys.argv[1:])

