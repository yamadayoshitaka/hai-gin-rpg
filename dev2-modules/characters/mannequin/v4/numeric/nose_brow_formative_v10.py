"""Reference independent nose-section, brow-groom and local UV formative controls.

Ranges control explicit anatomical surface profiles, not a portrait. Keeps the existing
mesh topology, vertex indices, skin, and every pre-existing morph. Not full retopology,
not an anatomical certification, not an image similarity score.
"""
import argparse, copy, io, json, math
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree

from local_mannequin_v5 import Model, effective
from anatomical_precision_v4 import aperture, front_z, reframe
from local_precision_v8 import compact, smooth
from face_material_v6 import raster, weight
from face_material_v7 import lip_weight
from appearance_materials import srgb_to_linear, linear_to_srgb
from dense_face_controls_v4 import append_sparse_delta
from audit_anatomy_glb_v4 import glb, read
from audit_glb import audit
from numeric_core import pack, directions
from complete_face_controls import digest

# Candidate strengths relative to current neutral anatomy, not fitted values.
REGISTRY = {
    "nose.dorsum_relief": (0.,1.,.90),
    "nose.bridge_narrow": (0.,1.,.80),
    "nose.tip_definition": (0.,1.,.80),
    "nose.columella": (0.,1.,.75),
    "material.nostril": (0.,1.,.72),
    "material.alar_crease": (0.,1.,.62),
    "material.lip_vermilion": (0.,1.,.85),
    "material.upper_lid": (0.,1.,.70),
    "material.lower_lid": (0.,1.,.55),
}
for s in ("L","R"):
    for k,d in (("ala_definition",.8),("nostril_recess",.65)):
        REGISTRY["nose."+s+"."+k]=(0.,1.,d)
    for k,d in (("arch",.85),("groom",.8),("shaft",.9)):
        REGISTRY["brow."+s+"."+k]=(0.,1.,d)
    for k,d in (("brow_skin",.90),("brow_hair",.65)):
        REGISTRY["material."+s+"."+k]=(0.,1.,d)

DEFAULT_PROFILE={k:r[2] for k,r in REGISTRY.items()}

def profile_values(profile):
    p=DEFAULT_PROFILE.copy() if profile is None else dict(profile)
    for k,v in p.items():
        if k not in REGISTRY or isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not REGISTRY[k][0]<=v<=REGISTRY[k][1]:
            raise ValueError("Invalid V10 nose/brow profile: "+k)
    return {k:float(p.get(k,0.)) for k in REGISTRY}

def section_interp(y,knots,values):
    """C1 shape-preserving longitudinal section loft, compact support."""
    g=PchipInterpolator(np.asarray(knots)*1e-3,np.asarray(values)*1e-3,extrapolate=False)
    return np.nan_to_num(g(y),nan=0.)

def nose_field(v,p):
    x,y,z=v.T
    front=smooth((z-.126)/.017)
    d=np.zeros_like(v)
    # Dorsum loft: longitudinal sections control the central crest and sloping
    # sidewalls independently, rather than a global nose stretch.
    crest=section_interp(y,[1535,1542,1551,1559,1566,1573],[0,.4,1.9,1.85,.65,0])
    ridge_halfwidth=.0078+section_interp(y,[1535,1550,1564,1573],[0,0,-1.1,0])
    d[:,2]+=p["nose.dorsum_relief"]*crest*compact(x/ridge_halfwidth)*front
    taper=section_interp(y,[1537,1543,1553,1564,1572],[0,.6,1.,.85,0])*1000
    d[:,0]-=p["nose.bridge_narrow"]*.22*x*taper*compact(x/.0165)*front
    # Distinct tip lobule section and supratip break, without changing the
    # central upper lip / eye socket vertices.
    tip=section_interp(y,[1523,1527,1532,1537,1543],[0,.7,1.35,.20,0])
    d[:,2]+=p["nose.tip_definition"]*tip*compact(x/.0070)*front
    d[:,0]-=p["nose.tip_definition"]*.12*x*compact((y-1.531)/.011)*compact(x/.014)*front
    d[:,2]-=p["nose.tip_definition"]*.0008*compact((y-1.538)/.005)*compact(x/.012)*front
    col=compact(x/.0035)*compact((y-1.5225)/.005)
    d[:,2]+=p["nose.columella"]*.00085*col*front
    d[:,1]+=p["nose.columella"]*.00055*col*front
    for s,sign in (("L",1),("R",-1)):
        xx=sign*x
        # Rounded wing section plus compact nasofacial groove, and a separate
        # change to the already recessed nostril area (not a newly cut hole).
        alar=compact((xx-.0105)/.006)*compact((y-1.528)/.008)
        crease=compact((xx-.0148)/.0038)*compact((y-1.529)/.010)
        recess=compact((xx-.0070)/.0042)*compact((y-1.523)/.0042)*smooth((.155-z)/.010)
        a=p["nose."+s+".ala_definition"]
        b=p["nose."+s+".nostril_recess"]
        d[:,2]+=(.0011*alar-.00145*crease)*a*front
        d[:,0]-=sign*.00060*crease*a*front
        d[:,2]-=.00115*recess*b*front
        # Lift the alar underside toward its actual existing cavity.
        d[:,1]+=.00045*recess*b*front
    return d

