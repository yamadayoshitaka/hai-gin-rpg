"""P512 fresh stock carving. No prior mesh or Blender file is imported.
Six registered silhouettes cut a common scalar field, surface nets reconstruct
the boundary inside Blender. Top/bottom are uncalibrated review references.
Sockets and mating parts are complementary implicit cuts; depth is estimated.
"""
import math,json,os,hashlib
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy import ndimage as ndi
from PIL import Image,ImageDraw
O=Path("work/p516");O.mkdir(parents=True,exist_ok=True)
M=Path("work/p506/measure");I=Path("work/p506/intake/corrected")
D=json.loads((M/"measurements.json").read_text())
manifest=json.loads((I/"candidate_manifest.json").read_text())
profile=None
if os.environ.get("P529_PROFILE"):
    profile=json.loads(Path(os.environ["P529_PROFILE"]).read_text())
    assert profile["character"]==manifest["character"]==os.environ["CHARACTER"]
    assert profile["identity_sha256"]==manifest["identity_sha256"]
    assert profile["front_png_sha256"]==manifest["slots"]["bald/front"]["original_png_sha256"]
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
angles={"front":0,"back":math.pi,"left_profile":math.pi/2,"right_profile":-math.pi/2,"left_45":math.pi/4,"right_45":-math.pi/4}
offset={"front":-.005713,"back":.003532,"left_profile":-.050107,"right_profile":.050823,"left_45":-.010705,"right_45":.011112}
# Use normalized full crown-to-neck image height = 1. Anatomical H is .875.
if profile:
    offset={k:float(profile["view_offsets"][k]) for k in angles}
H=float(profile["crown_chin_ratio"]) if profile else .875
views={}
for name,a in angles.items():
    im=Image.open(M/(name+".png")).convert("RGBA")
    x0,y0,x1,y1=D[name]["bbox"];h=y1-y0;mid=(x0+x1)/2
    crop=im.crop((x0,y0,x1+1,y1+1));size=(max(2,round(crop.width*1536/h)),1537)
    pix=np.asarray(crop.resize(size,Image.Resampling.LANCZOS))
    mask=pix[:,:,3]>=128
    sdf=(ndi.distance_transform_edt(mask)-ndi.distance_transform_edt(~mask)).astype(np.float32)/1536
    # Pad with exterior; source neck crop is an intentional base cut.
    sdf=np.pad(sdf,2,constant_values=-.005)
    rgb=pix[:,:,:3].astype(np.float32)/255
    nearest=ndi.distance_transform_edt(~mask,return_distances=False,return_indices=True)
    rgb=rgb[nearest[0],nearest[1]]
    views[name]={"a":a,"rgb":rgb,"mask":mask,"sdf":sdf,"offset":offset[name],"aspect":(x1-x0)/h}
# 0.004 Hcrop grid pitch. Independent stock axes in world coordinates.
step=.004
ax=[np.arange(-.52,.521,step,dtype=np.float32),np.arange(-.58,.581,step,dtype=np.float32),np.arange(-1.016,.025,step,dtype=np.float32)]
X,Y,Z=np.ix_(*ax)
shape=tuple(len(a) for a in ax);print("P516_STOCK",shape,flush=True)
def sample2(name,u,z):
    v=views[name];s=v["sdf"];h,w=v["mask"].shape
    xx=(u-v["offset"])*1536+(w-1)/2+2
    yy=-z*1536+2
    xx,yy=np.broadcast_arrays(xx,yy)
    return ndi.map_coordinates(s,[yy,xx],order=1,mode="constant",cval=-.025,prefilter=False)
# Signed positive inside. Each view extrudes its exact silhouette through stock.
field=np.full(shape,1,np.float32)
for name,a in angles.items():
    u=X*math.cos(a)+Y*math.sin(a)
    # Broadcast projection in slabs of z, limiting temporary memory.
    for k in range(0,shape[2],24):
        sl=slice(k,min(k+24,shape[2]))
        q=sample2(name,u,Z[:,:,sl])
        field[:,:,sl]=np.minimum(field[:,:,sl],q)
    print("P516_CUT",name,int(np.count_nonzero(field>0)),flush=True)
# Build continuous anatomical stock sections from signed front/profile
# silhouette measurements, not the ear-contaminated extruded cross sections.
# The ear-free lateral contour is an inferred guide, not a measured ear mask.
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
def window(x,lo,hi,fade):
    return np.clip((x-lo)/fade,0,1)*np.clip((hi-x)/fade,0,1)
zrow=ax[2].astype(float)
def measured_bounds(name):
    v=views[name];mask=v["mask"];h,w=mask.shape
    keep=mask.any(axis=1)
    rr=np.flatnonzero(keep)
    low=np.argmax(mask[keep],axis=1)
    high=w-1-np.argmax(mask[keep,::-1],axis=1)
    q=np.column_stack(((low-(w-1)/2)/1536+v["offset"],(high-(w-1)/2)/1536+v["offset"]))
    return np.column_stack([np.interp(-zrow*1536,rr,q[:,j]) for j in range(2)])
def reverse_bounds(q):return -q[:,::-1]
front_bounds=(measured_bounds("front")+reverse_bounds(measured_bounds("back")))*.5
side_bounds=(measured_bounds("left_profile")+reverse_bounds(measured_bounds("right_profile")))*.5
# Opposing sources are independently generated; average their signed extrema
# after the established estimated registration. Do not copy the ear ridge.
xc=front_bounds.mean(1);rx=np.diff(front_bounds,axis=1).ravel()*.5
yf=side_bounds[:,0].copy();yb=side_bounds[:,1].copy()
# Preserve measured crown/neck outside the ear zone. Interpolate smooth
# temple-to-cheek-to-jaw width across the ear zone, with no ear radius.
# Wide exclusion is deliberate: residual ridge above the ear was visible.
keep=(zrow<=-.69)|(zrow>=-.345)
# Smooth only measured anchors outside the excluded region, using a median
# filter first to suppress pixel-level jaggedness.
rx_clean=ndi.median_filter(rx,size=5,mode="nearest")
guide=PchipInterpolator(zrow[keep],rx_clean[keep],extrapolate=True)(zrow)
w=window(zrow,-.72,-.315,.045)
rx_clean=rx_clean*(1-w)+guide*w
rx_clean=gaussian_filter1d(rx_clean,5.5,mode="nearest")
xc=gaussian_filter1d(xc,9,mode="nearest")
# Sagittal profile: preserve nose/lips/chin landmarks (front extrema) with
# short filtering, and smooth the posterior neck more strongly. A broad
# smooth curve is blended on the underside, rather than a horizontal ledge.
yf0=yf.copy()
yf=gaussian_filter1d(ndi.median_filter(yf,size=3,mode="nearest"),1.65,mode="nearest")
yb=gaussian_filter1d(ndi.median_filter(yb,size=5,mode="nearest"),4.5,mode="nearest")
# Smooth the chin-to-neck transition locally, without moving the chin tip
# by more than 0.006 of crop height. The transition range is an estimated
# anatomical region from P507, not newly measured depth.
jaw=window(zrow,-.965,-.70,.055)
ys=gaussian_filter1d(yf,5.0,mode="nearest")
yf=yf+jaw*np.clip(ys-yf,-.006,.006)
# Clean sagittal profile defines front/back extrema. Each rounded section is
# elliptical (slightly fuller at cheeks); no repeated circumferential bands.
# At the chin the section changes continuously from head to neck.
yc=(yf+yb)*.5;ry=np.maximum((yb-yf)*.5,step*.5)
rx_clean=np.maximum(rx_clean,step*.5)
xx,yy=np.meshgrid(ax[0],ax[1],indexing="ij")
# Choose continuous exponent from the two diagonal silhouettes, fitting
# section width in their projection away from the ear and neck transitions.
diags=[(measured_bounds(n),a) for n,a in angles.items() if "45" in n]
theta=np.linspace(0,2*np.pi,180,endpoint=False)
ct,st=np.cos(theta),np.sin(theta)
exponents=np.linspace(1.75,2.55,17);errors=[]
for e in exponents:
    xp=xc[:,None]+rx_clean[:,None]*np.sign(ct)*np.abs(ct)**(2/e)
    yp=yc[:,None]+ry[:,None]*np.sign(st)*np.abs(st)**(2/e)
    er=np.zeros(len(zrow))
    for bounds,a in diags:
        pr=xp*np.cos(a)+yp*np.sin(a)
        er+=(pr.min(1)-bounds[:,0])**2+(pr.max(1)-bounds[:,1])**2
    errors.append(er)
