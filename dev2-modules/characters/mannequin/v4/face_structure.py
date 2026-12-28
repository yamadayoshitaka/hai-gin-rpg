"""Optional V4 face-cage controls for the pinned CC0 MakeHuman base topology.

All transforms act on the original continuous skin cage, before rigging and
export. The eyeball stays spherical and independent of palpebral aperture.
No reference pixels are transferred to geometry or textures.
"""
import numpy as np

# Skin-side eyelid edge anchors verified against the pinned base.obj and its
# eyelash root strips (not the free tips). Inner -> outer, on each side.
RIM_IDS = {
    "L": {"upper": [13363,13364,7767,7766,7765,7748,7747,7749,7750,7751,7752,7753,7754],
          "lower": [13361,7771,11717,7763,7762,7761,7760,7759,7758,7757,11716,7756]},
    "R": {"upper": [6767,6768,1075,1074,1073,1056,1055,1057,1058,1059,1060,1061,1062],
          "lower": [6765,1079,5102,1071,1070,1069,1068,1067,1066,1065,5101,1064]}
}
EYE_SCHEMA = {"width": (.85,1.18,1.),"upper_open": (.55,1.25,1.),
              "lower_open": (.55,1.25,1.),"outer_tilt": (-.10,.10,0.),
              "crease_depth": (-.02,.02,0.),
              "inner_tip": (-.35,.35,0.),"outer_tip": (-.35,.35,0.),
              "upper_curve": (-.30,.30,0.),"lower_curve": (-.30,.30,0.)}
LOWER_SCHEMA = {"chin_length": (.72,1.20,1.),"jaw_width": (.82,1.14,1.)}
MOUTH_SCHEMA = {"corner_L":(-.25,.25,0.),"corner_R":(-.25,.25,0.),
                "upper_curve":(-.25,.25,0.),"lower_curve":(-.25,.25,0.)}
NOSE_SCHEMA = {"bridge_width":(-.25,.25,0.),"tip_height":(-.15,.15,0.),
               "ala_width":(-.25,.25,0.)}
SCHEMA = {"eye_L": EYE_SCHEMA,"eye_R": EYE_SCHEMA,"lower_face": LOWER_SCHEMA,
          "mouth":MOUTH_SCHEMA,"nose":NOSE_SCHEMA}

def validate(config):
    if set(config)-set(SCHEMA):
        raise ValueError("Unknown face_structure region")
    result={}
    for region,schema in SCHEMA.items():
        inp=config.get(region,{})
        if set(inp)-set(schema):raise ValueError("Unknown face_structure control: "+region)
        result[region]={}
        for key,(lo,hi,default) in schema.items():
            val=float(inp.get(key,default))
            if not np.isfinite(val) or not lo<=val<=hi:raise ValueError("face_structure: "+region+"."+key)
            result[region][key]=val
    return result

def smooth(x):
    q=np.clip(x,0.,1.)
    return q*q*(3.-2.*q)

def fade(distance, core, outer):
    return 1.-smooth((distance-core)/(outer-core))

def rim(world,side,upper):
    return world[np.asarray(RIM_IDS[side]["upper" if upper else "lower"],dtype=int)]

