"""Generic V12 face contour and sectional nose controls on effective mesh arrays.

No reference image is read or fitted. Existing vertex indices, UV, skin and
morphs remain caller-owned. Controls produce compact C1/C2 position fields;
nose fields are XY-only because front imagery does not establish depth.
"""
import math
import numpy as np
from local_precision_v8 import compact,smooth

REGISTRY={}
def _reg(key,amp,unit,group,meaning):
    REGISTRY[key]={"id":key,"minimum":-amp,"maximum":amp,"default":0.,
                  "unit":unit,"group":group,"observable":"front_xy_candidate",
                  "meaning":meaning}
for s in ("L","R"):
    _reg(f"outline.{s}.jaw_width_m",.006,"m","outline","positive outward mandibular width")
    _reg(f"outline.{s}.jaw_angle_deg",9.,"deg","outline","positive lifts lateral jaw angle")
    _reg(f"outline.{s}.cheek_width_m",.006,"m","outline","positive cheekbone/lateral cheek width")
_reg("outline.chin.width_ratio",.24,"ratio","outline","additive anterior chin width")
_reg("outline.chin.height_m",.005,"m","outline","positive chin lengthening downward")
_reg("outline.chin.taper_ratio",.22,"ratio","outline","positive narrowing toward inferior tip")
_reg("outline.chin.curve_m",.003,"m","outline","positive lateral lower chin raised relative to tip")
_reg("nose12.ridge_taper_ratio",.22,"ratio","nose","positive narrower upper ridge and broader lower ridge")
_reg("nose12.tip_width_ratio",.22,"ratio","nose","additive nasal tip lobule width")
_reg("nose12.base_width_ratio",.22,"ratio","nose","additive inferior nasal base width")
_reg("nose12.base_y_m",.003,"m","nose","signed vertical lower nasal base position")
_reg("nose12.columella_width_ratio",.24,"ratio","nose","additive existing columella width")
for s in ("L","R"):
    _reg(f"nose12.{s}.ala_x_m",.002,"m","nose","positive outward local alar wing")
    _reg(f"nose12.{s}.ala_y_m",.0017,"m","nose","signed vertical local alar wing")
    _reg(f"nose12.{s}.nostril_aspect_ratio",.18,"ratio","nose","positive broadens existing nostril cross section and shortens its height")
    _reg(f"nose12.{s}.nostril_angle_deg",8.,"deg","nose","signed rotation of existing front nostril region")

def profile_values(profile):
    if not isinstance(profile,dict):raise ValueError("Profile must be dict")
    out={k:0. for k in REGISTRY}
    for k,v in profile.items():
        spec=REGISTRY.get(k)
        if not spec or isinstance(v,bool) or not isinstance(v,(float,int)) or not math.isfinite(v) or not spec["minimum"]<=v<=spec["maximum"]:
            raise ValueError("Invalid V12 face/nose entry: "+str(k))
        out[k]=float(v)
    return out

def outline_field(v,p):
    x,y,z=v.T;ax=abs(x)
    d=np.zeros_like(v,dtype=float)
    # The actual neck lies posterior/inferior to this anterior mandibular zone.
    # Use depth/y fade rather than moving a whole head or joint/body scale.
    front_jaw=smooth((z-.050)/.033)
    ear_guard=smooth((.078-ax)/.010)
    lateral=smooth((ax-.025)/.020)*ear_guard
    jaw_zone=compact((y-1.495)/.033)*front_jaw*lateral
    # Lateral cheek/zygoma, outside the eyelid and lip supports.
    front_cheek=smooth((z-.054)/.012)
    cheek_zone=compact((y-1.532)/.028)*smooth((ax-.041)/.015)*ear_guard*front_cheek
    for side,sign in (("L",1),("R",-1)):
        same=(x*sign>0)
        d[:,0]+=sign*p[f"outline.{side}.jaw_width_m"]*jaw_zone*same
        d[:,0]+=sign*p[f"outline.{side}.cheek_width_m"]*cheek_zone*same
        # Rotate the local ramus around anterior-inferior mandible, then fade
        # on the neck/border. Opposite hemiface and teeth do not participate.
        dx=sign*x-.034;dy=y-1.481
        a=np.deg2rad(p[f"outline.{side}.jaw_angle_deg"])
        c,s=np.cos(a),np.sin(a)
        d[:,0]+=sign*((c-1)*dx-s*dy)*jaw_zone*same
        d[:,1]+=(s*dx+(c-1)*dy)*jaw_zone*same
    # Anterior chin section: chin tip y≈1.465m in the neutral, lip floor
    # y≈1.49m, anterior neck much lower Z. The compact transition is zero
    # at the posterior neck and upper lip; no hidden dental translation.
    chiny=compact((y-1.470)/.019)
    chinx=smooth((.042-ax)/.019)
    chinz=smooth((z-.079)/.033)
    chin=chiny*chinx*chinz
    d[:,0]+=p["outline.chin.width_ratio"]*x*chin
    d[:,1]-=p["outline.chin.height_m"]*chin
    tipfade=smooth((1.481-y)/.015)
    d[:,0]-=p["outline.chin.taper_ratio"]*x*chin*tipfade
    d[:,1]+=p["outline.chin.curve_m"]*chin*smooth(ax/.023)*tipfade
    return d

