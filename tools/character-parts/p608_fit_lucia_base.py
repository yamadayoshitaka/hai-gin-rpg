"""Transfer Lucia's proven scalp topology to the actual Altea skin.
Reconstruct all vertices in Altea world coordinates from skin-plane intersections.
Head file stays byte-identical. No Blender or GPU required.
"""
import argparse,hashlib,json,struct
from pathlib import Path
import numpy as np
import trimesh
from scipy.ndimage import gaussian_filter1d
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(folder):
 m=json.loads((folder/"groom.json").read_text());b=np.fromfile(folder/"groom.bin",dtype="<f4")
 return m,{k:b[v["offset"]:v["offset"]+v["length"]].reshape(v["shape"]) for k,v in m["layout"].items()}
def glb(path,v,f,c):
 v=np.ascontiguousarray(v,dtype="<f4");f=np.ascontiguousarray(f,dtype="<u4").ravel();c=np.ascontiguousarray(c,dtype="<f4")
 arrays=[v,c,f];views=[];acc=[];blob=b""
 for i,a in enumerate(arrays):
  views.append({"buffer":0,"byteOffset":len(blob),"byteLength":a.nbytes,"target":34963 if i==2 else 34962})
  acc.append({"bufferView":i,"componentType":5125 if i==2 else 5126,"count":len(a),"type":"SCALAR" if i==2 else "VEC3"});blob+=a.tobytes()
 acc[0].update(min=v.min(0).tolist(),max=v.max(0).tolist())
 j={"asset":{"version":"2.0","generator":"P608 fitted scalp"},"scene":0,"scenes":[{"nodes":[0]}],"nodes":[{"mesh":0,"name":path.stem}],"meshes":[{"primitives":[{"attributes":{"POSITION":0,"COLOR_0":1},"indices":2,"material":0}]}],"materials":[{"doubleSided":True,"pbrMetallicRoughness":{"baseColorFactor":[1,1,1,1],"metallicFactor":0,"roughnessFactor":1},"extensions":{"KHR_materials_unlit":{}}}],"extensionsUsed":["KHR_materials_unlit"],"accessors":acc,"bufferViews":views,"buffers":[{"byteLength":len(blob)}]}
 raw=json.dumps(j,separators=(",",":")).encode();raw+=b" "*((-len(raw))%4)
 path.write_bytes(struct.pack("<4sII",b"glTF",2,28+len(raw)+len(blob))+struct.pack("<I4s",len(raw),b"JSON")+raw+struct.pack("<I4s",len(blob),b"BIN\0")+blob)