def deform(world,body_ids,config):
    """Smooth local mesh cage; return world copy with original index ordering.
    Units: scale ratios; tilt and crease depth are fractions of eye-center
    separation. Deformation fades outside the facial regions. Bones and eyeball
    proxy are later generated from an unchanged source, not squeezed.
    """
    cfg=validate(config)
    body_ids=np.asarray(body_ids,dtype=int)
    if not set(sum([sum(list(s.values()),[]) for s in RIM_IDS.values()],[])).issubset(set(body_ids)):
        raise ValueError("Pinned eyelid topology mismatch")
    old=np.asarray(world,dtype=float)
    result=old.copy()
    eye_centers=[]
    for side,sign in (("L",1),("R",-1)):
        up,lo=rim(old,side,True),rim(old,side,False)
        inner=(up[0]+lo[0])*.5;outer=(up[-1]+lo[-1])*.5
        eye_centers.append((inner+outer)*.5)
        p=cfg["eye_"+side]
        width=abs(outer[0]-inner[0]);cx=(inner[0]+outer[0])*.5
        if not .012<width<.050:raise ValueError("Unexpected eyelid width")
        half=width*.5
        x,y,z=old.T
        u=sign*(x-cx)/half
        line=inner[2]+(outer[2]-inner[2])*np.clip((u+1)/2,0,1)
        dz=z-line
        # Full-strength at the lid; smoothly vanishes in orbit, cheek, bridge.
        depth=np.maximum(0.,y-max(up[:,1].max(),lo[:,1].max()))
        support=fade(abs(u),1.04,1.80)*fade(abs(dz),half*.48,half*1.7)*fade(depth,.003,.038)
        # Keep eyelid deformation on the same side of the nose.
        support*=smooth(sign*x/(half*.75))
        ipd=2*abs(cx)
        height_factor=np.where(dz>=0,p["upper_open"],p["lower_open"])
        result[:,0]+=(x-cx)*(p["width"]-1)*support
        result[:,2]+=(dz*(height_factor-1)+p["outer_tilt"]*ipd*.5*u)*support
        # Independent canthus taper and lid curvature; compact support prevents
        # displacement outside the local orbit and preserves the opposite eye.
        local=fade(abs(u),1.0,1.28)*fade(abs(dz),half*.38,half*.95)*fade(depth,.002,.018)
        local*=smooth(sign*x/(half*.75))
        inner_tip=np.maximum(0.,1.-abs(u+1.)/.55)**2
        outer_tip=np.maximum(0.,1.-abs(u-1.)/.55)**2
        result[:,2]+=dz*(p["inner_tip"]*inner_tip+p["outer_tip"]*outer_tip)*local
        arch=np.maximum(0.,1.-u*u)**2
        result[:,2]+=dz*np.where(dz>=0,p["upper_curve"],p["lower_curve"])*arch*local
        # Shape the fold above the upper lid without moving the iris or lid line.
        crease=np.exp(-((dz-half*.72)/(half*.25))**2)*np.maximum(0.,1-u*u)
        result[:,1]+=p["crease_depth"]*ipd*crease*support
    ipd=float(abs(eye_centers[0][0]-eye_centers[1][0]))
    ez=float(np.mean([p[2] for p in eye_centers]))
    p=cfg["lower_face"]
    x,y,z=old.T
    # Lower jaw visual contour: mouth plane -> chin; fade to unaffected neck
    # and posterior skull. Fractions use anatomical eye separation, not image.
    mouth_z=ez-1.12*ipd
    distance=np.maximum(0.,mouth_z-z)
    # At 0.75 IPD below mouth the chin gets maximum vertical adjustment.
    neck_fade=fade(distance,.80*ipd,1.55*ipd)
    front=smooth((-y-.040)/.055)
    effect=neck_fade*front
    result[:,2]+=distance*(1-p["chin_length"])*effect
    result[:,0]+=x*(p["jaw_width"]-1)*smooth(distance/(.42*ipd))*effect*fade(abs(x),.85*ipd,1.5*ipd)
    # Conservative compact anatomical supports. These are provisional cage
    # controls, not calibrated lip/nose landmarks; real mesh QA is mandatory.
    mouth_center=ez-1.12*ipd
    u=x/(.40*ipd); v=(z-mouth_center)/ipd
    mouth_support=fade(abs(u),.95,1.35)*fade(abs(v),.12,.25)*front
    m=cfg["mouth"]
    left=np.maximum(0.,1.-abs(u-1.)/.55)**2
    right=np.maximum(0.,1.-abs(u+1.)/.55)**2
    # Corner elevation is an absolute local displacement: multiplying by
    # (z-mouth_center) would make the actual mouth corner nearly inert.
    result[:,2]+=ipd*.035*(m["corner_L"]*left+m["corner_R"]*right)*mouth_support
    result[:,2]+=(z-mouth_center)*np.where(v>=0,m["upper_curve"],m["lower_curve"])*np.maximum(0.,1-u*u)**2*mouth_support
    n=cfg["nose"]
    nz=(z-ez)/ipd
    nose_support=fade(abs(x),.13*ipd,.23*ipd)*fade(abs(nz+.38),.25,.48)*front
    # No nose displacement inside the mouth support or eyelid rim region.
    nose_support*=1.-fade(abs(v),.25,.35)
    bridge=fade(abs(nz+.12),.10,.28)
    ala=fade(abs(nz+.65),.08,.22)
    result[:,0]+=x*(n["bridge_width"]*bridge+n["ala_width"]*ala)*nose_support
    result[:,2]+=ipd*n["tip_height"]*.15*ala*nose_support
    # The pinned OBJ includes helper/eyelash/oral vertices. Never deform
    # non-skin source vertices implicitly: accessories need explicit binding.
    skin_mask=np.zeros(len(old),dtype=bool)
    if body_ids.ndim!=1 or np.any(body_ids<0) or np.any(body_ids>=len(old)):
        raise ValueError("Invalid body vertex indices")
    skin_mask[body_ids]=True
    result[~skin_mask]=old[~skin_mask]
    if not np.isfinite(result).all():raise ValueError("Nonfinite face cage")
    return result

