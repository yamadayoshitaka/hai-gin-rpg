"""V4 precision common: solve lash follicles against the actual eye aperture.
No reference portraits, projection texture transfer, or original mesh alteration.
The derived GLB preserves topology, joints, weights and existing targets.
"""
import argparse, json
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter1d
from audit_anatomy_glb_v4 import glb,read
from numeric_core import pack,directions
from complete_face_controls import append_delta,digest

def front_z(vertices,tri,xy):
    """Actual orthographic ray/triangle depth, not nearest vertex or hole filling."""
    q=vertices[tri];mn=q[:,:,:2].min(1);mx=q[:,:,:2].max(1)
    q=q[((mx>=xy.min(0))&(mn<=xy.max(0))).all(1)]
    a=q[:,0];u=q[:,1]-a;v=q[:,2]-a;den=u[:,0]*v[:,1]-u[:,1]*v[:,0]
    ok=abs(den)>1e-12;a=a[ok];u=u[ok];v=v[ok];den=den[ok]
    if not len(a):return np.full(len(xy),-np.inf)
    out=[]
    for pts in np.array_split(xy,max(1,int(np.ceil(len(xy)/256)))):
        r=pts[:,None,:]-a[None,:,:2]
        t=(r[:,:,0]*v[:,1]-r[:,:,1]*v[:,0])/den
        s=(u[:,0]*r[:,:,1]-u[:,1]*r[:,:,0])/den
        zz=a[:,2]+t*u[:,2]+s*v[:,2]
        valid=(t>=-1e-6)&(s>=-1e-6)&(t+s<=1+1e-6)
        out.extend(np.max(np.where(valid,zz,-np.inf),axis=1))
    return np.array(out)

def aperture(body,bt,eye,et):
    x=np.linspace(eye[:,0].min(),eye[:,0].max(),145)
    y=np.linspace(eye[:,1].min(),eye[:,1].max(),180)
    xy=np.stack(np.meshgrid(x,y),-1).reshape(-1,2)
    bz=front_z(body,bt,xy);ez=front_z(eye,et,xy)
    vis=(np.isfinite(ez)&(ez>bz+.00003)).reshape(len(y),len(x))
    ids=np.flatnonzero(vis.any(0))
    if len(ids)<30 or np.any(np.diff(ids)!=1):raise ValueError("Eye aperture unresolved")
    lo=np.array([y[np.flatnonzero(vis[:,i])[0]] for i in ids])
    hi=np.array([y[np.flatnonzero(vis[:,i])[-1]] for i in ids])
    if (hi-lo).max()<.003:raise ValueError("Eye aperture too narrow")
    return x[ids],gaussian_filter1d(lo,.75),gaussian_filter1d(hi,.75)

def rotations(old,new):
    # Minimal rotation between successive strand tangents, applied to each ring.
    u=np.gradient(old,axis=1);v=np.gradient(new,axis=1)
    u/=np.maximum(np.linalg.norm(u,axis=-1,keepdims=True),1e-12)
    v/=np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-12)
    a=np.cross(u,v);c=(u*v).sum(-1);s2=(a*a).sum(-1)
    if (c<-.9).any():raise ValueError("Reversed strand tangent")
    K=np.zeros(a.shape[:-1]+(3,3));K[...,0,1]=-a[...,2];K[...,0,2]=a[...,1];K[...,1,0]=a[...,2];K[...,1,2]=-a[...,0];K[...,2,0]=-a[...,1];K[...,2,1]=a[...,0]
    # Rodrigues: (1-c)/s² = 1/(1+c), including parallel tangents.
    return np.eye(3)+K+(K@K)/np.maximum(1+c,1e-9)[...,None,None]

def strands(v,rings):
    if len(v)%(rings*4):raise ValueError("Unexpected strand ring topology")
    return v.reshape(-1,rings,4,3)

def reframe(v,new):
    old=v.mean(2);R=rotations(old,new)
    return new[:,:,None,:]+np.einsum("...ij,...kj->...ki",R,v-old[:,:,None,:])

