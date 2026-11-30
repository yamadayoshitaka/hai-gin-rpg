#!/usr/bin/env python3
"""P30 image-constrained anatomical prior fitting (not a trained image-to-3D model).
Input: original calibrated images, their semantic measurements, and a rigged
anatomical prior. No 360 generated images or old diagnostic hull are required.
Outputs review-only GLB. No fabricated image or quality approval."""
import argparse, hashlib, json, struct
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import sparse, ndimage as ndi
from scipy.sparse.linalg import factorized
from scipy.spatial import cKDTree
import trimesh

IDS=("commander-male","garan","shion")
REGIONS=("jaw","neck","jaw","neck","face","jaw","neck","face","ear","face")
REQUIRED_ACTIONS={"blink","joy","anger","sorrow","fun","jawOpen"}
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read_glb(path):
    data=path.read_bytes()
    magic,version,total=struct.unpack_from("<4sII",data)
    if magic!=b"glTF" or version!=2 or total!=len(data): raise ValueError("invalid GLB")
    n,typ=struct.unpack_from("<II",data,12)
    if typ!=0x4e4f534a: raise ValueError("missing JSON")
    doc=json.loads(data[20:20+n])
    off=20+n; m,typ=struct.unpack_from("<II",data,off)
    if typ!=0x004e4942 or off+8+m!=len(data): raise ValueError("one embedded BIN required")
    return doc,bytearray(data[off+8:off+8+m])
def write_glb(path,doc,buf):
    j=json.dumps(doc,separators=(",",":"),ensure_ascii=False).encode()
    j+=b" "*((-len(j))%4); buf+=b"\0"*((-len(buf))%4)
    path.write_bytes(struct.pack("<4sII",b"glTF",2,28+len(j)+len(buf))+struct.pack("<II",len(j),0x4e4f534a)+j+struct.pack("<II",len(buf),0x004e4942)+buf)
def accessor(doc,buf,i):
    a=doc["accessors"][i]; v=doc["bufferViews"][a["bufferView"]]
    if a.get("sparse") or v.get("buffer",0)!=0: raise ValueError("unsupported sparse/external accessor")
    dtype={5126:"<f4",5121:"u1",5123:"<u2",5125:"<u4"}[a["componentType"]]
    k={"SCALAR":1,"VEC3":3}[a["type"]]; d=np.dtype(dtype)
    stride=v.get("byteStride",k*d.itemsize)
    return np.ndarray((a["count"],k),dtype=d,buffer=buf,offset=v.get("byteOffset",0)+a.get("byteOffset",0),strides=(stride,d.itemsize))
def append_vec3(doc,buf,arr):
    arr=np.asarray(arr,dtype="<f4"); buf.extend(b"\0"*((-len(buf))%4)); off=len(buf)
    buf.extend(arr.tobytes())
    views=doc.setdefault("bufferViews",[]); views.append({"buffer":0,"byteOffset":off,"byteLength":arr.nbytes,"target":34962})
    accessors=doc["accessors"]; accessors.append({"bufferView":len(views)-1,"componentType":5126,"count":len(arr),"type":"VEC3","min":arr.min(axis=0).tolist(),"max":arr.max(axis=0).tolist()})
    return len(accessors)-1
def load_views(root,spec):
    out=[]
    for v in spec["views"]:
        image=root/v["image"]; mask=root/v["mask"]
        if sha(image)!=v["image_sha256"] or sha(mask)!=v["mask_sha256"]: raise ValueError("reference hash mismatch")
        if v["provenance"]!="official-reference": raise ValueError("synthetic references are not observations")
        a=np.asarray(Image.open(mask).convert("L"))>127
        if Image.open(image).size!=(a.shape[1],a.shape[0]) or not a.any() or a.all(): raise ValueError("invalid mask")
        if a[0].any() or a[-1].any() or a[:,0].any() or a[:,-1].any(): raise ValueError("cropped mask")
        P=np.asarray(v["projection"],float)
        if P.shape!=(2,4) or not np.isfinite(P).all() or np.linalg.matrix_rank(P[:,:3])!=2: raise ValueError("invalid projection")
        points={k:np.asarray(q,float) for k,q in v["landmarks_px"].items()}
        if any(q.shape!=(2,) or not np.isfinite(q).all() or not(0<=q[0]<a.shape[1] and 0<=q[1]<a.shape[0]) for q in points.values()): raise ValueError("invalid landmark")
        out.append((P,a,points))
    if len(out)<2 or len({v["image_sha256"] for v in spec["views"]})!=len(out): raise ValueError("at least two distinct reference images")
    if np.linalg.matrix_rank(np.concatenate([p[:,:3] for p,_,_ in out]))!=3: raise ValueError("insufficient camera diversity")
    return out
