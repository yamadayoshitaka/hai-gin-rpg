"""P574 source-only quality revision. Preserve projected detail; review, not approval."""
from pathlib import Path
import ast
R=Path(__file__).resolve().parent
def patch(n,a,b):
    p=R/n;s=p.read_text();assert s.count(a)==1,(n,a[:80]);s=s.replace(a,b,1);ast.parse(s);p.write_text(s)
# Multiview UV atlas: prefer the facing source, reject silhouette edges.
p=R/"p562_head.py";s=p.read_text()
a=s.index("    xx=(x-v[\"offset\"])*1536+(fwid-1)/2;yy=-zz*1536",s.index("TW,TH=4096,2048"))
b=s.index("    atlas[j:j+len(z)]",a)
s=s[:a]+'''    total=np.zeros((*x.shape,3),np.float32);weights=np.zeros(x.shape,np.float32)
    for name,view in views.items():
        a0=view["a"];u=x*np.cos(a0)+y*np.sin(a0)
        ix=(u-view["offset"])*1536+(view["mask"].shape[1]-1)/2
        iy=-zz*1536
        conf=ndi.map_coordinates(view["sdf"],[iy+2,ix+2],order=1,mode="constant",cval=-1,prefilter=False)
        wgt=np.maximum(np.cos(angs-a0),0)**6*np.clip(conf/.012,0,1)
        pix=np.stack([ndi.map_coordinates(view["rgb"][:,:,c],[iy,ix],order=1,mode="nearest",prefilter=False) for c in range(3)],axis=2)
        total+=pix*wgt[:,:,None];weights+=wgt
    rgb=np.where(weights[:,:,None]>1e-6,total/np.maximum(weights[:,:,None],1e-6),neutral[None,None,:])
'''+s[b:]
ast.parse(s);p.write_text(s)
# Ear perimeter: retain the original sampled pixels, no blanket skin overlay.
# More angular samples and radial rings retain helix/concha shape.
patch("p562_head.py","poly=trace(outline)[::22]","poly=trace(outline)[::12]")
patch("p562_head.py","ring_count=24;N=len(poly)","ring_count=32;N=len(poly)")
# Keep color sampling density and avoid smoothing away the carved tips.
patch("p527_motion.py","300000/max(1,len(ob.data.polygons))","180000/max(1,len(ob.data.polygons))")
patch("p527_motion.py","for _ in range(12):","for _ in range(3):")
patch("p527_zone_finish.py","passes=72,max_H=.016","passes=16,max_H=.003")
print("P574_MULTIVIEW_SKIN_DETAIL_READY",flush=True)
