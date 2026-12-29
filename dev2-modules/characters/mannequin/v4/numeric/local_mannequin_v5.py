"""Reference-independent local surface / strand controls for the protected Dense V4.
Registry is sole source for runtime deformation and projection candidate selection.
All dimensions are metres internally, degrees for rotations and ratios for scale.
A sparse evaluated profile is exported as actual morph targets; the source is never
modified. Tests quantify local triangle safety, not full anatomical certification.
"""
import argparse, json, math, hashlib
from pathlib import Path
from collections import defaultdict
import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
from audit_anatomy_glb_v4 import glb,read
from numeric_core import pack,directions
from dense_face_controls_v4 import append_sparse_delta
from complete_face_controls import digest
from audit_glb import audit
PARENT="22ccfd5fdf6435b445beb1263f32b5f8ec3e1539f707382228d81bebf861683f"
VER="local-surface-strand-v5-1"
AXES="xyz"
def kernel(t):
    # Wendland C2 compact radial basis. Exactly zero outside support.
    t=np.minimum(np.abs(t),1.);return (1-t)**4*(4*t+1)
def farthest(v,count):
    if len(v)<count:raise ValueError(f"Insufficient unique samples {len(v)} for {count}")
    chosen=[int(np.argmin(np.linalg.norm(v-v.mean(0),axis=1)))]
    d=np.sum((v-v[chosen[0]])**2,axis=1)
    for _ in range(count-1):
        i=int(d.argmax());chosen.append(i);d=np.minimum(d,np.sum((v-v[i])**2,axis=1))
    return v[chosen]
def group_masks(v):
    x,y,z=v.T; a=abs(x); front=z>.095
    masks=[]
    # The masks are estimated from neutral anatomical extents, never the portrait.
    for s,side in ((1,"L"),(-1,"R")):
        ss=x*s>0
        masks += [
          (f"canthus_inner_{side}",f"目頭{side}",ss&front&(a>.009)&(a<.023)&(y>1.554)&(y<1.575),28),
          (f"canthus_outer_{side}",f"目尻{side}",ss&front&(a>.037)&(a<.052)&(y>1.553)&(y<1.579),28),
          (f"upper_lid_{side}",f"上まぶた{side}",ss&front&(a>=.022)&(a<=.039)&(y>=1.563)&(y<1.581),44),
          (f"lower_lid_{side}",f"下まぶた{side}",ss&front&(a>=.019)&(a<=.043)&(y>=1.552)&(y<1.563),42),
          (f"tearbag_{side}",f"涙袋{side}",ss&front&(a>.014)&(a<.051)&(y>=1.541)&(y<1.555),30),
          (f"alar_{side}",f"小鼻・鼻孔{side}",ss&(z>.122)&(a>.008)&(a<.024)&(y>1.516)&(y<1.541),35),
          (f"commissure_{side}",f"口角{side}",ss&(z>.119)&(a>.022)&(a<.038)&(y>1.485)&(y<1.514),30),
          (f"ear_{side}",f"耳{side}",ss&(a>.068)&(y>1.48)&(y<1.613),24),
        ]
    masks += [
      ("nose_ridge","鼻筋・鼻根",front&(a<.016)&(y>=1.542)&(y<1.579),36),
      ("nose_tip","鼻先・鼻柱",front&(a<.018)&(y>1.514)&(y<1.543),38),
      ("upper_lip","上唇・人中",front&(a<.026)&(y>=1.499)&(y<=1.519),42),
      ("lower_lip","下唇",front&(a<.026)&(y>=1.483)&(y<1.499),40),
      ("chin","顎先",front&(a<.045)&(y>1.45)&(y<1.487),34),
      ("forehead","額・生え際",front&(y>=1.581)&(y<1.675),50),
    ]
    for s,side in ((1,"L"),(-1,"R")):
        ss=x*s>0
        masks += [
          (f"cheek_{side}",f"頬・顎輪郭{side}",ss&(y>=1.46)&(y<=1.588)&(z>.05),48),
          (f"scalp_{side}",f"頭皮・こめかみ{side}",ss&(y>=1.595),44),
          (f"hand_{side}",f"手・指{side}",ss&(a>.38)&(y<1.48),28),
          (f"arm_{side}",f"肩・腕{side}",ss&(a>.15)&(y>.8)&(y<1.45),24),
          (f"leg_{side}",f"脚・足{side}",ss&(y<.82),35),
        ]
    masks += [("neck","首", (y>1.34)&(y<1.49),24),
              ("torso","体幹", (y>=.79)&(y<=1.43),50),
              ("head_other","頭部その他",y>1.4,30),
              ("body_other","全身その他",y<=1.4,30)]
    return masks
