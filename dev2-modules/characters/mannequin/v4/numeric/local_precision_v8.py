"""Anatomy-only local V8 controls, for formative testing before portrait fitting.

No reference image is loaded. Existing GLB streams, joints and morphs are
preserved. The fixed V7 review GLB is a diagnostic fixture, not a replacement
for the full editable common mannequin. Sampled triangle/attachment checks
are not a complete collision or animation certificate.
"""
import argparse, json, math
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from local_mannequin_v5 import Model, effective
from anatomical_precision_v4 import aperture, front_z, reframe
from semantic_face_v6 import check, hair_layout
from dense_face_controls_v4 import append_sparse_delta
from check_oral_r10 import inspect_meshes
from dental_surface_v4 import probe
from numeric_core import pack
from audit_glb import audit
from complete_face_controls import digest

REGISTRY = {}
def define(key, group, limit, unit, observation="front_xy_candidate"):
    REGISTRY[key] = dict(id=key, group=group, minimum=-limit, maximum=limit,
                         default=0., unit=unit, observation=observation,
                         step=limit/10, regression="enumerate_from_registry",
                         status="formative_candidate")

for s in ("L", "R"):
    for corner in ("inner", "outer"):
        define(f"{s}.eye.{corner}_taper", f"eye_{s}", .32, "ratio")
        define(f"{s}.eye.{corner}_sweep", f"eye_{s}", .00065, "m")
    define(f"{s}.tearbag.volume", f"tearbag_{s}", .00065, "m", "depth_requires_multiview")
    define(f"{s}.mouth.corner_taper", f"mouth_{s}", .25, "ratio")
    define(f"{s}.mouth.corner_lift", f"mouth_{s}", .0006, "m")
    define(f"{s}.brow.arch", f"brow_{s}", .0016, "m")
    define(f"{s}.brow.tail_lift", f"brow_{s}", .0014, "m")
    define(f"{s}.hairline.lateral", f"hairline_{s}", .0012, "m")
    define(f"{s}.hairline.forward", f"hairline_{s}", .0012, "m", "depth_requires_multiview")
define("nose.ridge_width", "nose", .10, "ratio")
define("nose.ridge_curve", "nose", .0007, "m", "depth_requires_multiview")
define("nose.tip_curve", "nose", .0006, "m", "depth_requires_multiview")

def compact(u): return np.maximum(1-np.asarray(u)**2, 0.)**3
def smooth(t):
    t=np.clip(t,0,1)
    return t*t*(3-2*t)

def validate(profile):
    for k,v in profile.items():
        r=REGISTRY[k]
        if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not r["minimum"]<=v<=r["maximum"]:
            raise ValueError("Out of range "+k)

def eye_field(v, ap, s, p):
    x,y,z=v.T
    xs,lo,hi=ap; u=(x-xs[0])/np.ptp(xs)
    mid=np.interp(x,xs,(lo+hi)/2)
    h=np.interp(x,xs,hi-lo)/2
    front=smooth((z-.106)/.018)
    d=np.zeros_like(v)
    for corner,end in (("inner",0 if s=="L" else 1),("outer",1 if s=="L" else 0)):
        w=compact((u-end)/.42)*compact((y-mid)/.009)*front
        # Scaling around the anatomical midline converges both lid boundaries.
        # Compact support and independent corner weights prevent opposite-side changes.
        d[:,1]-=p.get(f"{s}.eye.{corner}_taper",0.)*(y-mid)*w
        d[:,0]+=p.get(f"{s}.eye.{corner}_sweep",0.)*(1 if end==1 else -1)*w
    bag=compact((u-.5)/.58)*compact((y-(np.interp(x,xs,lo)-.005))/.0055)*front
    d[:,2]+=p.get(f"{s}.tearbag.volume",0.)*bag
    return d

