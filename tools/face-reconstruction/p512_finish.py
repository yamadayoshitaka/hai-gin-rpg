"""P512 fresh stock carving. No prior mesh or Blender file is imported.
Six registered silhouettes cut a common scalar field, surface nets reconstruct
the boundary inside Blender. Top/bottom are uncalibrated review references.
Sockets and mating parts are complementary implicit cuts; depth is estimated.
"""
import math,json
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy import ndimage as ndi
from PIL import Image,ImageDraw
O=Path("work/p512");O.mkdir(parents=True,exist_ok=True)
M=Path("work/p506/measure");I=Path("work/p506/intake/corrected")
D=json.loads((M/"measurements.json").read_text())
manifest=json.loads((I/"candidate_manifest.json").read_text())
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
angles={"front":0,"back":math.pi,"left_profile":math.pi/2,"right_profile":-math.pi/2,"left_45":math.pi/4,"right_45":-math.pi/4}
offset={"front":-.005713,"back":.003532,"left_profile":-.050107,"right_profile":.050823,"left_45":-.010705,"right_45":.011112}
# Use normalized full crown-to-neck image height = 1. Anatomical H is .875.
H=.875; views={}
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
shape=tuple(len(a) for a in ax);print("P512_STOCK",shape,flush=True)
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
    print("P512_CUT",name,int(np.count_nonzero(field>0)),flush=True)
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
(O/"P512_face_line_guides.json").write_text(json.dumps(clean_guides))
print("P512_RECONSTRUCTED_STOCK",int((field>0).sum()),flush=True)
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
# Sample the first visible surface from front/back for a given landmark.
def front_surface(x,z):
    i=int(np.argmin(abs(ax[0]-x)));k=int(np.argmin(abs(ax[2]-z)))
    j=np.flatnonzero(field[i,:,k]>0)
    return float(ax[1][j[0]]) if len(j) else -.22
# Dimensioned anatomical controls from P507 source review, not physical mm.
eye_x=.121;eye_z=-.460;nose_z=-.590;lip_z=-.736
part_refs={}
for name in ("eyes_open","eyes_closed","nose_front","nose_side","lips_closed","lips_open","ear_left","ear_right"):
    key="bald/"+name;im=Image.open(I/manifest["slots"][key]["path"]).convert("RGBA")
    a=np.asarray(im);ys,xs=np.where(a[:,:,3]>=128)
    part_refs[name]={"native_size":list(im.size),"alpha_bbox":[int(xs.min()),int(ys.min()),int(xs.max()),int(ys.max())],"aspect":float((xs.max()-xs.min()+1)/(ys.max()-ys.min()+1))}
def ell(cx,cy,cz,rx,ry,rz):
    return ((1-np.sqrt(((X-cx)/rx)**2+((Y-cy)/ry)**2+((Z-cz)/rz)**2))*min(rx,ry,rz)).astype(np.float32)
mat=bpy.data.materials.new("P512_source_projected_skin");mat.use_nodes=True
nodes=mat.node_tree.nodes;node=nodes.new("ShaderNodeVertexColor");node.layer_name="SourceColor"
bs=nodes.get("Principled BSDF");bs.inputs["Roughness"].default_value=.56
mat.node_tree.links.new(node.outputs["Color"],bs.inputs["Base Color"])
def rgb_for(p,norm):
    # Keep frontal facial detail, but do not project ear, neck shadows, or
    # side-view eye/lip features onto unfinished skin stock. Reference skin
    # colors are inferred from clean source samples; not true albedo recovery.
    v=views["front"];h,w=v["rgb"].shape[:2]
    x=(p[:,0]-v["offset"])*1536+(w-1)/2;y=-p[:,2]*1536
    front=np.stack([ndi.map_coordinates(v["rgb"][:,:,j],[y,x],order=1,mode="nearest",prefilter=False) for j in range(3)],axis=1)
    samples=[]
    for n in ("front","back","left_profile","right_profile"):
        a=views[n]["rgb"];hh,ww=a.shape[:2]
        samples.append(np.median(a[int(.19*hh):int(.34*hh),int(.43*ww):int(.57*ww)].reshape(-1,3),axis=0))
    skin=np.median(np.array(samples),axis=0)
    # A subtle skin tone gradient, not a baked directional shadow.
    z=p[:,2]
    shade=1-.035*np.exp(-((z+.60)/.20)**2)
    neutral=skin[None,:]*shade[:,None]
    width=np.maximum(np.interp(z,zrow,rx_clean),.035)
    side=np.abs(p[:,0]-np.interp(z,zrow,xc))/width
    # The geometric front hemisphere and interior of the face alone get
    # projected features. Fade continuously before the temple/ear region.
    center_y=np.interp(z,zrow,yc)
    frontness=np.clip((center_y-p[:,1])/.11,0,1)
    lateral=np.clip((.90-side)/.36,0,1)
    face=window(z,-.835,-.245,.085)*frontness*lateral
    face=face*face*(3-2*face)
    # suppress baked shadows below the mouth; preserve the mouth itself.
    bottom=np.clip((z+.84)/.055,0,1)
    face*=bottom*np.clip((norm[:,2]+.18)/.43,0,1)
    rgb=neutral*(1-face[:,None])+front*face[:,None]
    rgb=np.clip(rgb,0,1)
    return np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