def proj(x,P): return x@P[:,:3].T+P[:,3]
def triangulate(views,anchors):
    out={}
    for name,a in anchors.items():
        obs=[(P,points[name]) for P,_,points in views if name in points]
        if len(obs)<2: continue
        A=np.concatenate([P[:,:3] for P,q in obs]); b=np.concatenate([q-P[:,3] for P,q in obs])
        x,_,rank,sv=np.linalg.lstsq(A,b,rcond=None)
        if rank!=3 or sv[-1]<.05*sv[0]: continue
        if max(np.linalg.norm(proj(x,P)-q) for P,q in obs)>5: raise ValueError("inconsistent landmark "+name)
        out[name]=(int(a["vertex"]),a["region"],x,obs)
    if not {"jaw","neck","face","ear"}.issubset({r for _,r,_,_ in out.values()}): raise ValueError("need measured anchors in all anatomical regions")
    return out
def silhouette(x,f,P,a):
    from PIL import ImageDraw
    xy=proj(x,P)
    im=Image.new("1",(a.shape[1],a.shape[0])); draw=ImageDraw.Draw(im)
    for tri in f: draw.polygon([tuple(xy[i]) for i in tri],fill=1)
    r=np.asarray(im,dtype=bool)
    return float(np.count_nonzero(r&a)/max(1,np.count_nonzero(r|a)))
def score(x,f,views,targets):
    d={r:[] for r in set(REGIONS)}
    for i,r,t,obs in targets.values():
        d[r].extend(float(np.linalg.norm(proj(x[i],P)-q)) for P,q in obs)
    return {r:float(np.sqrt(np.mean(np.square(a)))) for r,a in d.items()},[silhouette(x,f,P,m) for P,m,_ in views]
def geometry_ok(x,f,base_normals):
    m=trimesh.Trimesh(vertices=x,faces=f,process=False)
    return bool(np.isfinite(x).all() and np.all(m.area_faces>1e-12) and np.all(np.sum(m.face_normals*base_normals,axis=1)>.1))