def face_field(v, aps, p, mouth):
    x,y,z=v.T
    d=sum((eye_field(v,a,s,p) for s,a in aps.items()),np.zeros_like(v))
    cy,hw=mouth
    front=smooth((z-.112)/.023)
    for s,sign in (("L",1),("R",-1)):
        u=sign*x/hw
        # Both upper and lower lips converge toward the same seam at the corner.
        w=compact((u-.90)/.48)*compact((y-cy)/.011)*front*(u>0)
        d[:,1]-=p.get(f"{s}.mouth.corner_taper",0.)*(y-cy)*w
        d[:,1]+=p.get(f"{s}.mouth.corner_lift",0.)*w
    ridge=compact(x/.014)*compact((y-1.555)/.024)*front
    d[:,0]+=p.get("nose.ridge_width",0.)*x*ridge
    d[:,2]+=p.get("nose.ridge_curve",0.)*ridge
    d[:,2]+=p.get("nose.tip_curve",0.)*compact(x/.015)*compact((y-1.537)/.012)*front
    return d

class Scalp:
    """Closest-point search over actual upper-head triangles; not a fitted sphere."""
    def __init__(self, v, faces):
        tri=v[faces]
        self.tri=tri[(tri[:,:,1].min(1)>1.59)]
        if len(self.tri)<32: raise ValueError("Scalp has insufficient real triangles")
        self.tree=cKDTree(self.tri.mean(1))

    def nearest(self, points):
        k=min(36,len(self.tri))
        _,ids=self.tree.query(points,k=k)
        t=self.tri[ids]
        a,b,c=t[:,:,0],t[:,:,1],t[:,:,2]
        q=points[:,None,:]
        u=b-a;v=c-a;r=q-a
        uu=(u*u).sum(-1);vv=(v*v).sum(-1);uv=(u*v).sum(-1)
        ru=(r*u).sum(-1);rv=(r*v).sum(-1)
        den=uu*vv-uv*uv;valid=den>1e-20
        su=(ru*vv-rv*uv)/np.where(valid,den,1)
        sv=(rv*uu-ru*uv)/np.where(valid,den,1)
        plane=a+su[...,None]*u+sv[...,None]*v
        ok=valid&(su>=0)&(sv>=0)&(su+sv<=1)
        cp=[plane]
        ds=[np.where(ok,((plane-q)**2).sum(-1),np.inf)]
        for start,end in ((a,b),(b,c),(c,a)):
            edge=end-start
            s=np.clip(((q-start)*edge).sum(-1)/np.maximum((edge*edge).sum(-1),1e-20),0,1)
            p=start+s[...,None]*edge
            cp.append(p);ds.append(((p-q)**2).sum(-1))
        D=np.stack(ds,axis=2);P=np.stack(cp,axis=2)
        i,j=np.unravel_index(D.reshape(len(points),-1).argmin(1),(k,4))
        return P[np.arange(len(points)),i,j]

def projected_response(delta):
    """Analytic orthographic response; NOT a rendered-image fit score."""
    views={}
    for label,deg in (("front",0),("oblique",45),("side",90),("back",180)):
        a=np.deg2rad(deg)
        x=delta[:,0]*np.cos(a)-delta[:,2]*np.sin(a)
        views[label]=float(np.max(np.hypot(x,delta[:,1]))*1000)
    return views