def obj_from_field(name,f,paint=True):
    p,faces=net(f)
    if p is None:raise RuntimeError("Empty cut: "+name)
    me=bpy.data.meshes.new(name);me.from_pydata(p.tolist(),[],faces.tolist());me.update()
    import bmesh
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free();me.update()
    ob=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(ob)
    me.materials.append(mat)
    for face in me.polygons:face.use_smooth=True
    if paint:
        pp=np.array([tuple(v.co) for v in me.vertices]);no=np.array([tuple(v.normal) for v in me.vertices])
        c=rgb_for(pp,no);col=me.color_attributes.new(name="SourceColor",type="FLOAT_COLOR",domain="POINT")
        col.data.foreach_set("color",np.column_stack((c,np.ones(len(c)))).astype(np.float32).ravel())
    print("P512_MESH",name,len(me.vertices),len(me.polygons),flush=True)
    return ob
# STAGE 1: Head stock only. No cavity cuts, no separate face parts.
# Their assembly is explicitly deferred until the 360 review is accepted.
stock=obj_from_field("P512_finished_head_stock",field,True)
del field
bpy.context.view_layer.update()
me=stock.data
vs=[v.co.copy() for v in me.vertices];fs=[tuple(p.vertices) for p in me.polygons]
tree=BVHTree.FromPolygons(vs,fs,all_triangles=False)
cs=np.asarray([tuple(v.color[:3]) for v in me.color_attributes["SourceColor"].data])
import bmesh
bm=bmesh.new();bm.from_mesh(me)
topology={"nonmanifold_edges":sum(not e.is_manifold for e in bm.edges),"vertices":len(me.vertices),"faces":len(me.polygons)}
bm.free()
def camera(az,el=0):
    a,e=np.radians([az,el])
    d=np.array([np.sin(a)*np.cos(e),-np.cos(a)*np.cos(e),np.sin(e)])
    r=np.array([np.cos(a),np.sin(a),0.])
    u=np.cross(d,r)
    return r,u,d
def render(az,el=0,W=112,paint=False,metrics=True):
    r,u,d=camera(az,el);center=np.array([0.,0.,-.50])
    grid=np.linspace(-.55,.55,W)
    im=np.zeros((W,W,3),np.uint8)+35;mask=np.zeros((W,W),bool)
    normals=np.zeros((W,W,3),np.float32)
    dv=Vector(-d);light=Vector((-.32,-.6,.72)).normalized()
    for iy,yy in enumerate(grid[::-1]):
        for ix,xx in enumerate(grid):
            start=center+r*xx+u*yy+d*2
            q,no,face,dist=tree.ray_cast(Vector(start),dv,4)
            if q is None:continue
            mask[iy,ix]=True;normals[iy,ix]=no
            if paint:
                c=cs[np.asarray(fs[face])].mean(0)
            else:c=np.array([.53,.47,.40])
            c=np.clip(c*(.40+.60*max(0,no.dot(light))),0,1)
            im[iy,ix]=np.uint8(np.where(c<=.0031308,12.92*c,1.055*c**(1/2.4)-.055)*255)
    report={}
    if metrics:
        dots=[]
        for axis in (0,1):
            m=np.moveaxis(mask,axis,0);n=np.moveaxis(normals,axis,0)
            ok=m[1:]&m[:-1]
            v=np.sum(n[1:]*n[:-1],axis=2)[ok]
            if len(v):dots.append(v)
        angles_deg=np.degrees(np.arccos(np.clip(np.concatenate(dots),-1,1))) if dots else np.array([180.])
        report={"coverage":float(mask.mean()),"adjacent_normal_angle_p95_deg":float(np.percentile(angles_deg,95)),"normal_angle_over_35_fraction":float(np.mean(angles_deg>35))}
    return Image.fromarray(im),mask,report