ex=exponents[np.argmin(np.array(errors),axis=0)]
# Do not fit ear-induced diagonal width; use a neutral smooth curve there.
ex=gaussian_filter1d(ex,10,mode="nearest")
ex=ex*(1-w)+2.0*w
ex=gaussian_filter1d(ex,6,mode="nearest")
# P512: the profile is a MIDLINE constraint, not a full-width extrusion.
# Separate the broad, smooth cheek/neck carrier from the central face relief.
# These carrier control points are provisional anatomical estimates based on
# the measured P511 side profile. They do not represent measured depth.
knots=np.array([-.99,-.95,-.91,-.88,-.85,-.82,-.78,-.73,-.68,-.63,-.58,-.53,-.48,-.43,-.38,-.33,-.26,-.17,-.08,0.])
guide=np.array([-.065,-.075,-.088,-.103,-.133,-.185,-.240,-.294,-.332,-.350,-.365,-.373,-.377,-.385,-.391,-.389,-.373,-.325,-.235,-.01])
carrier=PchipInterpolator(knots,guide,extrapolate=True)(np.clip(zrow,knots[0],knots[-1]))
# Use measured neck and crown, smoothly transition to the continuous face carrier.
fw=window(zrow,-.975,-.285,.10);fw=fw*fw*(3-2*fw)
carrier=yf*(1-fw)+np.maximum(carrier,yf)*fw
carrier=gaussian_filter1d(carrier,3.6,mode="nearest")
# Keep the actual profile at the central line, but smooth the high-frequency
# lips/nose/chin depth before applying it locally.
mid=gaussian_filter1d(yf,2.3,mode="nearest")
residual=np.minimum(mid-carrier,0.)
residual*=fw
# Chin is the center front protrusion. Off-axis the jaw edge rises
# continuously, instead of carrying a horizontal chin shelf all the way back.
jaw_width=PchipInterpolator(np.array([-.98,-.91,-.87,-.84,-.80,-.75,-.70,-.65,-.61,-.57,-.52,-.45,-.32]),np.array([.22,.24,.26,.34,.48,.62,.64,.40,.25,.38,.65,.75,.80]),extrapolate=True)(np.clip(zrow,-.98,-.32))
jaw_width=np.clip(jaw_width,.22,.80)
raw=field.copy()
for k,zv in enumerate(zrow):
    if not np.any(raw[:,:,k]>0):
        field[:,:,k]=np.minimum(raw[:,:,k],-step*.1)
        continue
    # Symmetric continuous x-dependent cross section. The back and side
    # are determined by the broad carrier; only the front is locally raised.
    tx=(xx-xc[k])/max(rx_clean[k],step*.5)
    txa=np.abs(tx)
    ycenter=(carrier[k]+yb[k])*.5
    radius=max((yb[k]-carrier[k])*.5,step*.5)
    # Raise the lower jaw boundary off the centerline by up to 0.075 Hcrop.
    # At lateral x, query a lower level of the midline relief, causing the
    # protrusion to disappear earlier in z. No fixed horizontal underside.
    jmask=window(np.array([zv]),-.965,-.71,.055)[0]
    qz=zv-.075*jmask*np.minimum(txa,1.)**1.7
    rel=np.interp(qz.ravel(),zrow,residual).reshape(xx.shape)
    loc=np.exp(-.5*(txa/max(jaw_width[k],.2))**2)*np.clip(1-txa**2,0,1)
    # Nasal and oral relief decay to zero toward the side of the face.
    # The underlying elliptical carrier has no feature-height rings.
    front_radius=np.maximum(radius-rel*loc,step*.5)
    yn=(yy-ycenter)/np.where(yy<ycenter,front_radius,radius)
    # Use continuous elliptic sections through the crown as well. This avoids
    # the raw-cut plane seam that reappeared in P511.
    power=2.0+(ex[k]-2.0)*(.45*(1-fw[k]))
    f=(1-(np.abs(tx)**power+np.abs(yn)**power)**(1/power))*min(rx_clean[k],radius)
    field[:,:,k]=f
del raw
field=ndi.gaussian_filter(field,1.25)
clean_guides={"z_crop":zrow.tolist(),"front_raw":front_bounds.tolist(),"side_raw":side_bounds.tolist(),"front_ear_free":np.column_stack((xc-rx_clean,xc+rx_clean)).tolist(),"side_finished":np.column_stack((yf,yb)).tolist(),"section_exponent":ex.tolist(),"estimated_cheek_neck_carrier":carrier.tolist(),"midline_relief":residual.tolist(),"relief_width":jaw_width.tolist()}
(O/"P516_face_line_guides.json").write_text(json.dumps(clean_guides))
print("P516_RECONSTRUCTED_STOCK",int((field>0).sum()),flush=True)
field[[0,-1],:,:]=-1;field[:,[0,-1],:]=-1;field[:,:,[0,-1]]=-1
# Surface nets: one vertex per crossing cell, averaged exact edge intersections.
corners=np.array([[0,0,0],[1,0,0],[0,1,0],[1,1,0],[0,0,1],[1,0,1],[0,1,1],[1,1,1]],np.int32)
edges=[(i,j) for i in range(8) for j in range(i+1,8) if np.abs(corners[i]-corners[j]).sum()==1]
def net(f):
    sz=np.array(f.shape)-1
    sl=lambda c:tuple(slice(int(v),int(v+n)) for v,n in zip(c,sz))
    mask=np.zeros(tuple(sz),np.uint8)
    for i,c in enumerate(corners):mask|=((f[sl(c)]>0).astype(np.uint8)<<i)
    cells=np.argwhere((mask!=0)&(mask!=255));del mask
    if len(cells)<10:return None,None
    vals=np.stack([f[tuple((cells+c).T)] for c in corners],axis=1)
    p=np.zeros((len(cells),3),np.float32);cnt=np.zeros(len(cells),np.float32)
    for i,j in edges:
        a,b=vals[:,i],vals[:,j];ok=(a>0)!=(b>0)
        t=a[ok]/(a[ok]-b[ok]);p[ok]+=corners[i]+t[:,None]*(corners[j]-corners[i]);cnt[ok]+=1
    p=p/np.maximum(cnt[:,None],1)+cells
    p=p*step+np.array([a[0] for a in ax])
    ids=np.full(tuple(sz),-1,np.int32);ids[tuple(cells.T)]=np.arange(len(cells),dtype=np.int32)
    faces=[]
    for k in range(3):
        m=np.moveaxis(f,k,0);cross=(m[:-1,1:-1,1:-1]>0)!=(m[1:,1:-1,1:-1]>0)
        idx=np.argwhere(cross);idx[:,1:]+=1
        # Four incident cells around each crossing grid edge.
        i0=idx.copy();i0[:,1:]-=1
        i1=i0.copy();i1[:,1]+=1
        i2=i1.copy();i2[:,2]+=1
        i3=i0.copy();i3[:,2]+=1
        lut=np.moveaxis(ids,k,0)
        q=np.stack([lut[tuple(i.T)] for i in (i0,i1,i2,i3)],axis=1)
        valid=(q>=0).all(axis=1)
        q=q[valid];sgn=m[tuple(idx[valid].T)]>0
        # cyclic axis permutation reverses handedness for Y.
        flip=sgn if k==1 else ~sgn
        q[flip]=q[flip][:,::-1]
        faces.append(q)
    return p,np.concatenate(faces)

# P516: preserve the approved P512 construction exactly until the facial
# attachment operation. Reference landmarks are read from the registered
# 384px review, not claimed as automatically detected 4K landmarks.
def px(x,y):return (x/383*1.1-.55,.05-y/383*1.1)
eyes=[(-1,*px(147,179)),(1,*px(235,179))]
nose_x,nose_z=px(191,218);mouth_x,mouth_z=px(191,273)
# Boundary anchors read from the actual 384px registered source. Continuous
# spline resampling gives 2561 samples, not 2561 independently measured points.
from scipy.interpolate import CubicSpline
def trace(points,N=2561):
    q=np.asarray(points,float);q=np.vstack((q,q[0]))
    t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))];t/=t[-1]
    return CubicSpline(t,q,axis=0,bc_type="periodic")(np.linspace(0,1,N,endpoint=False))