def fit(x,f,views,targets):
    # Weld coincident UV seam vertices for the fitting field, keeping original GLB topology.
    _, first, inv=np.unique(np.round(x,7),axis=0,return_index=True,return_inverse=True)
    u=x[first]; n=len(u); wf=inv[f]
    e=np.unique(np.sort(np.vstack([wf[:,[0,1]],wf[:,[1,2]],wf[:,[2,0]]]),axis=1),axis=0); e=e[e[:,0]!=e[:,1]]
    i,j=e.T; A=sparse.coo_matrix((np.ones(2*len(e)),(np.r_[i,j],np.r_[j,i])),shape=(n,n)).tocsr()
    L=sparse.diags(np.asarray(A.sum(axis=1)).ravel())-A
    H=(L.T@L).tocsc(); solver={}
    baseline=trimesh.Trimesh(vertices=x,faces=f,process=False).face_normals
    scores,ious=score(x,f,views,targets); original_ious=ious[:]; history=[]
    for k in range(100):
        region=REGIONS[k%10]; selected=[v for v in targets.values() if v[1]==region]
        w=np.zeros(n); rhs=np.zeros((n,3))
        for vertex,_,target,_ in selected:
            ix=inv[vertex]; w[ix]+=1; rhs[ix]+=target-u[ix]
        protected=np.array([inv[v[0]] for v in targets.values() if v[1]!=region])
        w[protected]+=8
        if region not in solver: solver[region]=factorized(H+sparse.diags(.12+20*w).tocsc())
        delta=np.column_stack([solver[region](20*rhs[:,c]) for c in range(3)])
        length=np.linalg.norm(delta,axis=1); delta*=np.minimum(1,.004/np.maximum(length,1e-12))[:,None]
        proposed=u+(.5*.8**((k//10)%5))*delta; trial=proposed[inv]
        row={"iteration":k+1,"region":region,"accepted":False,"before_rmse_px":scores}
        if not geometry_ok(trial,f,baseline):
            row["status"]="invalid_geometry";history.append(row);continue
        s,ii=score(trial,f,views,targets)
        row.update(candidate_rmse_px=s,ious=ii)
        if s[region]<scores[region]-1e-6 and all(s[r]<=scores[r]+.1 for r in scores if r!=region) and all(a>=b-.002 and a>=c-.01 for a,b,c in zip(ii,ious,original_ious)):
            u=proposed; scores=s; ious=ii; row["accepted"]=True
        history.append(row)
    return u[inv],history,scores,ious
def normals(x,f):
    m=trimesh.Trimesh(vertices=x,faces=f,process=False)
    return np.asarray(m.vertex_normals)
def run(manifest,out):
    root=manifest.parent; spec=json.loads(manifest.read_text()); id=spec["id"]
    if id not in IDS: raise ValueError("unknown character")
    prior=root/spec["prior_glb"]
    if sha(prior)!=spec["prior_sha256"]: raise ValueError("prior hash mismatch")
    if "diagnostic" in prior.name.lower(): raise ValueError("diagnostic mesh is not an anatomical prior")
    doc,buf=read_glb(prior)
    mesh=doc["meshes"][spec["skin_mesh"]]; prim=mesh["primitives"][spec["skin_primitive"]]
    if prim.get("mode",4)!=4: raise ValueError("triangular skin required")
    names=set(mesh.get("extras",{}).get("targetNames",[]))
    if not REQUIRED_ACTIONS.issubset(names): raise ValueError("anatomical prior lacks required facial targets")
    x=accessor(doc,buf,prim["attributes"]["POSITION"]).astype(float).copy()
    f=accessor(doc,buf,prim["indices"]).astype(int).reshape(-1,3).copy()
    if len(x)<5000 or len(f)<8000: raise ValueError("anatomical prior too sparse")
    views=load_views(root,spec); targets=triangulate(views,spec["anchors"])
    if any(not 0<=i<len(x) for i,_,_,_ in targets.values()): raise ValueError("anchor out of range")
    new,history,scores,ious=fit(x,f,views,targets)
    # Preserve named morph position offsets and animation channels; recalculate morph normal offsets.
    # Other facial parts are not deformed here; visual approval remains explicitly false.
    base_norm=normals(new,f); prim["attributes"]["POSITION"]=append_vec3(doc,buf,new)
    prim["attributes"]["NORMAL"]=append_vec3(doc,buf,base_norm); prim["attributes"].pop("TANGENT",None)
    for t in prim.get("targets",[]):
        if "POSITION" in t:
            dp=accessor(doc,buf,t["POSITION"]).astype(float).copy()
            t["NORMAL"]=append_vec3(doc,buf,normals(new+dp,f)-base_norm)
        t.pop("TANGENT",None)
    doc["buffers"][0]["byteLength"]=len(buf)
    out.mkdir(parents=True,exist_ok=True); output=out/(id+"_P30_REVIEW_ONLY.glb")
    write_glb(output,doc,buf)
    report={"id":id,"input_manifest_sha256":sha(manifest),"prior_sha256":sha(prior),"output_sha256":sha(output),"iterations":len(history),"accepted_iterations":sum(h["accepted"] for h in history),"history":history,"regional_rmse_px":scores,"reference_ious":ious,"action_names":sorted(names),"releaseApproved":False,"unverified":["independent neural inference","anatomical self-intersections","oral and eye parts alignment","hair and beard refitting","expression visual quality","speech audio synchronization"]}
    (out/(id+"_P30_audit.json")).write_text(json.dumps(report,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("reference_root",type=Path);p.add_argument("output",type=Path);a=p.parse_args()
    # Preflight all three before producing any candidate.
    manifests=[a.reference_root/i/"manifest.json" for i in IDS]
    for m in manifests:
        if not m.is_file(): raise SystemExit("missing reference manifest: "+str(m))
    for m in manifests: run(m,a.output)