def audit_local_controls(world, body_ids, protected_regions, tolerance=1e-8):
    """Measure single-control displacement against explicitly supplied vertex masks.
    Masks must be authored from the pinned topology, not inferred from the
    deformation itself. Missing masks cannot establish independence.
    """
    neutral=deform(world,body_ids,{})
    report={}
    for region, controls in SCHEMA.items():
        if region not in protected_regions or not protected_regions[region]:
            raise ValueError("Missing protected vertex regions for "+region)
        for key,(lo,hi,default) in controls.items():
            trials=[]
            for value in (lo,hi):
                changed=deform(world,body_ids,{region:{key:value}})
                displacement=np.linalg.norm(changed-neutral,axis=1)
                leaks={}
                for name,ids in protected_regions[region].items():
                    ids=np.asarray(ids,dtype=int)
                    if not len(ids) or ids.min()<0 or ids.max()>=len(neutral):
                        raise ValueError("Invalid protected mask "+name)
                    leaks[name]=float(displacement[ids].max())
                peak=float(displacement.max())
                trials.append({"value":value,"peak_m":peak,"protected_peak_m":leaks,
                               "pass":peak>tolerance and all(v<=tolerance for v in leaks.values())})
            report[region+"."+key]=trials
    return {"controls":report,"pass":all(t["pass"] for ts in report.values() for t in ts)}

def transfer_attachment_delta(neutral, deformed, attachment, anchor_ids, weights):
    """Transfer skin displacement to independently bound lash/brow roots.
    Anchor IDs and normalized interpolation weights are fixed at bind time.
    Never rebind to nearest vertices after deformation.
    """
    neutral=np.asarray(neutral,dtype=float)
    deformed=np.asarray(deformed,dtype=float)
    attachment=np.asarray(attachment,dtype=float)
    ids=np.asarray(anchor_ids)
    w=np.asarray(weights,dtype=float)
    if neutral.shape!=deformed.shape or neutral.ndim!=2 or neutral.shape[1]!=3:
        raise ValueError("Invalid skin topology")
    if attachment.ndim!=2 or attachment.shape[1]!=3 or ids.ndim!=2 or ids.shape!=w.shape or ids.shape[0]!=len(attachment) or ids.shape[1]==0:
        raise ValueError("Invalid attachment binding")
    if not np.issubdtype(ids.dtype,np.integer) or np.any(ids<0) or np.any(ids>=len(neutral)):
        raise ValueError("Invalid anchor indices")
    if not np.isfinite(w).all() or np.any(w<0) or not np.allclose(w.sum(axis=1),1.,atol=1e-7,rtol=0):
        raise ValueError("Invalid attachment weights")
    result=attachment+np.sum((deformed-neutral)[ids]*w[:,:,None],axis=1)
    if not np.isfinite(result).all():
        raise ValueError("Invalid attachment displacement")
    return result

def metrics(world):
    out={}
    for side in RIM_IDS:
        up,lo=rim(world,side,True),rim(world,side,False)
        width=float(abs(up[-1,0]-up[0,0]))
        mid=(up[0,0]+up[-1,0])*.5
        def at(points):
            order=np.argsort(points[:,0])
            return float(np.interp(mid,points[order,0],points[order,2]))
        gap=at(up)-at(lo)
        out[side]={"rim_width_m":width,"center_gap_m":gap,"aspect":gap/width,
                   "outer_minus_inner_z_m":float((up[-1,2]+lo[-1,2]-up[0,2]-lo[0,2])*.5)}
        if not .0025<gap<.024:raise ValueError("Eyelid opening outside safe neutral range")
    return out