eye_outline_px={
 -1:[[122,178],[129,173],[138,170],[148,169],[158,171],[168,175],[174,180],[167,184],[157,187],[146,188],[135,185],[127,182]],
  1:[[208,180],[215,175],[224,171],[235,169],[245,171],[255,174],[261,178],[255,183],[245,186],[235,188],[224,186],[215,184]]
}
nose_outline_px=[[183,184],[199,184],[202,204],[206,220],[213,235],[211,243],[202,248],[192,249],[181,247],[173,242],[172,235],[178,220],[181,202]]
lip_outline_px=[[162,273],[173,267],[184,264],[192,266],[199,264],[210,268],[221,273],[213,280],[202,285],[191,286],[179,283],[170,279]]
if profile:
    eyes=[(-1,*px(*profile["eye_centers"][0])),(1,*px(*profile["eye_centers"][1]))]
    nose_x,nose_z=px(*profile["nose_center"])
    mouth_x,mouth_z=px(*profile["mouth_center"])
    eye_outline_px={int(k):v for k,v in profile["eye_outlines"].items()}
    nose_outline_px=profile["nose_outline"]
    lip_outline_px=profile["lip_outline"]
eye_polys={k:trace(v) for k,v in eye_outline_px.items()}
def in_poly(x,y,poly):
    hit=np.zeros(np.broadcast(x,y).shape,dtype=bool)
    # 112 vertices sufficient for classification at .004 stock grid pitch;
    # retain the full 2561 trace for measurements and audit.
    q=poly[::max(1,len(poly)//112)]
    for a,b in zip(q,np.roll(q,-1,axis=0)):
        if abs(b[1]-a[1])<1e-9:continue
        hit^=((a[1]>y)!=(b[1]>y))&(x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0])
    return hit
def review_xy(p):
    return (p[:,0]+.55)/1.1*383,(.05-p[:,2])/1.1*383

# A dedicated local source crop is retained for each part and its reference.
refs={}
for name in ("eyes_open","eyes_closed","nose_front","nose_side","lips_closed","lips_open","ear_left","ear_right"):
    rec=manifest["slots"]["bald/"+name];im=Image.open(I/rec["path"]).convert("RGBA")
    refs[name]={"native_size":list(im.size),"alpha_bbox":im.getchannel("A").getbbox()}
def front_y(x,z):
    i=int(np.argmin(abs(ax[0]-x)));k=int(np.argmin(abs(ax[2]-z)))
    j=np.flatnonzero(field[i,:,k]>0)
    return float(ax[1][j[0]]) if len(j) else -.27
def side_x(side,y,z):
    j=int(np.argmin(abs(ax[1]-y)));k=int(np.argmin(abs(ax[2]-z)))
    i=np.flatnonzero(field[:,j,k]>0)
    return float(ax[0][i[-1] if side>0 else i[0]]) if len(i) else side*.22
# Generate a real 4096x2048 UV texture for the stock. The texture follows
# the same cylindrical mapping as mesh UVs, not independent camera decals.
# Sample the actual P512 implicit surface for its x/y at every theta.
R=720;theta=np.linspace(-np.pi,np.pi,R,endpoint=False)
rr=np.arange(0,.76,.002,dtype=np.float32)
cx=xc.copy();cy=(carrier+yb)*.5
rad=np.zeros((len(zrow),R),np.float32)
for k in range(len(zrow)):
    if not (field[:,:,k]>0).any():continue
    p=np.array([(cx[k]+np.sin(theta[:,None])*rr-ax[0][0])/step,(cy[k]-np.cos(theta[:,None])*rr-ax[1][0])/step])
    val=ndi.map_coordinates(field[:,:,k],p,order=1,mode="constant",cval=-1,prefilter=False)
    ii=np.max(np.where(val>0,np.arange(len(rr))[None,:],0),axis=1)
    jj=np.minimum(ii+1,len(rr)-1);a=val[np.arange(R),ii];b=val[np.arange(R),jj]
    rad[k]=rr[ii]+.002*np.clip(a/np.maximum(a-b,1e-8),0,1)
rad=np.column_stack((rad,rad[:,0]))
v=views["front"];fh,fwid=v["mask"].shape
samples=[]
for n in ("front","back","left_profile","right_profile"):
    a=views[n]["rgb"];hh,ww=a.shape[:2]
    samples.append(np.median(a[int(.19*hh):int(.34*hh),int(.43*ww):int(.57*ww)].reshape(-1,3),axis=0))
neutral=np.median(np.array(samples),axis=0)
TW,TH=4096,2048
atlas=np.zeros((TH,TW,3),np.uint8)
angs=np.linspace(-np.pi,np.pi,TW)
for j in range(0,TH,48):
    z=np.linspace(.02,-1.02,TH)[j:j+48,None]
    ri=(z-zrow[0])/step
    q=np.broadcast_to(ri,(len(z),TW))
    t=np.broadcast_to(np.linspace(0,R,TW),(len(z),TW))
    radi=ndi.map_coordinates(rad,[q,t],order=1,mode="nearest",prefilter=False)
    x=np.interp(z,zrow,cx)+radi*np.sin(angs)
    y=np.interp(z,zrow,cy)-radi*np.cos(angs)
    zz=np.broadcast_to(z,x.shape)
    xx=(x-v["offset"])*1536+(fwid-1)/2;yy=-zz*1536
    rgb=np.stack([ndi.map_coordinates(v["rgb"][:,:,c],[yy,xx],order=1,mode="nearest",prefilter=False) for c in range(3)],axis=2)
    side=np.abs(x-np.interp(z,zrow,cx))/np.maximum(np.interp(z,zrow,rx_clean),.035)
    frontal=np.clip(np.cos(angs)/.62,0,1)
    lateral=np.clip((.99-side)/.35,0,1)
    face=window(zz,-.865,-.22,.055)*np.clip(np.cos(angs)/.48,0,1)*np.clip((1.02-side)/.25,0,1)
    face=face*face*(3-2*face)
    # Fade the photographed neck shadow out rather than baking it onto the mesh.
    face*=np.clip((zz+.85)/.045,0,1)
    base=neutral[None,None,:]*(1-.030*np.exp(-((zz+.58)/.21)**2))[:,:,None]
    rgb=base*(1-face[:,:,None])+rgb*face[:,:,None]
    atlas[j:j+len(z)]=np.uint8(np.clip(rgb,0,1)*255+.5)
Image.fromarray(atlas).save(O/"P516_skin_atlas.png")
def material(name,img):
    m=bpy.data.materials.new(name);m.use_nodes=True
    node=m.node_tree.nodes.new("ShaderNodeTexImage")
    node.image=bpy.data.images.load(str(img.resolve()),check_existing=False);node.image.pack()
    bs=m.node_tree.nodes.get("Principled BSDF");bs.inputs["Roughness"].default_value=.58
    m.node_tree.links.new(node.outputs["Color"],bs.inputs["Base Color"])
    return m
skinmat=material("P516_skin_UV_4K",O/"P516_skin_atlas.png")
def stock_uv(p):
    z=p[:,2];a=np.arctan2(p[:,0]-np.interp(z,zrow,cx),-(p[:,1]-np.interp(z,zrow,cy)))
    return np.column_stack((a/(2*np.pi)+.5,(z+1.02)/1.04))
def sample_tex(arr,uv):
    u=np.mod(uv[:,0],1)*(arr.shape[1]-1);v=np.clip(1-uv[:,1],0,1)*(arr.shape[0]-1)
    return np.stack([ndi.map_coordinates(arr[:,:,c],[v,u],order=1,mode="nearest",prefilter=False) for c in range(3)],axis=1)/255.
def make_mesh(name,p,faces,uv,mat,tex,norm=None,wrap=False):
    me=bpy.data.meshes.new(name);me.from_pydata(p.tolist(),[],[tuple(f) for f in faces]);me.update()
    ob=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(ob);me.materials.append(mat)
    layer=me.uv_layers.new(name="UVMap")
    # Fix only the back seam, with repeated texture coordinates.
    uv_loop=np.empty((len(me.loops),2),np.float32)
    for f in me.polygons:
        f.use_smooth=True
        ids=np.asarray(f.vertices);q=uv[ids].copy()
        if wrap and np.ptp(q[:,0])>.5:q[q[:,0]<.5,0]+=1
        uv_loop[f.loop_start:f.loop_start+f.loop_total]=q
    layer.data.foreach_set("uv",uv_loop.ravel())
    if norm is not None:
        me.normals_split_custom_set_from_vertices(norm.tolist())
    me.update()
    return ob,sample_tex(tex,uv)
# Mesh original P512 surface once; only make local attachment changes.
p,faces=net(field);faces=np.asarray(faces,np.int32)
# Recalculate stock normals with Blender BMesh once before splitting.
import bmesh
me=bpy.data.meshes.new("P516_reference_stock");me.from_pydata(p.tolist(),[],faces.tolist());me.update()
bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free();me.update()
p=np.array([tuple(v.co) for v in me.vertices]);faces=np.array([tuple(f.vertices) for f in me.polygons],np.int32)
original=p.copy()
# P516: measured sagittal regression. Read the 4K alpha extrema directly,
# without resampling to the 1536 projection used for the preview texture.
# Both side sources are in the existing estimated camera registration.
def native_profile(name):
    im=Image.open(M/(name+".png")).convert("RGBA")
    mask=np.asarray(im.getchannel("A"))>=128
    x0,y0,x1,y1=D[name]["bbox"];h=y1-y0;mid=(x0+x1)/2
    row=np.flatnonzero(mask.any(1));sub=mask[row]
    l=(np.argmax(sub,axis=1)-mid)/h+offset[name]
    r=(mask.shape[1]-1-np.argmax(sub[:,::-1],axis=1)-mid)/h+offset[name]
    z=(y0-row)/h
    order=np.argsort(z)
    return z[order],l[order],r[order]
zq=np.linspace(-.88,-.37,2561)
zl,ll,lr=native_profile("left_profile")
zr,rl,rr=native_profile("right_profile")
target_left=np.interp(zq,zl,ll)
target_right=-np.interp(zq,zr,rr)
target=(target_left+target_right)*.5
# Width of the correction is obtained from the already traced front nose
# and lip boundaries. Taper to zero outside these measured regions.
def width_curve(poly):
    zz=.05-poly[:,1]/383*1.1
    xx=poly[:,0]/383*1.1-.55
    widths=[]
    for z in zq:
        hits=[]
        for i in np.flatnonzero((zz>z)!= (np.roll(zz,-1)>z)):
            j=(i+1)%len(zz)
            hits.append(xx[i]+(xx[j]-xx[i])*(z-zz[i])/(zz[j]-zz[i]))
        widths.append(max(abs(np.array(hits)-nose_x)) if hits else 0.)
    return np.array(widths)
nw=width_curve(trace(nose_outline_px)[::8])
lw=width_curve(trace(lip_outline_px)[::8])
width=np.maximum(nw,lw)
# Smooth weights across the part boundary; nose and lips are the only
# movable regions, chin and the accepted cheeks remain unchanged.
active=ndi.gaussian_filter1d((width>0).astype(float),30,mode="constant")
active=np.clip(active,0,1)
width=np.maximum(ndi.gaussian_filter1d(width,25),.018)
# Actual mesh extrema from triangle-edge crossings at each requested height.
# Edges are sampled by linear interpolation of their endpoints, including
# the original vertices. No guessed desired nose height is introduced.
edges=np.unique(np.sort(np.concatenate([faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,3]],faces[:,[3,0]],faces[:,[0,2]]]),axis=1),axis=0)
mask_edges=(np.maximum(p[edges[:,0],2],p[edges[:,1],2])>=zq[0])&(np.minimum(p[edges[:,0],2],p[edges[:,1],2])<=zq[-1])
ee=edges[mask_edges]
# Vectorized bin-by-bin exact crossing of the fixed z coordinates.
z1=p[ee[:,0],2];z2=p[ee[:,1],2]
edge_lists=[np.flatnonzero((np.minimum(z1,z2)<=z)&(np.maximum(z1,z2)>=z)&(np.abs(z2-z1)>1e-10)) for z in zq]
def sampled_lip_profile(v):
    vals=np.full(len(zq),np.nan)
    for i,(z,ids) in enumerate(zip(zq,edge_lists)):
        if len(ids):
            e=ee[ids];t=(z-z1[ids])/(z2[ids]-z1[ids])
            yy=v[e[:,0],1]+t*(v[e[:,1],1]-v[e[:,0],1])
            vals[i]=yy.min()
    good=np.isfinite(vals);assert good.sum()>len(vals)//2
    return np.interp(zq,zq[good],vals[good])
