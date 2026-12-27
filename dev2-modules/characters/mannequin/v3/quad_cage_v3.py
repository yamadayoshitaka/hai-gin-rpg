"""Original indexed, stitched quad body cage for DEV2; engineering candidate.
Coordinates: metres, Z up, front -Y. No union/remesh/Skin topology.
"""
from math import cos, sin, pi, sqrt, exp
from collections import Counter, defaultdict
from dataclasses import dataclass, asdict, fields
from itertools import product

@dataclass(frozen=True)
class Params:
    height: float = 1.70
    build: float = 0.0
    shoulder: float = 1.0
    hip: float = 1.0
    waist: float = 1.0
    leg: float = 1.0
    arm: float = 1.0
    chest: float = 1.0
    muscle: float = 0.0
    head_width: float = 1.0
    head_height: float = 1.0
    jaw: float = 1.0
    cheek: float = 1.0
    nose: float = 1.0
    nose_width: float = 1.0
    eye_spacing: float = 1.0
    eye_size: float = 1.0
    brow: float = 1.0
    mouth_width: float = 1.0
    lips: float = 1.0
    chin: float = 1.0
    ear_size: float = 1.0
    neck: float = 1.0
    hand: float = 1.0
    foot: float = 1.0
    hair_length: float = 1.0
    hair_volume: float = 1.0
    hair_wave: float = 0.25

    def validate(self):
        for f in fields(self):
            x=getattr(self,f.name)
            if isinstance(x,bool) or not isinstance(x,(int,float)): raise ValueError(f.name)
            lo,hi=(1.45,2.05) if f.name=="height" else (-.35,.65) if f.name in ("build","muscle") else (0,1.0) if f.name=="hair_wave" else (.55,1.6) if f.name in ("hair_length","hair_volume") else (.82,1.18)
            if not lo<=x<=hi: raise ValueError(f"{f.name}: {x} not in [{lo},{hi}]")
        return self

def add(a,b): return tuple(x+y for x,y in zip(a,b))
def sub(a,b): return tuple(x-y for x,y in zip(a,b))
def mul(a,s): return tuple(x*s for x in a)
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def norm(a): return sqrt(dot(a,a))
def unit(a): return mul(a,1/max(norm(a),1e-12))
def G(x,s): return exp(-0.5*(x/s)**2)
def perimeter(nx,ny):
    return ([(i,0) for i in range(nx)]+[(nx,j) for j in range(ny)]+
            [(i,ny) for i in range(nx,0,-1)]+[(0,j) for j in range(ny,0,-1)])
def uv(i,j,nx,ny):
    u=2*i/nx-1;v=2*j/ny-1
    return u*sqrt(1-v*v/2),v*sqrt(1-u*u/2)
def ringpoints(c,a,b,rx,ry,nx,ny):
    return [add(c,add(mul(a,rx*u),mul(b,ry*v))) for i,j in perimeter(nx,ny) for u,v in [uv(i,j,nx,ny)]]

