"""Segmented surface curve controls, fitted to the protected neutral common.
Every axis changes actual geometry; its physical endpoint range is measured
and stored. The user's reference image is never used when installing.
"""
import argparse,json
from pathlib import Path
import numpy as np
from audit_anatomy_glb_v4 import glb,read
from numeric_core import pack
from complete_face_controls import digest
from anatomical_precision_v4 import front_z,aperture,area_guard,strands

ANCHORS=Path(__file__).with_name("dense_surface_anchors_v4.json")
def compact(x):
    return np.maximum(0,1-np.asarray(x)**2)**3

def cardinal(u,knots,i):
    """C1 compact cardinal basis: exactly zero at adjacent knots."""
    u=np.asarray(u);c=knots[i]
    l=c-knots[i-1] if i else knots[1]-c
    r=knots[i+1]-c if i+1<len(knots) else c-knots[i-1]
    t=np.abs((u-c)/np.where(u<c,l,r))
    return np.where(t<1,1-3*t*t+2*t*t*t,0.)

def interp_curve(x,pts):
    pts=np.asarray(pts)[np.argsort(np.asarray(pts)[:,0])]
    return np.interp(x,pts[:,0],pts[:,1])

def disp(values,axis,amplitude):
    q=np.zeros((len(values),3));q[:,axis]=values*amplitude;return q

def limb_delta(roots,body,bt,field):
    """Move full brow fibers with each root, respecting actual skin surface."""
    q=field.copy();z0=front_z(body,bt,roots[:,:2]);z1=front_z(body,bt,roots[:,:2]+q[:,:2])
    good=(z0>.10)&(z1>.10)&np.isfinite(z0)&np.isfinite(z1)
    if not good.all():raise ValueError("Brow roots leave front skin")
    q[:,2]+=z1-z0
    return np.repeat(q,20,axis=0)

