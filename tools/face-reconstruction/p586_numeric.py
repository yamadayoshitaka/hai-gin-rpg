"""Conservative GLB numeric equivalence audit: reject on ambiguity or changed values."""
import json,struct,sys
from pathlib import Path
import numpy as np

def load(path):
    with open(path,"rb") as f:
        magic,version,total=struct.unpack("<4sII",f.read(12))
        if magic!=b"glTF" or version!=2: raise ValueError("invalid GLB")
        n,t=struct.unpack("<II",f.read(8))
        if t!=0x4e4f534a: raise ValueError("missing JSON")
        d=json.loads(f.read(n))
        n,t=struct.unpack("<II",f.read(8))
        if t!=0x004e4942: raise ValueError("missing binary buffer")
        return d,f.read(n)

def inspect(path):
    d,b=load(path)
    nodes=d.get("nodes",[])
    def name(i): return nodes[i].get("name",str(i))
    def view(index,offset,count,k,dt):
        v=d["bufferViews"][index]
        if v.get("buffer",0)!=0: raise ValueError("external buffer")
        return np.ndarray((count,k),dtype=dt,buffer=b,offset=v.get("byteOffset",0)+offset,strides=(v.get("byteStride",dt.itemsize*k),dt.itemsize)).copy()
    def read(i):
        a=d["accessors"][i]
        dt=np.dtype({5120:"i1",5121:"u1",5122:"<i2",5123:"<u2",5125:"<u4",5126:"<f4"}[a["componentType"]])
        k={"SCALAR":1,"VEC2":2,"VEC3":3,"VEC4":4,"MAT4":16}[a["type"]]
        result=view(a["bufferView"],a.get("byteOffset",0),a["count"],k,dt) if "bufferView" in a else np.zeros((a["count"],k),dtype=dt)
        if "sparse" in a:
            sp=a["sparse"]
            idx=sp["indices"]; val=sp["values"]
            it=np.dtype({5121:"u1",5123:"<u2",5125:"<u4"}[idx["componentType"]])
            indices=view(idx["bufferView"],idx.get("byteOffset",0),sp["count"],1,it).ravel()
            if np.any(indices>=a["count"]): raise ValueError("sparse index out of range")
            result[indices]=view(val["bufferView"],val.get("byteOffset",0),sp["count"],k,dt)
        return result
    data={}
    def put(key,val):
        if key in data: raise ValueError("duplicate audit key "+key)
        data[key]=val
    for si,s in enumerate(d.get("skins",[])):
        key="skin/"+str(si)+"/"
        joints=s["joints"]
        if "inverseBindMatrices" in s: put(key+"inverse_bind",read(s["inverseBindMatrices"]))
        for j in joints:
            node=nodes[j]
            for field,default in (("translation",[0,0,0]),("rotation",[0,0,0,1]),("scale",[1,1,1]),("matrix",[])):
                put(key+name(j)+"/"+field,np.array(node.get(field,default)))
    for a in d.get("animations",[]):
        for channel in a["channels"]:
            target=channel["target"]
            s=a["samplers"][channel["sampler"]]
            key="animation/"+a.get("name","")+"/"+name(target["node"])+"/"+target["path"]+"/"+s.get("interpolation","LINEAR")
            put(key+"/time",read(s["input"]))
            put(key+"/value",read(s["output"]))
    for node in nodes:
        if "mesh" not in node: continue
        mesh=d["meshes"][node["mesh"]]
        key="mesh/"+node.get("name","")+"/"
        for i,p in enumerate(mesh["primitives"]):
            for attr,acc in p["attributes"].items():
                if attr.startswith(("JOINTS_","WEIGHTS_")) or (not node.get("name","").startswith("hair_") and attr in ("POSITION","NORMAL")):
                    put(key+str(i)+"/"+attr,read(acc))
            for j,t in enumerate(p.get("targets",[])):
                for attr,acc in t.items(): put(key+str(i)+"/morph/"+str(j)+"/"+attr,read(acc))
    return data

def compare(before,after):
    a,b=inspect(before),inspect(after)
    errors=[]
    for k in sorted(set(a)|set(b)):
        if k not in a or k not in b: errors.append({"key":k,"reason":"missing"}); continue
        x,y=a[k],b[k]
        if x.shape!=y.shape: errors.append({"key":k,"reason":"shape"}); continue
        if not np.allclose(x,y,rtol=0,atol=1e-6,equal_nan=False):
            errors.append({"key":k,"reason":"value","max_delta":float(np.max(np.abs(x.astype(float)-y.astype(float))))})
    return {"numeric_pass":not errors,"checks":len(a),"errors":errors,"atol":1e-6,"scope":"bone transforms, inverse binds, animation keyframes, morph deltas, skin weights and non-hair positions/normals; not visual playback"}
if __name__=="__main__":
    a,b,out=sys.argv[1:4]
    try: report=compare(a,b)
    except Exception as exc: report={"numeric_pass":False,"error":str(exc)}
    Path(out).write_text(json.dumps(report,indent=2))
    if not report["numeric_pass"]: raise SystemExit(1)
