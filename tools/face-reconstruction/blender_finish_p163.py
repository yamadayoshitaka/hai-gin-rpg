"""Blender BMesh finishing of original-reference intermediate GLB.

Keep original animation channels, skin weights, UVs and morph deltas byte-identical.
Edit only base positions and normals using Blender mesh operations, with protected
feature and seam vertices. This is a candidate generator, not an approval gate.
"""
import bpy, bmesh, sys, json, struct, hashlib
from pathlib import Path
import numpy as np

src, dst, strength_arg = sys.argv[sys.argv.index("--")+1:]
src, dst = Path(src), Path(dst)
strength = float(strength_arg)
raw = src.read_bytes()
n = struct.unpack_from("<I", raw, 12)[0]
g = json.loads(raw[20:20+n])
buf = bytearray(raw[28+n:])
assert raw[:4] == b"glTF" and len(raw) == struct.unpack_from("<I", raw, 8)[0]
assert len(g.get("animations", [])) == 24
types = {"SCALAR":1, "VEC3":3}
dtypes = {5126:"<f4",5125:"<u4",5123:"<u2",5121:"u1"}

def read(aid):
    a = g["accessors"][aid]
    assert "sparse" not in a and a.get("bufferView") is not None
    v = g["bufferViews"][a["bufferView"]]
    dt = np.dtype(dtypes[a["componentType"]]); k = types[a["type"]]
    return np.ndarray((a["count"],k),dtype=dt,buffer=buf,
        offset=v.get("byteOffset",0)+a.get("byteOffset",0),
        strides=(v.get("byteStride",k*dt.itemsize),dt.itemsize)).copy()

def append(oldid, arr):
    arr = np.ascontiguousarray(arr,dtype="<f4")
    a = dict(g["accessors"][oldid])
    assert a["componentType"] == 5126 and a["type"] == "VEC3"
    buf.extend(b"\0"*(-len(buf)%4)); off=len(buf); buf.extend(arr.tobytes())
    g["bufferViews"].append({"buffer":0,"byteOffset":off,"byteLength":arr.nbytes,"target":34962})
    a["bufferView"]=len(g["bufferViews"])-1
    a.pop("byteOffset",None); a.pop("sparse",None)
    a["min"]=arr.min(axis=0).tolist(); a["max"]=arr.max(axis=0).tolist()
    g["accessors"].append(a); return len(g["accessors"])-1

def taper(x, lo, hi, pad):
    return np.clip((x-lo)/pad,0,1)*np.clip((hi-x)/pad,0,1)

report={"blender":bpy.app.version_string,"strength":strength,"parts":[]}
for m in g["meshes"]:
    name=m.get("name","")
    if name not in ("head_neck","hair_fused"):
        continue
    p=m["primitives"][0]; a=p["attributes"]
    v=read(a["POSITION"]); oldnorm=read(a["NORMAL"])
    f=read(p["indices"]).reshape(-1,3)
    x,y,z=v.T
    if name=="head_neck":
        # Cheek only; retain eyes, nose, jaw/neck, lip and beard boundary.
        w=taper(abs(x),.036,.069,.007)*taper(y,.061,.091,.006)*taper(z,.043,.095,.007)
        cap=.00035
    else:
        # Crown only; preserve frontal hairline, ears, nape and sideburns.
        w=taper(y,.157,.235,.012)*taper(z,-.125,.043,.012)
        cap=.00055
    mesh=bpy.data.meshes.new("finish_"+name)
    mesh.from_pydata(v.tolist(),[],f.tolist()); mesh.update()
    bm=bmesh.new(); bm.from_mesh(mesh); bm.verts.ensure_lookup_table()
    selected=[q for q in bm.verts if w[q.index]>.01 and q.is_manifold and not q.is_boundary]
    protect=np.ones(len(v),bool)
    protect[[q.index for q in selected]]=False
    for _ in range(3):
        bmesh.ops.smooth_vert(bm,verts=selected,factor=.25*strength,
            use_axis_x=True,use_axis_y=True,use_axis_z=True)
    q=np.array([tuple(u.co) for u in bm.verts],dtype=np.float32)
    d=(q-v)*w[:,None]; d[protect]=0
    dist=np.linalg.norm(d,axis=1)
    d*=np.minimum(1,cap/np.maximum(dist,1e-12))[:,None]
    q=v+d
    for u in bm.verts:u.co=q[u.index]
    bm.normal_update()
    norm=np.array([tuple(u.normal) for u in bm.verts],dtype=np.float32)
    valid=(np.linalg.norm(norm,axis=1)>.5)&(~protect)
    blend=(w*.5*strength*valid)[:,None]
    nn=oldnorm*(1-blend)+norm*blend
    mag=np.linalg.norm(nn,axis=1)
    normal=oldnorm.copy()
    normal[valid]=nn[valid]/np.maximum(mag[valid,None],1e-12)
    assert np.isfinite(q).all() and np.isfinite(normal).all()
    if np.any(d):
        a["POSITION"]=append(a["POSITION"],q)
        a["NORMAL"]=append(a["NORMAL"],normal)
    report["parts"].append({"name":name,"selected":len(selected),"changed":int((np.linalg.norm(d,axis=1)>1e-7).sum()),"maxDisplacementMM":float(np.linalg.norm(d,axis=1).max()*1000)})
    bm.free(); bpy.data.meshes.remove(mesh)
# Mild PBR material adjustment; textures and vertex colors are not replaced.
for m in g.get("materials",[]):
    p=m.get("pbrMetallicRoughness",{})
    name=m.get("name","").lower()
    if "silver hair" in name:
        p["roughnessFactor"]=max(.0,min(1.,float(p.get("roughnessFactor",.73))+.04*strength))
g["asset"]["generator"]="P163 original-reference rebuild; Blender BMesh candidate"
g["buffers"][0]["byteLength"]=len(buf)
js=json.dumps(g,separators=(",",":")).encode();js+=b" "*(-len(js)%4)
dst.write_bytes(struct.pack("<4sII",b"glTF",2,28+len(js)+len(buf))+struct.pack("<I4s",len(js),b"JSON")+js+struct.pack("<I4s",len(buf),b"BIN\0")+buf)
report["sha256"]=hashlib.sha256(dst.read_bytes()).hexdigest()
report["releaseApproved"]=False
dst.with_suffix(".json").write_text(json.dumps(report,indent=2))
print(json.dumps(report))
