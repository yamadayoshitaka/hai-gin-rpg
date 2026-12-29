"""Bounded material parameters applied to real candidate GLB textures/materials.
Source image pixels are never pasted onto the candidate. Lip mask follows actual
UV triangles weighted by installed mouth-shape support; it is a local proxy.
"""
import io
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from audit_anatomy_glb_v4 import read

MATERIALS={"skin":"Skin_Atlas","hair":"Hair_R9_FiberPBR","brow":"Brow_Hair","lash":"Lash_Brow"}
def specs(doc):
    materials={m.get("name"):m for m in doc.get("materials",[])}
    out={}
    def add(k,lo,hi,default=1.):
        out[k]={"type":"appearance_material","group":"外観","min":lo,"max":hi,"default":default}
    for region,name in MATERIALS.items():
        if name not in materials:continue
        for channel in ("red","green","blue"):add("appearance_"+region+"_"+channel,.55,1.55)
        rough=materials[name]["pbrMetallicRoughness"].get("roughnessFactor",1.)
        add("appearance_"+region+"_roughness",.15,1.,float(rough))
        if region in ("skin","hair"):add("appearance_"+region+"_contrast",.65,1.55)
    if MATERIALS["skin"] in materials:
        for channel in ("red","green","blue"):add("appearance_lip_"+channel,.55,1.55)
    return out

def lip_mask(doc,buf,size):
    node=next(n for n in doc["nodes"] if n.get("name")=="ContinuousBody")
    m=doc["meshes"][node["mesh"]];p=m["primitives"][0]
    uv=read(doc,buf,p["attributes"]["TEXCOORD_0"]).astype(float)
    tri=read(doc,buf,p["indices"]).reshape(-1,3)
    q=read(doc,buf,p["attributes"]["POSITION"])
    defs=doc["extras"]["v4_numeric_schema"]["controls"]
    names=m["extras"]["targetNames"];w=np.zeros(len(uv))
    for k in ("mouth_upper_shape","mouth_lower_shape","mouth_seam_height"):
        a=defs[k]
        for target in a["targets"]:
            d=read(doc,buf,p["targets"][names.index(target)]["POSITION"])
            amp=np.linalg.norm(d,axis=1);mx=float(amp.max())
            if mx>0:w=np.maximum(w,np.clip((amp/mx-.30)/.55,0,1))
    # The actual front mouth support, not oral cavity or the far side of the head.
    w[q[:,2] < .12]=0
    w=w*w*(3-2*w)
    W,H=size;pix=uv*[W-1,H-1];mask=np.zeros((H,W),np.float32)
    for t in tri[np.max(w[tri],axis=1)>0]:
        a,b,c=pix[t];u=b-a;v=c-a;den=u[0]*v[1]-u[1]*v[0]
        if abs(den)<1e-8:continue
        lo=np.maximum(np.floor(np.min([a,b,c],axis=0)).astype(int),0)
        hi=np.minimum(np.ceil(np.max([a,b,c],axis=0)).astype(int),[W-1,H-1])
        if np.any(lo>hi):continue
        x,y=np.meshgrid(np.arange(lo[0],hi[0]+1),np.arange(lo[1],hi[1]+1))
        dx=x-a[0];dy=y-a[1];s=(dx*v[1]-dy*v[0])/den;r=(u[0]*dy-u[1]*dx)/den
        valid=(s>=-1e-6)&(r>=-1e-6)&(s+r<=1+1e-6)
        values=np.clip(w[t[0]]*(1-s-r)+w[t[1]]*s+w[t[2]]*r,0,1)
        z=mask[lo[1]:hi[1]+1,lo[0]:hi[0]+1];np.maximum(z,np.where(valid,values,0),out=z)
    if not 0.00001<float(np.mean(mask>.05))<.05:raise ValueError("Unreliable lip UV support")
    return mask

def srgb_to_linear(x):
    return np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)
def linear_to_srgb(x):
    x=np.clip(x,0,1);return np.where(x<=.0031308,12.92*x,1.055*x**(1/2.4)-.055)

def texture_adjust(im,factor,contrast=1.,mask=None,lip_factor=None):
    x=np.asarray(im.convert("RGB"),dtype=np.float32)/255.
    a=srgb_to_linear(x)
    if contrast!=1.:
        low=gaussian_filter(a,sigma=(2.,2.,0))
        a=np.clip(low+(a-low)*contrast,0,1)
    gain=np.asarray(factor,dtype=np.float32)
    if mask is not None:
        # Skin and lip gains have disjoint weighted influence.
        gain=gain[None,None,:]*(1-mask[:,:,None])+np.asarray(lip_factor)[None,None,:]*mask[:,:,None]
    rgb=np.uint8(np.rint(linear_to_srgb(a*gain)*255))
    out=Image.fromarray(rgb)
    if "A" in im.getbands():out.putalpha(im.getchannel("A"))
    return out

def apply(doc,original_buf,buf,values,provided,add_image):
    materials={m["name"]:m for m in doc["materials"]};report={}
    for region,name in MATERIALS.items():
        prefix="appearance_"+region+"_"
        selected=any(k.startswith(prefix) for k in provided) or region=="skin" and any(k.startswith("appearance_lip_") for k in provided)
        if not selected:continue
        p=materials[name]["pbrMetallicRoughness"]
        gain=[values[prefix+ch] for ch in ("red","green","blue")]
        if prefix+"roughness" in provided:p["roughnessFactor"]=values[prefix+"roughness"]
        contrast=values.get(prefix+"contrast",1.)
        lip_gain=[values["appearance_lip_"+ch] for ch in ("red","green","blue")] if region=="skin" else None
        requires_rgb=any(v!=1. for v in gain) or contrast!=1. or lip_gain is not None and any(v!=1. for v in lip_gain)
        detail={"material":name,"linear_rgb_gain":gain,"roughness":p.get("roughnessFactor",1.),"contrast":contrast}
        if requires_rgb:
            if "baseColorTexture" in p:
                i=doc["textures"][p["baseColorTexture"]["index"]]["source"]
                bv=doc["bufferViews"][doc["images"][i]["bufferView"]];off=bv.get("byteOffset",0)
                # Use current buffer so legacy hair-light and RGB gains compose.
                im=Image.open(io.BytesIO(bytes(buf[off:off+bv["byteLength"]])))
                use_lip=region=="skin" and (lip_gain!=gain)
                mask=lip_mask(doc,original_buf,im.size) if use_lip else None
                adjusted=texture_adjust(im,gain,contrast,mask,lip_gain)
                add_image(doc,buf,i,adjusted,"V4_"+region+"_pixel_regression")
                detail["texture_modified"]=True
                if mask is not None:detail.update(lip_gain=lip_gain,lip_uv_pixels=int(np.count_nonzero(mask>.05)))
            else:
                old=np.array(p.get("baseColorFactor",[1.,1.,1.,1.]))
                old[:3]=np.clip(old[:3]*gain,0,1)
                p["baseColorFactor"]=old.tolist()
                detail["factor_modified"]=True
        report[region]=detail
    return report