class FormativeModel:
    def __init__(self,source):
        self.m=Model(source)
        self.old={n:effective(self.m,n) for n in self.m.mesh}
        v=self.old["ContinuousBody"]; self.bt=self.m.t["ContinuousBody"]
        self.aps={s:aperture(v,self.bt,self.old["Eyeball_"+s],self.m.t["Eyeball_"+s]) for s in ("L","R")}
        # Neutral dimensions in the existing V7 anatomical material definition.
        # No image lookup, and no measuring the reference image.
        self.mouth=(1.502,.022)
        self.scalp=Scalp(v,self.bt)
        self.roots={}
        for n,w in self.old.items():
            if n.startswith(("Eyebrow_","Lashes_","Hair_")):
                rings,width=(27,7) if n.startswith("Hair_") else (5,4) if n.startswith("Eyebrow_") else (6,4)
                if rings==27: hair_layout(w,self.m.t[n])
                self.roots[n]=w.reshape(-1,rings,width,3).mean(2)[:,0]

    def fields(self,p):
        validate(p);m=self.m;old=self.old;body=old["ContinuousBody"]
        ds={}
        d=face_field(body,self.aps,p,self.mouth)
        if np.any(d):ds["ContinuousBody"]=d
        for n,r in self.roots.items():
            s=n[-1]
            if n.startswith("Lashes_"):
                q=eye_field(r,self.aps[s],s,p)
                if np.any(q):ds[n]=np.repeat(q,24,axis=0)
            elif n.startswith("Eyebrow_"):
                shift=p.get(f"{s}.brow.arch",0);tail=p.get(f"{s}.brow.tail_lift",0)
                if not shift and not tail:continue
                u=(abs(r[:,0])-abs(r[:,0]).min())/np.ptp(abs(r[:,0]))
                dy=shift*np.sin(np.pi*u)**2+tail*smooth((u-.5)/.5)
                xy=r[:,:2].copy();xy[:,1]+=dy
                bz=front_z(body,self.bt,r[:,:2]);nz=front_z(body+d,self.bt,xy)
                if np.any(bz<.105) or np.any(nz<.105):raise ValueError("Missing brow attachment surface")
                q=np.column_stack([np.zeros(len(r)),dy,nz-bz])
                ds[n]=np.repeat(q,20,axis=0)
            elif n.startswith(("Hair_R9_fringe_","Hair_R9_temple_")):
                sx=p.get(f"{s}.hairline.lateral",0);sz=p.get(f"{s}.hairline.forward",0)
                if not sx and not sz:continue
                oldpoint=self.scalp.nearest(r)
                target=r+np.array([sx*(1 if s=="L" else -1),0,sz])
                newpoint=self.scalp.nearest(target)
                dr=newpoint-oldpoint
                # Each physical strand is reanchored to the scalp; preserve its
                # previous root offset and move the centerline smoothly.
                a=hair_layout(old[n],m.t[n]);center=a.mean(2)
                t=np.linspace(0,1,27);fade=1-smooth(t)
                new=center+dr[:,None,:]*fade[None,:,None]
                moved=reframe(a,new)
                moved[:,0]=a[:,0]+dr[:,None,:]
                ds[n]=moved.reshape(old[n].shape)-old[n]
                newroot=r+dr
                oldgap=np.linalg.norm(r-oldpoint,axis=1)
                newgap=np.linalg.norm(newroot-self.scalp.nearest(newroot),axis=1)
                if np.max(np.abs(newgap-oldgap))>.00055:
                    raise ValueError("Hair root surface-distance drift above 0.55 mm")
        return ds

    def inspect(self,p,oral=False,eye=False):
        ds=self.fields(p)
        changes={n:check(n,self.old[n],self.old[n]+d,self.m.t[n])
                 for n,d in ds.items() if np.max(np.abs(d))>1e-10}
        if p and any(p.values()) and not changes:raise ValueError("No effective deformation")
        response={v:max((projected_response(d)[v] for d in ds.values()),default=0)
                  for v in ("front","oblique","side","back")}
        r={"meshes":changes,"orthographic_vertex_response_mm":response}
        get=lambda n:(self.old[n]+ds.get(n,0),self.m.t[n])
        if oral:
            coarse=inspect_meshes(get,self.m.mesh);exact,holes=probe(get,self.m.mesh)
            if coarse or exact or holes:raise ValueError("Oral verification failed "+str((coarse,exact,holes)))
            r["oral"]={"protrusions":0,"unresolved_rays":0}
        if eye:
            b,t=get("ContinuousBody")
            r["eye_apertures"]={}
            for s in ("L","R"):
                ev,et=get("Eyeball_"+s);x,lo,hi=aperture(b,t,ev,et)
                r["eye_apertures"][s]={"width_mm":float(np.ptp(x)*1000),
                    "max_height_mm":float(np.max(hi-lo)*1000),
                    "area_mm2":float(np.trapezoid(hi-lo,x)*1e6)}
        return r,ds

