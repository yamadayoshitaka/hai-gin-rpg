"""V10 neutral formative correction of connected canthal and labial surface.
No portrait pixels. Eye aperture and lip seam measured on actual triangles.
Construct separate upper/lower target curves, invertible vertical section maps,
and anatomical lid/lip depth sections; retain original indexed topology, UV,
skin, and all old targets. This is a reversible corrective morph, not a new
retopology or formal quality approval.
"""
import argparse,json,math
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter1d
from local_mannequin_v5 import Model,effective
from anatomical_precision_v4 import aperture,front_z,reframe
from semantic_face_v6 import check,smooth
from dental_surface_v4 import probe
from check_oral_r10 import inspect_meshes
from dense_face_controls_v4 import append_sparse_delta
from numeric_core import pack
from complete_face_controls import digest
from audit_glb import audit
NAME='V10_NEUTRAL_EYE_LIP_SECTION'
REGISTRY={
    'eye_left_section':(0.,1.,1.),'eye_right_section':(0.,1.,1.),
    'lip_contact_section':(0.,1.,1.),'lip_shape_section':(0.,1.,1.),
}
def section_map(y,lo,hi,newlo,newhi,spread_upper,spread_lower):
    """Monotone piecewise vertical section transform. Exterior anchors fixed.
    Positive gap is retained; active gap segment uses actual extent, no sign flip.
    Smooth falloff at outer anchors. At the two rim points displacement exact.
    """
    if np.any(hi<=lo) or np.any(newhi<=newlo):raise ValueError('inverted vertical section')
    res=np.where(y>=hi,(newhi-hi)*np.maximum(1.-(y-hi)/spread_upper,0.)**2,
      np.where(y<=lo,(newlo-lo)*np.maximum(1.-(lo-y)/spread_lower,0.)**2,
        newlo+(newhi-newlo)*(y-lo)/(hi-lo)-y))
    return res

def eye_section(v,ap,side,amount):
    x,y,z=v.T;xx,lo,hi=ap
    starts=xx[0];span=np.ptp(xx)
    t=(x-starts)/span;u=np.clip(t,0,1);r=u if side=='L' else (1-u)
    l=np.interp(x,xx,lo);h=np.interp(x,xx,hi)
    mid=.5*(l+h);half=.5*np.maximum(h-l,.00009)
    l,h=mid-half,mid+half
    endpoints=(float((lo[0]+hi[0])/2),float((lo[-1]+hi[-1])/2))
    # Independently sculpt upper/lower arcs, offset peak toward the inner/outer
    # thirds. This avoids the old long horizontal plateau and blunt canthi.
    arch=np.sin(np.pi*r)**1.18
    c=endpoints[0]+(endpoints[1]-endpoints[0])*u
    desired_hi=c+.00485*arch*(1.+.22*(.5-r))
    desired_lo=c-.00330*np.sin(np.pi*r)**1.27*(1.+.13*(r-.5))
    # Keep finite terminal contacts; preserve edge position and converge near end.
    desired_hi=np.maximum(desired_hi,c+.00007)
    desired_lo=np.minimum(desired_lo,c-.00007)
    targetmid=(desired_hi+desired_lo)*.5
    # Retain at least 52% of the local section gap to avoid collapsing
    # tiny connected canthal bridge triangles.
    want_half=np.maximum((desired_hi-desired_lo)*.5,.52*half)
    desired_hi=targetmid+want_half;desired_lo=targetmid-want_half
    a=amount
    newlo=l+a*(desired_lo-l);newhi=h+a*(desired_hi-h)
    across=smooth((t+.15)/.15)*smooth((1.15-t)/.15)
    front=smooth((z-.110)/.011)
    side_mask=x>0 if side=='L' else x<0
    dy=section_map(y,l,h,newlo,newhi,.010,.009)*across*front*side_mask
    yp=y+dy
    # Recessed upper sulcus and lower tear trough, raised rims and tarsal roll;
    # each in local vertical sections referenced to the measured aperture.
    up=yp-newhi;down=newlo-yp
    shape=np.sin(np.pi*r)**.70*across*front*side_mask
    # Lens-shaped folds, not changes to iris or eyeball size.
    ridge=.00065*np.exp(-((up-.0008)/.0009)**2)
    crease=-.00066*np.exp(-((up-.0032)/.0010)**2)
    tarsal=.00048*np.exp(-((up-.0049)/.00165)**2)
    lower_rim=.00048*np.exp(-((down-.00075)/.0009)**2)
    tearbag=.00058*np.exp(-((down-.0024)/.00145)**2)
    trough=-.00035*np.exp(-((down-.0050)/.00165)**2)
    dz=a*shape*(ridge+crease+tarsal+lower_rim+tearbag+trough)
    # Restrict depth section (Gaussian tails are cut off to exact zeros).
    dz=np.where((abs(yp-mid)<.0105)&(abs(t-.5)<.65),dz,0.)
    return np.column_stack((np.zeros_like(x),dy,dz))

