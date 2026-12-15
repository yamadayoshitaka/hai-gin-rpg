"""P600 non-destructive UV base and blunt fringe from verified P599 master.
No Blender, no head regeneration, no identity changes.
"""
from pathlib import Path
import argparse,io,json,struct,hashlib
import numpy as np
from PIL import Image
def gltf(p):return np.ascontiguousarray(p[..., [0,2,1]]*[1,1,-1],dtype="<f4")
def write(path,verts,idx,mode=4,uv=None,tex=None,color=None):
    verts=np.ascontiguousarray(verts,dtype="<f4");idx=np.ascontiguousarray(idx,dtype="<u4").ravel()
    blob=bytearray();views=[];acc=[]
    def add(b,target=None):
        while len(blob)%4:blob.append(0)
        o=len(blob);blob.extend(b);v={"buffer":0,"byteOffset":o,"byteLength":len(b)}
        if target:v["target"]=target
        views.append(v);return len(views)-1
    def attr(a,t,c,target,bounds=False):
        a=np.ascontiguousarray(a);d={"bufferView":add(a.tobytes(),target),"componentType":c,"count":len(a),"type":t}
        if bounds:d.update(min=a.min(0).tolist(),max=a.max(0).tolist())
        acc.append(d);return len(acc)-1
    attrs={"POSITION":attr(verts,"VEC3",5126,34962,True)}
    if uv is not None:attrs["TEXCOORD_0"]=attr(np.asarray(uv,dtype="<f4"),"VEC2",5126,34962)
    if color is not None:attrs["COLOR_0"]=attr(np.asarray(color,dtype="<f4"),"VEC3",5126,34962)
    i=attr(idx,"SCALAR",5125,34963)
    mat={"pbrMetallicRoughness":{"baseColorFactor":[1,1,1,1] if color is not None or tex is not None else [.65,.68,.74,1],"metallicFactor":0,"roughnessFactor":.85},"doubleSided":True,"extensions":{"KHR_materials_unlit":{}}}
    doc={"asset":{"version":"2.0","generator":"P600"},"scene":0,"scenes":[{"nodes":[0]}],"nodes":[{"mesh":0,"name":path.stem}],"meshes":[{"name":path.stem,"primitives":[{"attributes":attrs,"indices":i,"mode":mode,"material":0}]}],"materials":[mat],"extensionsUsed":["KHR_materials_unlit"],"accessors":acc,"bufferViews":views}
    if tex is not None:
        f=io.BytesIO();Image.fromarray(tex).save(f,format="PNG")
        doc["images"]=[{"bufferView":add(f.getvalue()),"mimeType":"image/png"}];doc["textures"]=[{"source":0}];mat["pbrMetallicRoughness"]["baseColorTexture"]={"index":0}
    while len(blob)%4:blob.append(0)
    doc["buffers"]=[{"byteLength":len(blob)}];j=json.dumps(doc,separators=(",",":")).encode();j+=b" "*((-len(j))%4)
    path.write_bytes(struct.pack("<4sII",b"glTF",2,12+8+len(j)+8+len(blob))+struct.pack("<I4s",len(j),b"JSON")+j+struct.pack("<I4s",len(blob),b"BIN\0")+blob)
