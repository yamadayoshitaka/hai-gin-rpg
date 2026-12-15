"""Independent hair part candidates from actual registered source crops.
CPU-only. No monolithic hair reconstruction. Single crop depth is estimated;
all assets are review candidates, not production-approved meshes.
"""
import argparse, hashlib, json, math, struct, io, sys
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from scipy.spatial import Delaunay

# Canonical mount frame: head from y=0 to y=1, +z faces forward.
# Max extent and anchors are provisional placement priors, not measurements.
SLOTS={
 "fringe":("前髪",.60,.40,.065,[0,.73,.28],[0,0,0]),
 "side_left":("左サイド",.43,.56,.065,[-.29,.59,.02],[0,-math.pi/2,0]),
 "side_right":("右サイド",.43,.56,.065,[.29,.59,.02],[0,math.pi/2,0]),
 "rear_base":("後頭部",.65,.55,.11,[0,.63,-.26],[0,math.pi,0]),
 "nape":("うなじ",.48,.32,.065,[0,.34,-.24],[0,math.pi,0]),
 "braid":("編み込み",.52,.46,.07,[0,.69,-.28],[0,math.pi,0]),
 "bun":("お団子",.42,.36,.12,[0,.57,-.35],[0,math.pi,0]),
 "ribbon":("リボン",.42,.38,.025,[0,.43,-.36],[0,math.pi,0]),
 "clasp":("髪飾り",.20,.20,.025,[0,.62,-.36],[0,math.pi,0]),
 "crown":("頭頂",.65,.59,.11,[0,.86,0],[-math.pi/2,0,0])
}
def sha(b):return hashlib.sha256(b).hexdigest()
def mask_for(rgb,kind,alpha_candidate):
    a,method=alpha_candidate(rgb,kind)
    m=a>=128
    n,lab,stats,_=cv2.connectedComponentsWithStats(m.astype(np.uint8),8)
    if n<2:raise ValueError("empty foreground")
    biggest=int(stats[1:,4].max())
    keep=stats[:,4]>=max(10,int(biggest*.012));keep[0]=False
    m=keep[lab]
    if m.mean()<.015 or m.mean()>.98:raise ValueError("foreground ambiguous")
    return m,method

def write_glb(path,v,uv,f,texture):
    v=np.ascontiguousarray(v,dtype="<f4");uv=np.ascontiguousarray(uv,dtype="<f4");f=np.ascontiguousarray(f,dtype="<u4")
    normals=np.zeros_like(v)
    nn=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
    for k in range(3):np.add.at(normals,f[:,k],nn)
    normals/=np.maximum(np.linalg.norm(normals,axis=1,keepdims=True),1e-9)
    png=io.BytesIO();Image.fromarray(texture).save(png,format="PNG",optimize=True)
    blob=bytearray();views=[];accessors=[]
    def add(data,target=None):
        while len(blob)%4:blob.append(0)
        offset=len(blob);blob.extend(data)
        q={"buffer":0,"byteOffset":offset,"byteLength":len(data)}
        if target:q["target"]=target
        views.append(q);return len(views)-1
    def acc(data,typ,component,target,bounds=False):
        view=add(data.tobytes(),target)
        a={"bufferView":view,"componentType":component,"count":len(data),"type":typ}
        if bounds:a.update(min=data.min(0).tolist(),max=data.max(0).tolist())
        accessors.append(a);return len(accessors)-1
    vp=acc(v,"VEC3",5126,34962,True);no=acc(normals,"VEC3",5126,34962);ut=acc(uv,"VEC2",5126,34962);ix=acc(f.ravel(),"SCALAR",5125,34963)
    img=add(png.getvalue())
    doc={"asset":{"version":"2.0","generator":"P598 independent source part candidate"},"scene":0,"scenes":[{"nodes":[0]}],"nodes":[{"mesh":0,"name":path.stem}],"meshes":[{"name":path.stem,"primitives":[{"attributes":{"POSITION":vp,"NORMAL":no,"TEXCOORD_0":ut},"indices":ix,"material":0}]}],"materials":[{"pbrMetallicRoughness":{"baseColorTexture":{"index":0},"metallicFactor":0,"roughnessFactor":.72},"doubleSided":True}],"textures":[{"source":0}],"images":[{"bufferView":img,"mimeType":"image/png"}],"accessors":accessors,"bufferViews":views,"buffers":[{"byteLength":len(blob)}]}
    while len(blob)%4:blob.append(0)
    j=json.dumps(doc,separators=(",",":")).encode()
    j+=b" "*((-len(j))%4)
    path.write_bytes(struct.pack("<4sII",b"glTF",2,12+8+len(j)+8+len(blob))+struct.pack("<I4s",len(j),b"JSON")+j+struct.pack("<I4s",len(blob),b"BIN\0")+blob)

