"""Generic anatomical R3 morph fields, sampled on a deterministically refined cage.
All dimensions are fractions of measured interpupillary distance; controls have
signed millimeter displacement, compact C1 support, and stable vertex indices.
"""
import numpy as np

def frame_fields(p, eyes, oral):
    p=np.asarray(p); eyes=np.asarray(eyes); m=eyes.mean(0); u=float(np.linalg.norm(eyes[0]-eyes[1]))
    if not .035<u<.085:raise ValueError("unexpected IPD")
    mouth=np.asarray(oral).mean(0)
    # Use actual skin, not a photograph. Select outer surface near normalized landmarks.
    def front(x,z,rx=.12,rz=.095):
        d=((p[:,0]-x)/(u*rx))**2+((p[:,2]-z)/(u*rz))**2
        ids=np.where((d<1.8)&(p[:,1]<m[1]-.003))[0]
        if not len(ids):raise ValueError(f"no anterior support at {x,z}")
        return p[ids[np.argmin(p[ids,1]+.006*d[ids])]].copy()
    def ear(s,y,z,ry=.13,rz=.13):
        d=((p[:,1]-y)/(ry*u))**2+((p[:,2]-z)/(rz*u))**2
        ids=np.where((d<1.8)&(s*p[:,0]>.85*u))[0]
        if not len(ids):raise ValueError(f"no auricle support at {s,y,z}")
        return p[ids[np.argmax(s*p[ids,0]-.006*d[ids])]].copy()
    fields={}
    def add(name,region,center,radii,direction,limit=1.5,accessories=()):
        centers=np.atleast_2d(center).astype(float)
        fields[name]={"region":region,"centers":centers,"radii":np.asarray(radii)*u,
                      "direction":np.array(direction,dtype=float),"limit":limit,"accessories":tuple(accessories)}
    frontvec=(0,-1,0);inward=(0,1,0);up=(0,0,1);down=(0,0,-1)
    for side,s in (("L",1),("R",-1)):
        e=eyes[np.argmax(s*eyes[:,0])]
        def a(name,z,x=0,rx=.12,rz=.09):return front(e[0]+s*x*u,e[2]+z*u,rx,rz)
        def eye(name,c,r,d,lim=1.25,access=()):
            add("eye_"+side+"_"+name,"eye",c,r,d,lim,access)
        eye("upper_lid_volume",a("u",.105),(.23,.16,.095),frontvec,.9,("Lashes_upper_"+side,))
        eye("upper_lid_open",a("u",.069),(.23,.18,.085),up,.9,("Lashes_upper_"+side,))
        eye("lower_lid_volume",a("l",-.074),(.24,.18,.085),frontvec,.9,("Lashes_lower_"+side,))
        eye("lower_lid_open",a("l",-.066),(.24,.18,.085),down,.9,("Lashes_lower_"+side,))
        eye("upper_lid_fold_depth",[a("f",.19,-.10),a("f",.205,.02),a("f",.16,.14)],(.12,.15,.066),inward,.85)
        eye("tear_bag_volume",[a("t",-.15,-.10),a("t",-.165,.02),a("t",-.13,.14)],(.13,.18,.085),frontvec,1.4)
        eye("tear_trough_depth",[a("t",-.21,-.19),a("t",-.245,-.08),a("t",-.252,.04)],(.115,.20,.078),inward,1.2)
        eye("inner_canthus",a("i",0,-.23),(.10,.15,.11),(-s,0,0),.8,("Lashes_upper_"+side,"Lashes_lower_"+side))
        eye("outer_canthus_lift",a("o",.01,.25),(.13,.18,.15),up,1.2,("Lashes_upper_"+side,"Lashes_lower_"+side))
        eye("lateral_orbit_depth",a("o",-.01,.37),(.20,.24,.24),inward,1.4)
        eye("brow_ridge_volume",a("b",.32,.04),(.31,.30,.17),frontvec,1.5,("Eyebrow_"+side,))
        # Nose surface with independently measured ala, tip shoulder and nostril sill.
        def n(x,z):return front(m[0]+s*x*u,m[2]+z*u,.10,.09)
        add("nose_"+side+"_wall_width","nose",n(.085,-.32),(.15,.22,.32),(s,0,0),1.4)
        add("nose_"+side+"_tip_shoulder","nose",n(.08,-.55),(.12,.18,.13),frontvec,1.1)
        add("nose_"+side+"_ala_width","nose",n(.19,-.62),(.13,.24,.15),(s,0,0),1.25)
        add("nose_"+side+"_ala_volume","nose",n(.19,-.62),(.13,.24,.15),frontvec,1.1)
        add("nose_"+side+"_nostril_sill","nose",n(.13,-.70),(.105,.18,.09),down,.75)
        # Lip and skin outside the oral cavity; body alone, not teeth or tongue.
        def lip(x,z,rx=.09,rz=.08):return front(mouth[0]+s*x*u,mouth[2]+z*u,rx,rz)
        add("mouth_"+side+"_cupid_peak","mouth",lip(.10,.13),(.115,.15,.10),up,.8)
        add("mouth_"+side+"_upper_vermilion","mouth",lip(.14,.095),(.16,.17,.078),frontvec,.95)
        add("mouth_"+side+"_lower_vermilion","mouth",lip(.13,-.075),(.17,.19,.095),frontvec,1.2)
        add("mouth_"+side+"_corner_height","mouth",lip(.29,.015),(.16,.22,.15),up,1.2)
        add("mouth_"+side+"_corner_width","mouth",lip(.29,.015),(.16,.22,.15),(s,0,0),1.3)
        add("mouth_"+side+"_philtral_column","mouth",lip(.075,.28),(.085,.18,.135),frontvec,.95)
        # Curving support follows measured skin from nasal wing to lateral lip.
        fold=[n(.28,-.64),front(s*.34*u,mouth[2]+.30*u,.11,.12),lip(.41,-.02,.11,.13)]
        add("crease_"+side+"_nasolabial_depth","crease",fold,(.115,.20,.19),inward,1.15)
        ridge=[n(.38,-.62),front(s*.45*u,mouth[2]+.27*u,.13,.14),lip(.51,-.06,.12,.14)]
        add("crease_"+side+"_nasolabial_ridge","crease",ridge,(.17,.22,.24),frontvec,1.2)
        add("crease_"+side+"_marionette","crease",[lip(.35,-.13),lip(.38,-.30)],(.11,.20,.16),inward,1.0)
        add("contour_"+side+"_malar_volume","contour",front(s*.67*u,m[2]-.40*u,.18,.18),(.32,.42,.30),frontvec,2.3)
        add("contour_"+side+"_cheek_hollow","contour",front(s*.76*u,mouth[2]+.23*u,.17,.18),(.32,.36,.32),inward,2.0)
        add("contour_"+side+"_jawline_width","contour",front(s*.69*u,mouth[2]-.31*u,.17,.20),(.38,.50,.37),(s,0,0),2.8)
        add("contour_"+side+"_jaw_angle","contour",front(s*.91*u,mouth[2]-.15*u,.17,.20),(.29,.46,.35),(s,0,0),2.0)
        add("contour_"+side+"_chin_width","contour",lip(.22,-.43,.13,.15),(.25,.32,.24),(s,0,0),1.8)
        # Ear positions from measured lateral extent, normalized in local yz coordinates.
        earpts=p[(s*p[:,0]>1.08*u)&(p[:,2]>m[2]-u)&(p[:,2]<m[2]+.65*u)]
        if len(earpts)<30:raise ValueError("ear samples missing")
        y0,y1=np.percentile(earpts[:,1],[5,95]);z0,z1=np.percentile(earpts[:,2],[3,97])
        def ep(y,z):return ear(s,y0+y*(y1-y0),z0+z*(z1-z0))
        def ea(name,c,r,d,lim=1.25):add("ear_"+side+"_"+name,"ear",c,r,d,lim)
        ea("helix_rim",[ep(.72,.85),ep(.92,.66),ep(.92,.42)],(.16,.13,.15),(s,0,0))
        ea("antihelix",[ep(.60,.67),ep(.66,.47)],(.125,.115,.15),(s,0,0),.95)
        ea("concha_depth",ep(.40,.43),(.14,.12,.16),(-s,0,0),1.1)
        ea("tragus",ep(.12,.43),(.13,.11,.13),(s,0,0),.9)
        ea("lobule_size",ep(.49,.10),(.17,.16,.15),down,1.5)
        ea("upper_height",ep(.50,.92),(.24,.24,.20),up,1.8)
        ea("protrusion",ep(.69,.52),(.34,.40,.52),(s,0,0),2.0)
    def cen(name,x,z,r,d,lim):add(name,"nose" if name.startswith("nose") else "mouth" if name.startswith("mouth") else "contour",front(x,z),r,d,lim)
    cen("nose_radix_depth",0,m[2]+.07*u,(.18,.24,.20),inward,1.25)
    cen("nose_dorsum_projection",0,m[2]-.35*u,(.18,.25,.32),frontvec,1.5)
    cen("nose_tip_projection",0,m[2]-.56*u,(.19,.25,.17),frontvec,1.5)
    cen("nose_columella_length",0,m[2]-.72*u,(.09,.18,.11),down,.85)
    cen("mouth_philtral_groove",0,mouth[2]+.25*u,(.085,.18,.15),inward,.9)
    cen("mouth_upper_lip_close",0,mouth[2]+.07*u,(.36,.20,.12),down,1.25)
    cen("mouth_lower_lip_close",0,mouth[2]-.075*u,(.36,.20,.12),up,1.25)
    cen("mouth_labiomental_crease",0,mouth[2]-.29*u,(.30,.22,.105),inward,1.1)
    cen("chin_projection",0,mouth[2]-.49*u,(.33,.36,.23),frontvec,2.0)
    cen("chin_height",0,mouth[2]-.49*u,(.40,.35,.27),down,2.0)
    return u,fields