def mouth_opening(v,t):
    # 0.05mm vertical sampling, 0.2mm horizontal: enough to detect the
    # previously ~1mm oral opening at the commissures.
    xx=np.linspace(-.024,.024,241);yy=np.linspace(1.491,1.506,301)
    xy=np.stack(np.meshgrid(xx,yy),-1).reshape(-1,2)
    zz=front_z(v,t,xy).reshape(len(yy),len(xx))
    gap=zz<.105
    cols=np.flatnonzero(gap.any(0))
    if len(cols)<15:raise ValueError('Mouth opening unresolved or already closed')
    l=np.array([yy[np.flatnonzero(gap[:,i])[0]] for i in cols]);h=np.array([yy[np.flatnonzero(gap[:,i])[-1]] for i in cols])
    # ray centres represent bins; extend half a bin, then smooth measurement
    step=yy[1]-yy[0];l=gaussian_filter1d(l-step*.5,.68);h=gaussian_filter1d(h+step*.5,.68)
    return xx[cols],l,h,xx,yy,zz,gap

def mouth_section(v,ap,contact,shape):
    x,y,z=v.T;xx,ll,hh,*_=ap
    l=np.interp(x,xx,ll);h=np.interp(x,xx,hh);mid=(l+h)/2;half=(h-l)/2
    center=float(np.interp(0,xx,(ll+hh)/2))
    r=np.clip(np.abs(x)/max(abs(xx[0]),abs(xx[-1])),0,1)
    half=np.maximum(half,.000035);l=mid-half;h=mid+half
    # Relaxed labial contact curve: shallow central dip, bow and gently lifted
    # corners. Width is preserved. Positive narrow residual gap prevents overlap
    # of the upper/lower rims, unlike scaling them onto one line.
    # Stronger central contact retains >=20% of the measured gap at the
    # vulnerable commissure bridge, smoothly blending from the interior.
    targetmid=center+.00042*np.sin(np.pi*r)+.00050*r**3
    targethalf=np.minimum(np.maximum((.04+.16*smooth((r-.87)/.11))*half,.000009+(1-r)*.000010),half)
    newmid=mid+contact*(targetmid-mid);newhalf=half-contact*(half-targethalf)
    newlo=newmid-newhalf;newhi=newmid+newhalf
    # Support ends softly outside physical commissure, no cheek or chin motion.
    outside=np.maximum(np.maximum(xx[0]-x,x-xx[-1]),0)
    across=1.-smooth(outside/.0050)
    front=smooth((z-.110)/.020)
    dy=section_map(y,l,h,newlo,newhi,.0105,.0105)*across*front
    yp=y+dy;relative=yp-newmid
    # Different cross-sections for upper and lower vermilion, shaped by width
    # and a Cupid-bow curve, rather than simple extrusion/scaling of the mouth.
    belly=np.maximum(1.-r*r,0.)**.8
    cupid=.0045+.00125*np.exp(-((r-.30)/.22)**2)-.0010*np.exp(-(r/.15)**2)
    upper_bound=cupid*belly+.00035
    lower_bound=.0067*belly+.00025
    top_break=-.00080*np.exp(-((relative-upper_bound)/.0013)**2)
    top_roll=.00075*np.exp(-((relative-upper_bound*.48)/.0018)**2)
    lower_break=-.00067*np.exp(-((relative+lower_bound)/.00135)**2)
    lower_roll=.00048*np.exp(-((relative+lower_bound*.48)/.0017)**2)
    # Counter the old puffed outer lip projection: support shrinks toward corners.
    taper=-.00055*np.exp(-((relative)/.0034)**2)*r**2
    dep=shape*front*across*belly*(top_break+top_roll+lower_break+lower_roll+taper)
    dep=np.where(np.abs(relative)<.012,dep,0.)
    return np.column_stack((np.zeros_like(x),dy,dep))