def brow_groom(v,body_before,body_after,bt,side,p):
    a=v.reshape(-1,5,4,3);old=a.mean(2);roots=old[:,0]
    sign=1 if side=="L" else -1
    u=(sign*roots[:,0]-min(sign*roots[:,0]))/np.ptp(roots[:,0])
    arch=p["brow."+side+".arch"];groom=p["brow."+side+".groom"];shaft=p["brow."+side+".shaft"]
    # Smooth native center curve: keep signed original strand offsets from the
    # local central line instead of collapsing all roots onto a hard outline.
    du=(u[:,None]-u[None,:])/.085
    k=np.exp(-.5*du*du)
    line=k@roots[:,1]/k.sum(1)
    residual=roots[:,1]-line
    wanted=section_interp(u*1e-3,[0,.15,.45,.67,.84,1],
        [1575.6,1576.7,1578.8,1579.2,1577.7,1575.3])
    # Taper width toward the outer tail; fuller inner head, more coherent arch.
    widthfactor=np.interp(u,[0,.15,.45,.7,.85,1],[1.55,1.25,.85,.72,.50,.32])
    target_y=wanted+residual*widthfactor
    target_x=roots[:,0]+sign*.00135*(1-u)**2
    newroot=roots[:,:2]+arch*(np.column_stack([target_x,target_y])-roots[:,:2])
    oldrel=old[:,:,:2]-roots[:,None,:2]
    tip=oldrel[:,-1]
    tiplen=np.linalg.norm(tip,axis=1)
    # Individual follicle growth direction: steep medial hairs, arched central
    # hairs, swept-down lateral tails. Retain 25% measured individual variation.
    theta=np.deg2rad(np.interp(u,[0,.12,.4,.67,.86,1],[68,54,29,4,-17,-27]))
    length=tiplen*np.interp(u,[0,.22,.55,.78,1],[1.10,1.22,1.36,1.20,.90])
    curve_tip=np.column_stack([sign*np.cos(theta),np.sin(theta)])*length[:,None]
    t=np.linspace(0,1,5)
    direction=curve_tip[:,None,:]*t[None,:,None]
    direction[:,:,1]+=.00035*np.sin(np.pi*t)[None,:]*(1-u[:,None])
    xy=newroot[:,None,:]+oldrel*(1-groom)+groom*direction
    oldfront=front_z(body_before,bt,old[:,:,:2].reshape(-1,2)).reshape(old.shape[:2])
    newfront=front_z(body_after,bt,xy.reshape(-1,2)).reshape(old.shape[:2])
    if np.any(newfront<.110) or np.any(~np.isfinite(newfront)):
        raise ValueError(side+" brow missed the actual skin.")
    offset=old[:,:,2]-oldfront
    # Root offset preserved. Increase surface clearance of non-root cross
    # sections enough to show coherent hairs, not floating follicles.
    clearance=offset+groom*np.array([0,.00005,.00008,.00005,0])
    new=np.concatenate([xy,(newfront+clearance)[:,:,None]],axis=2)
    reframed=reframe(a,new)
    scale=1+shaft*np.array([.04,.27,.35,.18,.04])
    out=new[:,:,None,:]+(reframed-new[:,:,None,:])*scale[None,:,None,None]
    report={"strands":len(a),"root_max_shift_mm":float(np.max(np.linalg.norm(new[:,0]-old[:,0],axis=1))*1000),
       "root_attachment_error_mm":float(np.max(abs(new[:,0,2]-newfront[:,0]-offset[:,0]))*1000),
       "min_nonroot_center_clearance_mm":float(np.min(clearance[:,1:])*1000),
       "average_planar_length_before_mm":float(np.mean(tiplen)*1000),
       "average_planar_length_after_mm":float(np.mean(np.linalg.norm(xy[:,-1]-xy[:,0],axis=1))*1000),
       "max_cross_section_radius_increase_percent":float((scale.max()-1)*100),
       "outer_tail_root_thickness_factor_at_endpoint":float(1+arch*(widthfactor[-1]-1))}
    return out.reshape(v.shape),report