def mesh(rgb,m,slot):
    yy,xx=np.where(m);x0,x1=xx.min(),xx.max()+1;y0,y1=yy.min(),yy.max()+1
    rgb=rgb[y0:y1,x0:x1].copy();m=m[y0:y1,x0:x1].copy()
    h,w=m.shape;aspect=w/h
    # Foreground-only texture extrapolation avoids background leaking into edge faces.
    nearest=ndi.distance_transform_edt(~m,return_distances=False,return_indices=True)
    tex=rgb[nearest[0],nearest[1]]
    name,limitw,limith,depth,anchor,rotation=SLOTS[slot]
    scale=min(limitw/w,limith/h)
    width=w*scale;height=h*scale
    # Small fixed lattice + source contour samples, no dense whole-head voxel pass.
    n=96
    gw=max(6,round(n*w/max(w,h)));gh=max(6,round(n*h/max(w,h)))
    mm=cv2.resize(m.astype(np.uint8),(gw,gh),interpolation=cv2.INTER_AREA)>0
    # Use grid-cell quads with shared edges and front/back depth profile.
    # A closed side wall is created only on true boundary edges.
    dist=ndi.distance_transform_edt(mm);dist/=max(float(dist.max()),1.)
    verts=[];uv=[];faces=[];lookup={};bound={}
    def vertex(x,y,side):
        k=(x,y,side)
        if k in lookup:return lookup[k]
        xs=min(max(x,0),gw-1);ys=min(max(y,0),gh-1)
        d=dist[ys,xs]
        z=(depth*(.30+.70*math.sqrt(max(0.,d))))*(.5 if side==0 else -.5)
        lookup[k]=len(verts);verts.append([(x/gw-.5)*width,(.5-y/gh)*height,z]);uv.append([x/gw,y/gh]);return lookup[k]
    for y,x in zip(*np.where(mm)):
        a=[(x,y),(x,y+1),(x+1,y+1),(x+1,y)]
        for side in (0,1):
            q=[vertex(*k,side) for k in a]
            if side:q=q[::-1]
            faces.extend([(q[0],q[1],q[2]),(q[0],q[2],q[3])])
        for p,q in zip(a,a[1:]+a[:1]):
            key=tuple(sorted((p,q)))
            if key in bound:del bound[key]
            else:bound[key]=(p,q)
    for p,q in bound.values():
        a,b,c,d=vertex(*p,0),vertex(*q,0),vertex(*q,1),vertex(*p,1)
        faces.extend([(a,d,c),(a,c,b)])
    assert len(faces)>100
    preview=np.dstack((rgb,m.astype(np.uint8)*255))
    desc={"rgb":rgb[m].mean(0).tolist(),"aspect":float(aspect),"fill":float(m.mean())}
    return np.array(verts),np.array(uv),np.array(faces),tex,preview,desc

def main():
    p=argparse.ArgumentParser();p.add_argument("--source-repo",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    src=a.source_repo.resolve();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
    sys.path.insert(0,str(src/"tools/face-reconstruction"))
    from p593_restore_registered import restore
    from p499_alpha_superres import alpha_candidate
    import os
    os.chdir(src);parts=[];reports=[]
    for character in ("lucia","altea"):
        raw=out.parent/"private-source"/character
        restore(character,raw)
        manifest=json.loads((raw/"candidate_manifest.json").read_text())
        for slot,(label,*_) in SLOTS.items():
            key="hair/"+("top" if slot=="crown" else slot)
            r=manifest["slots"].get(key)
            if r is None:
                reports.append({"character":character,"slot":slot,"status":"source_absent"});continue
            try:
                path=raw/r["path"];data=path.read_bytes();assert sha(data)==r["sha256"]
                rgb=np.asarray(Image.open(path).convert("RGB"))
                m,method=mask_for(rgb,"silhouette",alpha_candidate)
                v,uv,f,tex,preview,desc=mesh(rgb,m,slot)
                part_id=character+"-"+slot
                dst=out/(part_id+".glb");write_glb(dst,v,uv,f,tex)
                Image.fromarray(preview).thumbnail if False else None
                im=Image.fromarray(preview);im.thumbnail((512,512));im.save(out/(part_id+".png"))
                _,_,_,_,anchor,rotation=SLOTS[slot]
                parts.append({"id":part_id,"name":label,"character":character,"slot":slot,"glb":dst.name,"preview":part_id+".png","anchor":anchor,"rotation":rotation,"descriptor":desc,"auto":True,"source_slot":key,"source_sha256":sha(data),"glb_sha256":sha(dst.read_bytes()),"native_size":[rgb.shape[1],rgb.shape[0]],"triangles":len(f),"alpha_method":method,"review_only":True,"geometry_method":"source silhouette closed depth shell","placement":"estimated normalized anchor"})
                reports.append({"character":character,"slot":slot,"status":"generated","triangles":len(f)})
            except Exception as e:
                reports.append({"character":character,"slot":slot,"status":"rejected","reason":str(e)})
    doc={"schema":"hair-part-library-v1","revision":"P598","parts":parts,"reports":reports,"review_only":True,"releaseApproved":False}
    (out/"manifest.json").write_text(json.dumps(doc,ensure_ascii=False,indent=2))
    print(json.dumps(reports,ensure_ascii=False),flush=True)
    for c in ("lucia","altea"):
        assert any(r["character"]==c for r in parts),f"{c}: no generated parts"
if __name__=="__main__":main()
