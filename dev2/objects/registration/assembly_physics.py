"""Aggregate uniform box estimates under hierarchical affine transforms."""
import numpy as np
import math
def transform(c):
    x,y,z=map(math.radians,c["rotation"])
    a,b,d=map(math.cos,(x,y,z)); e,f,g=map(math.sin,(x,y,z))
    rx=np.array([[1,0,0],[0,a,-e],[0,e,a]])
    ry=np.array([[b,0,f],[0,1,0],[-f,0,b]])
    rz=np.array([[d,-g,0],[g,d,0],[0,0,1]])
    t=np.eye(4)
    t[:3,:3]=rz@ry@rx@np.diag(c["scale"])
    t[:3,3]=c["position"]
    if not np.isfinite(t).all() or np.linalg.det(t[:3,:3])<=0: raise ValueError("invalid transform")
    return t
def run(structure,physics):
    if structure["status"]!="candidate" or physics["status"]!="candidate" or structure["objectId"]!=physics["objectId"]:
        raise ValueError("matching candidates required")
    parts={p["partId"]:p for p in physics["parts"]}
    assemblies={a["id"]:a for a in structure["assemblies"]}
    records=[]
    def walk(aid,t,path,stack):
        if aid in stack: raise ValueError("cyclic ASSY")
        for c in assemblies[aid]["children"]:
            u=t@transform(c); key=path+[c["instanceId"]]
            if c["kind"]=="ASSY": walk(c["refId"],u,key,stack|{aid})
            elif c["kind"]=="PART":
                p=parts[c["refId"]]; linear=u[:3,:3]
                mass=p["massKg"]*abs(np.linalg.det(linear))
                center=linear@np.array(p["centerM"])+u[:3,3]
                cov=linear@np.diag(np.square(p["sizeM"])/12)@linear.T
                inertia=mass*(np.trace(cov)*np.eye(3)-cov)
                records.append((key,mass,center,inertia))
            else: raise ValueError("invalid child kind")
    walk(structure["rootAssemblyId"],np.eye(4),[],set())
    mass=sum(r[1] for r in records)
    if not math.isfinite(mass) or mass<=0: raise ValueError("invalid assembly mass")
    center=sum((m*c for _,m,c,_ in records),np.zeros(3))/mass
    inertia=np.zeros((3,3))
    for _,m,c,i in records:
        d=c-center
        inertia+=i+m*(d@d*np.eye(3)-np.outer(d,d))
    if not np.isfinite(inertia).all(): raise ValueError("invalid inertia")
    return {"status":"candidate","objectId":structure["objectId"],"massKg":float(mass),
        "centerM":center.tolist(),"inertiaKgM2":inertia.tolist(),"coordinate":"root ASSY Z-up",
        "method":"transformed_uniform_box_estimates","review_required":True,
        "instances":[{"path":p,"massKg":float(m),"centerM":c.tolist(),"inertiaKgM2":i.tolist()} for p,m,c,i in records]}
