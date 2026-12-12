"""P575: restore front feature authority and periodic skin UV; bounded hair finish."""
from pathlib import Path
import ast
R=Path(__file__).resolve().parent
def patch(n,a,b):
    p=R/n;s=p.read_text();assert s.count(a)==1,(n,a[:80]);s=s.replace(a,b,1);ast.parse(s);p.write_text(s)
# Sample the periodic radial field without duplicating its first/last angular column.
patch("p562_head.py","t=np.broadcast_to(np.linspace(0,R,TW),(len(z),TW))","t=np.broadcast_to(np.linspace(0,R,TW,endpoint=False),(len(z),TW))")
# Keep facial features from a single registered frontal source; blend only peripheral skin.
patch("p562_head.py","    rgb=base*(1-face[:,:,None])+rgb*face[:,:,None]",'''    # Back texture is sampled only on the rear hemisphere; avoid duplicate facial features.
    back=views["back"]
    bx=(-x-back["offset"])*1536+(back["mask"].shape[1]-1)/2
    by=-zz*1536
    rear=np.stack([ndi.map_coordinates(back["rgb"][:,:,c],[by,bx],order=1,mode="nearest",prefilter=False) for c in range(3)],axis=2)
    rw=np.clip((-np.cos(angs)-.35)/.55,0,1)
    rw=rw*rw*(3-2*rw)
    base=base*(1-rw[None,:,None])+rear*rw[None,:,None]
    rgb=base*(1-face[:,:,None])+rgb*face[:,:,None]''')
patch("p562_head.py",'Image.fromarray(atlas).save(O/"P516_skin_atlas.png")','''edge=(atlas[:,0].astype(float)+atlas[:,-1].astype(float))*.5
for k in range(24):
    w=.5+.5*np.cos(np.pi*k/24)
    atlas[:,k]=np.uint8(atlas[:,k]*(1-w)+edge*w)
    atlas[:,-1-k]=np.uint8(atlas[:,-1-k]*(1-w)+edge*w)
Image.fromarray(atlas).save(O/"P516_skin_atlas.png")''')
patch("p527_motion.py","300000/max(1,len(ob.data.polygons))","100000/max(1,len(ob.data.polygons))")
patch("p527_zone_finish.py","passes=72,max_H=.016","passes=32,max_H=.006")
# Correct failed color round-trip by anchoring low frequency color to original pixels.
patch("p499_alpha_superres.py","        aa=cv2.resize(alpha,size,interpolation=cv2.INTER_LINEAR)",'''        down0=cv2.resize(work,(w,h),interpolation=cv2.INTER_AREA)
        residual=rgb_filled.astype(np.float32)-down0.astype(np.float32)
        work=np.uint8(np.clip(work.astype(np.float32)+cv2.resize(residual,size,interpolation=cv2.INTER_LINEAR),0,255))
        aa=cv2.resize(alpha,size,interpolation=cv2.INTER_LINEAR)''')
patch("p562_source_adapter.py",'    assert set(qa["slots"])==set(slots) and all(v["numeric_review_pass"] for v in qa["slots"].values()),"4K numeric gate failed"','''    bad={k:{f:v.get(f) for f in ("native_size","alpha_method","alpha_roundtrip_iou","rgb_roundtrip_mae","native_short_edge_below_64")} for k,v in qa["slots"].items() if not v["numeric_review_pass"]}
    assert set(qa["slots"])==set(slots) and not bad,("4K numeric gate failed",bad,sorted(set(slots)-set(qa["slots"])))''')
print("P575_READY",flush=True)