def error(v):
    cur=sampled_lip_profile(v);m=active>.75
    return float(np.mean(np.abs(cur[m]-target[m]))),cur
def report(cur):
    out={}
    for name,mask in [("nose",nw>0),("lips",lw>0)]:
        for side,tgt in [("left",target_left),("right",target_right)]:
            d=np.abs(cur[mask]-tgt[mask])/H
            out[name+"_"+side]={"mae_H":float(d.mean()),"p95_H":float(np.percentile(d,95)),"max_H":float(d.max())}
    return out
before_err,prior_profile=error(p);fit_history=[before_err/H]
# Remove narrow lateral ripples in the nose/lip surface via a smooth
# compact displacement field. Re-evaluate actual contour after each pass.
zz=p[:,2]
ww=np.interp(zz,zq,width,left=.018,right=.018)
az=np.interp(zz,zq,active,left=0,right=0)
dx=np.abs(p[:,0]-nose_x)/np.maximum(ww*1.35,.022)
lateral=np.clip(1-dx*dx,0,1)**2
frontmask=(p[:,1]<np.interp(zz,zrow,cy))
weight=az*lateral*frontmask
for it in range(16):
    old,cur=error(p)
    residual=ndi.gaussian_filter1d(target-cur,5,mode="nearest")
    delta=np.clip(np.interp(zz,zq,residual,left=0,right=0),-.015,.015)*weight
    choices=[]
    for gain in (.25,.5,.8,1.0):
        q=p.copy();q[:,1]+=gain*delta
        er,pr=error(q);choices.append((er,q,pr))
    er,q,pr=min(choices,key=lambda k:k[0])
    if er>=old-1e-7:break
    # Prevent degrading either source grossly when views disagree.
    if any(np.mean(np.abs(pr[active>.75]-t[active>.75]))>np.mean(np.abs(cur[active>.75]-t[active>.75]))+.0004 for t in (target_left,target_right)):break
    p=q;fit_history.append(er/H)
    print("P516_PROFILE_REGRESSION",it+1,er/H,flush=True)
    if er/H<.001:break
after_err,final_profile=error(p)
profile_report={"before":report(prior_profile),"after":report(final_profile),"mean_H_history":fit_history,"samples":len(zq),"target":"mean of independently registered 4K left/right alpha profiles","actual_source_disagreement_mae_H":float(np.mean(abs(target_left-target_right)[active>.75])/H)}
(O/"P516_profile_measurements.json").write_text(json.dumps({"z_H":(zq/H).tolist(),"left_H":(target_left/H).tolist(),"right_H":(target_right/H).tolist(),"before_H":(prior_profile/H).tolist(),"after_H":(final_profile/H).tolist(),"report":profile_report},indent=2))
# Actual apertures cut in the front stock. Preserve the rest of P512.
eye_specs=[]
for sign,x,z in eyes:
    fy=front_y(x,z)
    eye_specs.append((sign,x,z,fy))
    qx=(p[:,0]-x)/.067;qz=(p[:,2]-z)/.034
    dep=np.exp(-1.8*(qx*qx+qz*qz))
    p[:,1]+=.012*dep*(p[:,1]<np.interp(p[:,2],zrow,cy))
# Record shared surface normals after the local seat formation, before splitting.
me.vertices.foreach_set("co",p.astype(np.float32).ravel());me.update()
norm=np.array([tuple(v.normal) for v in me.vertices])
cent=p[faces].mean(1);isfront=cent[:,1]<np.interp(cent[:,2],zrow,cy)
labels=np.zeros(len(faces),np.int8)
# Source frontal landmarks define a smooth nose/lip boundary. Split the
# exact original surface: identical boundary coordinates and normals.
# Actual closed source outlines, not a large oval cut around the eye/mouth.
pxc,pyc=review_xy(cent)
labels[in_poly(pxc,pyc,trace(nose_outline_px))&isfront]=1
labels[in_poly(pxc,pyc,trace(lip_outline_px))&isfront]=2
for i,(sign,x,z,fy) in enumerate(eye_specs):
    poly=eye_polys[sign];mid=poly.mean(0)
    # Independent lid region follows a slightly enlarged version of the
    # source aperture; all shared skin edges retain exactly the same vertices.
    outer=mid+(poly-mid)*np.array([1.15,1.85])
    labels[in_poly(pxc,pyc,outer)&isfront]=3+i
    labels[in_poly(pxc,pyc,poly)&isfront]=-1