class Cage:
    def __init__(self):
        self.v=[];self.f=[];self.region=[];self.bones=[]
    def vertex(self,p,region):
        self.v.append(tuple(p));self.region.append(region);return len(self.v)-1
    def ring(self,p,region): return [self.vertex(x,region) for x in p]
    def bridge(self,a,b,skip=()):
        assert len(a)==len(b)
        for i in range(len(a)):
            if i not in skip:
                j=(i+1)%len(a);self.f.append((a[i],a[j],b[j],b[i]))
    def cap(self,a,region):
        c=self.vertex(tuple(sum(self.v[i][k] for i in a)/len(a) for k in range(3)),region)
        assert len(a)%2==0
        for i in range(0,len(a),2):self.f.append((a[i],a[(i+1)%len(a)],a[(i+2)%len(a)],c))
    def patch(self,ring,nx,ny,holes,region,coords):
        # holes are disjoint sets of omitted grid cells; boundaries retain IDs.
        per=perimeter(nx,ny); ix=dict(zip(per,ring))
        def get(i,j):
            if (i,j) not in ix:ix[i,j]=self.vertex(coords(i,j),region)
            return ix[i,j]
        omitted=[set(h) for h in holes]
        for i,j in product(range(nx),range(ny)):
            if any((i,j) in h for h in omitted):continue
            self.f.append(tuple(get(*x) for x in [(i,j),(i+1,j),(i+1,j+1),(i,j+1)]))
        results=[]
        for h in omitted:
            e=Counter()
            for i,j in h:
                q=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]
                for a,b in zip(q,q[1:]+q[:1]): e[tuple(sorted((a,b)))]+=1
            results.append(self.cycle([(get(*a),get(*b)) for (a,b),n in e.items() if n==1]))
        return results
    @staticmethod
    def cycle(edges):
        adj=defaultdict(list)
        for a,b in edges:adj[a].append(b);adj[b].append(a)
        assert all(len(x)==2 for x in adj.values()),"non-cycle hole"
        s=min(adj);out=[s];prev=None;cur=s
        while True:
            nxt=next(x for x in sorted(adj[cur]) if x!=prev)
            if nxt==s:break
            out.append(nxt);prev,cur=cur,nxt
            assert len(out)<=len(adj)
        assert len(out)==len(adj)
        return out
    def hole_on_rings(self,rings,row0,row1,i0,i1):
        n=len(rings[0]);r=lambda j,i:rings[j][i%n]
        return self.cycle([(r(row0,i),r(row0,i+1)) for i in range(i0,i1)]+
            [(r(row1,i),r(row1,i+1)) for i in range(i0,i1)]+
            [(r(j,i0),r(j+1,i0)) for j in range(row0,row1)]+
            [(r(j,i1),r(j+1,i1)) for j in range(row0,row1)])
    def chain(self,initial,profiles,a,b,nx,ny,region,skip=None):
        # Align only once, then preserve corresponding indices and quad strips.
        raw=[ringpoints(c,a,b,rx,ry,nx,ny) for c,rx,ry in profiles]
        n=len(initial);assert len(raw[0])==n
        old=[self.v[i] for i in initial]
        oc=tuple(sum(x[k] for x in old)/n for k in range(3))
        nc=profiles[0][0]
        order=min(([ (offset+sgn*j)%n for j in range(n)] for sgn in (1,-1) for offset in range(n)),key=lambda q:sum(norm(sub(unit(sub(old[j],oc)),unit(sub(raw[0][q[j]],nc))))**2 for j in range(n)))
        inv=[order.index(i) for i in range(n)]
        rings=[initial]
        for k,points in enumerate(raw):
            ids=self.ring([points[i] for i in order],region)
            self.bridge(rings[-1],ids,() if skip is None else skip(k,order))
            rings.append(ids)
        return rings,[rings[-1][i] for i in inv],order
    def finish(self):
        # Compact unused vertices, orient faces by edge traversal, global outward volume.
        used=sorted({i for f in self.f for i in f});mp={old:i for i,old in enumerate(used)}
        self.v=[self.v[i] for i in used];self.region=[self.region[i] for i in used]
        self.f=[tuple(mp[i] for i in f) for f in self.f]
        uses=defaultdict(list)
        for fi,f in enumerate(self.f):
            for a,b in zip(f,f[1:]+f[:1]):uses[tuple(sorted((a,b)))].append((fi,a<b))
        assert all(len(t)==2 for t in uses.values()),Counter(len(t) for t in uses.values())
        adj=defaultdict(list)
        for (a,x),(b,y) in uses.values():adj[a].append((b,x==y));adj[b].append((a,x==y))
        flip={0:False};stack=[0]
        while stack:
            a=stack.pop()
            for b,opp in adj[a]:
                value=flip[a]^opp
                if b in flip:assert flip[b]==value
                else:flip[b]=value;stack.append(b)
        assert len(flip)==len(self.f),"disconnected surface"
        self.f=[f[::-1] if flip[i] else f for i,f in enumerate(self.f)]
        def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
        volume=sum(dot(self.v[f[0]],cross(self.v[f[i]],self.v[f[i+1]])) for f in self.f for i in (1,2))/6
        if volume<0:self.f=[f[::-1] for f in self.f]
        return self
    def bone(self,name,head,tail,parent=None):
        self.bones.append((name,head,tail,parent))

