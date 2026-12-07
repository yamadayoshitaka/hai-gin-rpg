"""P400: independently regrow hair from neutral skin, measured root boundary,
and original portrait masks. Never read previous hair vertex positions to
construct geometry. Existing materials and named armature channels are reused.
Hidden depth is a constrained estimate, not an observed measurement."""
import bpy,bmesh,math
import numpy as np
from scipy import ndimage as ndi
from scipy.interpolate import PchipInterpolator
from mathutils import Vector

def unit(x):return x/np.maximum(1e-9,np.linalg.norm(x,axis=-1,keepdims=True))
def pix(P,angle):
    a=math.radians(angle);ax=np.array([math.cos(a),math.sin(a),0.])
    return 256+(P@ax)*512/1.24,256+(.5-P[...,2])*512/1.24
def mask_at(m,P,angle):
    x,y=pix(P,angle)
    return ndi.map_coordinates(m.astype(np.float32),[y,x],order=1,mode="constant",cval=0)
def source_mask(d,v,hd):
    m=np.zeros((512,512),bool);k=512/1.24/v["h"];sc=hd["scale"];ox,oy=hd["offset"]
    for y,runs in d.get("scanline_intervals4x",[]):
        yy=round(256+(y*sc+oy-v["q"]["top"]-.5*v["h"])*k)
        if not 0<=yy<512:continue
        for a,b in runs:
            x0=round(256+(a*sc+ox-v["cx"])*k);x1=round(256+(b*sc+ox-v["cx"])*k)
            if x1>=0 and x0<512:m[yy,max(0,x0):min(512,x1+1)]=True
    return ndi.binary_closing(m,iterations=2)
def mesh_data(ob,V,F,uv,t,tag):
    mat=list(ob.data.materials)
    assert mat and len(V)>0 and len(F)>0
    M=np.array(ob.matrix_world,float)
    local=(np.asarray(V)-M[:3,3])@np.linalg.inv(M[:3,:3]).T
    me=bpy.data.meshes.new(ob.name+"_P400_"+tag)
    me.from_pydata(local.tolist(),[],F);me.update()
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
    for m in mat:me.materials.append(m)
    for p in me.polygons:p.use_smooth=True
    layer=me.uv_layers.new(name="P400 longitudinal flow")
    for p in me.polygons:
        ids=[me.loops[i].vertex_index for i in p.loop_indices]
        us=[uv[j][0] for j in ids];seam=max(us)-min(us)>.5
        for li,j in zip(p.loop_indices,ids):
            u,v=uv[j];layer.data[li].uv=(u+1 if seam and u<.5 else u,v)
    return me,np.asarray(t,float)
def install(ob,me,t):
    # Blender's mesh replacement may reset the vertex group definitions.
    # Save the original names BEFORE switching data; reconstruct them in
    # the original order on the new mesh, using the retained armature as
    # authority for missing named channels. Never modify the old mesh's
    # vertex weights: a rejected candidate must be exactly reversible.
    old_names=[g.name for g in ob.vertex_groups]
    rig=next((m.object for m in ob.modifiers if m.type=="ARMATURE" and m.object is not None),None)
    if rig is None and ob.parent is not None and ob.parent.type=="ARMATURE":rig=ob.parent
    assert rig is not None and rig.type=="ARMATURE",(ob.name,"missing retained armature")
    assert "hair_root" in rig.data.bones,(ob.name,"missing root bone")
    channels=[ob.name+"_sway_"+str(i) for i in range(3)]
    has_chain=[n in rig.data.bones for n in channels]
    assert not any(has_chain) or all(has_chain),(ob.name,"incomplete sway chain")
    required_moving={"sideburn_left","sideburn_right","ear_back_left","ear_back_right","rear_base","nape","ribbon"}
    if ob.name.removeprefix("Character_hair_") in required_moving:
        assert all(has_chain),(ob.name,"required sway chain missing")
    names=list(dict.fromkeys(old_names+["hair_root"]+(channels if all(has_chain) else [])))
    assert len(t)==len(me.vertices) and len(t)>0,(ob.name,"weight parameter mismatch")
    assert np.isfinite(t).all()
    ob.data=me
    # New meshes have no deform groups in recent Blender versions.
    for n in names:
        if ob.vertex_groups.get(n) is None:ob.vertex_groups.new(name=n)
    root=ob.vertex_groups["hair_root"]
    idx=np.arange(len(me.vertices))
    # Re-installing a selected trial is deterministic, even if its new
    # mesh already has weights from the earlier evaluation.
    for g in ob.vertex_groups:g.remove(idx.tolist())
    if not all(has_chain):
        root.add(idx.tolist(),1.,"REPLACE")
    else:
        groups=[root]+[ob.vertex_groups[n] for n in channels]
        pin=.78 if ob.name.endswith("_rear_base") else (.46 if "_ear_back_" in ob.name else .28)
        q=np.clip((t-pin)/(1-pin),0,1);q=q*q*(3-2*q)*3
        if ob.name.endswith("_rear_base"):q*=.42
        ii=np.minimum(2,q.astype(int));ff=np.round(q-ii,3)
        for j in range(3):
            ids=idx[ii==j];f=ff[ii==j]
            for v in np.unique(f):
                use=ids[f==v].tolist()
                if 1-v>0:groups[j].add(use,float(1-v),"REPLACE")
                if v>0:groups[j+1].add(use,float(v),"REPLACE")
    me.update()
    # Validate every vertex, including fixed growth surface; don't hide
    # missing weights by marking the geometry trial successful.
    valid={g.index for g in ob.vertex_groups if g.name in rig.data.bones}
    for v in me.vertices:
        weights=[g.weight for g in v.groups if g.group in valid]
        if not weights or abs(sum(weights)-1.)>1e-4:
            raise RuntimeError((ob.name,"invalid normalized skin weights",v.index,weights))
    print("P400 weights verified",ob.name,len(me.vertices),"moving",all(has_chain),flush=True)