def triangle_check(v,q,t):
    cr,area=directions(t,v);nc,na=directions(t,q)
    affected=np.any(np.linalg.norm((q-v)[t],axis=2)>1e-10,axis=1)&(area>1e-12)
    if not np.any(affected):return {"changed_triangles":0,"minimum_area_ratio":1.,"flips":0}
    ratio=na[affected]/area[affected]
    flips=int(np.sum(np.sum(cr[affected]*nc[affected],axis=1)<=0))
    return {"changed_triangles":int(np.sum(affected)),"minimum_area_ratio":float(min(ratio)),"flips":flips}

def nose_response(old,new,tri):
    # Sample actual ray-triangle intersections at named anatomical sections.
    xs=np.array([0.,.002,.004,.006,.008,.010,.012,.014,.016])
    ys=np.array([1.522,1.524,1.528,1.532,1.538,1.544,1.551,1.559,1.566])
    q=np.stack(np.meshgrid(xs,ys),-1).reshape(-1,2)
    a=front_z(old,tri,q).reshape(len(ys),len(xs))*1000
    b=front_z(new,tri,q).reshape(len(ys),len(xs))*1000
    return {"x_mm":(xs*1000).tolist(),"y_mm":(ys*1000).tolist(),
        "front_depth_before_mm":a.tolist(),"front_depth_after_mm":b.tolist(),
        "maximum_sample_depth_delta_mm":float(np.max(abs(b-a))),
        "ridge_relief_center_to_8mm_before_at_1551_mm":float(a[6,0]-a[6,4]),
        "ridge_relief_center_to_8mm_after_at_1551_mm":float(b[6,0]-b[6,4]),
        "alar_relief_10mm_to_14mm_before_at_1528_mm":float(a[2,5]-a[2,7]),
        "alar_relief_10mm_to_14mm_after_at_1528_mm":float(b[2,5]-b[2,7])}

def native_vermilion(v,tri):
    """Measure the neutral/deformed surface lip groove instead of fixed atlas Y."""
    x,y,z=v.T
    xs=np.linspace(-.0208,.0208,61)
    ys=np.arange(1.492,1.506,.00018)
    grid=np.stack(np.meshgrid(xs,ys),axis=-1).reshape(-1,2)
    depth=front_z(v,tri,grid).reshape(len(ys),len(xs))
    span=7
    # The seam is a local inward valley bounded by upper and lower lips.
    # Use visible ray surface, not objective fitting to an image.
    score=np.minimum(np.roll(depth,span,axis=0),np.roll(depth,-span,axis=0))-depth
    score-=.06*abs(ys[:,None]-1.4985)
    valid=(ys>1.4945)&(ys<1.5025)
    idx=np.argmax(np.where(valid[:,None],score,-np.inf),axis=0)
    seam=gaussian_filter1d(ys[idx],1.)
    quality=score[idx,np.arange(len(xs))]
    if np.any(~np.isfinite(quality)) or np.median(quality)<.00035:
        raise ValueError("Cannot locate measured lip groove")
    yy=np.interp(x,xs,seam)
    u=x/.0212
    cap=np.maximum(1-u*u,0.)**.58
    cupid=.00058*(np.exp(-((u-.3)/.22)**2)+np.exp(-((u+.3)/.22)**2)-.60*np.exp(-(u/.19)**2))
    h=np.where(y>=yy,.0062+cupid,.0069)*cap
    t=abs(y-yy)/np.maximum(h,1e-8)
    mask=smooth((1.08-t)/.29)*smooth((1-abs(u))/.14)*smooth((z-.118)/.018)
    return mask,{"sampled_x_mm":(xs*1000).tolist(),"groove_y_mm":(seam*1000).tolist(),
        "median_valley_depth_mm":float(np.median(quality)*1000),
        "method":"actual front-ray surface groove; continuous tapered UV envelope"}