class Model:
    def __init__(self,path):
        self.path=Path(path);self.d,self.b=glb(path)
        self.mesh={n["name"]:self.d["meshes"][n["mesh"]] for n in self.d["nodes"] if "mesh" in n}
        self.v={};self.t={};self.tree={};self.face_ids={};self.raw={}
        for n,m in self.mesh.items():
            p=m["primitives"][0];self.v[n]=read(self.d,self.b,p["attributes"]["POSITION"]).astype(float)
            self.t[n]=read(self.d,self.b,p["indices"]).reshape(-1,3).astype(int)
            self.tree[n]=cKDTree(self.v[n]); self.raw[n]=directions(self.t[n],self.v[n])
            # sparse affected face lookup, duplicate seam vertices are kept
            tt=self.t[n];order=np.argsort(tt.ravel());verts=tt.ravel()[order]
            self.face_ids[n]=(np.searchsorted(verts,np.arange(len(self.v[n])+1)),order//3)
        self.fibers={}
        for n,v in self.v.items():
            if n.startswith("Hair_"): rings,width=9,7
            elif n.startswith("Eyebrow_"):rings,width=5,4
            elif n.startswith("Lashes_"):rings,width=6,4
            else:continue
            if len(v)%(rings*width):raise ValueError("Unexpected strand topology "+n)
            self.fibers[n]=(v.reshape(-1,rings,width,3),rings,width)
    def fields(self,s):
        n=s["mesh"];v=self.v[n];axis=s["axis"];kind=s["kind"]
        if kind=="surface":
            c=np.asarray(s["center"]);r=s["radius"];idx=np.asarray(self.tree[n].query_ball_point(c,r),int)
            w=kernel(np.linalg.norm(v[idx]-c,axis=1)/r);q=np.zeros((len(idx),3));q[:,axis]=w*s["amplitude"]
            return {n:(idx,q)}
        if kind=="fiber":
            a,rings,width=self.fibers[n];roots=a[:,0].mean(1);c=np.array(s["center"])
            f=np.flatnonzero(np.linalg.norm(roots-c,axis=1)<s["radius"])
            w=kernel(np.linalg.norm(roots[f]-c,axis=1)/s["radius"])
            t=np.linspace(0,1,rings); knot=s["knot"]
            # Separate longitudinal bend sections. Both root and far section fixed.
            g=kernel((t-knot)/s["long_radius"]);g[0]=0.
            idx=(f[:,None,None]*(rings*width)+np.arange(rings*width).reshape(1,rings,width)).ravel()
            q=np.zeros((len(idx),3));q[:,axis]=np.broadcast_to((w[:,None]*g[None,:])[:,:,None],(len(f),rings,width)).ravel()*s["amplitude"]
            return {n:(idx,q)}
        raise ValueError("Unknown kind "+kind)
    def subset_guard(self,n,idx,q,scale):
        starts,faces=self.face_ids[n]
        f=np.unique(np.concatenate([faces[starts[i]:starts[i+1]] for i in idx]))
        if not len(f):return 0.,1
        tri=self.t[n][f];v=self.v[n];ids,inv=np.unique(tri,return_inverse=True);tmp=v[ids].copy()
        loc=np.searchsorted(ids,idx); valid=(loc<len(ids))&(ids[np.minimum(loc,len(ids)-1)]==idx)
        tmp[loc[valid]]+=q[valid]*scale
        cr,ar=self.raw[n];old=cr[f];area=ar[f];nc,narea=directions(inv.reshape(-1,3),tmp)
        good=area>5e-11
        return (float(np.min(narea[good]/area[good])) if good.any() else 1.,int(np.sum(np.sum(old[good]*nc[good],1)<0)))
def base_spec(key,n,g,ja,kind,axis,c,r,amp,**extra):
    return dict(id=key,mesh=n,group=g,name_ja=ja,side=("L" if g.endswith("_L") or n.endswith("_L") else "R" if g.endswith("_R") or n.endswith("_R") else "C"),
      kind=kind,axis=axis,center=list(map(float,c)),radius=float(r),amplitude=float(amp),unit="normalized",physical_unit="m",minimum=-1.,maximum=1.,default=0.,step=.10,regression="master_enumerated_projection",observable="front_xy_candidate" if axis!=2 else "depth_requires_multiview",boundary="smooth_compact_C2",safety="no_reversal_area_ratio_ge_0.32",version=VER,**extra)
def build(source,out):
    if digest(source)!=PARENT:raise ValueError("Unexpected protected Dense V4 parent")
    m=Model(source);v=m.v["ContinuousBody"];unique=np.unique(v,axis=0)
    used=np.zeros(len(unique),bool);parts={};seeds=[]
    for group,ja,mask,quota in group_masks(unique):
        ids=np.flatnonzero(mask&~used);used[ids]=True
        count=min(quota,len(ids))
        if count<2:continue
        chosen=farthest(unique[ids],count);seeds.extend((group,ja,c) for c in chosen)
        vr=unique[ids];parts[group]={"mesh":"ContinuousBody","name_ja":ja,"pivot":np.mean(vr,0).tolist(),"half_extent":np.maximum(np.ptp(vr,axis=0)*.75,.004).tolist(),"kind":"surface_part"}
    allc=np.array([c for g,j,c in seeds]);nearest=cKDTree(allc).query(allc,k=2)[0][:,1]
    specs=[]
    for i,((g,ja,c),sep) in enumerate(zip(seeds,nearest)):
        local_dist=m.tree["ContinuousBody"].query(c,k=min(12,len(v)))[0][-1]
        # Limit radius to center separation when possible, and retain at least
        # the local mesh sampling neighborhood for a curve instead of a spike.
        r=max(float(sep)*.95,float(local_dist)*1.1,.0008)
        amp=min(.12*r,.0028 if c[1]>1.4 else .012)
        for ax in range(3):specs.append(base_spec(f"local.{g}.{i:04}.{AXES[ax]}","ContinuousBody",g,ja+"局所曲面 "+AXES[ax],"surface",ax,c,r,amp))
    for n,(a,rings,width) in m.fibers.items():
        roots=a[:,0].mean(1);center=farthest(np.unique(roots,axis=0),min(20 if n.startswith("Hair_") else 10,len(np.unique(roots,axis=0))))
        nn=cKDTree(center).query(center,k=2)[0][:,1]
        group=n;ja="毛束" if n.startswith("Hair_") else "眉毛" if n.startswith("Eyebrow_") else "まつ毛"
        parts[group]={"mesh":n,"name_ja":ja,"pivot":roots.mean(0).tolist(),"half_extent":np.maximum(np.ptp(m.v[n],axis=0)*.5,.001).tolist(),"kind":"fiber_part"}
        for i,(c,sep) in enumerate(zip(center,nn)):
            for k,knot in enumerate((.375,.875) if rings==9 else (.6,)):
                for ax in range(3):
                    specs.append(base_spec(f"local.{n}.{i:03}.section{k}.{AXES[ax]}",n,group,ja+f"曲線区間{k} {AXES[ax]}","fiber",ax,c,max(sep*1.3,.0005),.003 if rings==9 else .00035,knot=knot,long_radius=.50 if rings==9 else .65))
    # Explicit independent transform frame on every mesh and all named skin parts.
    for n,vv in m.v.items():
        if n in ("ContinuousBody",) or n in parts:continue
        parts[n]={"mesh":n,"name_ja":n,"pivot":vv.mean(0).tolist(),"half_extent":np.maximum(np.ptp(vv,axis=0)*.5,.001).tolist(),"kind":"rigid_part"}
    # Per-axis actual nonzero response and signed safety at min/max/mid/micro.
    accepted={};rejected={};minimum=1.; nvertices=[]
    for s in specs:
        n=s["mesh"];idx,q=m.fields(s)[n]
        if not len(idx) or not np.isfinite(q).all() or np.max(abs(q))<1e-7:
            rejected[s["id"]]="no measurable response";continue
        successful=False
        for factor in (1.,.5,.25,.125,.0625):
            tests=[m.subset_guard(n,idx,q,factor*t) for t in (-1.,1.,.5,.01)]
            if all(r>=.32 and rev==0 for r,rev in tests):
                successful=True;break
        if not successful:
            rejected[s["id"]]="triangle endpoints rejected";continue
        s["amplitude"]*=factor;s["recommended_physical_mm"]=s["amplitude"]*1000*.1
        s["verified_vertex_count"]=int(np.sum(np.linalg.norm(q,axis=1)>1e-7))
        s["max_displacement_mm"]=float(np.linalg.norm(q,axis=1).max()*factor*1000)
        s["minimum_sample_area_ratio"]=min(r for r,rev in tests);s["tested_values"]=[-1.,1.,.5,.01];s["range_design_factor"]=factor
        accepted[s["id"]]=s;minimum=min(minimum,s["minimum_sample_area_ratio"]);nvertices.append(s["verified_vertex_count"])
    transforms={}
    for g,p in parts.items():
        half=np.array(p["half_extent"]); extent=float(max(half)); mm=min(.008,max(.0005,extent*.12))
        for op,limit,unit in (("translate",mm,"m"),("rotate",5.,"deg"),("scale",.08,"ratio"),("pivot",mm,"m")):
            for i,ax in enumerate(AXES):
                key=f"part.{g}.{op}.{ax}";transforms[key]=dict(id=key,part=g,operation=op,axis=i,min=-limit,max=limit,default=0.,unit=unit,step=limit*.1,observable="projected_candidate" if op!="pivot" and ((op=="rotate" and ax=="z") or (op!="rotate" and ax!="z")) else "requires_multiview_or_companion_transform",version=VER)
    # Pivot changes are definition/compound controls (no standalone shape effect).
    d={"version":VER,"parent_sha256":PARENT,"legacy_shape_and_texture_controls":len(m.d["extras"]["v4_numeric_schema"]["controls"]),"local_shape_controls":accepted,"part_frames":parts,"part_controls":transforms,"test_scope":"actual neutral vertex response and sampled local triangle area/orientation; not self-intersection, posed rig, contact or photographic quality","rejected":rejected,
      "audit":{"requested_shape_controls":len(specs),"accepted_shape_controls":len(accepted),"tested_states":4*len(accepted),"minimum_sample_area_ratio":minimum,"median_affected_vertices":float(np.median(nvertices)),"part_frames":len(parts),"part_controls":len(transforms),"automatic_regression_route":"all shape ids and part controls select via master; pivot requires compound change","approved":False}}
    Path(out).write_text(json.dumps(d,ensure_ascii=False,separators=(",",":")));return d["audit"]
def candidate_ids(master,groups=None,front_only=False):
    # No hardcoded target list. Depth and hidden geometry remain manually/other-view adjustable.
    for k,v in master["local_shape_controls"].items():
        if groups and v["group"] not in groups:continue
        if front_only and v["observable"]!="front_xy_candidate":continue
        yield k
    for k,v in master["part_controls"].items():
        if v.get("verified") is False:continue
        if groups and v["part"] not in groups:continue
        if front_only and v["observable"]!="projected_candidate":continue
        yield k
def validate_value(k,v,lo,hi):
    if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not lo<=v<=hi:
        raise ValueError("Out of range "+k)
def effective(model,n):
    m=model.mesh[n];v=model.v[n].copy();p=m["primitives"][0]
    for w,t in zip(m.get("weights",[]),p.get("targets",[])):
        if w: v+=float(w)*read(model.d,model.b,t["POSITION"])
    return v
def part_field(model,part,settings):
    n=part["mesh"];v=model.v[n];p=np.asarray(part["pivot"])+settings["pivot"]
    q=v-p
    R=Rotation.from_euler("xyz",settings["rotate"],degrees=True)
    change=R.apply(q*(1+settings["scale"]))+p+settings["translate"]-v
    if part["kind"]=="surface_part":
        r=np.asarray(part["half_extent"]);w=kernel(np.linalg.norm(q/r,axis=1));change*=w[:,None]
    elif part["kind"]=="fiber_part":
        from anatomical_precision_v4 import reframe
        a,rings,width=model.fibers[n];old=a.mean(2)
        # Root locked; transform the CENTERLINE and parallel-transport the
        # cross-section. This avoids crushing the tiny fiber cross-section.
        q0=old-p
        shift=R.apply((q0*(1+settings["scale"])).reshape(-1,3)).reshape(old.shape)+p+settings["translate"]-old
        new=old+shift*np.linspace(0,1,rings)[None,:,None]**2
        moved=reframe(a,new);moved[:,0]=a[:,0]
        change=(moved-a).reshape(-1,3)
    return change
def apply(base,master_path,profile_path,out,report,neutral):
    if Path(out).exists() or Path(report).exists() or len({Path(x).resolve() for x in (base,master_path,profile_path,out,report)})!=5:raise ValueError("Use fresh distinct output/report paths")
    master=json.loads(Path(master_path).read_text());profile=json.loads(Path(profile_path).read_text())
    if digest(neutral)!=master["parent_sha256"] or master["version"]!=VER:raise ValueError("Master/neutral mismatch")
    neutral=Model(neutral);m=Model(base)
    if set(m.mesh)!=set(neutral.mesh) or m.d["skins"]!=neutral.d["skins"]:raise ValueError("Topology/rig mismatch")
    for n in m.mesh:
        if not np.array_equal(m.t[n],neutral.t[n]) or len(m.v[n])!=len(neutral.v[n]):raise ValueError("Topology mismatch "+n)
    deltas={n:np.zeros_like(v) for n,v in m.v.items()};used={};settings={}
    for k,val in profile.items():
        if k in master["local_shape_controls"]:
            s=master["local_shape_controls"][k];validate_value(k,val,-1,1)
            if val:
                for n,(idx,q) in neutral.fields(s).items(): deltas[n][idx]+=q*val
        elif k in master["part_controls"]:
            s=master["part_controls"][k]
            if s.get("verified") is False:raise ValueError("Part control has no certified neutral range: "+k)
            validate_value(k,val,s["min"],s["max"])
            settings.setdefault(s["part"],{x:np.zeros(3) for x in ("translate","rotate","scale","pivot")})[s["operation"]][s["axis"]]=val
        else:raise ValueError("Unknown ID "+k)
        used[k]=val
    for g,s in settings.items():
        p=master["part_frames"][g];deltas[p["mesh"]]+=part_field(neutral,p,s)
    # Move the existing follicles with their underlying skin field, without changing
    # their independently controlled distal offsets. Nearest-surface interpolation
    # is provisional, not proof of exact root/skin attachment.
    body_delta=deltas["ContinuousBody"]
    if np.any(body_delta):
        tree=neutral.tree["ContinuousBody"]
        for n,(a,rings,width) in neutral.fibers.items():
            roots=a[:,0].mean(1);dist,ix=tree.query(roots,k=4)
            w=1/np.maximum(dist,1e-6)**2;w/=w.sum(1,keepdims=True)
            root_move=np.sum(body_delta[ix]*w[:,:,None],axis=1)
            deltas[n]+=np.repeat(root_move,rings*width,axis=0)
    # Validate actual effective mesh in the requested combined profile.
    checks={};eff={};new={}
    for n,v in m.v.items():
        if np.max(np.abs(deltas[n]))<=1e-10:continue
        old=effective(m,n);q=old+deltas[n];cr,ar=directions(m.t[n],old);nc,na=directions(m.t[n],q);valid=ar>5e-11
        ratio=float((na[valid]/ar[valid]).min()) if valid.any() else 1.;rev=int(np.sum((cr[valid]*nc[valid]).sum(1)<0))
        checks[n]={"minimum_area_ratio":ratio,"reversals":rev,"max_displacement_mm":float(np.linalg.norm(deltas[n],axis=1).max()*1000)}
        if ratio<.32 or rev:raise ValueError(f"Combined deformation rejected; no scaling: {n} {checks[n]}")
        eff[n]=old;new[n]=q
    if "ContinuousBody" in new or any("Tooth_" in n for n in new):
        from check_oral_r10 import inspect_meshes
        oral=inspect_meshes(lambda n:(new[n] if n in new else effective(m,n),m.t[n]),m.mesh)
        if oral:raise ValueError("Oral exposure rejected "+str(oral))
    else:oral=[]
    buf=bytearray(m.b)
    for n,q in new.items():
        name="V5_LOCAL_PROFILE";mesh=m.mesh[n]
        if name in mesh.get("extras",{}).get("targetNames",[]):raise ValueError("Do not reapply to already evaluated V5 profile")
        append_sparse_delta(m.d,buf,mesh,name,deltas[n]);mesh["weights"][-1]=1.
    m.d["extras"]["v5_local_profile"]={"version":VER,"master_sha256":digest(master_path),"values":used,"approved":False}
    pack(m.d,buf,out);struct=audit(out)
    if struct["errors"]:raise ValueError(str(struct["errors"]))
    r={"input_sha256":digest(base),"output_sha256":digest(out),"requested":used,"checks":checks,"oral_probe":oral,"structural":struct,"approved":False}
    Path(report).write_text(json.dumps(r,ensure_ascii=False,indent=2));return r
if __name__=="__main__":
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest="cmd",required=True)
    b=sub.add_parser("build");b.add_argument("base");b.add_argument("master")
    a=sub.add_parser("apply")
    for x in ("base","master","profile","output","report","neutral"):a.add_argument(x)
    x=p.parse_args()
    if x.cmd=="build":print(json.dumps(build(x.base,x.master),ensure_ascii=False),flush=True)
    else:print(json.dumps(apply(x.base,x.master,x.profile,x.output,x.report,x.neutral)["checks"],ensure_ascii=False),flush=True)
