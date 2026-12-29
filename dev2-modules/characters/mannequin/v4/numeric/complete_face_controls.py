"""Install missing numeric facial bindings in an existing R12+ common GLB.
Reuses native morphs and creates local brow/globe targets; original immutable.
This is a compatibility extension, not a claim of R14 source identity or fit quality.
"""
import argparse, hashlib, json
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from scipy.interpolate import RBFInterpolator
from audit_anatomy_glb_v4 import glb, read
from numeric_core import pack, directions

def digest(p):
    h=hashlib.sha256()
    with Path(p).open("rb") as f:
        for block in iter(lambda:f.read(1<<20),b""):h.update(block)
    return h.hexdigest()

def append_delta(doc, buf, mesh, name, delta):
    arr=np.asarray(delta,dtype="<f4")
    if not np.isfinite(arr).all() or np.max(np.linalg.norm(arr,axis=1))<1e-7:
        raise ValueError("empty or invalid morph "+name)
    buf.extend(b"\0"*(-len(buf)%4));offset=len(buf);buf.extend(arr.tobytes())
    vi=len(doc["bufferViews"]);doc["bufferViews"].append({"buffer":0,"byteOffset":offset,"byteLength":arr.nbytes})
    ai=len(doc["accessors"]);doc["accessors"].append({"bufferView":vi,"componentType":5126,"count":len(arr),"type":"VEC3","min":arr.min(0).tolist(),"max":arr.max(0).tolist()})
    mesh["primitives"][0].setdefault("targets",[]).append({"POSITION":ai})
    names=mesh.setdefault("extras",{}).setdefault("targetNames",[])
    mesh.setdefault("weights",[0.]*len(names)).append(0.);names.append(name)

# Hair strands are narrow ribbons; nearest-vertex blend changes the gradient
# abruptly on adjacent vertices and can reverse faces. Global head-width
# changes require one continuous horizontal affine transform on every strand.
# Derive it from the actual upper scalp, never hard-code a character identity.
def scalp_width_follow(body, delta, vertices):
    scalp=body[:,1] >= float(body[:,1].max())-.08
    x=body[scalp,0].astype(float)
    if len(x)<40 or np.ptp(x)<.03:
        raise ValueError("Insufficient scalp samples for head-width attachment")
    fit=np.column_stack((x,np.ones_like(x)))
    a,c=np.linalg.lstsq(fit,delta[scalp,0],rcond=None)[0]
    residual=delta[scalp].astype(float).copy()
    residual[:,0]-=fit@np.array([a,c])
    error=float(np.linalg.norm(residual,axis=1).max())
    if not np.isfinite([a,c,error]).all() or abs(a)>.5 or error>.001:
        raise ValueError("Scalp width is not a supported affine field")
    out=np.zeros_like(vertices,dtype=float)
    out[:,0]=a*vertices[:,0]+c
    return out,{"scalp_samples":int(scalp.sum()),"slope":float(a),
                "offset_m":float(c),"maximum_scalp_residual_m":error}

def smooth_attachment_field(body, deltas, global_field):
    """One continuous field across independent parts; fit actual head targets.
    Local forehead fields decay outside the sampled region. The old nonzero
    attachment eligibility test is retained so unrelated parts stay unbound.
    """
    mask=body[:,1]>float(body[:,1].max())-.27
    v=body[mask].astype(float);center=v.mean(0);scale=.035
    if len(v)<100:raise ValueError("Insufficient head surface samples")
    idx=np.floor((v-v.min(0))/.012).astype(int)
    _,inv=np.unique(idx,axis=0,return_inverse=True);counts=np.bincount(inv)
    def avg(a):
        return np.stack([np.bincount(inv,weights=a[:,i])/counts for i in range(a.shape[1])],axis=-1)
    centers=avg(v)
    e=np.column_stack([x[mask] for x in deltas])
    field=RBFInterpolator((centers-center)/scale,avg(e),kernel="gaussian",
                          epsilon=1.,degree=1 if global_field else -1,smoothing=.03)
    err=np.linalg.norm((field((v-center)/scale)-e).reshape(-1,2,3),axis=2)
    rms=float(np.sqrt(np.mean(err**2)));mx=float(err.max())
    if not np.isfinite([rms,mx]).all() or rms>.001 or mx>.006:
        raise ValueError("Smooth attachment approximation exceeds source-fit tolerance")
    def follow(vertices):
        pred=np.concatenate([field((vertices[i:i+4096]-center)/scale)
                             for i in range(0,len(vertices),4096)],axis=0)
        return [pred[:,:3],pred[:,3:]]
    return follow,{"source_samples":int(len(v)),"voxel_samples":int(len(centers)),
                   "rms_source_fit_m":rms,"maximum_source_fit_m":mx,
                   "global_affine_tail":bool(global_field)}

