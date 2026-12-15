"""P595: shared source-bounded mandibular and lower hair regression.
Runs only inside the isolated Actions checkout after legacy adapters.
All geometry remains review-only; no identity or source substitution.
"""
from pathlib import Path
import ast, argparse
R=Path(__file__).resolve().parent
def change(s,a,b):
    assert s.count(a)==1,(a[:100],s.count(a))
    return s.replace(a,b,1)
def save(p,s):
    ast.parse(s);p.write_text(s)
q=argparse.ArgumentParser();q.add_argument("--character",choices=["altea","lucia"],required=True);a=q.parse_args()
head=R/("p562_head.py" if a.character=="altea" else "p516_assy.py")
hair=R/("p562_hair.py" if a.character=="altea" else "p527_carve.py")
s=head.read_text()
# Use observed neck recess rather than enforcing an invented minimum.
s=s.replace("neck_y=max(measured_neck,chin_y+.045*H)","neck_y=measured_neck")
# Fit the already reconstructed shared mesh, before splitting facial parts.
anchor='zq=np.linspace(-.88,-.37,2561)'
# P562 nests that anchor in its compatibility else; insert before the common
# native profile call in both versions, with the original zq kept intact.
s=change(s,'zl,ll,lr=native_profile("left_profile")','''# P595 dense sagittal regression in the jaw/under-chin band.
def p595_jaw_fit(vertices):
    v=vertices.copy(); base=v.copy()
    zl0,ll0,lr0=native_profile("left_profile")
    zr0,rl0,rr0=native_profile("right_profile")
    chin=float(profile["chin_xz"][1]) if profile and profile.get("chin_xz") else -H
    # Use actual registered jaw and neck rows, protecting the lower lip.
    zmin=max(float(zrow[0])+.025,chin-.18*H)
    zmax=min(float(zrow[-1])-.02,chin+.12*H)
    zz=np.linspace(zmin,zmax,144)
    left=np.interp(zz,zl0,ll0);right=-np.interp(zz,zr0,rr0)
    target=ndi.gaussian_filter1d((left+right)*.5,1.6)
    # Measure continuous triangle-edge crossings, not sparse vertex extrema.
    ee=np.unique(np.sort(np.concatenate([faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,3]],faces[:,[3,0]]]),axis=1),axis=0)
    ez=v[ee,2];good=(ez.max(1)>=zmin)&(ez.min(1)<=zmax)&(np.abs(ez[:,1]-ez[:,0])>1e-9)
    ee=ee[good];ez=ez[good]
    groups=[np.flatnonzero((ez.min(1)<=z)&(ez.max(1)>=z)) for z in zz]
    def contour(p):
        values=np.full(len(zz),np.nan)
        for i,ids in enumerate(groups):
            if len(ids):
                e=ee[ids];t=(zz[i]-ez[ids,0])/(ez[ids,1]-ez[ids,0])
                values[i]=np.min(p[e[:,0],1]+t*(p[e[:,1],1]-p[e[:,0],1]))
        ok=np.isfinite(values)
        if ok.sum()<len(zz)*.7: return None
        return np.interp(zz,zz[ok],values[ok])
    cur=contour(v)
    if cur is None:return v,{"status":"insufficient_mesh_rows","review_only":True}
    def score(c):
        return float(np.mean(abs(c-target)))
    history=[score(cur)]
    z=v[:,2];center=np.interp(z,zrow,xc);radius=np.maximum(np.interp(z,zrow,rx_clean),step)
    dx=np.abs(v[:,0]-center)/radius
    front=v[:,1]<np.interp(z,zrow,yc)
    wz=np.clip((z-zmin)/(.035*H),0,1)*np.clip((zmax-z)/(.035*H),0,1)
    w=wz*wz*(3-2*wz)*np.clip(1-(dx/.92)**2,0,1)**2*front
    # Smooth displacement over the common stock, preserve mesh topology and UV.
    for _ in range(10):
        delta=np.interp(z,zz,ndi.gaussian_filter1d(target-cur,2.5),left=0,right=0)*w
        best=None
        for gain in (.25,.5,.8):
            cand=v.copy();cand[:,1]=base[:,1]+np.clip(v[:,1]-base[:,1]+gain*delta,-.035*H,.035*H)
            c=contour(cand);err=score(c)
            # Do not sacrifice either independent side source to improve mean.
            if err<history[-1]-1e-7 and all(np.mean(abs(c-t))<=np.mean(abs(cur-t))+.0003 for t in (left,right)):
                if best is None or err<best[0]:best=(err,cand,c)
        if best is None:break
        err,v,cur=best;history.append(err)
    return v,{"status":"measured","samples":len(zz),"chin_z":chin,"mae_H_before":history[0]/H,"mae_H_after":history[-1]/H,"max_displacement_H":float(np.max(abs(v[:,1]-base[:,1]))/H),"accepted_steps":len(history)-1,"source_disagreement_H":float(np.mean(abs(left-right))/H),"review_only":True}
p,p595_jaw=p595_jaw_fit(p)
(O/"P595_jaw_mesh_audit.json").write_text(json.dumps(p595_jaw,indent=2))
print("P595_JAW",p595_jaw,flush=True)
zl,ll,lr=native_profile("left_profile")''')
save(head,s)
s=hair.read_text()
# Width-only registration can shorten/overshoot free ends. Fit both extents
# isotropically, limiting correction where independent source views disagree.
s=change(s,'    assert .00003<scale<.002,("registration scale unreasonable",n,scale)','''    if n in ("right","left","back","right_45","left_45","right_rear_45","left_rear_45"):
        width_scale=target_width/source_width
        height_scale=target_height/source_height
        scale=width_scale*float(np.clip((height_scale/max(width_scale,1e-9))**.5,.88,1.15))
    assert .00003<scale<.002,("registration scale unreasonable",n,scale)''')
