from pathlib import Path
import ast
R=Path(__file__).resolve().parent
def patch(n,a,b):
    p=R/n;s=p.read_text();assert s.count(a)==1,(n,a);s=s.replace(a,b,1);ast.parse(s);p.write_text(s)
# Smooth the static carved volume before cavity subtraction and texture projection.
patch("p562_hair.py","rounded=ndi.gaussian_filter(field,2.5)","rounded=ndi.gaussian_filter(field,3.8)")
patch("p562_hair.py","-step*2.5,step*2.5","-step*4,step*4")
patch("p562_hair.py","for gain in (.48,-.49,.48,-.49,.48,-.49,.42,-.43,.36,-.37,.28,-.26,.42,-.40,.35,-.33):","for gain in (.48,-.46)*16+(.32,-.30)*8:")
patch("p562_hair.py","3*pitch/np.maximum(length,1e-12)","4*pitch/np.maximum(length,1e-12)")
patch("p562_hair.py",'"passes":16','"passes":48')
# Restore source-supported shallow scalp gaps before final face protection.
patch("p562_hair.py","face_guard=protect_source_face(field,ax,V,[eyeL,eyeR],H,step)",'''# Fill shallow gaps only where independent views support hair.
xx,yy=np.meshgrid(ax[0],ax[1],indexing="ij")
added=0
for k in range(0,len(ax[2]),6):
    zz=ax[2][k:k+6];sl=field[:,:,k:k+len(zz)];sh=sl.shape
    ids=np.flatnonzero((sl.ravel()<=0)&(sl.ravel()>-4*step)&~occ[:,:,k:k+len(zz)].ravel())
    if not len(ids):continue
    ix,iy,iz=np.unravel_index(ids,sh)
    pp=np.column_stack((ax[0][ix],ax[1][iy],zz[iz]))
    support=np.zeros(len(ids),np.uint8);visible=np.zeros(len(ids),np.uint8)
    for n,v in V.items():
        sd=sample(v,"sdf",pp)
        hit=depths(v,pp)
        vis=(hit>-1.5)&(dot3(pp,v["d"])-hit>-.003)
        support+=(vis&(sd>2*step)).astype(np.uint8)
        visible+=vis.astype(np.uint8)
    near=ndi.maximum_filter(sl,size=3).ravel()[ids]>0
    ok=(support>=2)&(support==visible)&near
    flat=sl.copy().ravel();flat[ids[ok]]=step*.5
    field[:,:,k:k+len(zz)]=flat.reshape(sh);added+=int(ok.sum())
print("P577_SOURCE_SUPPORTED_GAP_FILL",added,flush=True)
face_guard=protect_source_face(field,ax,V,[eyeL,eyeR],H,step)''')
# Improve grazing side projection while still rejecting occluded/background samples.
patch("p562_hair.py","fw=np.clip((facing-.22)/.78,0,1)","fw=np.clip((facing-.10)/.90,0,1)")
patch("p562_hair.py","fw**2*np.exp(-np.minimum(d/.018,15)**2)*np.clip(sdf0/.009,0,1)","fw**2*np.exp(-np.minimum(d/.025,15)**2)*np.clip(sdf0/.005,0,1)")
patch("p562_hair.py","known=weight_sum>.022","known=weight_sum>.006")
print("P577_STATIC_HAIR_READY",flush=True)