def smoke_test():
    # Real Blender data swap + restoration test; checks both rigid scalp
    # and mandatory moving lock before the expensive source reconstruction.
    arm=bpy.data.armatures.new("P400_test_armature")
    rig=bpy.data.objects.new("P400_test_rig",arm)
    bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active=rig;rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    for n in ["hair_root"]+["Character_hair_sideburn_left_sway_"+str(i) for i in range(3)]:
        bone=arm.edit_bones.new(n);bone.head=(0,0,0);bone.tail=(0,0,1)
    bpy.ops.object.mode_set(mode="OBJECT")
    for name in ("Character_hair_growth_surface","Character_hair_sideburn_left"):
        old=bpy.data.meshes.new(name+"_old");old.from_pydata([(0,0,0),(1,0,0),(0,1,0)],[],[(0,1,2)])
        ob=bpy.data.objects.new(name,old);bpy.context.collection.objects.link(ob);ob.parent=rig
        mod=ob.modifiers.new("Hair sway","ARMATURE");mod.object=rig
        root=ob.vertex_groups.new(name="hair_root");root.add([0,1,2],1.,"REPLACE")
        if name.endswith("sideburn_left"):
            for i in range(3):ob.vertex_groups.new(name=name+"_sway_"+str(i))
        old_weights=[[(g.group,g.weight) for g in v.groups] for v in old.vertices]
        new=bpy.data.meshes.new(name+"_new");new.from_pydata([(0,0,0),(1,0,0),(1,1,0),(0,1,0)],[],[(0,1,2,3)])
        install(ob,new,np.array([0.,.33,.67,1.]))
        ob.data=old
        assert old_weights==[[(g.group,g.weight) for g in v.groups] for v in old.vertices]
        assert ob.vertex_groups.get("hair_root") is not None
        install(ob,new,np.array([0.,.33,.67,1.]))
    print("P400 real Blender mesh swap/weight/rollback smoke test passed",flush=True)