def complete(source,output,report):
    source,output,report=map(Path,(source,output,report))
    if len({p.resolve() for p in (source,output,report)})!=3 or output.exists() or report.exists():
        raise ValueError("Use new, separate output and report paths")
    original=digest(source);doc,b=glb(source);buf=bytearray(b)
    schema=doc["extras"]["v4_numeric_schema"]
    if schema.get("compatibility_extension") in ("face-controls-v1","face-controls-v2","face-controls-v3"):
        raise ValueError("Use the original protected pre-extension numeric common GLB")
    defs=schema["controls"]
    meshes={n["name"]:doc["meshes"][n["mesh"]] for n in doc["nodes"] if "mesh" in n}
    pos={n:read(doc,b,m["primitives"][0]["attributes"]["POSITION"]).astype(float) for n,m in meshes.items()}
    body=pos["ContinuousBody"];tree=cKDTree(body)
    registered={};skipped={};transfer_evidence={};smooth_evidence={}
    used={(n,t) for a in defs.values() if a["type"]=="morph" for n in a["nodes"] for t in a["targets"]}
    def register(key,nodes,targets,group,method):
        if key in defs:return
        if not nodes or any((n,t) in used for n in nodes for t in targets):
            skipped[key]="missing or overlapping binding";return
        vals=[]
        for n in nodes:
            m=meshes[n];names=m["extras"]["targetNames"]
            w=m.get("weights",[0.]*len(names));vals.append(float(w[names.index(targets[1])]-w[names.index(targets[0])]))
        if max(vals)-min(vals)>1e-6:
            skipped[key]="inconsistent neutral weights";return
        defs[key]={"type":"morph","min":-1.,"max":1.,"default":vals[0],"nodes":nodes,"targets":targets,"group":group,"binding_method":method}
        registered[key]=defs[key]
        used.update((n,t) for n in nodes for t in targets)
    def native(key,stem,group,attach=False):
        if key in defs:return
        targets=[stem+"__MIN",stem+"__MAX"]
        if not any(targets[0] in m.get("extras",{}).get("targetNames",[]) for m in meshes.values()):
            targets=[stem+"__NEG",stem+"__POS"]
        nodes=[]
        for n,m in meshes.items():
            names=m.get("extras",{}).get("targetNames",[])
            if not all(t in names for t in targets):continue
            if all(np.max(np.abs(read(doc,b,m["primitives"][0]["targets"][names.index(t)]["POSITION"])))>1e-7 for t in targets):
                nodes.append(n)
        if attach and "ContinuousBody" in nodes:
            # Follow the existing head/neck morph on independent components.
            # Existing nonzero native weights must not be changed.
            bm=meshes["ContinuousBody"];names=bm["extras"]["targetNames"]
            if any(abs(bm.get("weights",[0.]*len(names))[names.index(t)])>1e-8 for t in targets):
                skipped[key]="nonneutral master identity";return
            deltas=[read(doc,b,bm["primitives"][0]["targets"][names.index(t)]["POSITION"]) for t in targets]
            field,field_receipt=smooth_attachment_field(body,deltas,key in ("head_width","head_height","head_depth","neck_length"))
            smooth_evidence[key]={**field_receipt,"nodes":[]}
            for n,m in meshes.items():
                if n in nodes or n=="ContinuousBody":continue
                if not n.startswith(("Eyeball_","Eyebrow_","Lashes_","Hair_","Lower_Tooth_","Upper_Tooth_","Tongue")):continue
                if any(t in m.get("extras",{}).get("targetNames",[]) for t in targets):continue
                # Preserve the prior eligibility only; no discontinuous
                # nearest-neighbor interpolation enters the new target.
                dist,idx=tree.query(pos[n],k=4)
                w=1/np.maximum(dist,1e-5)**2;w/=w.sum(1,keepdims=True)
                eligibility=[np.einsum("ij,ijk->ik",w,x[idx]) for x in deltas]
                if min(np.max(np.abs(x)) for x in eligibility)<=1e-7:continue
                if key=="head_width" and n.startswith("Hair_"):
                    pairs=[scalp_width_follow(body,x,pos[n]) for x in deltas]
                    follow=[a for a,_ in pairs]
                    transfer_evidence[n]={"control":key,"method":"scalp_affine_width",
                                          "endpoints":[r for _,r in pairs]}
                else:
                    follow=field(pos[n])
                    smooth_evidence[key]["nodes"].append(n)
                if min(np.max(np.abs(x)) for x in follow)<=1e-7:
                    raise ValueError("Empty replacement attachment "+key+":"+n)
                p=m["primitives"][0];tri=read(doc,b,p["indices"]).reshape(-1,3)
                cr,ar=directions(tri,pos[n]);ok=ar>5e-11
                # Guard the full represented endpoint geometry, including all
                # pre-existing neutral weights as the numeric applier does.
                q0=pos[n].copy()
                for j,w in enumerate(m.get("weights",[])):
                    if w:q0+=w*read(doc,b,p["targets"][j]["POSITION"])
                for x in follow:
                    nc,na=directions(tri,q0+x)
                    if np.any(np.sum(cr[ok]*nc[ok],axis=1)<0) or np.any(na[ok]<.32*ar[ok]):
                        raise ValueError("Unsafe replacement attachment "+key+":"+n)
                for t,x in zip(targets,follow):append_delta(doc,buf,m,t,x)
                nodes.append(n)
        register(key,nodes,targets,group,"native_target_and_attachment_transfer" if attach else "native_target")
    def generated_pair(key, group, delta_pairs):
        if key in defs:return
        targets=[key+"__MIN",key+"__MAX"]
        for n,pair in delta_pairs.items():
            m=meshes[n];p=m["primitives"][0];tri=read(doc,b,p["indices"]).reshape(-1,3);cr,ar=directions(tri,pos[n]);ok=ar>5e-11
            for a in pair:
                cr2,ar2=directions(tri,pos[n]+a)
                if np.any(np.sum(cr[ok]*cr2[ok],axis=1)<0) or np.any(ar2[ok]<.32*ar[ok]):
                    skipped[key]="endpoint geometry guard";return
        for n,pair in delta_pairs.items():
            for t,a in zip(targets,pair):append_delta(doc,buf,meshes[n],t,a)
        register(key,list(delta_pairs),targets,group,"local_geometry")
    def generated(key, group, deltas):
        generated_pair(key,group,{n:(-a,a) for n,a in deltas.items()})
    for key,stem in {"head_width":"head-scale-horiz","head_height":"head-scale-vert","head_depth":"head-scale-depth","forehead_height":"forehead-scale-vert","forehead_projection":"forehead-trans","temple_width":"forehead-temple"}.items():
        native(key,stem,"頭部",attach=True)
    for key,stem in {"neck_width":"neck-scale-horiz","neck_depth":"neck-scale-depth","neck_length":"neck-scale-vert","neck_offset_x":"neck-trans","neck_offset_z":"neck-trans-down-up","neck_offset_depth":"neck-trans-backward-forward","neck_back_depth":"neck-back-scale-depth"}.items():
        native(key,stem,"首",attach=key=="neck_length")
    for s in "LR":
        for k,stem in {"width":"scale","height":"scale-vert","depth":"scale-depth","offset_x":"trans","offset_z":"trans-down-up","rotation":"rot","lobe":"lobe","shape":"shape","roundness":"shape-square-round","wing":"wing","flap":"flap"}.items():
            native("ear_"+s+"_"+k,s.lower()+"-ear-"+stem,"耳")
        for k in ("helix_rim","antihelix","concha_depth","tragus","lobule_size","upper_height","protrusion"):
            native("ear_"+s+"_"+k,"ear_"+s+"_"+k,"耳")
        for k in ("height","width","arch","tilt","horizontal"):
            native("brow_"+s+"_"+k,"browfit_"+s+"_"+k,"眉")
        native("brow_"+s+"_ridge","eye_"+s+"_brow_ridge_volume","眉")
        # Legacy globe translations contain nonzero teeth, tongue and lower
        # body displacements. Preserve those raw targets, but never bind
        # them as an independent eye position control.
        eye="Eyeball_"+s;center=(pos[eye].min(0)+pos[eye].max(0))/2
        em=meshes[eye];ep=em["primitives"][0];en=em["extras"]["targetNames"]
        for key,stem,axis in (("offset_x",s.lower()+"-eye-trans",0),
                              ("offset_z",s.lower()+"-eye-trans-down-up",1)):
            vectors=[]
            for tag in ("__MIN","__MAX"):
                delta=read(doc,b,ep["targets"][en.index(stem+tag)]["POSITION"])
                # Exact native globe translation along the intended axis;
                # remove legacy off-axis leakage, preserve directional extent.
                vector=np.zeros(3);vector[axis]=float(np.median(delta[:,axis]))
                if abs(vector[axis])<1e-7:raise ValueError("Empty eye translation "+stem+tag)
                vectors.append(vector)
            pairs={}
            for n in ("ContinuousBody",eye,"Lashes_upper_"+s,"Lashes_lower_"+s):
                r=np.linalg.norm(pos[n]-center,axis=1)
                fall=np.clip((.030-r)/.014,0,1);fall=fall*fall*(3-2*fall)
                if n==eye:fall[:]=1
                pairs[n]=tuple(fall[:,None]*v for v in vectors)
            generated_pair("globe_"+s+"_"+key,"目",pairs)
        brow="Eyebrow_"+s;v=pos[brow]
        # Thickness across each hair strand, not a global translation.
        center=np.median(v[:,1]);delta=np.zeros_like(v);delta[:,1]=(v[:,1]-center)*.12
        generated("brow_"+s+"_thickness","眉",{brow:delta})
        eye="Eyeball_"+s;center=(pos[eye].min(0)+pos[eye].max(0))/2
        # Coupled local envelope: same radial motion at the lash bases and lid.
        # A small smooth skin falloff avoids moving the brow or adjacent nose.
        for key,axis in (("radius",None),("offset_depth",2)):
            ds={}
            for n in ("ContinuousBody",eye,"Lashes_upper_"+s,"Lashes_lower_"+s):
                v=pos[n];q=v-center
                r=np.linalg.norm(q,axis=1)
                fall=np.clip((.026-r)/.012,0,1);fall=fall*fall*(3-2*fall)
                if n==eye:fall[:]=1
                if axis is None:a=q*.045*fall[:,None]
                else:a=np.zeros_like(q);a[:,axis]=.0005*fall
                if np.max(np.abs(a))>1e-7:ds[n]=a
            if eye in ds and "ContinuousBody" in ds:generated("globe_"+s+"_"+key,"目",ds)
    doc["extras"]["v4_numeric_schema"]["compatibility_extension"]="face-controls-v3"
    if digest(source)!=original:raise ValueError("Original changed")
    output.parent.mkdir(parents=True,exist_ok=True)
    tmp=output.with_suffix(".tmp.glb")
    if tmp.exists():raise ValueError("Temporary output already exists")
    try:
        pack(doc,buf,tmp)
        from audit_glb import audit
        a=audit(tmp)
        if a["errors"]:raise ValueError("GLB structural errors: "+str(a["errors"][:5]))
        if digest(source)!=original:raise ValueError("Original changed")
        tmp.replace(output)
    finally:
        tmp.unlink(missing_ok=True)
    evidence={"source_sha256":original,"output_sha256":digest(output),"original_unchanged":True,
              "control_count":len(defs),"new_control_count":len(registered),"registered":registered,"skipped":skipped,"attachment_transfer":transfer_evidence,"smooth_transfer":smooth_evidence,
              "mesh_count":a["meshes"],"bone_count":a["bones"],"triangle_count":a["triangles"],"structural_errors":a["errors"],
              "fit_verified":False,"approved":False}
    report.write_text(json.dumps(evidence,ensure_ascii=False,indent=2))
    return evidence

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("source","output","report"):p.add_argument(k,type=Path)
    a=p.parse_args();r=complete(a.source,a.output,a.report);print({k:v for k,v in r.items() if k not in ("registered",)})