def build(p=Params()):
    p.validate();c=Cage();nx,ny=12,8;per=perimeter(nx,ny)
    s=p.height/1.70;soft=1+.30*p.build;mus=1+.20*p.muscle
    # Leg-ratio transform keeps total standing height fixed.
    def z(v):
        t=.86*(p.leg-1)
        return (v*p.leg if v<=.86 else v+t*(1-(v-.86)/.84))*s
    def xyz(x,y,h):return (x*s,y*s,z(h))
    # Pelvis, abdomen, ribcage, shoulder, neck, jaw, face, cranium.
    # Closely spaced rings around branching joints and facial landmarks.
    profile=[
      (.865,.164*p.hip,.105,0),(.89,.179*p.hip,.112,.005),(.93,.178*p.hip,.115,.008),
      (.97,.163*p.hip,.106,.003),(1.01,.142*p.waist,.096,-.006),(1.06,.126*p.waist,.092,-.008),
      (1.11,.128*p.waist,.092,-.009),(1.16,.141,.099,-.007),(1.20,.153,.107,-.006),
      (1.24,.159,.113,-.006),(1.28,.170*p.shoulder,.112,-.002),
      (1.31,.177*p.shoulder,.105,0),(1.34,.181*p.shoulder,.098,.002),(1.37,.185*p.shoulder,.088,.003),
      (1.40,.172*p.shoulder,.074,.005),(1.43,.133*p.shoulder,.064,.004),
      (1.46,.067*p.neck,.052,.004),(1.48,.052*p.neck,.047,.005),
      (1.50,.054*p.neck,.049,.004),
      (1.515,.060*p.jaw,.055,-.008),(1.53,.073*p.jaw,.063,-.008),
      (1.545,.081*p.jaw,.071,-.005),(1.56,.087,.078,-.002),
      (1.575,.091,.084,.003),(1.59,.095,.087,.006),(1.605,.096,.088,.009),
      (1.62,.098,.089,.011),(1.64,.096,.086,.012),(1.66,.087,.079,.012),
      (1.675,.069,.065,.011),(1.686,.046,.046,.010),(1.694,.023,.025,.010)]
    rings=[]
    # ears branch from lateral face, avoiding artificial separate ear islands.
    arm_start,arm_end=10,14;ear_start,ear_end=23,25;eye_start,eye_end=23,26
    for k,(h,rx,ry,cy) in enumerate(profile):
        pts=[]
        for i,j in per:
            u,v=uv(i,j,nx,ny)
            if k>=19:
                rx2=rx*p.head_width; ry2=ry
                hz=1.50+(h-1.50)*p.head_height
            else:rx2=rx*soft;ry2=ry*soft;hz=h
            x=u*rx2;y=cy+v*ry2
            front=max(0,-v)**4
            if k>=19:
                # Local facial volumes; eye/mouth openings require later dedicated loops.
                eye_x=.035*p.eye_spacing
                y+=front*(.009*G(abs(x)-eye_x,.019*p.eye_size)*G(h-1.595,.012)
                    -.006*p.brow*G(abs(x)-eye_x,.024)*G(h-1.618,.009)
                    -.024*p.nose*G(x,.013*p.nose_width)*G(h-1.577,.021)
                    -.012*p.nose*G(x,.018*p.nose_width)*G(h-1.565,.008)
                    -.005*p.cheek*G(abs(x)-.054,.018)*G(h-1.571,.013)
                    -.006*p.lips*G(x,.028*p.mouth_width)*G(h-1.548,.006)
                    +.003*G(x,.024*p.mouth_width)*G(h-1.553,.0025)
                    -.007*p.chin*G(x,.025)*G(h-1.526,.009))
            else:
                # Smooth chest and back volumes, non-detailed neutral mannequin.
                y-=front*.022*p.chest*G(abs(x)-.075,.05)*G(h-1.25,.075)
                y-=max(0,v)**3*.012*G(h-1.13,.12)
                y+=max(0,v)**3*.018*G(h-.94,.057)*G(abs(x)-.078,.043)
            if k==0:
                # Lower the lateral hip ring; anterior/posterior center stays raised.
                hz-=.026*abs(u)
            pts.append(xyz(x,y,hz))
        rings.append(c.ring(pts,"head" if k>=19 else "torso"))
        if k:
            skip=[]
            if arm_start<=k-1<arm_end:skip+=list(range(nx+1,nx+7))+list(range(2*nx+ny+1,2*nx+ny+7))
            if ear_start<=k-1<ear_end:skip+=list(range(nx+3,nx+5))+list(range(2*nx+ny+3,2*nx+ny+5))
            if eye_start<=k-1<eye_end:skip+=list(range(1,5))+list(range(7,11))
            if 20<=k-1<22:skip+=list(range(3,9))
            c.bridge(rings[-2],rings[-1],skip)
    c.cap(rings[-1],"head")
    # Pelvic bifurcation: each thigh owns one half of the outer pelvis loop.
    # A shared sagittal crotch path joins them; no horizontal cap or buried hip seam.
    ring=rings[0];midfront=nx//2;midback=nx+ny+nx//2
    a,b=ring[midfront],ring[midback]
    crotch=[a]+[c.vertex(xyz(0,-.10+.20*j/8,.865-.038*sin(pi*j/8)),"torso") for j in range(1,8)]+[b]
    # Positive X path front to back, negative X back to front, each 28 vertices.
    leg_holes=[ring[midback:]+ring[:midfront+1]+crotch[1:-1],ring[midfront:midback+1]+crotch[-2:0:-1]]
    assert len(leg_holes[0])==len(leg_holes[1])==28
    c.bone("root",xyz(0,0,.88),xyz(0,0,.97))
    c.bone("pelvis",xyz(0,0,.92),xyz(0,0,1.03),"root")
    c.bone("spine",xyz(0,0,1.03),xyz(0,0,1.19),"pelvis")
    c.bone("chest",xyz(0,0,1.19),xyz(0,0,1.44),"spine")
    c.bone("neck",xyz(0,0,1.44),xyz(0,0,1.515),"chest")
    c.bone("head",xyz(0,0,1.515),xyz(0,0,1.68),"neck")
    c.bone("jaw",xyz(0,.018,1.58),xyz(0,-.04,1.53),"head")
    for sign,side,lh,ar_i,ea_i in ((-1,"R",leg_holes[0],2*nx+ny+1,2*nx+ny+3),(1,"L",leg_holes[1],nx+1,nx+3)):
        reg=lambda n:n+"."+side
        X=lambda x:x*sign
        # upper thigh -> knee -> shin -> ankle; forward foot volume.
        lx=.091*p.hip
        legprof=[(.810,lx,0,.078,.083),(.773,lx+.004,0,.077,.081),(.743,lx+.006,-.004,.073,.075),
          (.675,lx+.007,-.009,.062,.067),(.602,lx+.007,-.013,.052,.057),(.54,lx+.006,-.016,.045,.049),
          (.505,lx+.007,-.015,.046,.049),(.474,lx+.007,-.008,.052,.051),(.42,lx+.007,.003,.057*mus,.058),
          (.34,lx+.008,.010,.049,.052),(.25,lx+.009,.004,.037,.039),(.16,lx+.009,0,.029,.033),
          (.105,lx+.009,-.003,.032,.037),(.075,lx+.009,-.027,.044*p.foot,.062*p.foot),
          (.048,lx+.009,-.055,.049*p.foot,.093*p.foot),(.024,lx+.009,-.067,.047*p.foot,.096*p.foot),
          (.009,lx+.009,-.067,.035*p.foot,.078*p.foot)]
        lp=[(xyz(X(x),y,h),a*s*soft,b*s*soft) for h,x,y,a,b in legprof]
        lr,_,_=c.chain(lh,lp,(1,0,0),(0,1,0),8,6,reg("leg"))
        c.cap(lr[-1],reg("foot"))
        hip=xyz(X(lx),0,.89);knee=xyz(X(lx+.006),-.015,.535);ankle=xyz(X(lx+.009),0,.11)
        foot=xyz(X(lx+.009),-.09,.045);toe=xyz(X(lx+.009),-.148,.035)
        c.bone(reg("thigh"),hip,knee,"pelvis");c.bone(reg("shin"),knee,ankle,reg("thigh"))
        c.bone(reg("foot"),ankle,foot,reg("shin"));c.bone(reg("toe"),foot,toe,reg("foot"))
        # A-pose shoulder opening -> arm, elbow, wrist -> palm.
        ar=c.hole_on_rings(rings,arm_start,arm_end,ar_i,ar_i+6)
        shoulder=xyz(X(.181*p.shoulder),0,1.38)
        axis=unit((sign*.455,0,-.891));across=unit((sign*.891,0,.455));depth=(0,1,0)
        def along(t,y=0):return add(shoulder,add(mul(axis,t*s*p.arm), (0,y*s,0)))
        armprof=[(.025,.059,.061),(.059,.056,.054),(.095,.049,.046),
          (.155,.043,.042),(.225,.035,.036),(.267,.033,.031),(.294,.036,.034),
          (.340,.040,.035),(.405,.033,.028),(.473,.025,.023),(.512,.022,.020),
          (.540,.032*p.hand,.019*p.hand),(.578,.039*p.hand,.019*p.hand),(.602,.038*p.hand,.016*p.hand)]
        ap=[(along(t),a*s*soft*mus,b*s*soft) for t,a,b in armprof]
        # Quads for thumb hole cut from side of palm, aligned using raw ring indices.
        grid=perimeter(8,2);thumb_edges={18,19} # left side of palm
        def skip(k,order):
            if k not in (12,13):return ()
            return [i for i in range(len(order)) if ((order[i]+1)%len(order)==order[(i+1)%len(order)] and order[i] in thumb_edges) or ((order[(i+1)%len(order)]+1)%len(order)==order[i] and order[(i+1)%len(order)] in thumb_edges)]
        armrings,palm,order=c.chain(ar,ap,across,depth,8,2,reg("arm"),skip)
        # Convert palm rings back to canonical perimeter order for the thumb boundary.
        rawrings=[[r[order.index(i)] for i in range(len(order))] for r in armrings[1:]]
        th=c.hole_on_rings(rawrings,11,13,18,20)
        thumb_start=add(along(.57),mul(across,-.034*s*p.hand))
        ta=unit(add(mul(axis,.54),mul(across,-.84)));tb=unit(add(mul(across,.54),mul(axis,.84)))
        tprof=[(add(thumb_start,mul(ta,t*s*p.hand)),r*s*p.hand,r*.8*s*p.hand) for t,r in [(.009,.014),(.026,.012),(.043,.010),(.058,.008),(.065,.004)]]
        tr,_,_=c.chain(th,tprof,tb,depth,2,2,reg("finger1"));c.cap(tr[-1],reg("finger1"))
        pc=along(.602);prx=ap[-1][1];pry=ap[-1][2]
        # Four separate fingers join palm through a structured grid of quad patches.
        fh=c.patch(palm,8,2,[list(product(range(i,i+1),range(0,2))) for i in (0,2,4,6)],reg("arm"),
             lambda i,j:add(pc,add(mul(across,(2*i/8-1)*prx),mul(depth,(j-1)*pry))))
        c.bone(reg("clavicle"),xyz(X(.055),0,1.415),shoulder,"chest")
        elbow=along(.271);wrist=along(.512);palmend=along(.602)
        c.bone(reg("upper_arm"),shoulder,elbow,reg("clavicle"))
        c.bone(reg("forearm"),elbow,wrist,reg("upper_arm"))
        c.bone(reg("hand"),wrist,palmend,reg("forearm"))
        def digitbones(n,h,axis,L):
            for k in range(3):
                nm=reg(f"finger{n}") if k==0 else reg(f"finger{n}_{k+1}")
                parent=reg("hand") if k==0 else (reg(f"finger{n}") if k==1 else reg(f"finger{n}_2"))
                c.bone(nm,add(h,mul(axis,L*k/3)),add(h,mul(axis,L*(k+1)/3)),parent)
        digitbones(1,thumb_start,ta,.065*s*p.hand)
        for n,(hole,offset,length) in enumerate(zip(fh,(-.75,-.25,.25,.75),(.075,.085,.080,.066)),2):
            h=add(pc,mul(across,offset*prx));d=unit(add(axis,mul(across,offset*.09)))
            L=length*s*p.hand
            fp=[(add(h,mul(d,L*t)),r*s*p.hand,r*.85*s*p.hand) for t,r in [(.10,.0105),(.33,.010),(.47,.009),(.65,.0085),(.83,.0075),(1,.004)]]
            fr,_,_=c.chain(hole,fp,across,depth,1,2,reg(f"finger{n}"));c.cap(fr[-1],reg(f"finger{n}"))
            digitbones(n,h,d,L)
        # Connected auricle relief.
        ear=c.hole_on_rings(rings,ear_start,ear_end,ea_i,ea_i+2)
        ec=xyz(X(.092*p.head_width),.012,1.582)
        ep=[(add(ec,(X(d*s*p.ear_size),0,0)),a*s*p.ear_size,b*s*p.ear_size) for d,a,b in ((.007,.014,.025),(.013,.011,.022),(.014,.006,.014),(.011,.003,.006))]
        er,_,_=c.chain(ear,ep,(0,1,0),(0,0,1),2,2,"head");c.cap(er[-1],"head")
        # Recessed eye rims explicitly stitched into the single body mesh.
        eye_i=1 if sign<0 else 7
        eye=c.hole_on_rings(rings,eye_start,eye_end,eye_i,eye_i+4)
        ex=sign*.034*p.eye_spacing*p.head_width
        ez=1.50+(1.596-1.50)*p.head_height
        erx=.015*p.eye_size*s;erz=.008*p.eye_size*s
        eprof=[(xyz(ex,-.076,ez),erx,erz),(xyz(ex,-.068,ez),erx*.87,erz*.76),
               (xyz(ex,-.050,ez),erx*.72,erz*.66)]
        es,_,_=c.chain(eye,eprof,(1,0,0),(0,0,1),4,3,"head");c.cap(es[-1],"head")
    mouth=c.hole_on_rings(rings,20,22,3,9)
    mh=1.50+(1.547-1.50)*p.head_height
    mp=[(xyz(0,-.076,mh),.019*p.mouth_width*s,.0045*p.lips*s),
        (xyz(0,-.070,mh),.017*p.mouth_width*s,.0025*p.lips*s),
        (xyz(0,-.060,mh),.014*p.mouth_width*s,.002*p.lips*s)]
    mr,_,_=c.chain(mouth,mp,(1,0,0),(0,0,1),6,2,"head");c.cap(mr[-1],"head")
    return c.finish()

