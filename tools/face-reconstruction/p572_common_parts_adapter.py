"""Common source-carved hair parts, bounded mobile geometry and skin seam correction."""
from pathlib import Path
import ast
R=Path(__file__).resolve().parent
def patch(n,a,b):
    p=R/n;s=p.read_text();assert s.count(a)==1,(n,a[:80]);s=s.replace(a,b,1);ast.parse(s);p.write_text(s)
# Keep source-projected hair colors and accessory material; use existing
# regional rig rather than thousands of overlapping closed ribbons.
patch("p527_motion.py","300000/max(1,len(ob.data.polygons))","60000/max(1,len(ob.data.polygons))")
# Blend ear crop perimeter into surrounding skin, preserving inner relief.
patch("p562_head.py",'    path=O/("P516_ear_"+label+".png")','''    # Source outline distance, not rectangular patch edges.
    import cv2
    contour=np.column_stack(((poly[:,0]-center_px[0])/extent[0],(poly[:,1]-center_px[1])/extent[1]))
    contour=np.int32(np.clip((contour+1)*.5*(sz-1),0,sz-1))
    mask=np.zeros((sz,sz),np.uint8);cv2.fillPoly(mask,[contour],1)
    dist=ndi.distance_transform_edt(mask)
    edge=np.clip(dist/48.,0,1);edge=edge*edge*(3-2*edge)
    outside=ndi.binary_dilation(mask,iterations=32)&~mask
    if outside.any():
        tone=np.median(tex[outside],axis=0)
        tex=np.uint8(np.clip(tex*edge[:,:,None]+tone*(1-edge[:,:,None]),0,255))
    path=O/("P516_ear_"+label+".png")''')
patch("p562_head.py",'Image.fromarray(atlas).save(O/"P516_skin_atlas.png")','''edge=(atlas[:,0].astype(float)+atlas[:,-1].astype(float))*.5
for k in range(32):
    w=.5+.5*np.cos(np.pi*k/32)
    atlas[:,k]=np.uint8(atlas[:,k]*(1-w)+edge*w)
    atlas[:,-1-k]=np.uint8(atlas[:,-1-k]*(1-w)+edge*w)
Image.fromarray(atlas).save(O/"P516_skin_atlas.png")''')
print("P572_COMMON_PARTS_READY",flush=True)