def lashes(v,body,bt,eye,et,ap,upper):
    q=strands(v,6);old=q.mean(2);new=old.copy();x,lo,hi=ap
    roots=old[:,0]
    # Remap monotonically; keep individual strand distribution instead of piling
    # corner follicles onto one point. Body/eye aperture is measured per side.
    xx=x[0]+.00012+(roots[:,0]-roots[:,0].min())/np.ptp(roots[:,0])*(x[-1]-x[0]-.00024)
    yy=np.interp(xx,x,hi if upper else lo);sign=1 if upper else -1
    # Step onto the adjoining lid surface; ray through aperture alone hits the
    # back of the head, which is explicitly rejected here.
    offsets=np.linspace(.00006,.0015,25)
    sample=np.stack([np.broadcast_to(xx[:,None],(len(xx),len(offsets))),yy[:,None]+sign*offsets],-1)
    bz=front_z(body,bt,sample.reshape(-1,2)).reshape(sample.shape[:2])
    ez=front_z(eye,et,sample.reshape(-1,2)).reshape(sample.shape[:2])
    good=(bz>eye[:,2].mean())&(bz>ez+.00003)
    if not good.any(1).all():raise ValueError("Missing skin at eyelash follicle")
    ix=good.argmax(1);root=np.column_stack([xx,sample[np.arange(len(xx)),ix,1],bz[np.arange(len(xx)),ix]-.000035])
    off=old-roots[:,None,:]
    # Respect natural tapered strand shape; give the tip length/forward curl
    # independently of root registration, never project new hair into the skin.
    new[:,:,:2]=root[:,None,:2]+off[:,:,:2]*(1.25 if upper else 1.18)
    new[:,:,2]=root[:,None,2]+off[:,:,2]
    t=np.linspace(0,1,6)
    front=front_z(body,bt,new.reshape(-1,3)[:,:2]).reshape(new.shape[:2])
    front=np.where(front>eye[:,2].mean(),front,-np.inf)
    required=np.maximum(0,front[:,1:]+.00013-new[:,1:,2])
    # Clearance is determined by each ring, rather than extrapolating the
    # first ring's depth error all the way to the tip. A monotone envelope
    # keeps the fiber in front of skin without a sawtooth trajectory.
    extra=np.concatenate([np.zeros((len(old),1)),np.maximum.accumulate(required,axis=1)],axis=1)
    # Spread half the next ring rise backward, except at the embedded root.
    extra[:,1:-1]=np.maximum(extra[:,1:-1],.5*(extra[:,1:-1]+extra[:,2:]))
    if extra.max()>.008:raise ValueError("Excessive lash depth repair "+str(float(extra.max())))
    new[:,:,2]+=extra
    out=reframe(q,new).reshape(-1,3)
    old_depth=front_z(body,bt,old.reshape(-1,3)[:,:2]).reshape(old.shape[:2])
    new_depth=front_z(body,bt,new.reshape(-1,3)[:,:2]).reshape(new.shape[:2])
    return out,{"strands":len(q),"visible_centers_before":float(np.mean(old[:,:,2]>=old_depth)),
                "visible_nonroot_before":float(np.mean(old[:,1:,2]>=old_depth[:,1:])),
                "visible_nonroot_after":float(np.mean(new[:,1:,2]>=new_depth[:,1:])),
                "root_max_shift_mm":float(np.linalg.norm(root-roots,axis=1).max()*1000),
                "root_max_y_shift_mm":float(np.max(abs(root[:,1]-roots[:,1]))*1000),
                "max_forward_correction_mm":float(extra.max()*1000),
                "root_inset_mm":.035,"minimum_nonroot_center_clearance_mm":float((new[:,1:,2]-new_depth[:,1:]).min()*1000)}

def brows(v,body,bt):
    q=strands(v,5);old=q.mean(2);new=old.copy()
    z=front_z(body,bt,old.reshape(-1,3)[:,:2]).reshape(old.shape[:2])
    if np.any(z<.10):raise ValueError("Brow ray missed local skin")
    new[:,:,2]=z+np.array([-.000025,.000075,.000125,.00013,.000085])
    return reframe(q,new).reshape(-1,3),{"strands":len(q),"root_float_before_mm":float(np.median(old[:,0,2]-z[:,0])*1000),"root_inset_mm":.025}

def append_accessor(d,buf,arr):
    a=np.asarray(arr,dtype="<f4");buf.extend(b"\0"*(-len(buf)%4));offset=len(buf);buf.extend(a.tobytes())
    vi=len(d["bufferViews"]);d["bufferViews"].append({"buffer":0,"byteOffset":offset,"byteLength":a.nbytes})
    ai=len(d["accessors"]);d["accessors"].append({"bufferView":vi,"componentType":5126,"count":len(a),"type":"VEC3","min":a.min(0).tolist(),"max":a.max(0).tolist()});return ai