def displacement(points,field,mm):
    p=np.asarray(points); weights=np.zeros(len(p))
    for c in field["centers"]:
        d=np.sum(((p-c)/field["radii"])**2,axis=1)
        weights=np.maximum(weights,np.maximum(0,1-d)**2)
    return weights[:,None]*field["direction"][None,:]*mm*.001

def oral_fields(points,name):
    """Independent accessory geometry; does not deform the eyeballs."""
    p=np.asarray(points);lo=p.min(0);hi=p.max(0);c=(lo+hi)/2
    rel=(p-c)/np.maximum((hi-lo)/2,1.e-6);x,y,z=rel.T
    if name=="Tongue":
        return {"tongue_width":np.column_stack((x,np.zeros(len(p)),np.zeros(len(p)))),
                "tongue_tip_extension":np.column_stack((x*0,-np.clip(-y,0,1)**2,z*0)),
                "tongue_tip_lift":np.column_stack((x*0,y*0,np.clip(-y,0,1)**2)),
                "tongue_dorsal_groove":np.column_stack((x*0,y*0,-np.exp(-(x/.28)**2)*np.clip(z,0,1))),
                "tongue_bulk":rel}
    lab="upper" if name=="UpperTeeth" else "lower"
    return {f"teeth_{lab}_arch_width":np.column_stack((x,y*0,z*0)),
            f"teeth_{lab}_arch_depth":np.column_stack((x*0,y,z*0)),
            f"teeth_{lab}_height":np.column_stack((x*0,y*0,z)),
            f"teeth_{lab}_setback":np.tile((0,1,0),(len(p),1))}
