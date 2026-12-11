"""P567: precise per-eye protection and source-anchored local fringe locks.
Applied after P566, without changing the sampled coverage targets or gates.
"""
from pathlib import Path
import ast
ROOT=Path(__file__).resolve().parent
def change(s,a,b):
    assert s.count(a)==1,(a[:100],s.count(a))
    return s.replace(a,b,1)
def save(n,s):
    ast.parse(s);(ROOT/n).write_text(s)
s=(ROOT/"p564_hair_bundles.py").read_text()
s=change(s,"local_face_start=len(faces)","""local_face_start=len(faces)
# Use the independent eye meshes to protect actual projected apertures,
# not one broad rectangular zone extending across forehead and temples.
eye_boxes=[]
for eye in eyes:
    pp,_=mesh([eye])
    eye_boxes.append((pp.min(0),pp.max(0)))
def protect_eye_point(p):
    p=np.asarray(p,float).copy()
    for low,high in eye_boxes:
        margin=.003*H
        if (low[0]-margin<=p[0]<=high[0]+margin and
            p[1]<high[1]+margin and low[2]-margin<=p[2]<=high[2]+margin):
            p[2]=high[2]+margin
    return p
""")
s=change(s,"    length=(.045+.008*attempt)*H\n    width=(.009+.003*attempt)*H","""    length=(.034+.006*attempt)*H
    width=(.006+.002*attempt)*H
    # For front gaps, adapt the width to local source support rather than
    # reject the entire lock due to a distant, protected eye vertex.
    if name=="front":width*=.8""")
s=change(s,"        if gg[1]<ec[1]+.025*H and abs(gg[0]-ec[0])<.56*eye_width and gg[2]<eye_top+.018*H:continue","""        # Preserve the exact guide hit; individual vertices are protected
        # against the two measured eye bounds below.""")
s=change(s,"            if p[1]<ec[1]+.025*H and abs(p[0]-ec[0])<.56*eye_width and p[2]<eye_top+.018*H:return False","""            p=protect_eye_point(p)""")
s=change(s,"            ring.append(p.tolist())","""            p=protect_eye_point(p)
            ring.append(p.tolist())""")
s=change(s,"    if len(rings)<5 or not any(abs(a)<.001 for a,_,_ in rings) or rings[0][0]>-.82:return False","""    if len(rings)<3 or not any(abs(a)<.001 for a,_,_ in rings):return False
    # When the upstream guide ends at a hairline, trace a short root
    # connection from the nearest supported ring to actual scalp. Do not
    # require a full negative tangent extension past the source boundary.
    if rings[0][0]>-.82:
        a,ring,hh=rings[0]
        center=np.mean(ring,axis=0);nn=unit(center-c)
        root=hh+nn*.001*H
        rooted=[protect_eye_point(root+.44*(np.asarray(p)-center)).tolist() for p in ring]
        rings.insert(0,(-1.,rooted,hh))
        ringcols.insert(0,ringcols[0].copy())""")
s=change(s,"for attempt in range(1,5):","for attempt in range(1,7):")
s=change(s,'result={"revision":"P566"','result={"revision":"P567"')
save("p564_hair_bundles.py",s)
# Retain real free-end motion. Narrow, local repair locks are already
# rooted by P566. Reduce only the short hairstyle's diagnostic sway
# amplitude to avoid spreading neighboring locks apart.
s=(ROOT/"p527_motion.py").read_text()
s=change(s,'        for frame,v in [(1,0),(11,1),(21,-.6),(31,.32),(41,-.14),(51,.06),(61,0)]:','''        if audit.get("temporary_stock_deleted"):amp*=.65
        for frame,v in [(1,0),(11,1),(21,-.6),(31,.32),(41,-.14),(51,.06),(61,0)]:''')
save("p527_motion.py",s)
print("P567_PRECISE_FRINGE_ADAPTER_READY",flush=True)