def normals(v,t,old_normals):
    cr,ar=directions(t,v);out=np.zeros_like(v)
    for k in range(3):np.add.at(out,t[:,k],cr)
    l=np.linalg.norm(out,axis=1)
    good=l>1e-12;out[good]/=l[good,None];out[~good]=old_normals[~good]
    return out

def area_guard(t,old,new,orient=True):
    cr,ar=directions(t,old);nc,na=directions(t,new);valid=ar>5e-11
    minimum=float((na[valid]/ar[valid]).min()) if valid.any() else 1.
    reversed_count=int(((cr[valid]*nc[valid]).sum(1)<0).sum())
    return minimum,reversed_count if orient else 0

def lid_field(v,ap,side,kind):
    x,lo,hi=ap;px=v[:,0];span=x[-1]-x[0];u=(px-x[0])/span
    inside=np.clip(u,0,1);mid=(lo+hi)/2
    # Compact x taper; opposite face and brow never participate.
    extent=np.clip(1-np.maximum(np.maximum(x[0]-px,px-x[-1]),0)/.004,0,1)
    extent=extent*extent*(3-2*extent)
    upper=np.interp(px,x,hi);lower=np.interp(px,x,lo);middle=np.interp(px,x,mid)
    front=np.clip((v[:,2]-.112)/.012,0,1)
    d=np.zeros_like(v)
    if kind in ("upper_arch","lower_arch"):
        boundary=upper if kind=="upper_arch" else lower
        sign=1 if kind=="upper_arch" else -1
        f=np.exp(-((v[:,1]-boundary)/.0028)**2)*np.sin(np.pi*inside)**2
        d[:,1]=sign*.0012*f
    elif kind in ("inner_corner","outer_corner"):
        inner_u=0 if side=="L" else 1
        c=inner_u if kind=="inner_corner" else 1-inner_u
        f=np.exp(-((inside-c)/.19)**2-((v[:,1]-middle)/.003)**2)
        d[:,1]=.0011*f
    elif kind=="upper_rim_depth":
        f=np.exp(-((v[:,1]-upper)/.0017)**2)*np.sin(np.pi*inside)**2
        d[:,2]=.00055*f
    else:raise ValueError(kind)
    # Zero outside local vertical support; smooth transition.
    height=np.clip((.008-abs(v[:,1]-middle))/.003,0,1);height=height*height*(3-2*height)
    return d*(extent*front*height)[:,None]

def local_face_axes(d,b,mesh,body,bt):
    """Subdivide existing anatomical regions into small, smooth 3D supports.
    Derive centers from real installed target motion, not reference identity.
    Each local shape has explicit axis and compact ellipsoidal support.
    """
    p=mesh["primitives"][0];names=mesh["extras"]["targetNames"]
    defs=d["extras"]["v4_numeric_schema"]["controls"]
    def anchor(key,x=None,y=None):
        a=defs[key];delta=read(d,b,p["targets"][names.index(a["targets"][1])]["POSITION"])
        weight=np.linalg.norm(delta,axis=1)
        if x is not None:weight=weight*(body[:,0]*x>0)
        if weight.sum()<1e-7:raise ValueError("Missing anchor "+key)
        v=np.average(body,axis=0,weights=weight)
        if y is not None:v[1]=y
        front=front_z(body,bt,v[None,:2])[0]
        # For depth supports use measured front surface, not back of head.
        if not np.isfinite(front) or front<.09:raise ValueError("Invalid anchor "+key)
        v[2]=front
        return v
    def field(center,radii,axis,amp,radial=False):
        q=body-center;r=np.linalg.norm(q/np.array(radii),axis=1)
        f=np.maximum(0,1-r*r)**3
        f[r>=1]=0
        v=np.zeros_like(body)
        v[:,axis]=f*amp*(np.clip(q[:,axis]/radii[axis],-1,1)*2 if radial else 1.)
        return v
    out={}
    def add(k,group,center,radii,axis,amp,radial=False):
        out[k]=(group,field(center,radii,axis,amp,radial),center)
    a=anchor("nose_mid_width")
    add("precision_nose_bridge_width","鼻",a,(.012,.019,.012),0,.0012,True)
    a=anchor("nose_tip_projection")
    add("precision_nose_tip_width","鼻",a,(.013,.008,.011),0,.0013,True)
    for side,sign in (("L",1),("R",-1)):
        a=anchor("nose_nostril_"+side)
        # Alar edge separate from central columella and other side.
        a[0]+=sign*.003;z=front_z(body,bt,a[None,:2])[0]
        if z>.09:a[2]=z
        add("precision_nose_ala_"+side+"_splay","鼻",a,(.006,.006,.009),0,sign*.0011)
        a=anchor("mouth_upper_peak_"+side)
        add("precision_lip_upper_"+side+"_border","口",a,(.008,.006,.009),1,.0009)
        a=anchor("mouth_lower_shape",sign)
        # Isolate lower left/right vermilion from upper lip and lower jaw.
        a[1]=min(a[1],1.496);z=front_z(body,bt,a[None,:2])[0]
        if z>.09:a[2]=z
        add("precision_lip_lower_"+side+"_border","口",a,(.009,.005,.010),1,-.0009)
        a=anchor("face_jaw_curve",sign)
        add("precision_jaw_"+side+"_angle","輪郭",a,(.020,.021,.023),0,sign*.0028)
    a=anchor("face_chin_height")
    add("precision_chin_center_round","輪郭",a,(.020,.018,.023),1,-.0019)
    return out