# Source is closed-mouth. No open black slot in the skin at this stage.
# A separate interior remains behind the lips, to be rigged later.
objects=[];colors=[];part_stats={}
def add(ob,col):objects.append(ob);colors.append(col);return ob
uv=stock_uv(original) # preserve the existing texture correspondence during local y correction
for k,name in enumerate(("skin","nose","lips","lid_L","lid_R")):
    ff=faces[labels==k];assert len(ff)>0,name
    ids=np.unique(ff);local=np.full(len(p),-1,np.int32);local[ids]=np.arange(len(ids))
    ob,col=make_mesh("P516_"+name,p[ids],local[ff],uv[ids],skinmat,atlas,norm[ids],True)
    add(ob,col)
    part_stats[name]={"vertices":len(ids),"faces":len(ff),"bounds_H":(np.ptp(p[ids],axis=0)/H).tolist(),"shared_boundary":True}
bpy.data.meshes.remove(me)
# Analytic eyeballs; actual iris color sampled from the registered frontal
# PNG. The eyeball is a full ellipsoid behind the aperture, not pasted skin.
def sphere(name,center,radii,mat,tex,uvfun,segments=96,rings=48):
    verts=[np.array(center)+np.array([0,0,radii[2]])]
    for j in range(1,rings):
        phi=np.pi*j/rings
        for k in range(segments):
            t=2*np.pi*k/segments
            verts.append(np.array(center)+np.array(radii)*[np.sin(phi)*np.cos(t),np.sin(phi)*np.sin(t),np.cos(phi)])
    verts.append(np.array(center)+np.array([0,0,-radii[2]]))
    faces=[]
    for k in range(segments):faces.append((0,1+k,1+(k+1)%segments))
    for j in range(rings-2):
        a=1+j*segments;b=a+segments
        for k in range(segments):faces.append((a+k,b+k,b+(k+1)%segments,a+(k+1)%segments))
    for k in range(segments):faces.append((len(verts)-1,1+(rings-2)*segments+(k+1)%segments,1+(rings-2)*segments+k))
    pp=np.asarray(verts);return make_mesh(name,pp,faces,uvfun(pp),mat,tex)
# Eye front cap shaped to the measured aperture, with a closed back.
# The cap depth is fitted to the approved stock surface, not a fixed-radius
# sphere sticking out of the socket. Internal globe depth remains inferred.
# Cache the original stock's front depth from the implicit volume.
solid=field>0
front_idx=np.argmax(solid,axis=1)
front_valid=solid.any(axis=1)
front_grid=ax[1][front_idx].astype(np.float32)
nearest=ndi.distance_transform_edt(~front_valid,return_distances=False,return_indices=True)
front_grid=front_grid[nearest[0],nearest[1]]
front_grid=ndi.gaussian_filter(front_grid,.65)
del solid,nearest
def depth_at(x,z):
    return ndi.map_coordinates(front_grid,[(x-ax[0][0])/step,(z-ax[2][0])/step],order=1,mode="nearest",prefilter=False)