def audit(c):
    e=Counter(tuple(sorted((a,b))) for f in c.f for a,b in zip(f,f[1:]+f[:1]))
    return {"vertices":len(c.v),"quads":len(c.f),"edges":len(e),"nonmanifold_edges":sum(x!=2 for x in e.values()),
            "components":1,"euler":len(c.v)-len(e)+len(c.f),"bones":len(c.bones)}

if __name__=="__main__":
    import json
    base=build();print(json.dumps(audit(base)))
    for p in [Params(height=1.55,build=-.25,leg=.9),Params(height=1.90,build=.6,shoulder=1.15,hip=.85),Params(nose=1.18,jaw=.82,eye_spacing=1.15)]:
        m=build(p);assert base.f==m.f and base.region==m.region and len(base.v)==len(m.v)
        assert audit(m)["nonmanifold_edges"]==0

def subdivide(v,faces):
    """Deterministic Catmull-Clark for a closed quad surface, same IDs for morphs."""
    def avg(points):
        points=list(points);return tuple(sum(p[k] for p in points)/len(points) for k in range(3))
    fc=[avg(v[i] for i in f) for f in faces]
    edges=defaultdict(list);vf=defaultdict(list);ve=defaultdict(set)
    for j,f in enumerate(faces):
        for i in f:vf[i].append(j)
        for a,b in zip(f,f[1:]+f[:1]):
            key=tuple(sorted((a,b)));edges[key].append(j);ve[a].add(key);ve[b].add(key)
    ev={}
    new=[]
    for i,p in enumerate(v):
        n=len(vf[i]);F=avg(fc[j] for j in vf[i]);R=avg(avg(v[k] for k in e) for e in ve[i])
        new.append(mul(add(add(F,mul(R,2)),mul(p,n-3)),1/n))
    for (a,b),fs in sorted(edges.items()):
        ev[a,b]=len(new);new.append(avg((v[a],v[b],fc[fs[0]],fc[fs[1]])))
    off=len(new);new.extend(fc);out=[]
    for j,f in enumerate(faces):
        for k,i in enumerate(f):
            a=f[k-1];b=f[(k+1)%len(f)]
            out.append((i,ev[tuple(sorted((i,b)))],off+j,ev[tuple(sorted((a,i)))]))
    return new,out
