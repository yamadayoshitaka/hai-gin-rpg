"""Head-relative anatomical measurement in Blender world units.
Ear contours are geometric candidates; hairline and nape anchors inferred
from measured skin and brow landmarks, not observed bald-head hairlines.
"""
import numpy as np
from scipy import ndimage as ndi
from mathutils import Vector

def measure(head,tree,faceparts,dg):
    lo=head.min(0);hi=head.max(0);H=float(hi[2]-lo[2]);C=(lo+hi)/2
    z=(head[:,2]-lo[2])/H
    def cast(p,d):
        hit,_,_,_=tree.ray_cast(Vector(p),Vector(d),4*H)
        return None if hit is None else np.asarray(hit,float)
    def line_rear(zz):
        return cast([C[0],hi[1]+H,zz],[0,-1,0])
    ear={}
    for sign in (-1,1):
        x=sign*(head[:,0]-C[0])
        base=np.quantile(x[(z>.64)&(z<.76)],.99)
        q=head[(z>.36)&(z<.66)&(x>base+.009*H)&(head[:,1]>C[1]-.15*H)]
        if len(q)<50:raise ValueError("ear protrusion not identifiable on current skin")
        med=np.median(q,axis=0)
        q=q[abs(q[:,1]-med[1])<.085*H]
        low,high=np.quantile(q,[.015,.985],axis=0)
        # actual surface samples on side projection, not preset positions
        contour=[]
        for zz in np.linspace(low[2],high[2],65):
            sliceq=q[abs(q[:,2]-zz)<.007*H]
            if len(sliceq)<4:continue
            for yy in np.quantile(sliceq[:,1],[.03,.97]):
                p=cast([C[0]+sign*H,yy,zz],[-sign,0,0])
                if p is not None:contour.append(p.tolist())
        if len(contour)<30:raise ValueError("ear contour insufficient")
        # Perimeter attachment candidates on skin at adjacent positions.
        root=[]
        for a in np.linspace(0,2*np.pi,96,endpoint=False):
            yy=(low[1]+high[1])/2+(high[1]-low[1])*.63*np.cos(a)
            zz=(low[2]+high[2])/2+(high[2]-low[2])*.60*np.sin(a)
            p=cast([C[0]+sign*H,yy,zz],[-sign,0,0])
            if p is not None:root.append(p.tolist())
        ear[str(sign)]={"sign":sign,"bbox_low":low.tolist(),"bbox_high":high.tolist(),"center":np.median(q,axis=0).tolist(),"surface_outline":contour,"attachment_candidates":root,"protruding_vertices":len(q),"cranial_side_baseline":float(base)}
    # Measure rear centre and transverse skin sections through the neck.
    zz=np.linspace(lo[2]+.18*H,lo[2]+.65*H,190)
    rear=np.array([p for z0 in zz if (p:=line_rear(z0)) is not None])
    if len(rear)<100:raise ValueError("rear neck profile incomplete")
    profile=ndi.gaussian_filter1d(rear[:,1],3.)
    derivative=np.gradient(profile,rear[:,2])
    candidate=(rear[:,2]>lo[2]+.30*H)&(rear[:,2]<lo[2]+.48*H)
    idx=np.flatnonzero(candidate);j=idx[np.argmax(derivative[idx])]
    napez=float(rear[j,2])
    nape=[]
    for x in np.linspace(C[0]-.19*H,C[0]+.19*H,121):
        # rise towards ear bases; actual skin hit retained
        z0=napez+.045*H*(abs(x-C[0])/(.19*H))**1.5
        p=cast([x,hi[1]+H,z0],[0,-1,0])
        if p is not None:nape.append(p.tolist())
    if len(nape)<40:raise ValueError("nape transverse measurements incomplete")
    brow=[]
    for ob in faceparts:
        if "brow" not in ob.name.lower():continue
        ev=ob.evaluated_get(dg);me=ev.to_mesh()
        brow.extend([tuple(ev.matrix_world@v.co) for v in me.vertices]);ev.to_mesh_clear()
    browz=float(np.quantile(np.asarray(brow)[:,2],.95)) if brow else float(lo[2]+.64*H)
    foreheadz=min(float(hi[2]-.12*H),browz+.10*H)
    forehead=[]
    for x in np.linspace(C[0]-.24*H,C[0]+.24*H,121):
        z0=foreheadz-.045*H*(abs(x-C[0])/(.24*H))**1.5
        p=cast([x,lo[1]-H,z0],[0,1,0])
        if p is not None:forehead.append(p.tolist())
    sections=[]
    for z0 in np.linspace(lo[2]+.20*H,hi[2]-.01*H,100):
        pts=[]
        for a in np.linspace(0,2*np.pi,144,endpoint=False):
            d=np.array([np.sin(a),np.cos(a),0.])
            p=cast(np.array([C[0],C[1],z0])+d*H,-d)
            if p is not None:pts.append(p.tolist())
        sections.append({"z":float(z0),"surface":pts})
    return {"units":"Blender world units; not physical millimeters","bbox_low":lo.tolist(),"bbox_high":hi.tolist(),"head_height":H,"ears":ear,"rear_profile":rear.tolist(),"nape_transition_z":napez,"nape_skin_line":nape,"brow_top_z":browz,"forehead_hairline_candidate_z":foreheadz,"forehead_skin_line":forehead,"head_sections":sections,"limitations":["Ear attachment and hairline are geometric candidates, not anatomical segmentation","Nape hairline inferred from measured neck transition; actual hairline depends on reference","Head includes neck; height is normalization only"]}
