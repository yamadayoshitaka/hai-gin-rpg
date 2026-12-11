"""P568: plant locks on a texture-defined scalp domain, then trace its
multi-view direction field. The carved envelope is a temporary depth
constraint, not the source of the root pattern or final hair mesh.
P565/P566/P567 coverage and eye validation remain in force.
"""
from pathlib import Path
import ast
ROOT=Path(__file__).resolve().parent
def change(s,a,b):
    assert s.count(a)==1,(a[:120],s.count(a))
    return s.replace(a,b,1)
def save(n,s):
    ast.parse(s);(ROOT/n).write_text(s)

s=(ROOT/"p564_hair_bundles.py").read_text()
a=s.index("def add_bundle(phi0,fill=False,start_t=None):")
b=s.index("primary_count=len(records)",a)
# Replace the radial long-lock generator with an actual texture-space
# vector-field integrator. The remaining exact-ray repair code and all
# sampled coverage targets are unchanged.
s=s[:a]+'''
# Build a periodic texture-space map over the scalp. Each UV texel maps
# to an actual skin point and a source-supported temporary depth sample.
# Direction is estimated from 10 registered image structure tensors;
# use axial orientation (double angle) to avoid cancelling +/- flow.
from scipy.ndimage import distance_transform_edt, map_coordinates
UW,UH=512,192
TMAX=2.48
validtex=np.zeros((UH,UW),bool)
flowtex=np.zeros((UH,UW,2),np.float32)
coltex=np.zeros((UH,UW,3),np.float32)
conftex=np.zeros((UH,UW),np.float32)
depthtex=np.zeros((UH,UW),np.float32)
for iy,t in enumerate(np.linspace(.012,TMAX,UH)):
    for ix,phi in enumerate(np.arange(UW)*2*np.pi/UW):
        q=surface(float(phi),float(t))
        if q is None or t>end(phi)+.012:continue
        g,h,n=q
        obs=observed(g,n)
        if not obs:continue
        # Map the original hair colors to the corresponding skin UV.
        # Reject a texel unless the registered hair-source foreground
        # actually supports its location.
        aa=unit(np.array([math.sin(phi)*math.cos(t),-math.cos(phi)*math.cos(t),-math.sin(t)]))
        bb=unit(np.array([math.cos(phi),math.sin(phi),0.]))
        vals=[];weights=[]
        for w,coh,v,rgb in obs:
            if coh<.15:continue
            tangent=v-n*(v@n)
            length=np.linalg.norm(tangent)
            if length<.2:continue
            tangent/=length
            x=float(tangent@bb);y=float(tangent@aa)
            norm=max(math.hypot(x,y),1e-8);x/=norm;y/=norm
            vals.append([y*y-x*x,2*x*y]);weights.append(w*coh)
        ws=np.asarray([x[0] for x in obs])
        coltex[iy,ix]=np.average([x[3] for x in obs],axis=0,weights=ws)
        validtex[iy,ix]=True
        depthtex[iy,ix]=max(0.,float(np.dot(g-h,n)))
        if weights:
            v=np.average(vals,axis=0,weights=weights)
            conftex[iy,ix]=float(np.linalg.norm(v))*min(1.,sum(weights))
            flowtex[iy,ix]=v
        else:flowtex[iy,ix]=[1.,0.]
assert int(validtex.sum())>5000,"insufficient texture-supported scalp roots"
# Smooth the axial field in UV only, periodically across the back seam.
# The source color/mask remains unchanged. No holes are filled in the
# authorized planting domain by this smoothing.
from scipy.ndimage import gaussian_filter
w=gaussian_filter(validtex.astype(np.float32),(1.2,1.7),mode=("nearest","wrap"))
for k in range(2):
    flowtex[:,:,k]=gaussian_filter(flowtex[:,:,k]*validtex,(1.2,1.7),mode=("nearest","wrap"))/np.maximum(w,1e-6)
angletex=.5*np.arctan2(flowtex[:,:,1],flowtex[:,:,0])
rgb=np.uint8(np.clip(coltex*255,0,255))
# Save 4K texture-space previews of the sampled field; upsampling does
# not claim recovered native image detail.
texrgba=np.dstack((rgb,np.uint8(validtex)*255))
Image.fromarray(texrgba).resize((4096,2048),Image.Resampling.BILINEAR).save(O/"P568_scalp_plant_texture.png")
flow_preview=np.dstack((np.uint8((np.sin(angletex)+1)*127.5),np.uint8((np.cos(angletex)+1)*127.5),np.uint8(np.clip(conftex,0,1)*255),np.uint8(validtex)*255))
Image.fromarray(flow_preview).resize((4096,2048),Image.Resampling.BILINEAR).save(O/"P568_scalp_flow_texture.png")
np.savez_compressed(O/"P568_texture_field.npz",mask=validtex,axial_flow=flowtex,confidence=conftex,rgb=coltex,depth=depthtex)
def texcoord(phi,t):
    return int(np.clip(round((t-.012)/(TMAX-.012)*(UH-1)),0,UH-1)),int(round((phi%(2*np.pi))*UW/(2*np.pi)))%UW
def sample_texture(phi,t):
    if not .012<=t<=TMAX:return None
    y,x=texcoord(phi,t)
    if not validtex[y,x]:return None
    # Bilinear interpolation of the axial field with periodic longitude.
    fy=(t-.012)/(TMAX-.012)*(UH-1);fx=(phi%(2*np.pi))*UW/(2*np.pi)
    y0=int(fy);y1=min(y0+1,UH-1);x0=int(fx)%UW;x1=(x0+1)%UW
    dy=fy-y0;dx=fx%1
    corners=[(y0,x0,(1-dy)*(1-dx)),(y0,x1,(1-dy)*dx),(y1,x0,dy*(1-dx)),(y1,x1,dy*dx)]
    ww=sum(w for a,b,w in corners if validtex[a,b])
    if ww<.25:return None
    vec=sum(flowtex[a,b]*w for a,b,w in corners if validtex[a,b])/ww
    col=sum(coltex[a,b]*w for a,b,w in corners if validtex[a,b])/ww
    conf=sum(float(conftex[a,b])*w for a,b,w in corners if validtex[a,b])/ww
    return float(.5*np.arctan2(vec[1],vec[0])),col,conf

def add_bundle(phi0,fill=False,start_t=None):
    global flow_support,total_steps
    j=len(records)
    phi=float(phi0);t=.08 if start_t is None else float(start_t)
    path=[];normals=[];skin=[];cols=[];supports=[]
    # Local planted roots in multiple scalp bands, not just one crown.
    # Follow the texture tangent by integration. A small minimum
    # downstream component resolves orientation in uncertain source areas.
    max_steps=46 if fill else 36
    for k in range(max_steps):
        q=surface(phi,t);data=sample_texture(phi,t)
        if q is None or data is None or t>end(phi)-.005:break
        p,h,n=q;ang,col,confidence=data
        path.append(p);skin.append(h);normals.append(n);cols.append(col);supports.append(confidence)
        step=.026
        along=max(.20,math.cos(ang))
        across=math.sin(ang) if confidence>.025 else .35*math.sin(ang)
        # Bound only the numerical step; the traced direction is the
        # projected texture field, not an imposed radial centerline.
        phi+=float(np.clip(step*across/max(.24,math.sin(t)),-.085,.085))
        t+=step*along
    if len(path)<5:return False
    path=np.asarray(path);skin=np.asarray(skin);normals=np.asarray(normals)
    cols=gaussian_filter1d(np.asarray(cols),1.2,axis=0,mode="nearest")
    M=len(path);base=len(verts)
    flow_support+=sum(x>.025 for x in supports);total_steps+=M
    for k in range(M):
        n=normals[k];tangent=unit(path[min(M-1,k+1)]-path[max(0,k-1)])
        side=unit(np.cross(tangent,n));normal=unit(np.cross(side,tangent))
        if normal@n<0:normal=-normal
        frac=k/max(1,M-1)
        # Broad overlapping, flattened hair locks; root width is chosen
        # from physical spacing, not texture pixel size.
        halfwidth=(.0125 if fill else .0105)*H
        taper=min(1.,.50+frac*9.,.38+(1-frac)*10.)
        halfwidth*=taper
        thick=min(.0032*H,max(.0008*H,halfwidth*.24))
        rootblend=min(1.,k/2.)
        center=(skin[k]+normal*.0008*H)*(1-rootblend)+(path[k]-normal*thick*.45)*rootblend
        ring=[]
        for m in range(K):
            ang=2*np.pi*m/K
            p=center+side*(halfwidth*math.cos(ang))+normal*(thick*math.sin(ang))
            # Same frontal guard as P567 primary stage. Exact local
            # repairs have a separate per-eye protection and final gate.
            if p[1]<ec[1]+.025*H and abs(p[0]-ec[0])<.56*eye_width:
                p[2]=max(p[2],eye_top+.018*H)
            h0,no,_,dist=ht.find_nearest(Vector(p))
            if h0 is not None and float((Vector(p)-h0).dot(no))<-.0012*H:
                p=np.asarray(h0)+np.asarray(no)*.0006*H
            ring.append(p.tolist())
            shade=.96+.045*math.sin(ang)+.018*math.cos(j*1.618)
            rgb=np.clip(cols[k]*shade,0,1)
            lin=np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
            colors.append([*lin.tolist(),1.])
        verts.extend(ring)
        if k:
            a=base+(k-1)*K;b=base+k*K
            for m in range(K):faces.append((a+m,a+(m+1)%K,b+(m+1)%K,b+m))
    faces.append(tuple(base+m for m in range(K-1,-1,-1)))
    faces.append(tuple(base+(M-1)*K+m for m in range(K)))
    records.append({"bundle":j,"samples":M,"root":skin[0].tolist(),"tip":path[-1].tolist(),"flow_supported_steps":sum(x>.025 for x in supports),"gap_fill":fill,"texture_root_uv":[float(phi0%(2*np.pi)/(2*np.pi)),float((.08 if start_t is None else start_t)/TMAX)]})
    return True

# Distributed root planting. Root candidates are tested against the
# texture alpha, actual skin support and local flow. Stagger neighboring
# rows; vary angular spacing by ring circumference.
seed_candidates=0
root_bands=[.025,.19,.37,.55,.73,.91,1.09,1.27,1.45,1.63,1.81,1.99,2.17]
for row,t in enumerate(root_bands):
    count=max(10,int(round(2*np.pi*.34*max(.10,math.sin(t))/.036)))
    for j in range(count):
        phi=2*np.pi*(j+.5*(row%2))/count
        if sample_texture(phi,t) is None:continue
        if t>end(phi)-.10:continue
        seed_candidates+=1
        add_bundle(phi,start_t=t)
assert len(records)>=128,"insufficient texture-rooted hair locks"
texture_report={"revision":"P568","planting_domain":"registered multi-view source hair alpha projected into scalp UV","texture_field_size":[UW,UH],"preview_texture_size":[4096,2048],"valid_texels":int(validtex.sum()),"flow_confident_texels":int(np.count_nonzero(validtex&(conftex>.025))),"root_bands":len(root_bands),"seed_candidates":seed_candidates,"initial_texture_rooted_bundles":len(records),"native_detail_invented":False,"guide_role":"temporary depth constraint only","visual_approval":False}
(O/"P568_texture_planting.json").write_text(json.dumps(texture_report,indent=2))
''' +s[b:]
s=change(s,'MAX_BUNDLES=768','MAX_BUNDLES=max(900,primary_count+360)')
s=change(s,'result={"revision":"P567"','result={"revision":"P568","texture_planting":texture_report')
s=change(s,'"hair_method":"P564 independent traced bundles"','"hair_method":"P568 texture-space planted independent bundles"')
save("p564_hair_bundles.py",s)
print("P568_TEXTURE_ROOT_ADAPTER_READY",flush=True)
