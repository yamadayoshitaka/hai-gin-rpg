"""P335 candidate-only supplement: actual image bytes and manually estimated contours.
No full SOURCE64 or independent multi-view calibration claim."""
from pathlib import Path
import json,hashlib,math
import numpy as np
from PIL import Image
from mathutils import Vector
P=Path("assets/face-jobs/lucia/source64/candidates")
def load(o):
    m=json.loads((P/"candidate_manifest.json").read_text())
    for rec in m["images"]:
        q=P/rec["name"]
        if hashlib.sha256(q.read_bytes()).hexdigest()!=rec["sha256"]:raise ValueError("candidate image hash mismatch "+q.name)
        with Image.open(q) as im:
            if list(im.size)!=rec["size"]:raise ValueError("candidate dimensions mismatch")
            im.load()
    (o/"candidate_manifest.json").write_text(json.dumps(m,indent=2))
    return m
def ear_plan(m,refs,headco):
    fc=next(c for c in refs if c["name"]=="front");out=[];v=headco.copy()
    for q in m["guide"]["ear_anchors"]:
        side=q["side"];c=next(c for c in refs if c["name"]==q["view"])
        px,py=q["ear_center"];z=2-(py-c["top"]+.5)/c["ppu"];y=(px-c["cx"])/c["ppu"]*c["right"][1]
        base=(q["front_attachment_x"]-fc["cx"])/fc["ppu"]
        h=q["ear_height"]/c["ppu"];w=q["ear_width"]/c["ppu"]
        # Smooth only the lateral excess around the original ear; avoid eye, jaw and neck.
        x0=v[:,0].copy();wt=np.exp(-((v[:,1]-y)/(w*.95))**4-((v[:,2]-z)/(h*.64))**4)
        excess=np.maximum(0,side*(x0-base));v[:,0]-=side*np.minimum(excess,.125)*wt
        out.append({"side":side,"base":float(base),"y":float(y),"z":float(z),"width":float(w),"height":float(h),"removed_max":float(np.max(np.abs(v[:,0]-x0)))})
    return v,out
def ears(m,plan,skin,mesh,assign_uv):
    import bpy,bmesh
    result=[]
    trace=np.asarray(m["guide"]["ear_profile_trace_normalized"])
    # Closed, layered pinna surface from the annotated profile; depth remains estimated.
    for p in plan:
        side=p["side"];base=p["base"];cy=p["y"];cz=p["z"];w=p["width"];h=p["height"]
        q=np.vstack([trace,trace[0]]);arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]
        t=np.linspace(0,arc[-1],64,endpoint=False);outline=np.column_stack([np.interp(t,arc,q[:,j]) for j in (0,1)])
        outline-=np.array([.50,.50]);outline[:,1]*=-1
        # Same traced outline is a provisional prior for both ears; no independent-side claim.
        verts=[];faces=[];N=len(outline)
        # Back sheet, edge, helix, concha and center produce an anatomical bowl instead of a solid lump.
        rings=[(1.,.008),(.98,.035),(.82,.058),(.65,.036),(.42,.012),(.17,.009)]
        for r,depth in rings:
            for u,v in outline:
                verts.append((base+side*(depth+.016*v),cy+u*w*r,cz+v*h*r))
        for i in range(len(rings)-1):
            for j in range(N):
                k=i*N+j;l=i*N+(j+1)%N;faces.append((k,l,l+N,k+N))
        faces.append(tuple(reversed(range(N))));faces.append(tuple((len(rings)-1)*N+j for j in range(N)))
        ob=mesh("P335_independent_ear_"+("L" if side>0 else "R"),verts,faces,skin)
        bm=bmesh.new();bm.from_mesh(ob.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(ob.data);bm.free()
        assign_uv(ob);result.append(ob)
    return result
def hair_refs(m,refs):
    im=Image.open(P/"front_views.webp").convert("RGB")
    for rec in m["guide"]["hair_color_patches"]:
        n=rec["name"];a=np.asarray(im.crop(tuple(rec["box"])))
        # Conservative crop wholly inside visually traced hair; no background segmentation claim.
        med=np.median(a.reshape(-1,3),axis=0);d=np.linalg.norm(a.astype(float)-med,axis=2);mask=d<=np.percentile(d,85)
        refs[n]={"im":a,"mask":mask,"safe":mask,"median":np.median(a[mask],axis=0)}
    return np.median([r["median"] for r in refs.values()],axis=0)/255.,refs
def bun(mesh,material,center,R):
    # Dense closed ellipsoidal foundation, not a torus. It is wrapped with independently swept braids.
    cx,cy,cz=center;v=[];f=[];N=64;M=24;D=.105
    for j in range(1,M):
        a=math.pi*j/M
        for i in range(N):
            t=2*math.pi*i/N;v.append((cx+R*math.sin(a)*math.cos(t),cy+D*math.sin(a)*math.sin(t),cz+R*.96*math.cos(a)))
    for j in range(M-2):
        for i in range(N):
            k=j*N+i;l=j*N+(i+1)%N;f.append((k,l,l+N,k+N))
    lo=len(v);v.append((cx,cy,cz+R*.96));hi=len(v);v.append((cx,cy,cz-R*.96))
    for i in range(N):f.append((lo,(i+1)%N,i));f.append((hi,(M-2)*N+i,(M-2)*N+(i+1)%N))
    return mesh("P335_solid_bun_core",v,f,material)