def complete_precision(source,output,report):
    source,output,report=map(Path,(source,output,report))
    if len({p.resolve() for p in (source,output,report)})!=3 or output.exists() or report.exists():raise ValueError("Use separate new paths")
    sha=digest(source);d,b=glb(source);buf=bytearray(b);schema=d["extras"]["v4_numeric_schema"]
    if schema.get("compatibility_extension")!="face-controls-v3":raise ValueError("Requires protected v3 common")
    meshes={n["name"]:d["meshes"][n["mesh"]] for n in d["nodes"] if "mesh" in n}
    defs=schema["controls"]
    def pos(n):return read(d,buf,meshes[n]["primitives"][0]["attributes"]["POSITION"]).astype(float)
    def tris(n):return read(d,b,meshes[n]["primitives"][0]["indices"]).reshape(-1,3)
    body=pos("ContinuousBody");bt=tris("ContinuousBody")
    repairs={};axes={};skipped={}
    for side in "LR":
        en="Eyeball_"+side;eye=pos(en);et=tris(en);ap=aperture(body,bt,eye,et)
        for part in ("upper","lower","brow"):
            name="Eyebrow_"+side if part=="brow" else "Lashes_"+part+"_"+side
            p=meshes[name]["primitives"][0];v=pos(name);t=tris(name)
            if part=="brow":new,r=brows(v,body,bt)
            else:new,r=lashes(v,body,bt,eye,et,ap,part=="upper")
            ratio,_=area_guard(t,v,new,orient=False)
            if ratio<.20 or not np.isfinite(new).all():raise ValueError("Unsafe strand rebuild "+name+":"+str(ratio))
            r["minimum_triangle_area_ratio"]=ratio
            old_n=read(d,b,p["attributes"]["NORMAL"])
            p["attributes"]["POSITION"]=append_accessor(d,buf,new)
            p["attributes"]["NORMAL"]=append_accessor(d,buf,normals(new,t,old_n))
            repairs[name]=r
        # Local control around actual aperture. Lash roots follow the same
        # body field at their own root; rigid root displacement of whole fiber.
        for kind in ("upper_arch","lower_arch","inner_corner","outer_corner","upper_rim_depth"):
            key="lid_"+side+"_"+kind
            fields={"ContinuousBody":lid_field(body,ap,side,kind)}
            for part in ("upper","lower"):
                n="Lashes_"+part+"_"+side
                if kind.startswith("upper") and part!="upper" or kind.startswith("lower") and part!="lower":continue
                v=pos(n);roots=strands(v,6).mean(2)[:,0]
                f=lid_field(roots,ap,side,kind)
                fields[n]=np.repeat(f,24,axis=0)
            bounds={}
            for name,delta in fields.items():
                v=pos(name);t=tris(name)
                ratios=[area_guard(t,v,v+sign*delta) for sign in (-1,1)]
                bounds[name]=ratios
            if not all(a>=.32 and n==0 for runs in bounds.values() for a,n in runs) or any(np.max(abs(f))<1e-7 for f in fields.values()):
                skipped[key]=bounds;continue
            targets=[key+"__MIN",key+"__MAX"]
            for name,delta in fields.items():
                for tag,sign in zip(targets,(-1,1)):append_delta(d,buf,meshes[name],tag,sign*delta)
            defs[key]={"type":"morph","min":-1.,"max":1.,"default":0.,"nodes":list(fields),"targets":targets,"group":"目","binding_method":"projected_anatomical_aperture"}
            axes[key]={"nodes":list(fields),"endpoint_checks":bounds,"max_delta_mm":max(float(np.linalg.norm(f,axis=1).max()*1000) for f in fields.values())}
    # Subregional nose/lip/jaw axes. Use the same area guard plus actual
    # tooth-exterior guard for BOTH endpoints before registering lower-face axes.
    from check_oral_r10 import inspect_meshes
    static={n:(pos(n),tris(n)) for n in meshes if "_Tooth_" in n}
    for key,(group,delta,center) in local_face_axes(d,b,meshes["ContinuousBody"],body,bt).items():
        bounds=[area_guard(bt,body,body+sign*delta) for sign in (-1,1)]
        if not all(a>=.32 and n==0 for a,n in bounds) or np.max(abs(delta))<1e-7:
            skipped[key]={"endpoint_checks":bounds};continue
        oral=[]
        if group in ("口","輪郭"):
            for sign in (-1,1):
                oral.append(inspect_meshes(lambda n:(body+sign*delta,bt) if n=="ContinuousBody" else static[n],meshes))
            if any(oral):
                skipped[key]={"tooth_exterior":oral};continue
        targets=[key+"__MIN",key+"__MAX"]
        for tag,sign in zip(targets,(-1,1)):append_delta(d,buf,meshes["ContinuousBody"],tag,sign*delta)
        defs[key]={"type":"morph","min":-1.,"max":1.,"default":0.,"nodes":["ContinuousBody"],"targets":targets,"group":group,"binding_method":"compact_local_anatomical_support"}
        axes[key]={"nodes":["ContinuousBody"],"endpoint_checks":{"ContinuousBody":bounds},
                   "anchor_m":center.tolist(),"affected_vertices":int(np.sum(np.linalg.norm(delta,axis=1)>1e-7)),
                   "max_delta_mm":float(np.linalg.norm(delta,axis=1).max()*1000),"oral_endpoint_probe":oral}
    # Reduce inherited oversized multilobe reflection; preserve real iris atlas.
    mat=next(m for m in d["materials"] if m["name"]=="Eye_PhotoTexture")
    mat["pbrMetallicRoughness"]["roughnessFactor"]=.32
    mat["extensions"]["KHR_materials_clearcoat"]["clearcoatFactor"]=.12
    mat["extensions"]["KHR_materials_specular"]["specularFactor"]=.35
    schema["compatibility_extension"]="face-controls-v4-precision"
    schema["precision_parent_sha256"]=sha
    output.parent.mkdir(parents=True,exist_ok=True);tmp=output.with_suffix(".tmp.glb")
    if tmp.exists():raise ValueError("Temporary output exists")
    try:
        pack(d,buf,tmp)
        from audit_glb import audit
        a=audit(tmp)
        if a["errors"]:raise ValueError(str(a["errors"][:5]))
        if digest(source)!=sha:raise ValueError("Protected base altered")
        tmp.replace(output)
    finally:tmp.unlink(missing_ok=True)
    receipt={"source_sha256":sha,"output_sha256":digest(output),"control_count":len(defs),"new_controls":axes,"skipped_controls":skipped,
             "strand_repairs":repairs,"eye_material":{"roughnessFactor":.32,"clearcoatFactor":.12,"specularFactor":.35},
             "mesh_count":a["meshes"],"bone_count":a["bones"],"triangle_count":a["triangles"],"structural_errors":a["errors"],"approved":False}
    report.write_text(json.dumps(receipt,ensure_ascii=False,indent=2));return receipt
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("source","output","report"):p.add_argument(k,type=Path)
    a=p.parse_args();print(json.dumps(complete_precision(a.source,a.output,a.report),ensure_ascii=False))