for sign,x,z,fy in eye_specs:
    poly=eye_polys[sign][::20];N=len(poly);mid=poly.mean(0)
    label="L" if sign<0 else "R"
    # Source-specific 1024px eye map, preserves iris, sclera and catchlight.
    lo=poly.min(0)-3;hi=poly.max(0)+3;sz=1024
    gx,gy=np.meshgrid(np.linspace(lo[0],hi[0],sz),np.linspace(lo[1],hi[1],sz))
    xx=(gx/383*1.1-.55-v["offset"])*1536+(fwid-1)/2;yy=-(.05-gy/383*1.1)*1536
    tex=np.uint8(np.clip(np.stack([ndi.map_coordinates(v["rgb"][:,:,k],[yy,xx],order=1,mode="nearest") for k in range(3)],axis=2),0,1)*255+.5)
    path=O/("P516_eye_"+label+".png");Image.fromarray(tex).save(path);m=material("P516_eye_"+label+"_UV",path)
    verts=[];uvs=[];nr=24
    for back in (False,True):
        for j in range(nr+1):
            t=max(.001,j/nr)
            # Small underlap covers the discrete aperture edge, but the
            # outermost part is recessed under the lid to avoid overlap.
            q=mid+t*1.075*(poly-mid)
            xx=q[:,0]/383*1.1-.55;zz=.05-q[:,1]/383*1.1
            dep=.012*np.exp(-1.8*(((xx-x)/.067)**2+((zz-z)/.034)**2))
            yy=depth_at(xx,zz)+dep
            if back:yy+=.030*(1-t*t)+.009
            else:yy+=.009*t**5-.004*(1-t*t)
            if j==nr:yy=depth_at(xx,zz)+dep+.009
            verts.extend(np.column_stack((xx,yy,zz)));uvs.extend(np.column_stack(((q[:,0]-lo[0])/(hi[0]-lo[0]),1-(q[:,1]-lo[1])/(hi[1]-lo[1]))))
    ff=[];block=(nr+1)*N
    for back in (0,1):
        for j in range(nr):
            for k in range(N):
                a=back*block+j*N+k;b=back*block+j*N+(k+1)%N
                f=(a,b,b+N,a+N);ff.append(f if back==0 else f[::-1])
        ff.append(tuple(back*block+k for k in (range(N-1,-1,-1) if back==0 else range(N))))
    for k in range(N):
        a=nr*N+k;b=nr*N+(k+1)%N;ff.append((a,a+block,b+block,b))
    pp=np.asarray(verts);ob,col=make_mesh("P516_eyeball_"+label,pp,ff,np.asarray(uvs),m,tex)
    bm=bmesh.new();bm.from_mesh(ob.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(ob.data);bm.free();ob.data.update()
    add(ob,col)
    part_stats["eyeball_"+label]={"aperture_trace_review_px":eye_outline_px[sign],"trace_samples":2561,"bounds_H":(np.ptp(pp,axis=0)/H).tolist(),"max_forward_from_seat_H":.004/H,"internal_depth_estimated":True}
# A dark oral cavity behind the narrow lip aperture. Teeth/tongue are
# separate simple geometry, hidden behind the closed mouth for now.
oraltex=np.full((4,4,3),[63,32,34],np.uint8);path=O/"P516_oral.png";Image.fromarray(oraltex).save(path);oralmat=material("P516_oral",path)
mouth_y=front_y(mouth_x,mouth_z)
ob,col=sphere("P516_oral_cavity",(mouth_x,mouth_y+.048,mouth_z),(.053,.018,.012),oralmat,oraltex,lambda p:np.full((len(p),2),.5),64,24);add(ob,col)
# Ears: independently traced lateral silhouette (registered 384px source
# landmarks), fitted to the local stock width. Their internal relief is
# inferred, not recovered by multiview photogrammetry.
# Left profile shown in reference: ear outline read around x=183..230,
# y=157..237. Right profile is mirrored only for attachment orientation.
outline=np.array([[205,158],[215,160],[224,167],[228,177],[226,190],[221,203],[211,216],[202,228],[193,235],[186,231],[184,221],[186,209],[188,196],[188,181],[194,166]],float)
ear_full_trace=trace(outline)
# Preserve left/right observed outer boundaries, not a mirrored ear thickness.
fbound=measured_bounds("front");bbound=reverse_bounds(measured_bounds("back"))
ear_bounds=fbound.copy() # frontal source is authoritative for visible ear spread
ear_front_fit={}
ear_checks={}
ear_review_mesh={}
# Use the actual stock mesh as an occlusion reference, not just its maximum
# frontal width. The facial regression is unchanged from P515.
stock_tree=BVHTree.FromPolygons([Vector(v) for v in p],faces.tolist(),all_triangles=False)
# Keep exact lateral voxel boundary for collision clearance. A smoothed
# surface is used for shape, not to decide whether an ear is buried.
exact_side_maps={}
# Sample stock lateral depth once and smooth it in Y/Z. The old nearest
# voxel query produced a ribbed ear when repeated at every radial vertex.
occupancy=field>0
side_maps={}
for ss in (-1,1):
    idx=np.argmax(occupancy if ss<0 else occupancy[::-1],axis=0)
    if ss>0:idx=len(ax[0])-1-idx
    val=ax[0][idx].astype(np.float32);valid=occupancy.any(axis=0)
    near=ndi.distance_transform_edt(~valid,return_distances=False,return_indices=True)
    exact_side_maps[ss]=val[near[0],near[1]]
    side_maps[ss]=ndi.gaussian_filter(exact_side_maps[ss],1.5)
del occupancy
def smooth_root(ss,y,z):
    return ndi.map_coordinates(side_maps[ss],[(np.asarray(y)-ax[1][0])/step,(np.asarray(z)-ax[2][0])/step],order=1,mode="nearest",prefilter=False)
from scipy.interpolate import CubicSpline
t0=np.linspace(0,1,len(outline)+1);sp=CubicSpline(t0,np.vstack((outline,outline[0])),axis=0,bc_type="periodic")
poly=ear_full_trace[::22];mid=np.array([205,197])
def exact_root(ss,y,z):
    return ndi.map_coordinates(exact_side_maps[ss],[(np.asarray(y)-ax[1][0])/step,(np.asarray(z)-ax[2][0])/step],order=1,mode="nearest",prefilter=False)
def ease(a):
    a=np.clip(a,0,1);return a*a*(3-2*a)
def bins_max(v,ids,nb):
    out=np.full(nb,-np.inf);np.maximum.at(out,ids,v)
    good=np.isfinite(out)
    if not good.any():return np.zeros(nb)
    return np.interp(np.arange(nb),np.flatnonzero(good),out[good])
for side,label,n in [(-1,"L","right_profile"),(1,"R","left_profile")]:
    if profile:
        outline=np.array(profile["ears"][label]["outline"],float)
        poly=trace(outline)[::22]
        mid=np.asarray(profile["ears"][label]["center"],float)
    vv=views[n];hh,ww=vv["mask"].shape
    # Texture crop from the registered full profile, not an arbitrary scaled closeup.
    center_px=mid.copy();extent=np.maximum(np.abs(poly-mid).max(0)*1.3,5) if profile else np.array([34.,48.]);sz=1024
    tx=np.linspace(-1,1,sz);ty=np.linspace(-1,1,sz)
    Xp,Yp=np.meshgrid(center_px[0]+tx*extent[0],center_px[1]+ty*extent[1])
    u=Xp/383*1.1-.55
    if side<0:u=-u
    z=.05-Yp/383*1.1
    ix=(u-vv["offset"])*1536+(ww-1)/2;iy=-z*1536
    tex=np.stack([ndi.map_coordinates(vv["rgb"][:,:,c],[iy,ix],order=1,mode="nearest") for c in range(3)],axis=2)
    tex=np.uint8(np.clip(tex,0,1)*255)
    path=O/("P516_ear_"+label+".png");Image.fromarray(tex).save(path);m=material("P516_ear_"+label+"_UV",path)
    ring_count=24;N=len(poly);verts=[];uvs=[]
    qgrid=np.asarray([mid+max(.002,j/ring_count)*(edge-mid) for j in range(ring_count+1) for edge in poly])
    tgrid=np.repeat(np.maximum(.002,np.arange(ring_count+1)/ring_count),N)
    yy=qgrid[:,0]/383*1.1-.55;zz=.05-qgrid[:,1]/383*1.1
    root=smooth_root(side,yy,zz);exact=exact_root(side,yy,zz)
    ymin=float(yy.min());ymax=float(yy.max())
    free=np.clip((yy-ymin)/max(ymax-ymin,1e-6),0,1)
    # Separate attached anterior strip, free helix and lower lobe.
    # The lobe is determined from the lower portion of the existing
    # source trace, NOT from the angle-dependent hinge taper of P515.
    lobe_min=float(profile["ears"][label]["lobe_y"]) if profile else 211
    lobe=ease((qgrid[:,1]-lobe_min)/max(1.,(poly[:,1].max()-lobe_min)*.6) if profile else (qgrid[:,1]-211)/15)
    # Narrow front attachment band that vanishes at the lower lobe.
    attach=(1-ease((free-.06)/.21))*(1-lobe)
    detached=1-attach
    # Free lower rim must have a full thickness outside the skull. A
    # small clearance floor is a geometry/assembly constraint, not a
    # requested change to the character's profile.
    thickness=.006+.005*lobe+.003*(1-tgrid*tgrid)
    clearance=.0025+.0015*lobe
    helix=.007*np.exp(-((tgrid-.79)/.19)**2)
    concha=.004*np.exp(-((qgrid[:,0]-199)/9)**2-((qgrid[:,1]-199)/15)**2)
    relief=(.004*(1-tgrid*tgrid)+helix-concha)*np.sin(np.pi*tgrid*.5)
    hinge=free**1.15
    # Evaluate assembled projection envelope in front and both oblique
    # views. For a view where the ear is hidden by the head, the stock
    # envelope correctly dominates.
    nb=96;zmin=float(zz.min());zmax=float(zz.max())
    zfit=np.linspace(zmin,zmax,nb)
    ids=np.clip(np.rint((zz-zmin)/(zmax-zmin)*(nb-1)).astype(int),0,nb-1)
    use=(p[:,2]>=zmin-.004)&(p[:,2]<=zmax+.004)
    pp0=p[use];pi=np.clip(np.rint((pp0[:,2]-zmin)/(zmax-zmin)*(nb-1)).astype(int),0,nb-1)
    fits=[]
    for name,wgt in (("front",3.),("left_45",1.),("right_45",1.)):
        a0=angles[name];c0=np.cos(a0);s0=np.sin(a0)
        stock=bins_max(side*(pp0[:,0]*c0+pp0[:,1]*s0),pi,nb)
        bd=measured_bounds(name);ref=side*np.interp(zfit,zrow,bd[:,0 if side<0 else 1])
        fits.append((name,wgt,c0,s0,stock,ref))
    def shape(ang,shift,lower):
        # preserve attachment at the anterior root. Fit a distinct lobe
        # displacement instead of rotating the lobe into the skull.
        proposed=side*root+np.tan(np.radians(ang))*(yy-ymin)*hinge+shift*hinge+lower*lobe+relief
        # For fully free tissue the inner face must clear the real stock.
        required=side*exact+thickness+clearance
        outside=np.maximum(proposed,required)
        # Contact strip is deliberately embedded, transitions continuously.
        attached=side*root+.002
        outer=detached*outside+attach*attached
        return side*outer,side*(outer-thickness)
    def evaluate(ang,shift,lower):
        outer,inner=shape(ang,shift,lower)
        errors={};curves={};err=0.
        for name,wgt,c0,s0,stock,ref in fits:
            est=np.maximum(stock,bins_max(side*(outer*c0+yy*s0),ids,nb))
            # The lower ear is weighted independently so upper helix
            # agreement cannot hide a missing lobe.
            weights=1+1.5*ease((zmax-zfit)/(zmax-zmin)-.48)
            errors[name]=float(np.mean(abs(est-ref))/H)
            curves[name]=est
            err+=wgt*float(np.mean(weights*(est-ref)**2))
        # Check free tissue and the lobe against actual skull boundary.
        d=side*(inner-exact)
        free_mask=attach<.03
        pen=np.maximum(clearance[free_mask]-d[free_mask],0)
        err+=20*float(np.mean(pen*pen))
        return err,errors,curves
    candidates=[(evaluate(a0,s0,l0)[0],a0,s0,l0) for a0 in np.arange(-8,49,4) for s0 in (0,.006,.012) for l0 in (0,.005,.010)]
    _,ang,shift,lower=min(candidates)
    candidates=[(evaluate(a0,s0,l0)[0],a0,s0,l0) for a0 in np.linspace(max(-8,ang-4),min(48,ang+4),9) for s0 in np.linspace(max(0,shift-.004),shift+.004,5) for l0 in np.linspace(max(0,lower-.004),lower+.004,5)]
    err,ang,shift,lower=min(candidates)
    _,errs,curves=evaluate(ang,shift,lower)
    outer,inner=shape(ang,shift,lower)
    # Verify actual visibility with BVH rays from side and +/-45 degrees.
    # This detects the lobe being covered by the skull independently of
    # an overall silhouette score. The attachment strip is excluded.
    outer_xyz=np.column_stack((outer,yy,zz));inner_xyz=np.column_stack((inner,yy,zz))
    lobe_mask=(lobe>.80)&(attach<.03);free_mask=attach<.03
    clearance_actual=side*(inner-exact)
    # Check signed field at both sides of the free lobe, not just X envelope.
    def sdf_points(pp):
        return ndi.map_coordinates(field,[ (pp[:,i]-ax[i][0])/step for i in range(3)],order=1,mode="constant",cval=-1,prefilter=False)
    lobes=np.flatnonzero(lobe_mask);selected=lobes[::max(1,len(lobes)//256)]
    vis={}
    for da in (-45,0,45):
        az=np.radians(side*90+da)
        direction=Vector((np.sin(az),-np.cos(az),0))
        visible=0
        for ix in selected:
            q=Vector(outer_xyz[ix])
            hit,no,idx,dist=stock_tree.ray_cast(q+direction*.0001,direction,2.)
            visible+=int(hit is None)
        vis[str(da)]=float(visible/max(1,len(selected)))
    sf_in=sdf_points(inner_xyz);sf_out=sdf_points(outer_xyz)
    ear_checks[label]={"lobe_samples":int(lobe_mask.sum()),"lobe_inner_inside_stock_fraction":float(np.mean(sf_in[lobe_mask]>0)),"lobe_outer_inside_stock_fraction":float(np.mean(sf_out[lobe_mask]>0)),"free_inner_inside_stock_fraction":float(np.mean(sf_in[free_mask]>0)),"lobe_clearance_min_H":float(np.min(clearance_actual[lobe_mask])/H),"lobe_visibility_from_side_offsets":vis,"projection_mae_H":errs,"fit_objective":float(err),"attachment_fraction":float(np.mean(attach>.5)),"lobe_region_source_review_y_min":211}
    print("P516_EAR_CHECK",label,json.dumps(ear_checks[label]),flush=True)
    # Keep actual lower-lobe vertices and report them on the dimension image.
    ear_review_mesh[label]={"outer":outer_xyz[::4].tolist(),"lobe":outer_xyz[lobe_mask][::4].tolist()}
    for surface in (outer,inner):
        verts.extend(np.column_stack((surface,yy,zz)).tolist())
        uvs.extend(np.column_stack(((qgrid[:,0]-mid[0])/extent[0]*.5+.5,.5-(qgrid[:,1]-mid[1])/extent[1]*.5)).tolist())
    front=next(f for f in fits if f[0]=="front")
    est=curves["front"];stockfr=front[4];fr=front[5]
    ear_front_fit[label]={"yaw_deg":float(ang),"hinge_shift_H":float(shift/H),"lobe_shift_H":float(lower/H),"frontal_mae_H":errs["front"],"z_H":(zfit/H).tolist(),"source_outer_H":(fr/H).tolist(),"predicted_outer_H":(est/H).tolist(),"side_outline_width_H":float(np.ptp(yy)/H),"height_H":float(np.ptp(zz)/H),"max_visible_width_H":float(np.max(np.maximum(est-stockfr,0))/H)}
    ff=[];block=(ring_count+1)*N
    for back in (0,1):
        for j in range(ring_count):
            for k in range(N):
                a=back*block+j*N+k;b=back*block+j*N+(k+1)%N
                face=(a,b,b+N,a+N);ff.append(face if back==0 else face[::-1])
        ff.append(tuple(back*block+k for k in (range(N-1,-1,-1) if back==0 else range(N))))
    for k in range(N):
        a=ring_count*N+k;b=ring_count*N+(k+1)%N;ff.append((a,a+block,b+block,b))
    pp=np.array(verts)
    # Recalculate mesh normals after construction; UVs remain attached.
    ob,col=make_mesh("P516_ear_"+label,pp,ff,np.array(uvs),m,tex)
    bm=bmesh.new();bm.from_mesh(ob.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(ob.data);bm.free();ob.data.update()
    add(ob,col)
    part_stats["ear_"+label]={"bounds_H":(np.ptp(pp,axis=0)/H).tolist(),"source_outline_review_px":outline.tolist(),"trace_samples":2561,"frontal_silhouette_primary":True,"front_fit":ear_front_fit[label],"lobe_checks":ear_checks[label],"internal_relief_estimated":True}
(O/"P516_ear_lobe_audit.json").write_text(json.dumps({"checks":ear_checks,"front_fit":ear_front_fit,"source_trace_review_px":outline.tolist(),"trace_basis":"P515 source trace retained; lower part of trace separately constrained"},indent=2))
del field,rad
# Review via actual geometry, UV texture sampled at vertices. This is a
# diagnostic raster, not a Blender beauty render.
bpy.context.view_layer.update()
vs=[];fs=[];rgbv=[]
for ob,col in zip(objects,colors):
    k=len(vs);vs.extend([ob.matrix_world@v.co for v in ob.data.vertices]);fs.extend(tuple(k+i for i in f.vertices) for f in ob.data.polygons);rgbv.extend(col)
tree=BVHTree.FromPolygons(vs,fs,all_triangles=False);rgbv=np.asarray(rgbv)
def camera(az,el):
    a,e=np.radians([az,el]);d=np.array([np.sin(a)*np.cos(e),-np.cos(a)*np.cos(e),np.sin(e)]);r=np.array([np.cos(a),np.sin(a),0]);u=np.cross(d,r);return r,u,d
def render(az,el=0,W=384,paint=True):
    r,u,d=camera(az,el);grid=np.linspace(-.55,.55,W);center=np.array([0,0,-.5]);im=np.zeros((W,W,3),np.uint8)+35;mask=np.zeros((W,W),bool);normals=np.zeros((W,W,3),np.float32)
    light=Vector((-.30,-.55,.72)).normalized();dv=Vector(-d)
    for iy,yy in enumerate(grid[::-1]):
        for ix,xx in enumerate(grid):
            q,no,idx,dist=tree.ray_cast(Vector(center+r*xx+u*yy+d*2),dv,4)
            if q is None:continue
            mask[iy,ix]=True;normals[iy,ix]=no
            rgb=rgbv[np.asarray(fs[idx])].mean(0) if paint else np.array([.73,.67,.59])
            im[iy,ix]=np.uint8(np.clip(rgb*(.65+.35*max(0,no.dot(light))),0,1)*255)
    return Image.fromarray(im),mask,normals
W=384;panel=Image.new("RGB",(3*W,6*(W+30)),(28,33,39));draw=ImageDraw.Draw(panel);scores={}
for j,(n,a) in enumerate(angles.items()):
    v0=views[n];hh,ww=v0["mask"].shape
    u=np.linspace(-.55,.55,W);z=np.linspace(.05,-1.05,W);xx,yy=np.meshgrid((u-v0["offset"])*1536+(ww-1)/2,-z*1536)
    ref=ndi.map_coordinates(v0["mask"].astype(np.uint8),[yy,xx],order=0,mode="constant",cval=0).astype(bool)
    rgb=np.stack([ndi.map_coordinates(v0["rgb"][:,:,i],[yy,xx],order=1,mode="nearest") for i in range(3)],axis=2)
    src=Image.fromarray(np.where(ref[:,:,None],rgb*255,35).astype(np.uint8))
    clay,pred,_=render(math.degrees(a),W=W,paint=False);paint,_,_=render(math.degrees(a),W=W)
    score=float((ref&pred).sum()/max(1,(ref|pred).sum()));scores[n]=score
    for k,(im,label) in enumerate([(src,n+" source"),(clay,"geometry | IoU %.1f%%"%(score*100)),(paint,"UV textured assembly")]):
        y=j*(W+30);panel.paste(im,(k*W,y+30));draw.text((k*W+5,y+7),label,fill="white")
panel.save(O/"P516_head_comparison.jpg",quality=95)
# Horizontal and vertical inspection, 1 degree each. Record discontinuities
# (not source agreement where no source exists).
inspect={}
for axis in ("horizontal","vertical"):
    T=72;sheet=Image.new("RGB",(6*216,4*234),(28,33,39));dr=ImageDraw.Draw(sheet);records=[]
    for deg in range(360):
        az,el=(deg,0) if axis=="horizontal" else (0,deg)
        _,mask,no=render(az,el,W=T,paint=False)
        good=mask[1:]&mask[:-1];dot=np.sum(no[1:]*no[:-1],axis=2)[good]
        records.append({"degree":deg,"normal_jump_over_35":float(np.mean(dot<np.cos(np.deg2rad(35)))) if len(dot) else None})
        if deg%15==0:
            im,_,_=render(az,el,W=216);k=deg//15;x=k%6*216;y=k//6*234;sheet.paste(im,(x,y+18));dr.text((x+5,y+3),str(deg)+" deg",fill="white")
    sheet.save(O/("P516_"+axis+"_360_review.jpg"),quality=95);inspect[axis]=records
# Save a readable dimension image from the same actual reference coordinates.
Q=Image.new("RGB",(768,510),(28,33,39));dd=ImageDraw.Draw(Q)
for j,n in enumerate(("front","left_profile")):
    v0=views[n];hh,ww=v0["mask"].shape;u=np.linspace(-.55,.55,384);z=np.linspace(.05,-1.05,384)
    xx,yy=np.meshgrid((u-v0["offset"])*1536+(ww-1)/2,-z*1536)
    mask=ndi.map_coordinates(v0["mask"].astype(np.uint8),[yy,xx],order=0,mode="constant",cval=0)>0
    rgb=np.stack([ndi.map_coordinates(v0["rgb"][:,:,i],[yy,xx],order=1,mode="nearest") for i in range(3)],axis=2)
    Q.paste(Image.fromarray(np.where(mask[:,:,None],rgb*255,35).astype(np.uint8)),(j*384,24))
dd.text((8,4),"P516 reference landmarks | H = crown-to-chin estimate",fill="white")
for tr in [*eye_polys.values(),trace(nose_outline_px),trace(lip_outline_px)]:
    dd.line([(float(x),24+float(y)) for x,y in np.vstack((tr[::8],tr[0]))],fill=(60,240,140),width=1)
for x,y in (profile["eye_centers"]+[profile["nose_center"],profile["mouth_center"]] if profile else ((147,179),(235,179),(191,218),(191,273))):
    dd.ellipse((x-3,y+21,x+3,y+27),fill=(60,240,140))
dd.line([(384+float(x),24+float(y)) for x,y in np.vstack((poly,poly[0]))],fill=(60,240,140),width=2)
dd.text((8,420),"Eye center spacing / H = %.3f | Ear side outline / H = %.3f x %.3f"%((eyes[1][1]-eyes[0][1])/H,np.ptp(poly[:,0])*1.1/383/H,np.ptp(poly[:,1])*1.1/383/H),fill="white")
dd.text((8,445),"Source boundary traces; fitted eye cap; ear exterior limited by front/back",fill="white")
Q.save(O/"P516_part_dimensions.jpg",quality=95)
# Dedicated dimension overlay: actual front and profile source, contour
# before/after, measured projection widths and fitted ear yaw.
from PIL import ImageFont
T=1000;sheet=Image.new("RGB",(2*T,1450),(28,33,39));dd2=ImageDraw.Draw(sheet)
try:
    font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",22)
    small=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",18)
except OSError:font=small=None
def text2(x,y,t,fill="white",f=font):dd2.text((x,y),t,fill=fill,font=f)
def xy2(u,z,k=0):return (k*T+(u+.55)/1.1*(T-1),45+(.05-z)/1.1*(T-1))
for k,n in enumerate(("front","left_profile")):
    vv=views[n];hh,ww0=vv["mask"].shape
    u=np.linspace(-.55,.55,T);z=np.linspace(.05,-1.05,T)
    xx0,yy0=np.meshgrid((u-vv["offset"])*1536+(ww0-1)/2,-z*1536)
    mk=ndi.map_coordinates(vv["mask"].astype(np.uint8),[yy0,xx0],order=0,mode="constant",cval=0)>0
    co=np.stack([ndi.map_coordinates(vv["rgb"][:,:,j],[yy0,xx0],order=1,mode="nearest") for j in range(3)],axis=2)
    sheet.paste(Image.fromarray(np.where(mk[:,:,None],co*255,35).astype(np.uint8)),(k*T,45))
    text2(k*T+12,10,n+" | normalized anatomical H")
for curve,col in [(target_left,(90,240,150)),(prior_profile,(255,170,80)),(final_profile,(90,180,255))]:
    ok=active>.15;dd2.line([xy2(u,z,1) for u,z in zip(curve[ok],zq[ok])],fill=col,width=3)
for name,mk in [("nose",nw>0),("lips",lw>0)]:
    ids=np.flatnonzero(mk)
    if len(ids):
        i=ids[np.argmin(target[ids])]
        p0=xy2(target[i],zq[i],1);p1=xy2(final_profile[i],zq[i],1)
        dd2.line([p0,p1],fill=(255,230,80),width=5)
        dd2.ellipse((p0[0]-5,p0[1]-5,p0[0]+5,p0[1]+5),fill=(255,230,80))
        text2(1010,1080+(0 if name=="nose" else 45),name+" tip profile delta / H = %.4f"%((final_profile[i]-target[i])/H))
for label,ss in [("L",-1),("R",1)]:
    e=ear_front_fit[label];z=np.asarray(e["z_H"])*H
    for key,col in [("source_outer_H",(90,240,150)),("predicted_outer_H",(90,180,255))]:
        dd2.line([xy2(ss*u*H,q) for u,q in zip(e[key],z)],fill=col,width=3)
    i=int(np.argmax(np.asarray(e["predicted_outer_H"])-np.asarray(e["source_outer_H"])))
    a0=xy2(ss*e["source_outer_H"][i]*H,z[i]);b0=xy2(ss*e["predicted_outer_H"][i]*H,z[i])
    dd2.line([a0,b0],fill=(255,230,80),width=4)
    text2(12,1080+(0 if label=="L" else 85),label+" ear yaw %.1f deg | front MAE/H %.4f"%(e["yaw_deg"],e["frontal_mae_H"]))
    text2(12,1110+(0 if label=="L" else 85),"height/H %.3f | side width/H %.3f | visible width/H %.3f"%(e["height_H"],e["side_outline_width_H"],e["max_visible_width_H"]),f=small)
text2(12,1310,"Green: source contour | Orange: before | Blue: after")
text2(12,1350,"Yaw is fitted to front visibility; hidden depth and inner ear anatomy are inferred.",f=small)
# Explicit lobe dimensions and actual geometry projection.
for label,ss in [("L",-1),("R",1)]:
    check=ear_checks[label]
    for x,y,z in ear_review_mesh[label]["lobe"]:
        u,v=xy2(x,z,0);dd2.ellipse((u-1,v-1,u+1,v+1),fill=(255,205,70))
        if ss>0:
            u,v=xy2(y,z,1);dd2.ellipse((u-1,v-1,u+1,v+1),fill=(255,205,70))
    text2(1010,1170+(0 if label=="L" else 70),label+" lobe: outer inside %.2f%% | inner inside %.2f%%"%(100*check["lobe_outer_inside_stock_fraction"],100*check["lobe_inner_inside_stock_fraction"]),f=small)
    text2(1010,1198+(0 if label=="L" else 70),"side visibility %.1f%% | min clearance/H %.4f"%(100*check["lobe_visibility_from_side_offsets"]["0"],check["lobe_clearance_min_H"]),f=small)
sheet.save(O/"P516_nose_lip_ear_dimensions.jpg",quality=95)

# Export actual UV textures packed in GLB. Hair and morphs are subsequent steps.
bpy.ops.object.select_all(action="DESELECT")
for ob in objects:ob.select_set(True)
bpy.context.view_layer.objects.active=objects[0]
bpy.ops.export_scene.gltf(filepath=str(O/"P516_head_assy.glb"),export_format="GLB",use_selection=True,export_animations=False)
audit={"character":manifest["character"],"identity_sha256":manifest["identity_sha256"],"revision":"P516","profile_regression":profile_report,"ear_front_fit":ear_front_fit,"ear_lobe_checks":ear_checks,"ear_lobe_clearance_pass":all(c["lobe_inner_inside_stock_fraction"]==0 and c["lobe_outer_inside_stock_fraction"]==0 for c in ear_checks.values()),"base":"P512 deterministic stock geometry","part_traces_manual_from_registered_source":True,"trace_interpolated_samples":2561,"closed_lips":True,"eye_caps_fitted_to_stock":True,"ear_front_back_bounds":True,"local_eye_displacement_max":float(np.max(np.linalg.norm(p-original,axis=1))),"part_specs":part_stats,"part_source_refs":refs,"source_iou":scores,"inspection":inspect,"skin_atlas":[TW,TH],"uv_textures_embedded":True,"internal_eye_ear_depth_estimated":True,"nose_lips_lids_open_patch_shared_boundary":True,"hair_attached":False,"expression_morphs":False,"quality_pass":False,"releaseApproved":False}
(O/"audit.json").write_text(json.dumps(audit,indent=2))
print("P516_COMPLETE",scores,part_stats,flush=True)