def compile_controls(d,b,body,bt,meshes,data):
    points={int(k):np.array(v) for k,v in data["xy_m"].items()}
    curves=data["curves"];ipd=data["neutral_camera"]["ipd_m"]
    def curve(name):return np.array([points[i] for i in curves[name]])
    def vpos(n):return read(d,b,meshes[n]["primitives"][0]["attributes"]["POSITION"]).astype(float)
    def tri(n):return read(d,b,meshes[n]["primitives"][0]["indices"]).reshape(-1,3)
    def nearest_ids(path,xy,n=1):
        return sorted(path,key=lambda i:float(np.linalg.norm(points[i]-xy)))[:n]
    def observation(ids,axis,physical):
        # Detector points can suggest visible x/y changes, never hidden depth.
        if axis==2 or not ids:return None
        return {"ids":ids,"axis":axis,"signed_effect_ipd":float(physical/ipd*(1 if axis==0 else -1))}
    def entry(k,group,fields,amp,axis,ids=None,desc="",anchor=None):
        return {"key":k,"group":group,"fields":fields,"amplitude_m":amp,"axis":axis,
                "observation":observation(ids,axis,amp),"description":desc,"anchor_m":None if anchor is None else list(anchor)}

    # Eye contour: independent 4-point upper/lower segments plus canthus
    # width and tilt. Measured opening comes from ray casting the actual eye.
    for side,sign in (("L",1),("R",-1)):
        eye=vpos("Eyeball_"+side);et=tri("Eyeball_"+side)
        x,lo,hi=aperture(body,bt,eye,et);span=x[-1]-x[0]
        def uv(v):return (v[:,0]-x[0])/span if sign>0 else (x[-1]-v[:,0])/span
        knots=np.array([0,.18,.39,.61,.82,1.])
        def outline(v,u0,part,axis,amp,i):
            u=uv(v);boundary=interp_curve(v[:,0],np.column_stack([x,hi if part=="upper" else lo]))
            gap=interp_curve(v[:,0],np.column_stack([x,hi-lo]))
            radius=np.clip(gap*.72,.0015,.0045)
            f=cardinal(u,knots,i)*compact((v[:,1]-boundary)/radius)*np.clip((v[:,2]-.109)/.012,0,1)
            return disp(f,axis,amp)
        for part in ("upper","lower"):
            n="Lashes_"+part+"_"+side;roots=strands(vpos(n),6).mean(2)[:,0]
            path=curves["eye_"+side+"_"+part]
            for i,label in enumerate(("inner","inner_mid","outer_mid","outer"),1):
                xx=x[0]+span*knots[i] if sign>0 else x[-1]-span*knots[i]
                yy=float(np.interp(xx,x,hi if part=="upper" else lo))
                for axis,axisname,amp in ((1,"height",.0020 if part=="upper" else -.0017),(2,"rim_depth",.0011)):
                    f=outline(body,knots[i],part,axis,amp,i);r=outline(roots,knots[i],part,axis,amp,i)
                    yield entry(f"detail_eye_{side}_{part}_{label}_{axisname}","目",{"ContinuousBody":f,n:np.repeat(r,24,axis=0)},amp,axis,nearest_ids(path,[xx,yy]),"cardinal lid rim, corresponding lash follicle follows",[xx,yy])
        # Actual inner and outer edge with a separate horizontal and vertical displacement.
        for label,u0 in (("inner",0.),("outer",1.)):
            xx=x[0]+span*u0 if sign>0 else x[-1]-span*u0
            yy=float((np.interp(xx,x,hi)+np.interp(xx,x,lo))/2)
            paths=curves["eye_"+side+"_upper"]+curves["eye_"+side+"_lower"]
            def corner(v,axis,amp):
                f=compact((v[:,0]-xx)/.005)*compact((v[:,1]-yy)/.005)*np.clip((v[:,2]-.109)/.012,0,1)
                return disp(f,axis,amp)
            for axis,axisname,amp in ((0,"width",sign*(.0018 if label=="outer" else -.0018)),(1,"tilt",.0017)):
                fields={"ContinuousBody":corner(body,axis,amp)}
                for part in ("upper","lower"):
                    n="Lashes_"+part+"_"+side
                    roots=strands(vpos(n),6).mean(2)[:,0]
                    fields[n]=np.repeat(corner(roots,axis,amp),24,axis=0)
                yield entry(f"detail_eye_{side}_{label}_canthus_{axisname}","目",fields,amp,axis,nearest_ids(paths,[xx,yy]),"localized canthus with both lash roots",[xx,yy])
        # Tear bag, not a painted stripe. Three separate subregions below the
        # lower rim; projection, vertical position/volume and lower crease.
        bag_knots=np.array([0,.22,.50,.78,1.])
        for i,label in enumerate(("inner","center","outer"),1):
            xx=x[0]+span*bag_knots[i] if sign>0 else x[-1]-span*bag_knots[i]
            yy=np.interp(xx,x,lo)
            for axis,axisname,amp,offset,radius in ((2,"volume",.0020,.0035,.0031),(1,"height",.0015,.0038,.0034),(2,"crease",-.00125,.0072,.0025)):
                lower=np.interp(body[:,0],x,lo)
                f=cardinal(uv(body),bag_knots,i)*compact((body[:,1]-(lower-offset))/radius)*np.clip((body[:,2]-.108)/.013,0,1)
                yield entry(f"detail_tearbag_{side}_{label}_{axisname}","目",{"ContinuousBody":disp(f,axis,amp)},amp,axis,None,"lower lid skin only; no inferred depth from frontal landmarks",[xx,yy-offset])
        # Brow follicles. Each section can move height, lengthwise and
        # thickness separately. Surface ray follows projected skin per strand.
        n="Eyebrow_"+side;roots=strands(vpos(n),5).mean(2)[:,0]
        xmin,xmax=roots[:,0].min(),roots[:,0].max();bu=(roots[:,0]-xmin)/(xmax-xmin)
        if sign<0:bu=1-bu
        bk=np.array([0.,.16,.50,.84,1.])
        bx=np.linspace(0,1,9);by=np.array([np.median(roots[np.argsort(abs(bu-z))[:22],1]) for z in bx])
        baseline=np.interp(bu,bx,by)
        for i,label in enumerate(("head","arch","tail"),1):
            knot=bk[i];mask=cardinal(bu,bk,i);at=np.argmin(abs(bu-knot));center=roots[at,:2]
            for axis,axisname,amp in ((1,"height",.003),(0,"horizontal",sign*.0022),(1,"thickness",.0014)):
                f=mask
                if axisname=="thickness":f=mask*np.clip((roots[:,1]-baseline)/.002,-1.,1.)
                def make(s):return limb_delta(roots,body,bt,disp(f,axis,amp*s))
                yield entry(f"detail_brow_{side}_{label}_{axisname}","眉",{n:(make(-1),make(1))},amp,axis,None if axisname=="thickness" else nearest_ids(curves["brow_"+side],center,2),"individual brow follicle root follows skin",center)

    # Nose: independent ridge intervals, width, lateral deviation and depth.
    ridge=curve("nose_ridge");ridge=ridge[np.argsort(ridge[:,1])]
    ys=ridge[:,1];levels=np.array([ys[0],ys[1],ys[2],ys[3],ys[4],ys[5],ys[6],ys[7]])
    for i,label in enumerate(("tip","supratip","lower","middle","upper","root"),1):
        cy=levels[i];cx=float(np.interp(cy,ridge[:,1],ridge[:,0]));z=front_z(body,bt,np.array([[cx,cy]]))[0]
        if z<.10:raise ValueError("Invalid nose center")
        f=cardinal(body[:,1],levels,i)*compact((body[:,0]-cx)/.013)*np.clip((body[:,2]-.110)/.027,0,1)
        for axis,name,amp in ((0,"width",.0023),(0,"lateral",.0015),(2,"projection",.0025)):
            w=f
            if name=="width":w=f*np.clip((body[:,0]-cx)/.005,-1,1)
            ids=nearest_ids(curves["nose_ridge"],[cx,cy]) if name=="lateral" else None
            yield entry(f"detail_nose_{label}_{name}","鼻",{"ContinuousBody":disp(w,axis,amp)},amp,axis,ids,"separate longitudinal nasal ridge segment",[cx,cy])
    # Alar/nostril region: independent local rim radii and wing position.
    for side,sign,ala,nostril in (("L",1,327,326),("R",-1,98,97)):
        for label,id,radii,axes in (("ala",ala,(.008,.008),((0,"width",sign*.0025),(1,"height",.0018),(2,"projection",.0018))),
              ("nostril",nostril,(.005,.0045),((0,"width",sign*.0012),(1,"height",.0012),(2,"rim_depth",.0013)))):
            cx,cy=points[id];f=compact((body[:,0]-cx)/radii[0])*compact((body[:,1]-cy)/radii[1])*np.clip((body[:,2]-.112)/.028,0,1)
            for axis,name,amp in axes:
                w=f
                if label=="nostril" and name in ("width","height"):
                    # Radial deformation of the existing nostril rim, rather than translate the entire nose.
                    w=f*np.clip((body[:,axis]-[cx,cy][axis])/radii[axis]*2,-1,1)
                ids=[id] if label=="ala" else None
                yield entry(f"detail_nose_{side}_{label}_{name}","鼻",{"ContinuousBody":disp(w,axis,amp)},amp,axis,ids,"local existing nasal surface/rim",[cx,cy])

    # Lip outlines use actual neutral landmark curves, with seam locked for
    # border controls; independent upper/lower thickness and projection.
    outer_up=curve("lip_upper_outer");outer_lo=curve("lip_lower_outer")
    inner_up=curve("lip_upper_inner");inner_lo=curve("lip_lower_inner")
    xmin,xmax=outer_up[:,0].min(),outer_up[:,0].max();u=(body[:,0]-xmin)/(xmax-xmin)
    lk=np.array([0.,.12,.31,.50,.69,.88,1.])
    seam=(interp_curve(body[:,0],inner_up)+interp_curve(body[:,0],inner_lo))/2
    front=np.clip((body[:,2]-.116)/.022,0,1)
    for part,outer,inner in (("upper",outer_up,inner_up),("lower",outer_lo,inner_lo)):
        border=interp_curve(body[:,0],outer);s=1 if part=="upper" else -1
        thickness=np.maximum(s*(border-seam),.0015);r=s*(body[:,1]-seam)/thickness
        # Smooth support vanishes at seam and well outside lip border.
        f=np.where(r>0,compact((r-1)/1.05)*np.clip(r/.55,0,1),0.)*front
        for i,label in enumerate(("R_corner","R_peak","center","L_peak","L_corner"),1):
            xx=xmin+(xmax-xmin)*lk[i];yy=float(interp_curve(np.array([xx]),outer)[0])
            hat=cardinal(u,lk,i)
            for axis,name,amp in ((1,"border_height",s*.0024),(2,"fullness",.0024)):
                w=f*hat
                if axis==2:w=hat*front*compact((r-.64)/.65)*np.clip(r/.4,0,1)
                yield entry(f"detail_lip_{part}_{label}_{name}","口",{"ContinuousBody":disp(w,axis,amp)},amp,axis,nearest_ids(curves["lip_"+part+"_outer"],[xx,yy]),"independent vermilion curve knot; seam locked",[xx,yy])
    for i,label in enumerate(("R_corner","R_peak","center","L_peak","L_corner"),1):
        xx=xmin+(xmax-xmin)*lk[i];yy=float((interp_curve(np.array([xx]),inner_up)[0]+interp_curve(np.array([xx]),inner_lo)[0])/2)
        f=cardinal(u,lk,i)*compact((body[:,1]-seam)/.0038)*front
        yield entry(f"detail_lip_seam_{label}_height","口",{"ContinuousBody":disp(f,1,.0013)},.0013,1,nearest_ids(curves["lip_upper_inner"]+curves["lip_lower_inner"],[xx,yy],2),"upper/lower seam moves together",[xx,yy])
    for side,sign,xx,id in (("L",1,xmax,291),("R",-1,xmin,61)):
        cy=points[id][1];f=compact((body[:,0]-xx)/.0065)*compact((body[:,1]-cy)/.0055)*front
        for axis,name,amp in ((0,"width",sign*.0025),(1,"height",.0020)):
            yield entry(f"detail_lip_{side}_commissure_{name}","口",{"ContinuousBody":disp(f,axis,amp)},amp,axis,[id],"mouth commissure",[xx,cy])