def lash_attachment(v,body,bt,eye,et,old_ap,new_ap,upper):
    q=v.reshape(-1,6,4,3);old=q.mean(2);roots=old[:,0];x,lo,hi=new_ap
    ox=old_ap[0]
    # Respect each follicle's original longitudinal distribution and reproject
    # its root and cross-section on adjoining real skin.
    u=np.clip((roots[:,0]-ox[0])/np.ptp(ox),0,1)
    xx=x[0]+.00016+u*(np.ptp(x)-.00032)
    yy=np.interp(xx,x,hi if upper else lo);sgn=1 if upper else -1
    offsets=np.linspace(.00008,.00135,31)
    sample=np.stack([np.broadcast_to(xx[:,None],(len(xx),len(offsets))),yy[:,None]+sgn*offsets],-1)
    bz=front_z(body,bt,sample.reshape(-1,2)).reshape(sample.shape[:2]);ez=front_z(eye,et,sample.reshape(-1,2)).reshape(sample.shape[:2])
    good=(bz>eye[:,2].mean())&(bz>ez+.000025)
    if not good.any(1).all():raise ValueError('Unresolved lash attachment on actual skin')
    ix=good.argmax(1);root=np.column_stack([xx,sample[np.arange(len(xx)),ix,1],bz[np.arange(len(xx)),ix]-.000025])
    delta=old-roots[:,None,:]
    new=root[:,None]+delta
    # Curl only the free fiber, keeping follicle on the lid surface.
    tt=np.linspace(0,1,6);arc=tt**2
    edge=(u-.5)*2
    new[:,:,0]+=edge[:,None]*arc[None,:]*(.0006 if upper else .00020)
    new[:,:,1]+=sgn*arc[None,:]*(.00040 if upper else .00012)*(1-.45*np.abs(edge[:,None]))
    zskin=front_z(body,bt,new.reshape(-1,3)[:,:2]).reshape(new.shape[:2])
    zskin=np.where(zskin>eye[:,2].mean(),zskin,-np.inf)
    needed=np.maximum(0,zskin[:,1:]+.00008-new[:,1:,2])
    rise=np.concatenate([np.zeros((len(old),1)),np.maximum.accumulate(needed,axis=1)],axis=1)
    rise[:,1:-1]=np.maximum(rise[:,1:-1],.5*(rise[:,1:-1]+rise[:,2:]))
    if rise.max()>.004:raise ValueError('Excessive lash clearance displacement')
    new[:,:,2]+=rise
    out=reframe(q,new).reshape(v.shape)
    zs=front_z(body,bt,new.reshape(-1,3)[:,:2]).reshape(new.shape[:2])
    vis=np.mean(new[:,1:,2]>=zs[:,1:])
    return out,{'strand_count':len(q),'follicle_max_shift_mm':float(np.linalg.norm(root-roots,axis=1).max()*1000),
      'max_z_clearance_correction_mm':float(rise.max()*1000),'nonroot_front_visible_fraction':float(vis)}

def oral_visibility(body,bt,old,m,grid):
    xx,yy=grid
    xy=np.stack(np.meshgrid(xx,yy),-1).reshape(-1,2)
    zz=front_z(body,bt,xy)
    # Rasterize all real teeth together, no tooth-hiding opacity or appearance.
    vs=[];ts=[];offset=0
    for n,w in old.items():
        if '_Tooth_' in n:
            vs.append(w);ts.append(m.t[n]+offset);offset+=len(w)
    tz=front_z(np.concatenate(vs),np.concatenate(ts),xy)
    visible=np.isfinite(tz)&(tz>zz+.00005)
    gap=zz<.105
    pixel_area=float((xx[1]-xx[0])*(yy[1]-yy[0])*1e6)
    return {'front_visible_tooth_sample_count':int(visible.sum()),
      'front_visible_tooth_area_mm2':float(visible.sum()*pixel_area),
      'oral_opening_sample_count':int(gap.sum()),'oral_opening_area_mm2':float(gap.sum()*pixel_area),
      'sampling_pitch_mm':[float((xx[1]-xx[0])*1000),float((yy[1]-yy[0])*1000)]}