def main():
    p=argparse.ArgumentParser();p.add_argument("--master",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args();out=a.out;out.mkdir(parents=True,exist_ok=True)
    with np.load(a.master) as m:
        pts=m["points"].copy();v=m["scalp_vertices"];f=m["scalp_triangles"];ids=m["root_triangle"];bary=m["barycentric"];head_sha=str(m["head_sha256"])
    assert pts.shape==(100000,17,3) and v.shape==(7681,3)
    # One-to-one UV disk for original 160 x 48 scalp mesh. No angular wrap
    # seams, no modification to scalp or face coordinates.
    angles=np.arange(160)*2*np.pi/160;radius=np.repeat(np.arange(1,49)/48,160);ang=np.tile(angles,48)
    uv=np.vstack(([.5,.5],np.column_stack((.5+.49*radius*np.sin(ang),.5+.49*radius*np.cos(ang)))))
    yy,xx=np.mgrid[-1:1:2048j,-1:1:2048j];theta=np.arctan2(xx,yy);r=np.hypot(xx,yy)
    # Procedural silver root texture, stable direction and subtle striations.
    strand=.035*np.sin(theta*210+.8*np.sin(r*18))+.018*np.sin(theta*421+r*9)
    tone=np.clip(.57+.10*r+strand,0,1);tex=np.uint8(np.stack((tone*.96,tone,tone*1.035),axis=-1)*255)
    write(out/"lucia_hair_base.glb",gltf(v),f,uv=uv,tex=tex)
    rng=np.random.default_rng(600)
    # Preserve independent root assignments.  P599 uses negative Y forward.
    # Use scalp outer-ring bounds, not the nose/ear silhouette, for the
    # front sector.  Root azimuth and projected lateral width select bangs.
    ring=v[-160:];cx,cy=(v[:,:2].min(0)+v[:,:2].max(0))*.5
    root=pts[:,0];ang=np.arctan2(root[:,0]-cx,-(root[:,1]-cy))
    H=float(np.median((pts[:,1,2]-pts[:,-1,2])/1.45))
    crown=float(v[:,2].max());width=float(np.ptp(v[:,0]))
    fringe=(np.abs(ang)<np.deg2rad(63))&(np.abs(root[:,0]-cx)<.42*width)
    # Blunt straight cut at brow height, based on crown/head dimensions.
    # A 0.006H edge variation avoids a ruler-perfect polygon edge.
    cut=crown-.37*H+rng.uniform(-.003,.003,len(pts))*H
    valid=fringe&(pts[:,1,2]>cut)&(pts[:,-1,2]<cut)
    assert valid.sum()>3000
    # Intersect actual strand polyline with cut plane, then resample the
    # surviving arc to 17 points. Master remains untouched.
    for k in range(2,17):
        hit=valid&(pts[:,k-1,2]>cut)&(pts[:,k,2]<=cut)
        if not hit.any():continue
        a0=pts[hit,k-1];b0=pts[hit,k]
        t=(cut[hit]-a0[:,2])/(b0[:,2]-a0[:,2])
        end=a0+(b0-a0)*t[:,None]
        pts[hit,k:]=end[:,None,:]
    # Resample by cumulative length to remove degenerate terminal segments.
    pp=np.empty_like(pts)
    length=np.linalg.norm(np.diff(pts,axis=1),axis=-1)
    ar=np.column_stack((np.zeros(len(pts)),np.cumsum(length,axis=1)))
    for j,t in enumerate(np.linspace(0,1,17)):
        d=ar[:,-1]*t;idx=np.minimum((ar<=d[:,None]).sum(1)-1,15);idx=np.maximum(idx,0)
        k=np.arange(len(pts));w=np.clip((d-ar[k,idx])/np.maximum(ar[k,idx+1]-ar[k,idx],1e-10),0,1)
        pp[:,j]=pts[k,idx]*(1-w[:,None])+pts[k,idx+1]*w[:,None]
    pts=pp
    def lines(name,p):
        i=np.arange(p.shape[0]*17,dtype=np.uint32).reshape(-1,17)
        write(out/name,gltf(p).reshape(-1,3),np.stack((i[:,:-1],i[:,1:]),-1),1)
    lines("lucia_straight_100000.glb",pts)
    # Real visible ribbon triangles, not one-pixel line primitives.
    # Select proportional random subset, keep all five logical areas in
    # master.  Side/rest stay uncut, only the front sector is cut.
    pick=np.sort(rng.choice(len(pts),12000,replace=False))
    def cards(name,selection):
        if not len(selection):return
        p=pts[selection,::2].copy();n,k,_=p.shape
        tangent=np.gradient(p,axis=1);tangent/=np.maximum(np.linalg.norm(tangent,axis=-1,keepdims=True),1e-8)
        a=ang[selection];radial=np.column_stack((np.sin(a),-np.cos(a),np.zeros(n)))[:,None,:]
        side=np.cross(tangent,radial);side/=np.maximum(np.linalg.norm(side,axis=-1,keepdims=True),1e-8)
        # at near-horizontal roots use tangential fallback
        fallback=np.broadcast_to(np.column_stack((np.cos(a),np.sin(a),np.zeros(n)))[:,None,:],side.shape)
        side=np.where(np.linalg.norm(side,axis=-1,keepdims=True)<.1,fallback,side)
        w=.0028*H*np.linspace(.7,1,k)[None,:,None];q=np.stack((p-side*w,p+side*w),axis=2)
        i=np.arange(n*k*2,dtype=np.uint32).reshape(n,k,2)
        ff=np.stack((np.stack((i[:,:-1,0],i[:,:-1,1],i[:,1:,1]),-1),np.stack((i[:,:-1,0],i[:,1:,1],i[:,1:,0]),-1)),axis=2).reshape(-1,3)
        c=rng.uniform(.54,.78,n)[:,None,None]*np.array([.96,1.,1.035])[None,None,:]
        c=np.broadcast_to(c,(n,k*2,3)).reshape(-1,3).copy()
        write(out/name,gltf(q).reshape(-1,3),ff,color=c)
    cards("lucia_straight_preview.glb",pick)
    cards("lucia_fringe.glb",pick[valid[pick]])
    cards("lucia_remaining_hair.glb",pick[~valid[pick]])
    # exact immutable root IDs and uncut original still available in P599.
    np.savez_compressed(out.parent/"lucia_p600_cut_master.npz",points=pts,root_triangle=ids,barycentric=bary,scalp_vertices=v,scalp_triangles=f,fringe_mask=valid,head_sha256=head_sha)
    report={"revision":"P600","character":"lucia","strand_count":100000,"points_per_strand":17,"preview_strands":12000,"scalp_triangles":len(f),"scalp_uv_vertices":len(uv),"scalp_texture":[2048,2048],"fringe_strands":int(valid.sum()),"fringe_preview_strands":int(valid[pick].sum()),"fringe_cut_height_range":[float(cut[valid].min()),float(cut[valid].max())],"head_sha256":head_sha,"head_geometry_changed":False,"cut_height_estimated":True,"root_texture":"procedural silver, not source projection","review_only":True}
    (out/"manifest.json").write_text(json.dumps(report,ensure_ascii=False,indent=2));print("P600_COMPLETE",json.dumps(report),flush=True)
if __name__=="__main__":main()
