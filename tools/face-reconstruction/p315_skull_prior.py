"""P315 anatomy prior from fixed P245 layout only; no donor mesh/texture."""
import json,hashlib,math
from pathlib import Path
import numpy as np
from PIL import Image
def load_templates(root):
    m=json.loads((root/"manifest.json").read_text());evidence=[]
    for e in m["files"]:
        p=root/e["name"];raw=p.read_bytes()
        assert len(raw)==e["bytes"] and hashlib.sha1(("blob %d\0"%len(raw)).encode()+raw).hexdigest()==e["git_blob_sha"]
        with Image.open(p) as im:evidence.append({"name":p.name,"dimensions":list(im.size),"sha256":hashlib.sha256(raw).hexdigest()})
    # Use the bald layout's actual front and profile silhouette as a bounded
    # anatomical proportion prior. Not an observation of the new character.
    from scipy import ndimage as ndi
    im=Image.open(root/"01_bald.webp").convert("RGB")
    w,h=im.size
    assert w%3==0 and h%2==0
    def measure(i):
        a=np.asarray(im.crop((i%3*w//3,i//3*h//2,(i%3+1)*w//3,(i//3+1)*h//2)),float)
        bg=np.median(np.concatenate([a[:6].reshape(-1,3),a[:,:6].reshape(-1,3),a[:,-6:].reshape(-1,3)]),axis=0)
        mask=np.linalg.norm(a-bg,axis=2)>38
        mask=ndi.binary_fill_holes(ndi.binary_closing(mask,iterations=3))
        labs,n=ndi.label(mask);count=np.bincount(labs.ravel());count[0]=0
        mask=labs==count.argmax();yy,xx=np.where(mask);top=int(yy.min());bottom=int(yy.max())
        # upper cranial band, independent of neck and shoulder width
        rows=mask[top+int((bottom-top)*.15):top+int((bottom-top)*.43)]
        widths=rows.sum(1);width=float(np.quantile(widths,.85))
        return {"top":top,"bottom":bottom,"cranial_band_width":width,"height":bottom-top}
    front,side=measure(0),measure(2)
    ratio=float(np.clip(side["cranial_band_width"]/max(front["cranial_band_width"],1),1.10,1.45))
    return {"files":evidence,"front_measurement":front,"profile_measurement":side,"cranial_depth_width_prior":ratio,"source":"P245 layout silhouette prior, bounded; not target identity","identity_transfer":False}
def skull(coords,prior):
    # Anatomical volume precedes attachment of the facial surface.
    # Build the continuous cranial vault in the target's coordinate system.
    from mathutils import Vector
    lo=np.min(coords,axis=0);hi=np.max(coords,axis=0)
    width=float(np.ptp(coords[:,0]));face_h=float(coords[10,2]-coords[152,2])
    rx=width*.53;ry=rx*prior["cranial_depth_width_prior"]
    rz=face_h*.69
    center=np.array([float((lo[0]+hi[0])*.5),float(np.median(coords[:,1])+ry*.64),float(coords[10,2]-face_h*.19)])
    return center,np.array([rx,ry,rz])
def close_on_vault(bm,loop,center,radii):
    # Smooth annular transition to an ellipsoidal cranial vault.  Rear
    # rings are sampled from the skull, not scaled copies of facial outline.
    from mathutils import Vector
    import os
    refit=os.environ.get("FACE_MATERIAL_SEPARATION")=="1"
    old=loop;angles=[]
    for v in loop:
        q=np.array(v.co)-center
        angles.append(math.atan2(q[2]/radii[2],q[0]/radii[0]))
    if refit:
        # Regularize angular spacing around the vault while preserving the
        # exact source facial rim. Avoid sparse angles and a peaked crown.
        angle=np.unwrap(np.asarray(angles));direction=1 if angle[-1]>angle[0] else -1
        regular=angle[0]+direction*np.arange(len(angle))*2*math.pi/len(angle)
        angles=(.35*angle+.65*regular).tolist()
    # Preserve boundary order. Interpolate between face edge and vault
    # latitude with cubic continuity, then continue to posterior pole.
    for k in range(1,33):
        t=k/33;theta=-.28+(.5*math.pi+.28)*t
        ring=[]
        for i,v in enumerate(loop):
            a=angles[i]
            target=center+np.array([radii[0]*math.cos(theta)*math.cos(a),radii[1]*math.sin(theta),radii[2]*math.cos(theta)*math.sin(a)])
            blend=min(1.,t/(.36 if refit else .24));blend=blend*blend*(3-2*blend)
            q=(1-blend)*np.array(v.co)+blend*target
            ring.append(bm.verts.new(tuple(q)))
        for i in range(len(old)):
            f=bm.faces.new((old[i],old[(i+1)%len(old)],ring[(i+1)%len(old)],ring[i]));f.material_index=1
        old=ring
    cap=bm.verts.new(tuple(center+np.array([0,radii[1],0])))
    for i in range(len(old)):
        f=bm.faces.new((old[i],old[(i+1)%len(old)],cap));f.material_index=1
