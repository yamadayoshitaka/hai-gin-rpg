"""Reusable silhouette/flow hairstyle in 3-D, with distributed part-line roots.
Uses the same skinned, surface-conforming head cage as V4. No image planes.
"""
import math,random
import numpy as np
from mathutils import Vector

def build_flow(cfg,lod,at,mesh,bind,strand,material,rig):
    opt=cfg.get("flow",{})
    part=float(opt.get("part",.30))       # radians, signed front part
    density=float(opt.get("density",1.))
    length=float(opt.get("length",1.))
    radius=float(opt.get("strand_radius",.00040))
    sweep=float(opt.get("sweep",1.))
    volume=float(opt.get("volume",1.))
    if not (-.6<=part<=.6 and .35<=density<=1.5 and .65<=length<=1.6 and
            .00018<=radius<=.00075 and .65<=sweep<=1.3 and .65<=volume<=1.6):
        raise ValueError("flow hair parameters")
    color=cfg.get("color",[.31,.30,.29])
    factors=[.12,.30,.55,.80,1.0,1.23,1.48]
    mats=[material("Hair_Flow_%02d"%j,tuple(min(.85,max(.0,c*f)) for c in color),.36+.012*j) for j,f in enumerate(factors)]
    rng=random.Random(20261228);result=[]
    # Continuous scalp-following root foundation: front recessed, side/back
    # progressively lower. Roots are spread along a part line, not one apex.
    n,k=100,18
    v=[tuple(at(0.,0.,.002))];f=[]
    for i in range(1,k+1):
        for j in range(n):
            th=2*math.pi*j/n;front=max(0,-math.sin(th))
            end=1.63-.91*front
            v.append(tuple(at(th,end*i/k,.003*volume)))
    for j in range(n):f.append((0,1+j,1+(j+1)%n))
    for i in range(k-1):
        for j in range(n):
            a=1+i*n+j;b=1+i*n+(j+1)%n
            f.append((a,a+n,b+n,b))
    cap=mesh("Hair_FlowScalp",v,f,mats[0]);bind(cap,rig,fixed="head");result.append(cap)
    # Angle convention: theta=-pi/2 is front, phi=0 is crown.
    # Front fringe is split into independent long diagonal and shorter side locks.
    # Side/back locks have broad root distributions with gravity-driven tails.
    mirror=1 if part>=0 else -1
    part_theta=-math.pi/2+abs(part)
    eye_mid=(rig.data.bones["eye.L"].head_local+rig.data.bones["eye.R"].head_local)*.5
    ipd=(rig.data.bones["eye.L"].head_local-rig.data.bones["eye.R"].head_local).length
    zones=[
        ("MajorSweep",520,(part_theta-.28,part_theta+.10),(.06,.87),(-3.02,-2.16),(1.24,1.70),(.035,.100)),
        ("FringeWisps",34,(part_theta-.20,part_theta+.04),(.30,.83),(-2.38,-1.73),(1.0,1.32),(.001,.017)),
        ("CrownFill",320,(-3.10,-.03),(.025,.24),(-3.10,-.03),(.72,1.36),(.005,.039)),
        ("MinorSweep",330,(part_theta-.02,part_theta+.27),(.07,.87),(-.87,-.10),(1.28,1.73),(.065,.14)),
        ("LeftTemple",280,(-3.02,-2.23),(.27,.92),(-3.12,-2.54),(1.55,1.78),(.085,.16)),
        ("RightTemple",280,(-.89,-.12),(.27,.92),(-.61,.03),(1.55,1.78),(.085,.16)),
        ("Back",580,(.20,2.91),(.22,.97),(.16,2.98),(1.48,1.79),(.10,.20))]
    div=1 if lod==0 else 3 if lod==1 else 8
    def mix(a,b,t):return a+(b-a)*t
    def reflected(theta):
        return theta if mirror>0 else -math.pi-theta
    for name,base,root_th,root_ph,end_th,end_ph,hang in zones:
        count=max(12,int(base*density/div));v=[];f=[];shade=[]
        for i in range(count):
            u=(i+rng.random())/count
            th0=mix(*root_th,rng.random())
            ph0=mix(*root_ph,u if i%2 else rng.random())
            th1=mix(*end_th,u)
            if name in ("Back","CrownFill"):th1=mix(*end_th,u);th0=th1+rng.uniform(-.28,.28)
            elif name in {"LeftTemple","RightTemple"}:th0=th1+rng.uniform(-.30,.30)
            else:th1=th0+(th1-th0)*sweep
            ph1=mix(*end_ph,rng.random())
            # Many fine locks share a guide but have independent radii/depth.
            offset=rng.uniform(.0045,.014)*volume
            h=mix(*hang,rng.random())*length
            rad=radius*(.38 if name=="FringeWisps" else 1.)*rng.uniform(.65,1.24)*(1 if lod==0 else 1.40 if lod==1 else 1.9)
            phase=rng.uniform(0,2*math.pi);pts=[];radii=[];clearance=ipd*rng.uniform(.89,1.07)
            steps=19 if lod==0 else 13 if lod==1 else 9
            for j in range(steps):
                t=j/(steps-1)
                a=min(t/.76,1.)
                # Turn direction gradually, mostly before vertical fall.
                angle=mix(th0,th1,a*a*(3-2*a))
                ph=mix(ph0,ph1,a)
                p=at(reflected(angle),ph,offset+.002*math.sin(math.pi*a))
                if t>.76:
                    tail=(t-.76)/.24
                    p.z-=h*tail
                    p.x+=mirror*.006*math.sin(phase+tail*2.2)*tail
                    p.y+=.005*math.sin(phase+tail*2.6)*tail
                # Keep the neutral eye aperture, rather than dropping long
                # fringe strands straight in front of eyes. This clearance is
                # relative to the rig and scales with any adult face.
                if name!="Back" and name!="FringeWisps":
                    side=-1 if name in ("MajorSweep","LeftTemple") else 1 if name in ("MinorSweep","RightTemple") else (1 if math.cos(th1)>0 else -1)
                    side*=mirror
                    mask=max(0.,min(1.,(eye_mid.z+.035-p.z)/.030))
                    mask=mask*mask*(3-2*mask)
                    required=clearance
                    p.x+=side*max(0.,required-side*p.x)*mask
                pts.append(p)
                radii.append(max(.00004,rad*(.70+.30*math.sin(math.pi*t))*(1-t**3)))
            for _ in range(2):
                pts=[pts[0]]+[(pts[j-1]+pts[j]*2+pts[j+1])*.25 for j in range(1,len(pts)-1)]+[pts[-1]]
            old=len(f);strand(v,f,pts,radii,4 if lod==0 else 3,.72)
            shade_idx=rng.choices(range(2,len(mats)),weights=[2,4,5,4,1])[0]
            # Roots slightly darker; individual length shading varies.
            shade.extend([max(1,shade_idx-1) if j<(len(f)-old)*.18 else shade_idx for j in range(len(f)-old)])
        ob=mesh("Hair_Flow_"+name,v,f,mats[0])
        for mat in mats[1:]:ob.data.materials.append(mat)
        for poly,i in zip(ob.data.polygons,shade):poly.material_index=i
        bind(ob,rig,fixed="head");result.append(ob)
    return result
