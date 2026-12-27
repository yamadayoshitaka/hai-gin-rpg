"""Calibrated, rights-cleared skin-only orthographic photo projection onto stable body UV.
No face guessing. Supply aligned RGBA panels (transparent outside skin) and per-view matrices.
Unseen texels retain the fallback skin atlas. RGB is appearance, not automatically delit PBR."""
import argparse, json
from pathlib import Path
import numpy as np
from PIL import Image
from model_data import obj,load_controls,preset,get_cfg,subset,to_world

def pixels(tri,w,h):
    lo=np.maximum(np.floor(tri.min(0)).astype(int),0);hi=np.minimum(np.ceil(tri.max(0)).astype(int),[w-1,h-1])
    if np.any(hi<lo):return None
    a,b,c=tri;mat=np.stack((b-a,c-a),axis=1)
    if abs(np.linalg.det(mat))<1e-10:return None
    x,y=np.meshgrid(np.arange(lo[0],hi[0]+1),np.arange(lo[1],hi[1]+1));p=np.stack((x+.5,y+.5),-1)
    bc=(p-a)@np.linalg.inv(mat).T;bc=np.concatenate((1-bc.sum(-1,keepdims=True),bc),axis=-1);ok=(bc>=-1e-6).all(-1)
    return y[ok],x[ok],bc[ok]
def run(assets,preset_path,manifest_path,base,out,size):
    manifest=json.loads(Path(manifest_path).read_text())
    if manifest.get('authorized_original_or_licensed') is not True or not manifest.get('skin_only_panels'):raise ValueError('Requires rights-cleared, skin-only images')
    data=Path(assets)/'makehuman/data';raw,uv,groups=obj(data/'3dobjs/base.obj');q,h=preset(data,raw,get_cfg(preset_path),load_controls(data,len(raw)));ids,f,fu=subset(groups,['body']);ground=q[ids,1].min();scale=h/(q[ids,1].max()-ground);v=to_world(q[ids],ground,scale)
    uv=uv.copy();uv[:,1]=1-uv[:,1];uv*=size
    triangles=[(np.array([face[0],face[j],face[j+1]]),np.array([u[0],u[j],u[j+1]])) for face,u in zip(f,fu) for j in range(1,len(face)-1)]
    fallback=np.asarray(Image.open(base).convert('RGB').resize((size,size)),dtype=np.float32);acc=np.zeros_like(fallback);weights=np.zeros((size,size),dtype=np.float32)
    for view in manifest['views']:
        rgb=np.asarray(Image.open(Path(manifest_path).parent/view['image']).convert('RGBA'),dtype=np.float32);ih,iw=rgb.shape[:2];m=np.asarray(view['world_to_pixel'],dtype=float);d=np.asarray(view['toward_camera'],dtype=float)
        if m.shape!=(2,4) or d.shape!=(3,) or np.linalg.norm(d)<.9:raise ValueError('invalid calibration')
        d/=np.linalg.norm(d);p=v@m[:,:3].T+m[:,3];depth=v@d;zbuf=np.full((ih,iw),-np.inf)
        for i,_ in triangles:
            result=pixels(p[i],iw,ih)
            if result is None:continue
            y,x,b=result;np.maximum.at(zbuf,(y,x),b@depth[i])
        for i,t in triangles:
            n=np.cross(v[i[1]]-v[i[0]],v[i[2]]-v[i[0]]);n/=max(1e-12,np.linalg.norm(n));facing=max(0,float(n@d))
            if facing<.25:continue
            result=pixels(uv[t],size,size)
            if result is None:continue
            y,x,b=result;pxy=b@p[i];ix=np.floor(pxy[:,0]).astype(int);iy=np.floor(pxy[:,1]).astype(int);ok=(ix>=0)&(iy>=0)&(ix<iw)&(iy<ih);ix=np.clip(ix,0,iw-1);iy=np.clip(iy,0,ih-1)
            sample=rgb[iy,ix];w=ok*(sample[:,3]/255)*facing**3*((b@depth[i])>=zbuf[iy,ix]-.007)
            np.add.at(acc,(y,x),sample[:,:3]*w[:,None]);np.add.at(weights,(y,x),w)
    covered=weights>1e-5;alpha=np.minimum(weights*2.5,1)[...,None];paint=acc/np.maximum(weights[...,None],1e-5);result=fallback*(1-alpha)+paint*alpha
    Image.fromarray(np.uint8(np.clip(result,0,255))).save(out)
    return {'projected_pixels':int(covered.sum()),'atlas_pixels':size*size,'views':len(manifest['views']),'automatic_lighting_removal':False}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--assets',required=True);p.add_argument('--preset',required=True);p.add_argument('--manifest',required=True);p.add_argument('--base',required=True);p.add_argument('--out',required=True);p.add_argument('--size',type=int,default=2048);a=p.parse_args();print(json.dumps(run(a.assets,a.preset,a.manifest,a.base,a.out,a.size),indent=2))