def material(m,buf,old,new,p):
    name="ContinuousBody";v=new[name];tri=m.t[name];x,y,z=v.T
    mat=next(a for a in m.d["materials"] if a["name"]=="Skin_Atlas")["pbrMetallicRoughness"]
    image_index=m.d["textures"][mat["baseColorTexture"]["index"]]["source"]
    view=m.d["bufferViews"][m.d["images"][image_index]["bufferView"]];off=view.get("byteOffset",0)
    im=Image.open(io.BytesIO(m.b[off:off+view["byteLength"]])).convert("RGB")
    tex=read(m.d,m.b,m.mesh[name]["primitives"][0]["attributes"]["TEXCOORD_0"]).astype(float)
    masks={}
    # Existing nostril recesses and alar creases, located by anatomical 3D support:
    # no black painted nostril hole in front of intact nose.
    masks["material.nostril"]=compact((abs(x)-.007)/.0044)*compact((y-1.523)/.004)*smooth((.154-z)/.008)*smooth((z-.132)/.01)
    masks["material.alar_crease"]=compact((abs(x)-.0147)/.0036)*compact((y-1.529)/.009)*smooth((z-.128)/.012)
    for s in ("L","R"):
        xx,lo,hi=aperture(v,tri,new["Eyeball_"+s],m.t["Eyeball_"+s])
        up=weight(v,xx,hi+.00025,.00082);down=weight(v,xx,lo-.00012,.00068)
        for key,val in (("material.upper_lid",up),("material.lower_lid",down)):
            masks[key]=np.maximum(masks.get(key,0.),val)
        roots=new["Eyebrow_"+s].reshape(-1,5,4,3)[:,0].mean(1)
        dx,ind=cKDTree(roots[:,:2]).query(v[:,:2])
        # Side-specific follicle tint behind actual hair, no eyebrow drawn elsewhere.
        masks["material."+s+".brow_skin"]=compact(dx/.00165)*(z>.105)*((x>0) if s=="L" else (x<0))
    # Native seam defined by anterior geometry; no portrait lip pixels.
    masks["material.lip_vermilion"],lip_measurement=native_vermilion(v,tri)
    colors={
      "material.nostril":(.62,.74,.81),"material.alar_crease":(.10,.20,.26),
      "material.upper_lid":(.32,.43,.47),"material.lower_lid":(.13,.24,.27),
      "material.lip_vermilion":(.09,.28,.28),
      "material.L.brow_skin":(.35,.44,.46),"material.R.brow_skin":(.35,.44,.46)}
    rgb=srgb_to_linear(np.asarray(im,np.float32)/255.)
    counts={}
    for k,w in masks.items():
        if not p[k]:continue
        vis=raster(tex,tri,w,im.size)
        c=np.asarray(colors[k],np.float32)
        rgb*=1-p[k]*vis[:,:,None]*c
        counts[k]={"mask_pixels":int((vis>.05).sum()),"peak_mask":float(vis.max())}
    changed=np.uint8(np.rint(np.clip(linear_to_srgb(np.clip(rgb,0,1)),0,1)*255))
    changed_count=int(np.sum(np.any(changed!=np.asarray(im),axis=2)))
    if changed_count:
        img=io.BytesIO();Image.fromarray(changed).save(img,format="PNG");data=img.getvalue()
        buf.extend(b"\0"*(-len(buf)%4));off=len(buf);buf.extend(data)
        m.d["bufferViews"].append({"buffer":0,"byteOffset":off,"byteLength":len(data)})
        m.d["images"][image_index]["bufferView"]=len(m.d["bufferViews"])-1
        m.d["images"][image_index]["mimeType"]="image/png"
    clones={}
    for s in ("L","R"):
        gain=p["material."+s+".brow_hair"]
        if not gain:continue
        for pr in m.mesh["Eyebrow_"+s]["primitives"]:
            src=pr["material"];target=copy.deepcopy(m.d["materials"][src])
            target["name"]+="__V10_"+s
            pbr=target["pbrMetallicRoughness"];orig=pbr.get("baseColorFactor",[1,1,1,1])
            tint=[.44,.46,.47]
            pbr["baseColorFactor"]=[float(orig[i]*(1-gain*tint[i])) for i in range(3)]+[orig[3]]
            clones[s]={"before":orig,"after":pbr["baseColorFactor"]}
            pr["material"]=len(m.d["materials"]);m.d["materials"].append(target)
    return {"mask_counts":counts,"changed_texture_pixels":changed_count,"brow_material_clones":clones,
      "lip_measurement":lip_measurement,
      "material_channels":"Skin_Atlas baseColor image and Eyebrow L/R baseColorFactor only; no iris, normal or roughness edits"}