# Six reference checks use the original registered geometry. The 720 other
# angle checks are geometric diagnostics, not fake source agreement.
scores={};jaw_scores={}
W=384;panel=Image.new("RGB",(W*3,(W+30)*len(angles)),(28,33,39));dr=ImageDraw.Draw(panel)
for j,(n,a) in enumerate(angles.items()):
    v=views[n];h,w=v["mask"].shape
    # Match the centered projection in render.
    u=np.linspace(-.55,.55,W);z=np.linspace(.05,-1.05,W)
    xx,yy=np.meshgrid((u-v["offset"])*1536+(w-1)/2,-z*1536)
    ref=ndi.map_coordinates(v["mask"].astype(np.uint8),[yy,xx],order=0,mode="constant",cval=0).astype(bool)
    rgb=np.stack([ndi.map_coordinates(v["rgb"][:,:,i],[yy,xx],order=1,mode="nearest") for i in range(3)],axis=2)
    source=np.where(ref[:,:,None],rgb*255,35).astype(np.uint8)
    edge=ref&~ndi.binary_erosion(ref);source[edge]=[80,240,140]
    clay,pred,_=render(math.degrees(a),W=W,paint=False,metrics=False)
    painted,_,_=render(math.degrees(a),W=W,paint=True,metrics=False)
    score=float((pred&ref).sum()/max(1,(pred|ref).sum()))
    scores[n]=score
    jaw_mask=(z[:,None]>=-.91)&(z[:,None]<=-.73)
    jaw_scores[n]=float(((pred&ref)&jaw_mask).sum()/max(1,((pred|ref)&jaw_mask).sum()))
    y=j*(W+30)
    for i,(im,label) in enumerate([(Image.fromarray(source),n+" | source"),(clay,"clay | IoU %.2f%%"%(score*100)),(painted,"color projection")]):
        arr=np.array(im);arr[edge]=[80,240,140]
        panel.paste(Image.fromarray(arr),(i*W,y+30));dr.text((i*W+6,y+8),label,fill="white")
panel.save(O/"P512_head_comparison.jpg",quality=95)
# Show the actual signed guide used for shaping, distinct from raw source.
T=640
guide_sheet=Image.new("RGB",(2*T,T+38),(28,33,39));gd=ImageDraw.Draw(guide_sheet)
for k,n in enumerate(("front","left_profile")):
    v=views[n];h,w=v["mask"].shape
    uu=np.linspace(-.55,.55,T);zz=np.linspace(.05,-1.05,T)
    xx0,yy0=np.meshgrid((uu-v["offset"])*1536+(w-1)/2,-zz*1536)
    mask=ndi.map_coordinates(v["mask"].astype(np.uint8),[yy0,xx0],order=0,mode="constant",cval=0).astype(bool)
    rgb=np.stack([ndi.map_coordinates(v["rgb"][:,:,i],[yy0,xx0],order=1,mode="nearest") for i in range(3)],axis=2)
    img=np.where(mask[:,:,None],rgb*255,35).astype(np.uint8);edge=mask&~ndi.binary_erosion(mask);img[edge]=[245,150,70]
    im=Image.fromarray(img);g=ImageDraw.Draw(im)
    lines=np.asarray(clean_guides["front_ear_free" if k==0 else "side_finished"])
    ok=(zrow>=-1)&(zrow<=0)
    for j in (0,1):
        g.line(list(zip((lines[ok,j]+.55)/1.1*(T-1),(.05-zrow[ok])/1.1*(T-1))),fill=(65,235,150),width=2)
    guide_sheet.paste(im,(k*T,38));gd.text((k*T+8,8),n+" | orange: raw | green: finished guide (ear-free estimate)",fill="white")
