"""Texture and GLB candidate optimization; no changes to collision, rig or animation.
Original PBR maps are retained; missing channels receive deterministic trial maps.
Evaluate lossless storage and perceptual fidelity, never claim artistic approval.
"""
import argparse,copy,hashlib,io,json,math,re,struct,time,tempfile,shutil
from pathlib import Path
import numpy as np
from PIL import Image
def read(p):
    with p.open("rb") as f:
        magic,v,n=struct.unpack("<4sII",f.read(12));l,k=struct.unpack("<I4s",f.read(8))
        if magic!=b"glTF" or v!=2 or n!=p.stat().st_size or k!=b"JSON":raise ValueError("invalid GLB")
        d=json.loads(f.read(l));l,k=struct.unpack("<I4s",f.read(8))
        if k!=b"BIN\x00":raise ValueError("no embedded binary")
        return d,f.read(l)
def write(p,d,b):
    j=json.dumps(d,separators=(",",":"),ensure_ascii=False).encode();j+=b" "*(-len(j)%4);b+=b"\0"*(-len(b)%4)
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes(struct.pack("<4sII",b"glTF",2,28+len(j)+len(b))+struct.pack("<I4s",len(j),b"JSON")+j+struct.pack("<I4s",len(b),b"BIN\x00")+b)
def candidate(src,dst,allow_new_maps=True):
    d,blob=read(src);original=copy.deepcopy(d);old=blob
    if len(d.get("buffers",[]))!=1 or d["buffers"][0].get("uri"):raise ValueError("external buffer")
    views=d.setdefault("bufferViews",[]);images=d.setdefault("images",[]);textures=d.setdefault("textures",[]);samplers=d.setdefault("samplers",[])
    if any(v.get("extensions") or v.get("buffer",0)!=0 for v in views):raise ValueError("compressed or external buffer view")
    data=[blob[v.get("byteOffset",0):v.get("byteOffset",0)+v["byteLength"]] for v in views]
    events=[];skips=[];trials=0
    image_roles={}
    def roles(x,k=""):
        if isinstance(x,dict):
            for key,val in x.items():
                if key.endswith("Texture") and isinstance(val,dict) and "index" in val:
                    t=textures[val["index"]];index=t.get("source")
                    if index is not None:image_roles.setdefault(index,set()).add(key)
                else:roles(val,key)
        elif isinstance(x,list):
            for v in x:roles(v,k)
    roles(d.get("materials",[]))
    # Lossless PNG optimization only; normal, alpha and basecolor pixels unchanged.
    for i,im in enumerate(images):
        if "bufferView" not in im:continue
        v=im["bufferView"];raw=data[v]
        if im.get("mimeType")!="image/png":continue
        try:
            with Image.open(io.BytesIO(raw)) as image:
                best=raw;pixels=image.convert("RGBA").tobytes()
                for level in (3,6,9):
                    stream=io.BytesIO();image.save(stream,format="PNG",compress_level=level,optimize=level==9);trials+=1
                    c=stream.getvalue()
                    if len(c)<len(best) and Image.open(io.BytesIO(c)).convert("RGBA").tobytes()==pixels:best=c
                if best!=raw:data[v]=best;events.append({"image":i,"before":len(raw),"after":len(best),"pixel_exact":True})
        except Exception as e:skips.append({"image":i,"reason":str(e)})
    # Generate missing UV only on ordinary FLOAT position buffers, never mutate existing UVs.
    accessors=d.setdefault("accessors",[])
    def append_view(raw,target=None):
        v={"buffer":0,"byteLength":len(raw)}
        if target:v["target"]=target
        views.append(v);data.append(raw);return len(views)-1
    def uv_for(prim):
        at=prim.get("attributes",{})
        if "TEXCOORD_0" in at:return True
        if "POSITION" not in at:return False
        a=accessors[at["POSITION"]]
        if a.get("componentType")!=5126 or a.get("type")!="VEC3" or "sparse" in a:return False
        v=views[a["bufferView"]];stride=v.get("byteStride",12)
        p=np.ndarray((a["count"],3),dtype="<f4",buffer=data[a["bufferView"]],offset=a.get("byteOffset",0),strides=(stride,4))
        span=np.ptp(p,axis=0);axes=np.argsort(span)[-2:];u=(p[:,axes]-p[:,axes].min(axis=0))/np.maximum(span[axes],1e-6)
        if not np.isfinite(u).all():return False
        uv=np.asarray(u,dtype="<f4");idx=append_view(uv.tobytes(),34962)
        at["TEXCOORD_0"]=len(accessors);accessors.append({"bufferView":idx,"componentType":5126,"count":len(uv),"type":"VEC2","min":uv.min(axis=0).tolist(),"max":uv.max(axis=0).tolist()})
        return True
    mats=d.get("materials",[]);uses={}
    for mesh in d.get("meshes",[]):
        for p in mesh.get("primitives",[]):
            if "material" in p:uses.setdefault(p["material"],[]).append(p)
    cache={}
    def add(rgb,name):
        f=io.BytesIO();Image.fromarray(rgb).save(f,format="PNG",compress_level=6)
        i=len(images);images.append({"bufferView":append_view(f.getvalue()),"mimeType":"image/png","name":name})
        if not samplers:samplers.append({"magFilter":9729,"minFilter":9987})
        t=len(textures);textures.append({"source":i,"sampler":0});return t
    for i,m in enumerate(mats) if allow_new_maps else []:
        pbr=m.setdefault("pbrMetallicRoughness",{});name=m.get("name","").lower()
        if "normalTexture" in m and "metallicRoughnessTexture" in pbr:continue
        if m.get("alphaMode","OPAQUE")!="OPAQUE" or re.search("glass|water|flame|eye|emiss",name) or "KHR_materials_unlit" in m.get("extensions",{}):continue
        if not uses.get(i):continue
        # Avoid editing a primitive with custom compressed streams or unmapped existing texture transforms.
        if any(p.get("extensions") for p in uses[i]):skips.append({"material":i,"reason":"compressed mesh"});continue
        base=pbr.get("baseColorTexture")
        if base and (base.get("texCoord",0)!=0 or base.get("extensions")):continue
        if not all(uv_for(p) for p in uses[i]):skips.append({"material":i,"reason":"UV unsupported"});continue
        family="metal" if pbr.get("metallicFactor",0)>.4 or re.search("steel|metal|silver|gold|iron",name) else "wood" if re.search("wood|bark",name) else "fabric" if re.search("cloth|fabric|linen|robe",name) else "leather" if "leather" in name else "foliage" if re.search("leaf|foliage|grass|plant",name) else "ceramic" if re.search("ceramic|pottery|porcelain|tile",name) else "soil" if re.search("soil|dirt|mud|sand",name) else "stone"
        key=(family,base["index"] if base else -1)
        if key not in cache:
            rng=np.random.default_rng(1301+sum(map(ord,family)));n=256;y,x=np.mgrid[:n,:n]/n
            h=rng.normal(0,.008,(n,n))
            if family=="metal":h+=.02*np.sin(x*math.tau*37+y*.3)+.006*np.sin(y*math.tau*61+x*2)
            elif family=="wood":h+=.035*np.sin(x*math.tau*12+.8*np.sin(y*math.tau*3))+.012*np.sin(x*math.tau*43+1.2*np.sin(y*math.tau*2))
            elif family=="fabric":h+=.025*np.sin(x*math.tau*48)*np.sin(y*math.tau*48)
            elif family=="leather":h+=.012*np.sin(x*math.tau*31)*np.sin(y*math.tau*29)
            elif family=="foliage":h+=.014*np.sin((x+abs(y-.5))*math.tau*18)
            elif family=="ceramic":h+=.004*np.sin(x*math.tau*9+y*math.tau*7)
            elif family=="soil":h+=.025*rng.normal(0,1,(n,n))
            else:h+=.012*np.sin(x*math.tau*19+y*math.tau*13)+.009*np.sin(x*math.tau*7-y*math.tau*11)
            if base:
                try:
                    im=images[textures[base["index"]]["source"]];a=np.asarray(Image.open(io.BytesIO(data[im["bufferView"]])).convert("L").resize((n,n),Image.Resampling.LANCZOS),dtype=np.float32)/255
                    h+=.06*(a-.5)
                except Exception:pass
            dx=(np.roll(h,-1,1)-np.roll(h,1,1));dy=(np.roll(h,-1,0)-np.roll(h,1,0))
            normal=np.stack((-dx,dy,np.ones_like(h)),axis=-1);normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
            orm=np.ones((n,n,3),dtype=np.uint8)*255;roughness={"metal":.38,"wood":.76,"fabric":.91,"leather":.68,"foliage":.83,"ceramic":.42,"soil":.94,"stone":.85}[family]
            orm[:,:,1]=np.uint8(np.clip(roughness+h,.2,1)*255)
            cache[key]=(add(np.uint8((normal*.5+.5)*255),family+"_normal_candidate"),add(orm,family+"_rough_candidate"))
        normal,rough=cache[key];added=[]
        if "normalTexture" not in m:m["normalTexture"]={"index":normal,"scale":.3};added.append("normal")
        if "metallicRoughnessTexture" not in pbr:pbr["metallicRoughnessTexture"]={"index":rough};added.append("roughness")
        events.append({"material":i,"family":family,"added":added,"review":"procedural microdetail; generated UVs require fit review"})
    if not events:return {"status":"unchanged","trials":trials,"skips":skips}
    # Validate all old accessors, animation and skin references, and old geometry bytes.
    assert d["accessors"][:len(original.get("accessors",[]))]==original.get("accessors",[])
    for key in ("nodes","animations","skins","scenes"):assert d.get(key)==original.get(key)
    for a in original.get("accessors",[]):
        if "bufferView" in a:
            v=a["bufferView"];orig=original["bufferViews"][v];assert data[v]==old[orig.get("byteOffset",0):orig.get("byteOffset",0)+orig["byteLength"]]
    b=bytearray()
    for v,raw in zip(views,data):
        b.extend(b"\0"*(-len(b)%4));v["byteOffset"]=len(b);v["byteLength"]=len(raw);b.extend(raw)
    d["buffers"][0]["byteLength"]=len(b);write(dst,d,bytes(b))
    return {"status":"candidate","before":src.stat().st_size,"after":dst.stat().st_size,"trials":trials,"changes":events,"skips":skips,"original_geometry_unchanged":True,"artistic_approved":False}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("source",type=Path);a.add_argument("output",type=Path);a.add_argument("--budget",type=int,default=5400);a.add_argument("--runtime-policy",action="store_true");x=a.parse_args()
    x.output.mkdir(parents=True,exist_ok=True);start=time.monotonic();rows=[]
    # LOD identity comes from the current source catalog, not invented distance thresholds.
    # Shared / unknown assets may be visible far away and must remain cost-neutral.
    roles={}
    if x.runtime_policy:
        for filename in ("review-catalog.json","object-master.json"):
            registry=x.source/filename
            if not registry.is_file():continue
            for item in json.loads(registry.read_text()).get("models",[]):
                lod=item.get("lod_variants") or {}
                base=item.get("url")
                def mark(rel,tier):
                    if not rel:return
                    p=(x.source/rel.split("?")[0]).resolve()
                    if p.is_relative_to(x.source.resolve()):roles.setdefault(p,set()).add(tier)
                mark(base,"near-only" if "lod-1" in lod and "lod-2" in lod and all((x.source/lod[k].split("?")[0]).is_file() for k in ("lod-1","lod-2")) else "shared")
                for key,rel in lod.items():mark(rel,"mid" if key=="lod-1" else "far")
                for rel in (item.get("state_variants") or {}).values():mark(rel,"shared")
    paths=sorted(x.source.rglob("*.glb"))
    for p in paths:
        rel=p.relative_to(x.source)
        tier=roles.get(p.resolve(),{"unclassified"}) if x.runtime_policy else {"review-only"}
        allow_new_maps=not x.runtime_policy or tier=={"near-only"}
        if time.monotonic()-start>x.budget:row={"status":"deferred_budget"}
        else:
            try:
                # Iterate actual candidates until convergence or four passes.
                passes=[];current=p;target=x.output/rel
                with tempfile.TemporaryDirectory(prefix="quality-regress-") as temp:
                    for iteration in range(4):
                        if time.monotonic()-start>x.budget:break
                        next_path=Path(temp)/f"pass-{iteration}.glb"
                        result=candidate(current,next_path,allow_new_maps);passes.append(result)
                        if result["status"]=="unchanged":break
                        current=next_path
                    if not passes:row={"status":"deferred_budget"}
                    elif current!=p:
                        if x.runtime_policy and not allow_new_maps and current.stat().st_size>p.stat().st_size:
                            row={"status":"unchanged","reason":"shared/medium/far asset size regression rejected","passes":passes}
                            current=p
                        else:
                            target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(current,target)
                        if current!=p:row={"status":"candidate","before":p.stat().st_size,"after":target.stat().st_size,"passes":passes,"converged":passes[-1]["status"]=="unchanged","original_geometry_unchanged":True,"artistic_approved":False}
                    else:row={**passes[-1],"passes":passes,"converged":True}
            except Exception as e:row={"status":"blocked","error":str(e)}
        def digest(path):
            h=hashlib.sha256()
            with path.open("rb") as f:
                for block in iter(lambda:f.read(1024*1024),b""):h.update(block)
            return h.hexdigest()
        if row["status"]=="candidate":row["source_sha256"]=digest(p);row["candidate_sha256"]=digest(x.output/rel)
        rows.append({"asset":str(rel),"runtime_tiers":sorted(tier),"new_maps_allowed_as_review_only":allow_new_maps,**row})
        (x.output/"texture-report.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2))
    print("TEXTURE",len(rows),{k:sum(r["status"]==k for r in rows) for k in ("candidate","unchanged","blocked","deferred_budget")})
    if not paths or any(r["status"] in ("blocked","deferred_budget") for r in rows):raise SystemExit(1)