def geometry(m,p,guard=True):
    names=["ContinuousBody","Eyebrow_L","Eyebrow_R","Eyeball_L","Eyeball_R"]
    old={n:effective(m,n) for n in names}
    new={n:q.copy() for n,q in old.items()}
    b=old["ContinuousBody"];bt=m.t["ContinuousBody"]
    new["ContinuousBody"]=b+nose_field(b,p)
    checks={"ContinuousBody":triangle_check(b,new["ContinuousBody"],bt)}
    brows={}
    for s in ("L","R"):
        n="Eyebrow_"+s
        if any(p["brow."+s+"."+k] for k in ("arch","groom","shaft")):
            new[n],brows[s]=brow_groom(old[n],b,new["ContinuousBody"],bt,s,p)
        checks[n]=triangle_check(old[n],new[n],m.t[n])
    if guard and any(q["flips"] or q["minimum_area_ratio"]<.32 for q in checks.values()):
        raise ValueError("Nose/brow area or orientation guard failed: "+str(checks))
    return old,new,checks,brows

def run(source,output,report,profile=None):
    if Path(output).exists() or Path(report).exists():raise ValueError("Fresh output required")
    p=profile_values(profile);m=Model(source); old,new,checks,brows=geometry(m,p)
    buf=bytearray(m.b)
    for n in ("ContinuousBody","Eyebrow_L","Eyebrow_R"):
        delta=new[n]-old[n]
        if np.max(np.abs(delta))<1e-10:continue
        name="V10_NOSE_SECTION_LOFT" if n=="ContinuousBody" else "V10_BROW_GROOM_"+n[-1]
        append_sparse_delta(m.d,buf,m.mesh[n],name,delta)
        m.mesh[n]["weights"][-1]=1.
    mat=material(m,buf,old,new,p)
    m.d["extras"]["v10_nose_brow_formative"]={"registry":REGISTRY,"profile":p,"approved":False,
        "reference_images_used":False,"image_regression_started":False,
        "geometry":"anatomically sectioned nose loft/recess and brow root/centerline/cross section; topology preserved"}
    pack(m.d,buf,output);structure=audit(output)
    if structure["errors"]:raise ValueError(str(structure["errors"]))
    d,b=glb(output)
    if bytes(b[:len(m.b)])!=bytes(m.b):raise ValueError("Existing BIN changed")
    result={"source_sha256":digest(source),"output_sha256":digest(output),"profile":p,
      "geometry_checks":checks,"brows":brows,"nose_sections":nose_response(old["ContinuousBody"],new["ContinuousBody"],m.t["ContinuousBody"]),
      "materials":mat,"structure":structure,"binary_prefix_unchanged":True,
      "approved":False,"reference_images_used":False,"image_regression_started":False,
      "limits":["existing topology retained, no new nasal cavity cut","projected anatomical samples and local triangle guards only, no full self-intersection certification","visual improvement needs human render comparison, not a likeness score"]}
    Path(report).write_text(json.dumps(result,indent=2))
    return result

if __name__=="__main__":
    a=argparse.ArgumentParser()
    for k in ("source","output","report"):a.add_argument(k)
    a.add_argument("--profile");args=a.parse_args()
    p=json.loads(Path(args.profile).read_text()) if args.profile else None
    print(json.dumps(run(args.source,args.output,args.report,p),indent=2))
