"""Exact frontal tooth/skin ray probe and dependent rigid dental-row placement.
No tooth deletion, opacity tricks, or facial parameter shrink. This sampled
front check is not full 3D occlusion/contact certification.
"""
import numpy as np
from anatomical_precision_v4 import front_z

def tooth_samples(v,t):
    q=v[t]
    return np.concatenate([v,q.mean(1),
        (.6*q+.2*np.roll(q,1,axis=1)+.2*np.roll(q,2,axis=1)).reshape(-1,3)])

def probe(mesh,names,shifts=None):
    body,bt=mesh("ContinuousBody");shifts=shifts or {};observed={};holes=[]
    for n in names:
        if not n.startswith(("Lower_Tooth_","Upper_Tooth_")):continue
        row=n.split("_",1)[0];v,t=mesh(n)
        q=tooth_samples(v,t);q[:,2]-=shifts.get(row,0.)
        z=front_z(body,bt,q[:,:2])
        # True opening: ray does not hit the anterior face. Restrict to the
        # oral envelope, never treat a cheek/back-of-head hole as an intended tooth gap.
        opening=(z<.105)&(abs(q[:,0])<.031)&(q[:,1]>1.486)&(q[:,1]<1.516)
        missing=(z<.105)&~opening
        if missing.any():holes.append({"mesh":n,"count":int(missing.sum())})
        gap=q[:,2]-z;bad=(gap>.00015)&~opening&~missing
        if bad.any():observed[n]={"row":row,"count":int(bad.sum()),"max_protrusion_m":float(gap[bad].max())}
    return observed,holes

def place(mesh,names):
    before,holes=probe(mesh,names)
    if holes:raise ValueError("Unresolved exterior rays outside oral aperture")
    shifts={}
    for item in before.values():
        row=item["row"];shifts[row]=max(shifts.get(row,0.),item["max_protrusion_m"]+.00018)
    if any(s>.0025 for s in shifts.values()):raise ValueError("Dental row interference exceeds 2.5 mm permitted rigid attachment")
    after,holes=probe(mesh,names,shifts)
    if after or holes:raise ValueError("Dependent dental row placement did not clear exterior")
    return {"before":before,"row_translation_posterior_m":shifts,"after":after,"unresolved_rays":holes,"scope":"frontal sampled vertices, triangle centroids and barycentric points; not full contact certification"}