def append_sparse_delta(doc,buf,mesh,name,delta):
    """Lossless sparse POSITION accessor; avoid allocating dense all-zero face targets."""
    a=np.asarray(delta,dtype="<f4")
    ix=np.flatnonzero(np.any(a!=0,axis=1))
    if not len(ix) or not np.isfinite(a).all():raise ValueError("Empty/nonfinite target "+name)
    idx_type=5123 if len(a)<=65536 else 5125
    def add(data):
        buf.extend(b"\0"*(-len(buf)%4));offset=len(buf);buf.extend(data.tobytes())
        i=len(doc["bufferViews"]);doc["bufferViews"].append({"buffer":0,"byteOffset":offset,"byteLength":data.nbytes})
        return i
    ii=add(ix.astype("<u2" if idx_type==5123 else "<u4"));vv=add(a[ix])
    ai=len(doc["accessors"])
    doc["accessors"].append({"componentType":5126,"count":len(a),"type":"VEC3","min":a.min(0).tolist(),"max":a.max(0).tolist(),
                             "sparse":{"count":len(ix),"indices":{"bufferView":ii,"componentType":idx_type},"values":{"bufferView":vv}}})
    mesh["primitives"][0].setdefault("targets",[]).append({"POSITION":ai})
    names=mesh.setdefault("extras",{}).setdefault("targetNames",[])
    mesh.setdefault("weights",[0.]*len(names)).append(0.);names.append(name)

