"""Candidate-only texture-derived PBR repair for old GLBs.
Retain original base color, geometry, node names, animation and material factors.
No invented native resolution; normal map is estimated from existing albedo.
"""
import argparse,io,json,struct
from pathlib import Path
import numpy as np
from PIL import Image
from extract_master_assemblies import read_glb,write_glb

def repair(path):
    doc,raw=read_glb(path);blob=bytearray(raw)
    if len(doc.get("buffers",[]))!=1 or doc["buffers"][0].get("uri"):raise ValueError("Expected embedded GLB")
    textures=doc.setdefault("textures",[]);images=doc.setdefault("images",[]);views=doc.setdefault("bufferViews",[])
    generated={};changes=[];skips=[]
    def source_image(tex):
        t=textures[tex];i=images[t["source"]];v=views[i["bufferView"]]
        if v.get("buffer",0)!=0:raise ValueError("External image")
        o=v.get("byteOffset",0);return Image.open(io.BytesIO(blob[o:o+v["byteLength"]])).convert("RGB")
    def add_texture(rgb,name,sampler):
        image=Image.fromarray(rgb,"RGB");stream=io.BytesIO();image.save(stream,format="PNG",compress_level=6)
        binary=stream.getvalue();blob.extend(b"\0"*(-len(blob)%4));view=len(views)
        views.append({"buffer":0,"byteOffset":len(blob),"byteLength":len(binary)});blob.extend(binary)
        im=len(images);images.append({"bufferView":view,"mimeType":"image/png","name":name})
        tex=len(textures);t={"source":im}
        if sampler is not None:t["sampler"]=sampler
        textures.append(t);return tex
    for m in doc.get("materials",[]):
        name=m.get("name","material");pbr=m.get("pbrMetallicRoughness",{})
        base=pbr.get("baseColorTexture")
        if not base or m.get("alphaMode","OPAQUE")!="OPAQUE" or any(k in name.lower() for k in ("glass","water","flame")):
            if "normalTexture" not in m:skips.append(name)
            continue
        if "normalTexture" in m and "metallicRoughnessTexture" in pbr:continue
        index=base["index"];key=index
        if key not in generated:
            img=source_image(index);img.thumbnail((1024,1024),Image.Resampling.LANCZOS)
            a=np.asarray(img,dtype=np.float32)/255
            h=a@np.array([.2126,.7152,.0722],dtype=np.float32)
            smooth=(h+np.roll(h,1,0)+np.roll(h,-1,0)+np.roll(h,1,1)+np.roll(h,-1,1))*.2
            dx=(np.roll(smooth,-1,1)-np.roll(smooth,1,1))*1.25
            dy=(np.roll(smooth,-1,0)-np.roll(smooth,1,0))*1.25
            n=np.stack((-dx,dy,np.ones_like(h)),axis=-1);n/=np.linalg.norm(n,axis=-1,keepdims=True)
            normal=np.uint8(np.clip((n*.5+.5)*255,0,255))
            rough=np.ones_like(normal)*255;rough[:,:,1]=np.uint8(np.clip(.84+.18*(smooth-.5),.55,.98)*255)
            sampler=textures[index].get("sampler")
            generated[key]=(add_texture(normal,"derived_normal_"+str(index),sampler),add_texture(rough,"derived_roughness_"+str(index),sampler))
        normal,rough=generated[key];uv=base.get("texCoord",0)
        def info(i):
            x={"index":i,"texCoord":uv}
            if base.get("extensions"):x["extensions"]=base["extensions"]
            return x
        fixed=[]
        if "normalTexture" not in m:m["normalTexture"]={**info(normal),"scale":.28};fixed.append("normal")
        if "metallicRoughnessTexture" not in pbr:pbr["metallicRoughnessTexture"]=info(rough);fixed.append("roughness")
        changes.append({"material":name,"added":fixed})
    if changes:
        doc["buffers"][0]["byteLength"]=len(blob);tmp=path.with_suffix(".repair.glb")
        write_glb(tmp,doc,bytes(blob));tmp.replace(path)
    return {"path":str(path),"changes":changes,"exempt_or_untextured":skips,"method":"estimated from existing albedo; visual review required"}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("root",type=Path);a=p.parse_args()
    names=("castle-design-1","castle-design-2","castle-design-3","castle-review","castle-variant-large")
    rows=[]
    for name in names:
        path=a.root/name/"materials/material-review.glb"
        if not path.is_file():raise FileNotFoundError(path)
        rows.append(repair(path))
    (a.root/"legacy-pbr-repair-audit.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2))
    print("Legacy PBR repairs",[(Path(x["path"]).parts[-3],len(x["changes"])) for x in rows])