def apply_formative_profile(source, profile, output, report):
    """Numerical entry point for every registered shape axis.
    Intentionally accepts no reference image, score, or retry budget.
    The full image-regression coordinator must separately enforce the
    neutral formation gate and explicit generation/round authorization.
    """
    if Path(output).exists() or Path(report).exists():
        raise ValueError("Use fresh paths")
    f=FormativeModel(source)
    result,ds=f.inspect(profile,oral=True,eye=True)
    buf=bytearray(f.m.b)
    for n,d in ds.items():
        if np.max(np.abs(d))>1e-10:
            append_sparse_delta(f.m.d,buf,f.m.mesh[n],"V8_FORMATIVE_PROFILE",d)
            f.m.mesh[n]["weights"][-1]=1.
    f.m.d["extras"]["v8_formative"]={"registry":REGISTRY,"profile":profile,
        "reference_images_used":False,"approved":False,"projection":"analytic response only"}
    pack(f.m.d,buf,output)
    result["glb_audit"]=audit(output)
    if result["glb_audit"]["errors"]:
        raise ValueError("Structural GLB audit failed")
    result.update(source_sha256=digest(source),profile=profile,approved=False,
                  reference_images_used=False,regression_started=False)
    Path(report).write_text(json.dumps(result,indent=2),encoding="utf-8")
    return result

def capabilities(source,report,output=None):
    if Path(report).exists() or (output and Path(output).exists()):raise ValueError("Use fresh paths")
    f=FormativeModel(source)
    rows={}
    for k,s in REGISTRY.items():
        a=[]
        for val in (s["minimum"],s["minimum"]/2,s["maximum"]/2,s["maximum"]):
            try:
                result,_=f.inspect({k:val})
                a.append({"value":val,"passed":True,**result})
            except ValueError as ex:a.append({"value":val,"passed":False,"reason":str(ex)})
        rows[k]=a
    passed=[k for k,v in rows.items() if all(x["passed"] for x in v)]
    # A prescribed half-range alternating-sign deformation exercises combined
    # control dispatch; it is selected without any portrait or similarity.
    profile={k:(REGISTRY[k]["maximum"]*.25 if i%2 else REGISTRY[k]["minimum"]*.25)
             for i,k in enumerate(passed)}
    combo={"passed":False}
    try:
        result,ds=f.inspect(profile,oral=True,eye=True)
        combo={"passed":True,"profile":profile,**result}
        if output:
            buf=bytearray(f.m.b)
            for n,d in ds.items():
                if np.max(np.abs(d))>1e-10:
                    append_sparse_delta(f.m.d,buf,f.m.mesh[n],"V8_FORMATIVE_PROFILE",d)
                    f.m.mesh[n]["weights"][-1]=1.
            f.m.d["extras"]["v8_formative"]={"registry":REGISTRY,"profile":profile,
                  "reference_images_used":False,"approved":False,"projection":"analytic response only"}
            pack(f.m.d,buf,output)
            combo["glb_audit"]=audit(output)
            if combo["glb_audit"]["errors"]:raise ValueError("Structural GLB audit failed")
    except ValueError as ex:combo={"passed":False,"profile":profile,"reason":str(ex)}
    doc={"source_sha256":digest(source),"source_review_only":bool(f.m.d.get("extras",{}).get("review_only")),
         "new_controls":len(REGISTRY),"passed_controls":len(passed),
         "failed_controls":[k for k in REGISTRY if k not in passed],"individual":rows,"combined":combo,
         "rom_test":"four nonzero sample values; zero identity implicit",
         "reference_images_used":False,"regression_started":False,"approved":False,
         "limitations":["no topology rebuild","no exhaustive self-intersection or animation test",
             "analytic vertex projection is not image regression","review source may lack legacy edit controls"]}
    Path(report).write_text(json.dumps(doc,indent=2),encoding="utf-8")
    return doc

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("source");p.add_argument("report");p.add_argument("--output");p.add_argument("--profile")
    a=p.parse_args()
    if a.profile:
        if not a.output:p.error("--profile needs --output")
        r=apply_formative_profile(a.source,json.loads(Path(a.profile).read_text()),a.output,a.report)
        print(json.dumps(r,indent=2))
    else:
        r=capabilities(a.source,a.report,a.output)
        print(json.dumps({k:r[k] for k in ("new_controls","passed_controls","failed_controls","combined")},indent=2))