# A local second-pass signed cut/restore uses independent exact masks.
s=change(s,'nape_audit=nape_finish(field,ax,occ,V,H,step)','''nape_audit=nape_finish(field,ax,occ,V,H,step)
def p595_lower_hair(stock,axes,cavity,views,H,pitch):
    ec=np.mean([eyeL,eyeR],axis=0)
    cx=float((lo[0]+hi[0])*.5);cy=float((lo[1]+hi[1])*.5)
    hw=float(hi[0]-lo[0])*.5
    xx,yy=np.meshgrid(axes[0],axes[1],indexing="ij")
    lateral=np.abs(xx-cx)>hw*.52
    rear=yy>cy+.035*H
    zones={"nape":{"removed":0,"restored":0},"side_left":{"removed":0,"restored":0},"side_right":{"removed":0,"restored":0}}
    candidates=("right","left","back","right_45","left_45","right_rear_45","left_rear_45")
    available=tuple(n for n in candidates if n in views)
    missing=tuple(n for n in candidates if n not in views)
    assert len(available)>=4 and "back" in available,(available,missing)
    assert any(n.startswith("right") for n in available) and any(n.startswith("left") for n in available)
    print("P595_AVAILABLE_HAIR_VIEWS",available,"missing",missing,flush=True)
    for k,z in enumerate(axes[2]):
        if z>ec[2]+.18*H or z<hi[2]-.98*H:continue
        slab=stock[:,:,k].copy()
        area=(rear|lateral)&~cavity[:,:,k]
        # Limit additions to the existing rooted surface neighborhood.
        near=area&(slab>-.012*H)&(slab<.028*H)
        ids=np.flatnonzero(near.ravel())
        if not len(ids):continue
        p=np.column_stack((xx.ravel()[ids],yy.ravel()[ids],np.full(len(ids),z)))
        yes=np.zeros(len(ids),np.int8);no=yes.copy()
        for name in available:
            v=views[name];sd=sample(v,"sdf",p)
            dep=depths(v,p);gap=dot3(p,v["d"])-dep
            radial=dot3(p-np.array([cx,cy,0.]),v["d"])
            visible=(radial>.035*H)&((dep<-1.5)|(gap>-.003))
            yes+=(visible&(sd>pitch)).astype(np.int8)
            no+=(visible&(sd<-2*pitch)).astype(np.int8)
        old=slab.ravel()[ids].copy()
        # No unsupported extrapolation and no change to crown or scalp.
        cut=(no>=2)&(yes==0)&(old>0)
        add=(yes>=2)&(no==0)&(old<=0)&(old>=-3*pitch)
        new=old.copy();new[cut]=-pitch*.65;new[add]=pitch*.35
        slab.ravel()[ids]=new
        stock[:,:,k]=slab
        for name,mask in (("nape",p[:,1]>cy+.035*H),("side_left",(p[:,1]<=cy+.035*H)&(p[:,0]<cx)),("side_right",(p[:,1]<=cy+.035*H)&(p[:,0]>=cx))):
            zones[name]["removed"]+=int(np.count_nonzero(cut&mask))
            zones[name]["restored"]+=int(np.count_nonzero(add&mask))
    return {"zones":zones,"source_views":len(available),"available_views":list(available),"missing_views":list(missing),"minimum_independent_support":2,"max_restore_distance":3*pitch,"cavity_protected":True,"review_only":True}
p595_hair=p595_lower_hair(field,ax,occ,V,H,step)
(O/"P595_lower_hair_audit.json").write_text(json.dumps(p595_hair,indent=2))
print("P595_LOWER_HAIR",p595_hair,flush=True)''')
save(hair,s)
print("P595_SHARED_REGRESSION_READY",a.character,flush=True)