def complete_dense(source,output,report):
    source,output,report=map(Path,(source,output,report))
    if len({p.resolve() for p in (source,output,report)})!=3 or output.exists() or report.exists():raise ValueError("Use separate new files")
    sha=digest(source);data=json.loads(ANCHORS.read_text())
    if sha!=data["base_sha256"]:raise ValueError("Neutral anchors require the exact audited precision common SHA")
    d,b=glb(source);buf=bytearray(b);schema=d["extras"]["v4_numeric_schema"]
    if schema.get("compatibility_extension")!="face-controls-v4-precision":raise ValueError("Requires precision common")
    meshes={n["name"]:d["meshes"][n["mesh"]] for n in d["nodes"] if "mesh" in n}
    def pos(n):return read(d,b,meshes[n]["primitives"][0]["attributes"]["POSITION"]).astype(float)
    def tris(n):return read(d,b,meshes[n]["primitives"][0]["indices"]).reshape(-1,3)
    body=pos("ContinuousBody");bt=tris("ContinuousBody")
    definitions=schema["controls"];registered={};rejected={}
    from check_oral_r10 import inspect_meshes
    tooth={n:(pos(n),tris(n)) for n in meshes if "_Tooth_" in n}
    for spec in compile_controls(d,b,body,bt,meshes,data):
        key=spec["key"];group=spec["group"];fields=spec["fields"];tested=[]
        # Define the safe physical range during installation; store measured
        # effective endpoint amplitude, do not clamp a runtime request.
        for factor in (1.,.75,.5):
            pairs={n:tuple(factor*x for x in (f if isinstance(f,tuple) else (-f,f))) for n,f in fields.items()}
            checks={};ok=True
            for n,a in pairs.items():
                v=pos(n);t=tris(n)
                if any(not np.isfinite(delta).all() or np.max(abs(delta))<1e-7 for delta in a):ok=False;break
                rr=[area_guard(t,v,v+delta) for delta in a];checks[n]=rr
                if any(r<.32 or count for r,count in rr):ok=False
            oral=[]
            if ok and group=="口":
                for delta in pairs["ContinuousBody"]:
                    oral.append(inspect_meshes(lambda n:(body+delta,bt) if n=="ContinuousBody" else tooth[n],meshes))
                if any(oral):ok=False
            tested.append({"physical_range_factor":factor,"triangle_checks":checks,"oral":oral,"passed":bool(ok)})
            if ok:break
        if not ok:
            rejected[key]=tested;continue
        targets=[key+"__MIN",key+"__MAX"]
        for n,a in pairs.items():
            for tag,delta in zip(targets,a):append_sparse_delta(d,buf,meshes[n],tag,delta)
        obs=spec["observation"]
        if obs:obs={**obs,"signed_effect_ipd":obs["signed_effect_ipd"]*factor}
        cfg={"type":"morph","min":-1.,"max":1.,"default":0.,"nodes":list(pairs),"targets":targets,"group":group,"binding_method":"segmented_surface_curve","physical_endpoint_nominal_mm":float(abs(spec["amplitude_m"])*factor*1000),"description":spec["description"]}
        if obs:cfg["dense_observation"]=obs
        definitions[key]=cfg
        registered[key]={"group":group,"anchor_m":spec["anchor_m"],"range_factor":factor,"physical_endpoint_nominal_mm":cfg["physical_endpoint_nominal_mm"],"nodes":list(pairs),"actual_max_displacement_mm":max(float(np.linalg.norm(a,axis=1).max()*1000) for p in pairs.values() for a in p),"affected_vertices":{n:int(np.sum(np.linalg.norm(a[1],axis=1)>1e-7)) for n,a in pairs.items()},"endpoint_checks":tested[-1],"observation":obs}
    schema["compatibility_extension"]="face-controls-v4-dense"
    schema["dense_parent_sha256"]=sha
    schema["dense_anchor_sha256"]=digest(ANCHORS)
    output.parent.mkdir(parents=True,exist_ok=True);tmp=output.with_suffix(".tmp.glb")
    if tmp.exists():raise ValueError("Temp path already exists")
    try:
        pack(d,buf,tmp)
        from audit_glb import audit
        a=audit(tmp)
        if a["errors"]:raise ValueError(str(a["errors"][:5]))
        if digest(source)!=sha:raise ValueError("Protected source changed")
        tmp.replace(output)
    finally:tmp.unlink(missing_ok=True)
    receipt={"source_sha256":sha,"output_sha256":digest(output),"anchor_sha256":digest(ANCHORS),"control_count":len(definitions),"registered":registered,"rejected":rejected,"mesh_count":a["meshes"],"bone_count":a["bones"],"triangle_count":a["triangles"],"structure_errors":a["errors"],"approved":False}
    report.write_text(json.dumps(receipt,ensure_ascii=False,indent=2));return receipt
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("source","output","report"):p.add_argument(k,type=Path)
    a=p.parse_args();r=complete_dense(a.source,a.output,a.report);print("controls",r["control_count"],"registered",len(r["registered"]),"rejected",len(r["rejected"]),flush=True)