class Regrow:
    def __init__(self,skin,views,refs,reg,measurements,boundary,trees,ears):
        self.views=views;self.refs=refs;self.trees=trees;self.tree=trees["neutral"];self.ears=ears
        self.parts={n:{k:source_mask(d,views[n],reg[n]) for k,d in measurements.get(n,{}).items()} for n in views}
        W=np.array([tuple(skin.matrix_world@v.co) for v in skin.data.vertices])
        self.top=float(W[:,2].max());self.center=np.median(W[(W[:,2]>.64)&(W[:,2]<.94)],axis=0)
        self.apex=W[W[:,2]>=self.top-.012].mean(axis=0)
        self.boundary=np.asarray(boundary,float)
        self.ear_fields={n:ndi.distance_transform_edt(~m) for n,m in ears.items()}
        self.hull={}
        for n,v in views.items():
            k=1.24*v["h"]/512
            from PIL import Image
            af=(k,0,v["cx"]-k*256,0,k,v["q"]["top"]+v["h"]/2-k*256)
            bald=np.asarray(Image.fromarray(v["q"]["mask"].astype(np.uint8)*255).transform((512,512),Image.Transform.AFFINE,af,Image.Resampling.NEAREST))>127
            m=ndi.binary_fill_holes(bald|refs[n]);self.hull[n]=ndi.binary_dilation(m,iterations=2)
        self.shell=None
    def ear_bad(self,P,margin=1.):
        bad=np.zeros(P.shape[:-1],bool)
        for n,m in self.ear_fields.items():
            a=math.radians(self.views[n]["a"]);dr=np.array([math.sin(a),-math.cos(a),0.])
            x,y=pix(P,self.views[n]["a"])
            val=ndi.map_coordinates(m,[y,x],order=1,mode="constant",cval=1000.)
            bad|=(val<margin)&(((P-self.center)@dr)>.025)
        return bad
    def ray(self,ax,dr,u,z):
        p=ax*u+np.array([0,0,z])+dr*2
        h,no,_,_=self.tree.ray_cast(Vector(p),Vector(-dr),4.)
        return np.array(h) if h is not None else None
    def scalp(self,theta,z):
        dr=np.array([math.cos(theta),math.sin(theta),0.])
        p=np.array([self.center[0],self.center[1],z])+dr*2
        h,no,_,_=self.tree.ray_cast(Vector(p),Vector(-dr),4.)
        if h is None:
            # At the very apex, use the measured upper cranial centroid.
            return np.array([self.apex[0],self.apex[1],z]),dr
        n=np.array(no);return np.array(h),unit(n if n@dr>0 else -n)
    def build_shell(self,scale):
        # Independently ray-sample the bald scalp; extend a root-to-nape
        # meridian only as far as the registered source permits.
        N=240;R=96;theta=np.linspace(-np.pi/2,3*np.pi/2,N,endpoint=False)
        b=np.interp(np.arange(N)*len(self.boundary)/N,np.arange(len(self.boundary)+1),np.r_[self.boundary,self.boundary[0]])
        C=np.empty((R,N,3));normal=np.empty_like(C)
        for j,a in enumerate(theta):
            for i,t in enumerate(np.linspace(0,1,R)):
                z=self.top-.020-(self.top-.020-b[j])*t
                C[i,j],normal[i,j]=self.scalp(a,z)
        # Fit continuous volume to intersection of full head silhouettes.
        # Hair masks alone omit occluded rear hair; never use them as the
        # hard visual hull. Maximal feasible radial offset is estimated.
        allowed=np.zeros((R,N))
        for dist in np.linspace(.004,.100,32):
            P=C+normal*dist;ok=np.ones((R,N),bool);supported=np.zeros((R,N))
            for n,v in self.views.items():
                ok&=mask_at(self.hull[n],P,v["a"])>.45
                aa=math.radians(v["a"]);dr=np.array([math.sin(aa),-math.cos(aa),0.])
                supported+=((normal@dr)>.05)*(mask_at(self.refs[n],P,v["a"])>.45)
            ok&=(supported>=1)&~self.ear_bad(P,1.4)
            allowed=np.where(ok,dist,allowed)
        allowed=ndi.gaussian_filter(allowed,(2.,3.),mode=("nearest","wrap"))
        t=np.linspace(0,1,R)[:,None]
        thickness=np.maximum(.003,allowed*scale)*(.35+.65*np.sin(np.pi*(.10+.88*t))**.5)
        ridge=.0025*(.5+.5*np.cos(2*np.pi*(np.arange(N)[None,:]/N*56+.5*np.sin(np.pi*t))))**2
        P=C+normal*(thickness+ridge)[:,:,None]
        # Top volume constrained by the measured crown top in each view.
        tops=[np.flatnonzero(m.any(axis=1))[0] for m in self.refs.values() if m.any()]
        top_target=.5-(np.median(tops)-256)*1.24/512
        lift=float(np.clip(top_target-self.top,.005,.095))*scale
        P[:,:,2]+=lift*(1-t)**3
        bad=self.ear_bad(P,1.8)
        end=np.ones(N)
        for j in range(N):
            ids=np.flatnonzero(bad[:,j])
            if ids.size:end[j]=max(.08,(ids[0]-3)/(R-1))
        end=np.minimum(end,ndi.gaussian_filter1d(ndi.minimum_filter1d(end,size=5,mode="wrap"),2,mode="wrap"))
        row=np.linspace(0,1,160)[:,None]*end[None,:]*(R-1)
        col=np.broadcast_to(np.arange(N)[None,:],row.shape)
        P=np.stack([ndi.map_coordinates(P[:,:,k],[row,col],order=1,mode="grid-wrap") for k in range(3)],axis=-1)
        # Preserve original dense final sampling: 480 azimuths,160 rows.
        rr=np.broadcast_to(np.arange(160)[:,None],(160,480));cc=np.broadcast_to(np.arange(480)[None,:]/2,(160,480))
        P=np.stack([ndi.map_coordinates(P[:,:,k],[rr,cc],order=1,mode="grid-wrap") for k in range(3)],axis=-1)
        self.shell=P;self.shell_top=self.apex+np.array([0,0,lift+.006])
        return {"radial_samples":32,"scalp_rays":N*R,"final_rows":160,"final_azimuths":480,"ear_boundary_shortened_columns":int((end<.999).sum()),"crown_lift":lift}
    def shell_mesh(self,ob,tag):
        P=self.shell;R,N=P.shape[:2];V=P.reshape(-1,3).tolist();V.append(self.shell_top.tolist())
        UV=[(j/N,1-i/(R-1)) for i in range(R) for j in range(N)]+[(.5,1.)]
        t=np.r_[np.repeat(np.linspace(0,1,R),N),0.];F=[];pole=R*N
        for j in range(N):
            k=(j+1)%N;F.append((pole,k,j))
            for i in range(R-1):F.append((i*N+j,i*N+k,(i+1)*N+k,(i+1)*N+j))
        return mesh_data(ob,V,F,UV,t,tag)
    def ribbons(self,ob,part,tag):
        P=self.shell;R,N=P.shape[:2]
        slots=([(-1,j) for j in range(28)] if part=="crown_left" else [(1,j) for j in range(28)] if part=="crown_right" else [(s,j) for s in (-1,1) for j in range(28,48)])
        V=[];F=[];UV=[];T=[];L=80;K=13
        for side,j in slots:
            t,q=np.meshgrid(np.linspace(.025,.985,L),np.linspace(-1,1,K),indexing="ij")
            a=-np.pi/2+side*(.035+3.07*(j+.5)/48+.17*np.sin(np.pi*t))+q*(.045+.020*np.sin(np.pi*t))
            c=((a+np.pi/2)%(2*np.pi))*N/(2*np.pi);r=t*(R-1)
            pos=np.stack([ndi.map_coordinates(P[:,:,k],[r,c],order=1,mode="grid-wrap") for k in range(3)],axis=-1)
            radial=unit(pos-self.center);lift=(.0006+.003*(1-q*q)**2)*np.sin(np.pi*t)**.55
            pos+=radial*lift[:,:,None]
            bad=self.ear_bad(pos,1.3);ids=np.flatnonzero(bad.any(axis=1))
            if len(ids):
                end=max(.08,float(t[max(0,ids[0]-2),0]));r=t/float(t.max())*end*(R-1)
                pos=np.stack([ndi.map_coordinates(P[:,:,k],[r,c],order=1,mode="grid-wrap") for k in range(3)],axis=-1)
                pos+=unit(pos-self.center)*lift[:,:,None]
            off=len(V);V.extend(pos.reshape(-1,3).tolist());UV.extend(np.stack(((q+1)/2,1-t),axis=-1).reshape(-1,2).tolist());T.extend(t.ravel())
            for i in range(L-1):
                for k in range(K-1):
                    a0=off+i*K+k;F.append((a0,a0+1,a0+K+1,a0+K))
        return mesh_data(ob,V,F,UV,T,tag)
    def region(self,part):
        s="left" if part.endswith("_left") else "right"
        if part=="fringe_center":
            a=self.parts["front"].get("fringe_left");b=self.parts["front"].get("fringe_right")
            if a is None or b is None:return None,None
            m=a|b;xx=np.indices(m.shape)[1];return "front",m&(abs(xx-256)<35)
        if part.startswith(("fringe","sideburn")):n="front";label=part
        elif part.startswith("ear_cover"):n="right90" if s=="left" else "left90";label="ear_cover"
        elif part.startswith("ear_back"):n="back";label="sideburn_"+("right" if s=="left" else "left")
        elif part=="nape":n="back";label="nape"
        else:return None,None
        return n,self.parts.get(n,{}).get(label)
    def track(self,m):
        # Longest connected component; track a single interval per row,
        # avoiding jumps across the eye/ear/background.
        lab,num=ndi.label(m,structure=np.ones((3,3),int));counts=np.bincount(lab.ravel());counts[0]=0
        if num==0 or counts.max()<20:return []
        m=lab==counts.argmax();rows=[];last=None
        for y in np.flatnonzero(m.any(axis=1)):
            xs=np.flatnonzero(m[y]);runs=[a for a in np.split(xs,np.flatnonzero(np.diff(xs)>1)+1) if len(a)>1]
            if not runs:continue
            run=max(runs,key=lambda a:len(a) if last is None else len(a)-1.5*abs(a.mean()-last))
            last=run.mean();rows.append((y,run))
        return rows
    def lock(self,ob,part,count,scale,tag):
        n,m=self.region(part)
        if m is None or m.sum()<20:return None,{"reason":"no independent measured region"}
        rows=self.track(m)
        if len(rows)<6:return None,{"reason":"insufficient connected source rows"}
        a=math.radians(self.views[n]["a"]);ax=np.array([math.cos(a),math.sin(a),0.]);dr=np.array([math.sin(a),-math.cos(a),0.])
        shell=self.shell.reshape(-1,3);sx=shell@ax;sz=shell[:,2];sd=(shell-self.center)@dr
        V=[];F=[];UV=[];T=[];L=38;K=12
        native_span=rows[-1][0]-rows[0][0];ys=np.array([q[0] for q in rows],float)
        widths=np.array([len(q[1]) for q in rows])*1.24/512
        guides=max(3,min(int(count),36))
        for j in range(guides):
            frac=(j+.5)/guides
            uu=np.array([(np.quantile(q[1],frac)-256)*1.24/512 for q in rows])
            zz=.5-(ys-256)*1.24/512
            u0=uu[0];z0=zz[0]
            cost=((sx-u0)/.065)**2+((sz-z0)/.10)**2+np.where(sd>0,0,80)
            root=shell[int(cost.argmin())].copy()
            points=[root];radii=[max(.0015,float(widths[0])/(guides*1.6))]
            depth=float(root@dr)
            for i,(u,z,w) in enumerate(zip(uu,zz,widths)):
                t=(i+1)/len(rows);h=self.ray(ax,dr,float(u),float(z))
                rad=float(np.clip(w/max(2,guides)*.85*scale,.0016,.018))
                if h is not None:
                    want=float(h@dr)+rad+.007
                    depth+=float(np.clip(want-depth,-.010,.018))
                elif part.startswith(("ear_back","sideburn")):
                    # Free tip depth remains inferred, constrained by the
                    # other measured full-head silhouettes below.
                    depth+=.0008
                pt=ax*u+dr*depth+np.array([0.,0.,z])
                blend=min(1.,t*7);pt=root*(1-blend)+pt*blend
                points.append(pt);radii.append(rad)
            pp=np.array(points);pp=ndi.gaussian_filter1d(pp,1.4,axis=0,mode="nearest");pp[0]=root
            ar=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pp,axis=0),axis=1))]
            ids=np.r_[True,np.diff(ar)>1e-6]
            if ids.sum()<4:continue
            u=ar[ids]/ar[-1];tt=np.linspace(0,1,L);P=PchipInterpolator(u,pp[ids],axis=0)(tt)
            rr=np.interp(tt,u,np.asarray(radii)[ids]);rr*=1-.88*tt**8
            # Clearance of full sections, not only centerline; keep roots.
            for _ in range(3):
                for i in range(2,L):
                    for tree in self.trees.values():
                        h,no,_,dist=tree.find_nearest(Vector(P[i]))
                        if h is None or dist>.055:continue
                        nn=np.array(no);d=float((P[i]-np.array(h))@nn)
                        if d<rr[i]+.004:P[i]+=nn*min(.012,rr[i]+.004-d)
                P=ndi.gaussian_filter1d(P,.75,axis=0,mode="nearest");P[0]=root
            # Preserve measured ear visibility by smoothly tapering full
            # sections when a region approaches the exposed pinna.
            for i in range(1,L):
                if self.ear_bad(P[i][None,:],1.)[0]:rr[i]*=.40
            tang=unit(np.gradient(P,axis=0));prev=None;off=len(V)
            for i,(p,r) in enumerate(zip(P,rr)):
                t0=tang[i];q=np.array([0.,0.,1.]) if prev is None and abs(t0[2])<.85 else np.array([1.,0.,0.]) if prev is None else prev
                q=unit(q-t0*(q@t0));prev=q;z=np.cross(t0,q)
                for k in range(K):
                    ang=2*np.pi*k/K;V.append(p+r*(q*np.cos(ang)+.65*z*np.sin(ang)));UV.append((k/K,tt[i]));T.append(tt[i])
                if i:
                    for k in range(K):
                        x=off+(i-1)*K+k;y=off+(i-1)*K+(k+1)%K;F.append((x,y,y+K,x+K))
            F.extend([tuple(off+k for k in range(K-1,-1,-1)),tuple(off+(L-1)*K+k for k in range(K))])
        if not V:return None,{"reason":"no continuous guide"}
        return mesh_data(ob,V,F,UV,T,tag),{"guide_count":len(V)//(L*K),"source_view":n,"source_pixels":int(m.sum()),"measured_vertical_pixels":int(native_span),"hidden_depth_inferred":True}