guide_sheet.save(O/"P512_face_line_guides.jpg",quality=95)

# Extra inspection of ear seat and jaw underside, colored and clay.
T=360;close=Image.new("RGB",(T*2,(T+22)*6),(28,33,39));dd=ImageDraw.Draw(close)
for j,(az,el) in enumerate([(90,0),(-90,0),(45,-25),(-45,-25),(90,25),(-90,25)]):
    for k,paint in enumerate((False,True)):
        im,_,_=render(az,el,W=T,paint=paint,metrics=False)
        close.paste(im,(k*T,j*(T+22)+22))
        dd.text((k*T+5,j*(T+22)+3),str(az)+" / "+str(el)+" | "+("source color" if paint else "clay"),fill="white")
close.save(O/"P512_ear_jaw_review.jpg",quality=95)
# One-degree full circles, one horizontal and one vertical. Save all
# 720 actual low-res clay renders as two contact sheets, and a separate
# higher resolution overview every 15 degrees.
results={}
for axis in ("horizontal","vertical"):
    tile=84;cols=20;rows=18
    sheet=Image.new("RGB",(cols*tile,rows*(tile+14)),(28,33,39));draw=ImageDraw.Draw(sheet)
    big=208;review=Image.new("RGB",(6*big,4*(big+20)),(28,33,39));d2=ImageDraw.Draw(review)
    rec=[]
    for degree in range(360):
        az,el=(degree,0) if axis=="horizontal" else (0,degree)
        im,_,m=render(az,el,W=tile,paint=False);m["degree"]=degree;rec.append(m)
        x=degree%cols*tile;y=degree//cols*(tile+14);sheet.paste(im,(x,y+14));draw.text((x+3,y+1),str(degree),fill="white")
        if degree%15==0:
            im,_,_=render(az,el,W=big,paint=False,metrics=False);k=degree//15;x=k%6*big;y=k//6*(big+20)
            review.paste(im,(x,y+20));d2.text((x+5,y+4),axis+" "+str(degree)+" deg",fill="white")
        if degree%60==0:print("P512_360",axis,degree,flush=True)
    sheet.save(O/("P512_"+axis+"_360_all.jpg"),quality=92)
    review.save(O/("P512_"+axis+"_360_review.jpg"),quality=95)
    results[axis]=rec
# Save only finished stock. Parts are deliberately not created or attached.
bpy.ops.object.select_all(action="DESELECT");stock.select_set(True)
bpy.context.view_layer.objects.active=stock
bpy.ops.export_scene.gltf(filepath=str(O/"P512_head_stock.glb"),export_format="GLB",use_selection=True,export_animations=False)
audit={"revision":"P512","stage":"head stock finish before sockets or parts","no_prior_mesh":True,"source_views":list(angles),"source_iou":scores,"jaw_band_iou":jaw_scores,"localized_midline_relief":True,"jaw_offaxis_height_transition":True,"carrier_depth_estimated":True,"topology":topology,"inspection_angles":results,"inspection_resolution_px":84,"source_comparison_px":384,"part_refs":part_refs,"parts_attached":False,"part_stage_deferred":True,"ear_seat_provisional":True,"cross_section_rebuilt":True,"ear_free_lateral_guide_inferred":True,"sagittal_profile_constrained":True,"diagonal_shape_exponent_fitted":True,"side_skin_color_estimated":True,"ear_removed_from_stock_intentionally":True,"jaw_local_smoothing":True,"local_color_correction":True,"top_bottom_uncalibrated":True,"quality_pass":False,"releaseApproved":False}
(O/"audit.json").write_text(json.dumps(audit,indent=2))
print("P512_BODY_COMPLETE",scores,"jaw",jaw_scores,topology,flush=True)