def eye_metrics(ap):
    x,l,h=ap;t=(x-x[0])/np.ptp(x)
    return {'width_mm':float(np.ptp(x)*1000),'max_height_mm':float((h-l).max()*1000),
      'left_end_band_mm':float((h-l)[(t>.08)&(t<.22)].mean()*1000),
      'right_end_band_mm':float((h-l)[(t>.78)&(t<.92)].mean()*1000),
      'area_mm2':float(np.trapezoid(h-l,x)*1e6)}
def run(source,output,report,profile=None):
    if Path(output).exists() or Path(report).exists():raise ValueError('Fresh paths required')
    p={k:d for k,(lo,hi,d) in REGISTRY.items()}
    if profile:
        for k,v in profile.items():
            lo,hi,_=REGISTRY[k]
            if isinstance(v,bool) or not math.isfinite(v) or not lo<=v<=hi:raise ValueError(k)
            p[k]=v
    m=Model(source);old={n:effective(m,n) for n in m.mesh};body=old['ContinuousBody'];bt=m.t['ContinuousBody']
    aps={s:aperture(body,bt,old['Eyeball_'+s],m.t['Eyeball_'+s]) for s in ('L','R')}
    mouth=mouth_opening(body,bt);before=oral_visibility(body,bt,old,m,mouth[3:5])
    d=sum((eye_section(body,aps[s],s,p['eye_'+('left' if s=='L' else 'right')+'_section']) for s in ('L','R')),np.zeros_like(body))
    d+=mouth_section(body,mouth,p['lip_contact_section'],p['lip_shape_section'])
    ds={'ContinuousBody':d}
    newbody=body+d
    checks={'ContinuousBody':check('ContinuousBody',body,newbody,bt)}
    aps2={s:aperture(newbody,bt,old['Eyeball_'+s],m.t['Eyeball_'+s]) for s in ('L','R')}
    after=oral_visibility(newbody,bt,old,m,mouth[3:5])
    get=lambda n:(newbody if n=='ContinuousBody' else old[n],m.t[n])
    oral=inspect_meshes(get,m.mesh);exact,holes=probe(get,m.mesh)
    if oral or exact or holes:raise ValueError('Oral exterior violation '+str((oral,exact,holes)))
    lash={}
    for n,w in old.items():
        if not n.startswith('Lashes_'):continue
        s=n[-1];amount=p['eye_'+('left' if s=='L' else 'right')+'_section']
        if not amount:continue
        q,rr=lash_attachment(w,newbody,bt,old['Eyeball_'+s],m.t['Eyeball_'+s],aps[s],aps2[s],n.startswith('Lashes_upper'))
        ds[n]=q-w
        checks[n]=check(n,w,q,m.t[n]);lash[n]=rr
    buf=bytearray(m.b)
    for n,delta in ds.items():
        if not np.max(np.abs(delta))>1e-10:continue
        mesh=m.mesh[n]
        if NAME in mesh.get('extras',{}).get('targetNames',[]):raise ValueError('Corrective profile already applied')
        append_sparse_delta(m.d,buf,mesh,NAME,delta);mesh['weights'][-1]=1.
    m.d['extras']['v10_eye_lip_section']={'profile':p,'registry':REGISTRY,'approved':False,
      'geometry':'connected local boundary and cross-section corrective target; not retopology','reference_images_used':False}
    pack(m.d,buf,output);a=audit(output)
    if a['errors']:raise ValueError(str(a['errors']))
    r={'source_sha256':digest(source),'output_sha256':digest(output),'profile':p,'checks':checks,
      'eyes':{s:{'before':eye_metrics(aps[s]),'after':eye_metrics(aps2[s])} for s in ('L','R')},
      'oral_visibility':{'before':before,'after':after},'oral_exterior':{'coarse':oral,'exact':exact,'unresolved_rays':holes},
      'lash_attachment':lash,'structure':a,'approved':False,'reference_images_used':False,
      'limitations':['No retopology; old indexed topology and morph definitions retained.','Front sampled aperture/exposure, not complete self-intersection or animated lip-contact proof.','No resemblance metric.']}
    Path(report).write_text(json.dumps(r,indent=2));return r
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('source','output','report'):p.add_argument(k)
    p.add_argument('--profile',type=Path)
    a=p.parse_args()
    print(json.dumps(run(a.source,a.output,a.report,json.loads(a.profile.read_text()) if a.profile else None),indent=2))