def nose_field(v,p):
    x,y,z=v.T;ax=abs(x)
    d=np.zeros_like(v,dtype=float)
    front=smooth((z-.126)/.017)
    ridge=compact((y-1.554)/.022)*compact(x/.0145)
    taper=np.clip((1.553-y)/.022,-1,1)
    d[:,0]+=p["nose12.ridge_taper_ratio"]*x*ridge*taper*front
    tip=compact((y-1.533)/.012)*compact(x/.0125)
    d[:,0]+=p["nose12.tip_width_ratio"]*x*tip*front
    base=compact((y-1.525)/.010)*compact(x/.022)
    d[:,0]+=p["nose12.base_width_ratio"]*x*base*front
    d[:,1]+=p["nose12.base_y_m"]*base*front
    col=compact((y-1.523)/.006)*compact(x/.0045)
    d[:,0]+=p["nose12.columella_width_ratio"]*x*col*front
    for side,sign in (("L",1),("R",-1)):
        xx=sign*x
        ala=compact((xx-.011)/.009)*compact((y-1.529)/.010)
        d[:,0]+=sign*p[f"nose12.{side}.ala_x_m"]*ala*front
        d[:,1]+=p[f"nose12.{side}.ala_y_m"]*ala*front
        # Native nostril groove approximately x=±7mm,y=1.525m. Transform
        # existing local ring envelope about its own center; no cavity painting.
        dx=xx-.007;dy=y-1.525
        local=compact(dx/.0058)*compact(dy/.0065)*front
        aspect=p[f"nose12.{side}.nostril_aspect_ratio"]
        angle=np.deg2rad(p[f"nose12.{side}.nostril_angle_deg"])
        c,s=np.cos(angle),np.sin(angle)
        nx=dx*(1+aspect);ny=dy/(1+aspect)
        d[:,0]+=sign*(c*nx-s*ny-dx)*local
        d[:,1]+=(s*nx+c*ny-dy)*local
    return d

def fields(old,triangles,profile):
    """Return sparse mesh-name -> full XYZ displacement; omitted mesh is zero."""
    p=profile_values(profile)
    if not any(p.values()):return {}
    v=np.asarray(old["ContinuousBody"],float)
    d=outline_field(v,p)+nose_field(v,p)
    if not np.isfinite(d).all():raise ValueError("Invalid V12 face field")
    return {"ContinuousBody":d} if np.any(d) else {}

def _section(v,t,y):
    """Exact plane-triangle edge intersections for frontal contour traces."""
    q=v[t];points=[]
    for i,j in ((0,1),(1,2),(2,0)):
        a,b=q[:,i],q[:,j];den=b[:,1]-a[:,1]
        use=(abs(den)>1e-12)&((a[:,1]-y)*(b[:,1]-y)<=0)
        a,b,den=a[use],b[use],den[use]
        if len(a):points.append(a+(b-a)*((y-a[:,1])/den)[:,None])
    return np.concatenate(points) if points else np.empty((0,3))

def contour_traces(old,triangles):
    """Exact section candidates, excluding central neck/posterior ears.

    Returns sample landmarks in 3D; projected X/Y is observable. Z is existing
    anatomy only. These are not semantic image landmarks nor similarity scores.
    """
    v=np.asarray(old["ContinuousBody"]);t=triangles["ContinuousBody"]
    pts={}
    for y_mm in (1468,1475,1485,1495,1505,1515,1525,1535,1545,1555):
        q=_section(v,t,y_mm*.001)
        # Frontal face contour in front of neck and ear z range; no new
        # silhouette segmentation around an image or obsolete anchor file.
        q=q[q[:,2]>.066]
        for side,sign in (("L",1),("R",-1)):
            if len(q):pts[f"outline.{side}.y{y_mm}"]=q[np.argmax(sign*q[:,0])]
    x,y,z=v.T
    q=v[(abs(x)<.002)&(z>.103)&(y>1.448)&(y<1.490)]
    if len(q):pts["outline.chin.tip"]=q[np.argmin(q[:,1])]
    return pts

traces=contour_traces