def main():
 p=argparse.ArgumentParser();p.add_argument("root",type=Path);a=p.parse_args();root=a.root;src=root/"lucia/model";dst=root/"altea/model"
 lm,l=read(src);m,old=read(dst);head=dst/"lucia_skinhead.glb";before=digest(head)
 scene=trimesh.load(head,force="scene",process=False)
 skin=[]
 for node in scene.graph.nodes_geometry:
  mat,name=scene.graph[node]
  if node.lower() in ("skin","p516_skin") or name.lower() in ("skin","p516_skin"):
   mesh=scene.geometry[name].copy();mesh.apply_transform(mat);skin.append(mesh)
 assert len(skin)==1,[(n,scene.graph[n][1]) for n in scene.graph.nodes_geometry]
 mesh=skin[0];tri=np.asarray(mesh.triangles);v=np.asarray(mesh.vertices);lo=v.min(0);hi=v.max(0);H=float(hi[1]-lo[1]);cx,_,cz=m["center"];top=float(hi[1])
 # Horizontal section rays from the target center; outermost positive
 # intersection is used. The opposite side is never a valid hit.
 A=360;Y=256;ys=np.linspace(lo[1]+H*.0005,top-H*.0005,Y);angles=np.arange(A)*2*np.pi/A
 dirs=np.column_stack((np.sin(angles),np.cos(angles)));en=np.zeros((A,Y))
 low=tri[:,:,1].min(1);high=tri[:,:,1].max(1)
 for j,y in enumerate(ys):
  q=tri[(low<y)&(high>=y)];pts=[];owners=[]
  for u,w in [(0,1),(1,2),(2,0)]:
   b,c=q[:,u],q[:,w];hit=(b[:,1]<y)!=(c[:,1]<y)
   ids=np.where(hit)[0];b=b[hit];c=c[hit]
   t=(y-b[:,1])/(c[:,1]-b[:,1]);pts.append((b+(c-b)*t[:,None])[:,[0,2]]-[cx,cz]);owners.append(ids)
  if not pts:continue
  pts=np.concatenate(pts);owners=np.concatenate(owners)
  if not len(pts):continue
  ix=np.argsort(owners,kind="stable");pts=pts[ix];owners=owners[ix]
  good=np.flatnonzero(owners[1:]==owners[:-1]);b=pts[good];e=pts[good+1]-b
  if not len(b):continue
  # solve t*direction = b+u*edge; t>=0 and 0<=u<=1
  den=dirs[:,0,None]*e[None,:,1]-dirs[:,1,None]*e[None,:,0]
  ok=np.abs(den)>1e-10;den=np.where(ok,den,1)
  t=(b[:,0]*e[:,1]-b[:,1]*e[:,0])[None,:]/den
  u=(b[None,:,0]*dirs[:,1,None]-b[None,:,1]*dirs[:,0,None])/den
  en[:,j]=np.max(np.where(ok&(t>0)&(u>=-1e-6)&(u<=1+1e-6),t,0),axis=1)
  # Open seams can make ray intersection fail even though section vertices
  # are present. Use nearby measured section endpoints in angular space.
  # Also reject implausibly small near-side intersections when the outer
  # boundary is clearly represented by real vertices.
  rr=np.hypot(pts[:,0],pts[:,1]);aa=np.arctan2(pts[:,0],pts[:,1])
  bins=np.rint((aa%(2*np.pi))*A/(2*np.pi)).astype(int)%A;outer=np.zeros(A)
  np.maximum.at(outer,bins,rr)
  near=np.maximum.reduce([np.roll(outer,k) for k in range(-2,3)])
  en[:,j]=np.maximum(en[:,j],near*.995)
 # Missing samples are reconstructed using the normalized Lucia template
 # where the target skin has no direct section evidence.
 template=l["envelope"][:A];ly=np.linspace(lm["envelope_y_min"],lm["envelope_y_max"],template.shape[1]);query=lm["center"][1]-(top-ys)/H*lm["head_height"]
 fallback=np.vstack([np.interp(query,ly,template[i]) for i in range(A)])*H/lm["head_height"]
 miss=en<=1e-8;measured=int((~miss).sum())
 for i in range(A):
  good=np.flatnonzero(~miss[i])
  if len(good)>1:en[i,miss[i]]=np.interp(np.flatnonzero(miss[i]),good,en[i,good])
  else:en[i,miss[i]]=fallback[i,miss[i]]
 en=np.where(en>0,en,fallback)
 assert measured>A*Y*.60,"insufficient measured scalp sections"
 en=gaussian_filter1d(en,.8,axis=0,mode="wrap")
 assert np.isfinite(en).all() and en.max()<H*1.3
 def rad(a,y):
  u=(a%(2*np.pi))*A/(2*np.pi);i=np.floor(u).astype(int)%A;f=u-np.floor(u)
  vv=np.clip((y-ys[0])/(ys[-1]-ys[0])*(Y-1),0,Y-1);j=np.floor(vv).astype(int);g=vv-j;k=np.minimum(j+1,Y-1)
  return (en[i,j]*(1-g)+en[i,k]*g)*(1-f)+(en[(i+1)%A,j]*(1-g)+en[(i+1)%A,k]*g)*f
 R=lm["rings"];B=lm["azimuth_count"];assert (R,B)==(48,160)
 # Copy template's hairline and ring height profile, then reconstruct
 # radius from Altea sections. No use of the broken Altea scalp grid.
 tpl=l["surface"][1:].reshape(R,B,3);theta=np.broadcast_to(np.arange(B)*2*np.pi/B,(R,B))
 depth=np.maximum.accumulate(np.maximum(0,(lm["center"][1]-tpl[:,:,1])/lm["head_height"]),axis=0)
 yy=top-H*depth;rr=rad(theta,yy)+H*.0028
 # Near the crown the template ring radius smoothly approaches zero.
 tr=np.hypot(tpl[:,:,0]-lm["center"][0],tpl[:,:,2]-lm["center"][2])/lm["head_height"]*H
 blend=np.clip(depth/.035,0,1);rr=np.minimum(rr,rr*blend+tr*(1-blend)*1.15)
 surface=np.column_stack(((cx+np.sin(theta)*rr).ravel(),yy.ravel(),(cz+np.cos(theta)*rr).ravel()))
 crown=np.array([[cx,top+H*.0028,cz]]);surface=np.vstack((crown,surface))
 # Preserve topology, compute continuous exterior normals.
 faces=[]
 for i in range(B):faces.append([0,1+i,1+(i+1)%B])
 for j in range(R-1):
  for i in range(B):
   k=1+j*B+i;n=1+j*B+(i+1)%B;faces.extend(([k,k+B,n],[n,k+B,n+B]))
 faces=np.array(faces,dtype=np.uint32)
 n=np.zeros_like(surface);q=surface[faces];fn=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])
 for k in range(3):np.add.at(n,faces[:,k],fn)
 n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)
 outward=surface-np.array([cx,top-H*.40,cz]);n[np.sum(n*outward,axis=1)<0]*=-1
 # Reuse Lucia's root UV distribution and sample the reconstructed surface.
 roots=l["roots"].copy();a0=roots[:,3];r=roots[:,4]
 u=(a0%(2*np.pi))*B/(2*np.pi);i=np.floor(u).astype(int)%B;f=u-np.floor(u);k=(i+1)%B
 rv=np.clip(r,0,1)*R;j=np.floor(rv).astype(int);g=rv-j;jj=np.minimum(j+1,R)
 idx=lambda j,i:np.where(j==0,0,1+(j-1)*B+i)
 ids=[idx(j,i),idx(j,k),idx(jj,i),idx(jj,k)]
 def interp(q):
  return (q[ids[0]]*(1-f[:,None])+q[ids[1]]*f[:,None])*(1-g[:,None])+(q[ids[2]]*(1-f[:,None])+q[ids[3]]*f[:,None])*g[:,None]
 rn=interp(n);rn/=np.maximum(np.linalg.norm(rn,axis=1,keepdims=True),1e-10)
 roots[:,:3]=interp(surface)-rn*H*.001
 # Neutral base and short fibers, color assigned by source-aware viewer.
 rng=np.random.default_rng(608);shade=rng.uniform(.70,.96,len(surface));glb(dst/"lucia_hair_base.glb",surface,faces,np.repeat(shade[:,None],3,axis=1))
 pick=rng.choice(len(roots),24000,replace=False);p=roots[pick,:3];nn=rn[pick];down=np.array([0.,-1.,0.]);t=down-nn*np.sum(nn*down,axis=1)[:,None];t/=np.maximum(np.linalg.norm(t,axis=1,keepdims=True),1e-8)
 side=np.cross(nn,t);side/=np.maximum(np.linalg.norm(side,axis=1,keepdims=True),1e-8)
 z=np.linspace(0,1,4)[None,:,None];length=rng.uniform(.008,.017,len(p))[:,None,None]*H
 mid=p[:,None,:]+nn[:,None,:]*(.003*H+length*.22*np.sin(z*np.pi))+t[:,None,:]*length*z
 wide=H*.00065*(1-.9*z*z);vv=np.stack((mid-side[:,None,:]*wide,mid+side[:,None,:]*wide),axis=2).reshape(-1,3)
 ix=np.arange(len(p)*8).reshape(-1,4,2);ff=np.stack((np.stack((ix[:,:-1,0],ix[:,:-1,1],ix[:,1:,1]),-1),np.stack((ix[:,:-1,0],ix[:,1:,1],ix[:,1:,0]),-1)),2).reshape(-1,3)
 shade=rng.uniform(.5,.95,len(p));cc=np.repeat(np.repeat(shade,8)[:,None],3,axis=1);glb(dst/"lucia_base_short_fibers.glb",vv,ff,cc)
 arrays={"surface":surface,"normals":n,"envelope":en,"roots":roots};layout={};off=0;blob=b""
 for k,x in arrays.items():
  x=np.ascontiguousarray(x,dtype="<f4");assert np.isfinite(x).all()
  layout[k]={"offset":off,"length":x.size,"shape":list(x.shape)};off+=x.size;blob+=x.tobytes()
 (dst/"groom.bin").write_bytes(blob);m.update(center=[cx,top,cz],head_height=H,width=float(np.ptp(surface[:,0])),envelope_y_min=float(ys[0]),envelope_y_max=float(ys[-1]),layout=layout,sha256=hashlib.sha256(blob).hexdigest(),derived_from="Lucia P602 scalp topology fitted to Altea P597 skin cross sections; original head preserved",base_revision="P608")
 (dst/"groom.json").write_text(json.dumps(m,indent=2))
 hist=np.histogram(roots[:,3],bins=np.linspace(-np.pi,np.pi,9))[0]
 assert hist.min()>4000 and hist.max()<28000 and digest(head)==before
 back=surface[1:].reshape(R,B,3)[-1,B//2];assert back[2]<cz and back[1]<top-.55*H
 assert np.all(np.diff(yy,axis=0)<=1e-8)
 audit={"head_sha256":before,"template":"lucia","target":"altea","root_octants":hist.tolist(),"base_vertices":len(surface),"base_triangles":len(faces),"head_unchanged":True,"section_samples":A*Y,"section_measured":measured,"section_interpolated":int(miss.sum()),"back_rim":back.tolist(),"visualApproved":False}
 (dst/"p608-base-audit.json").write_text(json.dumps(audit,indent=2));print("P608_BASE",json.dumps(audit),flush=True)
if __name__=="__main__":main()
