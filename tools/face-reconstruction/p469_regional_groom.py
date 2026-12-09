"""Generic six-view groom measurement and Blender review. No character coordinates.
Input contract: green 6x6 sheet, rows 0 hair+head, 1 bald, 2 hair-only;
columns front, left-facing, right-facing, back, top, underside.
Orthographic registration is inferred, not calibrated photogrammetry.
"""
import os, json, math, hashlib
from pathlib import Path
import bpy
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from skimage.measure import marching_cubes
from mathutils import Vector
SRC=Path(os.environ["GROOM_SHEET"]).resolve()
OUT=Path(os.environ.get("GROOM_OUT","work/p469")).resolve()
OUT.mkdir(parents=True,exist_ok=True)
NAMES=["front","left","right","back","top","bottom"]
A={"source":str(SRC),"sha256":hashlib.sha256(SRC.read_bytes()).hexdigest(),"character":os.environ.get("CHARACTER_ID","unknown"),"review_only":True,"releaseApproved":False,"views":{},"parts":[],"method":"actual scalp ray surface, image structure tensor flow, distributed part strips, clean strand texture","native_detail_increased":False}
def save():
    (OUT/"audit.json").write_text(json.dumps(A,indent=2,allow_nan=False))
save()
sheet=Image.open(SRC).convert("RGB")
raw=np.asarray(sheet)
# Use white grid lines when present; do not count them as foreground.
def edges(axis):
    white=(raw.min(2)>235)&(np.ptp(raw.astype(np.int16),axis=2)<18)
    rate=white.mean(axis=axis)
    idx=np.flatnonzero(rate>.72)
    groups=np.split(idx,np.where(np.diff(idx)>1)[0]+1) if len(idx) else []
    mid=[int(np.mean(g)) for g in groups if len(g)]
    L=len(rate)
    ans=[0]
    for j in range(1,6):
        target=j*L/6
        q=[v for v in mid if abs(v-target)<.065*L]
        ans.append(min(q,key=lambda v:abs(v-target)) if q else round(target))
    ans.append(L)
    assert min(np.diff(ans))>30
    return ans
xs=edges(0);ys=edges(1)
A["grid"]={"x":xs,"y":ys,"sheet_size":list(sheet.size)}
data={}
def mask_of(im):
    # Resample before chroma segmentation. 4K is interpolation, not new detail.
    w,h=im.size
    sc=4096/max(w,h)
    big=np.asarray(im.resize((round(w*sc),round(h*sc)),Image.Resampling.LANCZOS))
    r,g,b=np.moveaxis(big.astype(np.int16),2,0)
    green=(g>90)&(g-np.maximum(r,b)>32)
    white=(np.minimum(np.minimum(r,g),b)>235)&(np.maximum(np.maximum(r,g),b)-np.minimum(np.minimum(r,g),b)<18)
    m=~green
    # White hair is valid; remove only near-white grid pixels at cell edge.
    m[:4,:]&=~white[:4,:];m[-4:,:]&=~white[-4:,:];m[:,:4]&=~white[:,:4];m[:,-4:]&=~white[:,-4:]
    # 512-grid signed fields for bounded runtime; preserve native-scale strands.
    sz=(round(w*512/max(w,h)),round(h*512/max(w,h)))
    mask=np.asarray(Image.fromarray(m.astype(np.uint8)*255).resize(sz,Image.Resampling.BOX))>110
    lab,_=ndi.label(mask);count=np.bincount(lab.ravel());count[0]=0
    mask=np.isin(lab,np.flatnonzero(count>=max(5,int(mask.size*.00008))))
    rgb=np.asarray(im.resize(sz,Image.Resampling.LANCZOS)).copy()
    assert .015<mask.mean()<.95,("invalid crop",im.size,mask.mean())
    return rgb,mask
def bbox(m):
    y,x=np.where(m);return [int(x.min()),int(y.min()),int(x.max()),int(y.max())]
def runs(row):
    ix=np.flatnonzero(row)
    return [(int(v[0]),int(v[-1])) for v in np.split(ix,np.where(np.diff(ix)>1)[0]+1) if len(v)]
for j,n in enumerate(NAMES):
    d={}
    for row,key in enumerate(("full","bald","hair")):
        # proportional margin avoids the white separator and image labels
        mx=max(2,round((xs[j+1]-xs[j])*.018));my=max(2,round((ys[row+1]-ys[row])*.018))
        box=(xs[j]+mx,ys[row]+my,xs[j+1]-mx,ys[row+1]-my)
        im=sheet.crop(box);rgb,m=mask_of(im)
        d[key]={"rgb":rgb,"mask":m,"box":bbox(m),"native":list(im.size),"crop":box}
    data[n]=d
    A["views"][n]={k:{"native_size":v["native"],"mask_size":list(v["mask"].shape[::-1]),"bbox":v["box"],"rows":[runs(r) for r in v["mask"]]} for k,v in d.items()}
    print("MEASURED",n,flush=True)
save()
# Infer registration: align isolated hair to full head+crown by upper outline,
# full and bald by common skull width; use one normalized coordinate system.
# Coordinate conventions x right in front, y rear, z up.
# Use original pixels consistently within each view; no assumption of common
# physical scale between independently generated images.
def band(m,lo=.13,hi=.34):
    x0,y0,x1,y1=bbox(m);h=y1-y0+1
    vals=[]
    for r in m[y0+round(lo*h):y0+round(hi*h)+1]:
        q=np.flatnonzero(r)
        if len(q)>5: vals.append((q[-1]-q[0]+1,(q[-1]+q[0])/2))
    return np.median(vals,axis=0)
# All 4 vertical views aligned to a normalized scalp width/depth. Use bald
# crown height as scale rather than length of hairstyle.
vertical=NAMES[:4]
baldbands={n:band(data[n]["bald"]["mask"]) for n in vertical}
# width/depth ratio inferred from skull silhouette aspect ratios.
ratios=[]
for n in vertical:
    b=data[n]["bald"]["box"];ratios.append(baldbands[n][0]/max(1,b[3]-b[1]+1))
depth=float(np.clip(np.mean(ratios[1:3])/np.mean([ratios[0],ratios[3]]),.65,1.5))
A["scalp_depth_to_width_estimate"]=depth
dirs={"front":(1,0),"left":(0,1),"right":(0,-1),"back":(-1,0)}
for n in vertical:
    d=data[n];b=d["bald"];f=d["full"];h=d["hair"]
    bw,bc=baldbands[n];fw,fc=band(f["mask"]);hw,hc=band(h["mask"])
    target=depth if n in ("left","right") else 1.
    bs=target/bw
    # full/crown widths reflect the hair volume: source hair+head and
    # isolated hair may use different zoom, so align their crown bands.
    # Full vs bald scale from total head extent when available; bounded.
    bh=b["box"][3]-b["box"][1]+1;fh=f["box"][3]-f["box"][1]+1
    fs=bs*np.clip(bh/fh,.65,1.5)
    hs=fs*fw/hw
    crown= (b["box"][1]-f["box"][1])*bs
    crown=float(np.clip(crown,.02,.20))
    for k,s,u,z in (("bald",bs,bc,0.),("full",fs,fc,crown),("hair",hs,hc,crown)):
        d[k]["reg"]=(float(s),float(u),float(d[k]["box"][1]),float(z))
    A["views"][n]["registration"]={k:list(d[k]["reg"]) for k in ("bald","full","hair")}
# Accessory color only a candidate, do not hard-code blue or braid.
# Detect distinct saturated contiguous regions relative to dominant hair color.
# Keep them in the source envelope; report as candidates, never discard by color.
for n in NAMES:
    d=data[n]["hair"];rgb=d["rgb"].astype(float);m=d["mask"]
    sat=(rgb.max(2)-rgb.min(2))/np.maximum(rgb.max(2),1)
    med=float(np.median(sat[m]))
    cand=m&(sat>max(.42,med+.24))
    lab,k=ndi.label(cand);cnt=np.bincount(lab.ravel());cnt[0]=0
    comps=[]
    for i in np.flatnonzero(cnt>max(25,m.sum()*.006)):
        comps.append({"bbox":bbox(lab==i),"area":int(cnt[i])})
    A["views"][n]["distinct_color_candidates"]=comps


from scipy.ndimage import gaussian_filter,gaussian_filter1d,map_coordinates
from mathutils.bvhtree import BVHTree
from mathutils import Vector
A["revision"]="P468"
A["source_projection_texture_used"]=False
FACE=Path(os.environ["GROOM_FACE_BLEND"]).resolve()
assert FACE.is_file(),FACE
bpy.ops.wm.open_mainfile(filepath=str(FACE))
scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update()
skin=bpy.data.objects[os.environ.get("GROOM_SKIN_OBJECT","Character_skin_continuous")]
assert skin.type=="MESH"
faceparts=[o for o in scene.objects if o.type=="MESH" and o.name.startswith("Character_") and not o.name.startswith("Character_hair_")]
assert skin in faceparts
for o in list(scene.objects):
    if o.type=="MESH" and o not in faceparts:o.hide_render=True;o.hide_set(True)
dg=bpy.context.evaluated_depsgraph_get();ev=skin.evaluated_get(dg);me=ev.to_mesh()
head=np.array([tuple(ev.matrix_world@v.co) for v in me.vertices])
tree=BVHTree.FromPolygons([Vector(x) for x in head],[tuple(p.vertices) for p in me.polygons])
ev.to_mesh_clear()
H=float(np.ptp(head[:,2]));top=float(head[:,2].max());assert H>.1
q=head[(head[:,2]>top-.36*H)&(head[:,2]<top-.12*H)]
lo=np.quantile(q,.015,axis=0);hi=np.quantile(q,.985,axis=0)
cx,cy=((lo+hi)/2)[:2];rx,ry=((hi-lo)/2)[:2]
origin=Vector((cx,cy,top-.31*H))
# Actual mesh is authoritative for scalp, not inferred cross-section.
# Sample a smooth polar grid on head from outside, avoiding the face below hairline.
NA=192;NT=101
angles=np.arange(NA)*2*math.pi/NA
theta=np.linspace(0,2.20,NT)
scalp=np.zeros((NA,NT,3),float);miss=0
for i,a in enumerate(angles):
    for j,t in enumerate(theta):
        d=Vector((math.cos(a)*math.sin(t),math.sin(a)*math.sin(t),math.cos(t)))
        hit,no,idx,dist=tree.ray_cast(origin+d*(2*H),-d,3*H)
        if hit is None:
            miss+=1;hit=origin+Vector((rx*d.x,ry*d.y,.31*H*d.z))
        scalp[i,j]=hit
assert miss<NA*NT*.08,("scalp ray misses",miss)
# Smooth source irregularities while retaining measured form. Periodic azimuth.
scalp=gaussian_filter1d(gaussian_filter1d(scalp,2.4,axis=0,mode="wrap"),2.2,axis=1,mode="nearest")
scalp[:,0,:]=np.mean(scalp[:,0,:],axis=0)
def interp(a,t):
    ai=(a%(2*math.pi))*NA/(2*math.pi);ti=np.clip(t,0,theta[-1])*(NT-1)/theta[-1]
    i=int(ai);j=min(NT-2,int(ti));f=ai-i;g=ti-j
    p=(1-f)*((1-g)*scalp[i%NA,j]+g*scalp[i%NA,j+1])+f*((1-g)*scalp[(i+1)%NA,j]+g*scalp[(i+1)%NA,j+1])
    return Vector(p)
# Fit image scale to actual skull upper-band dimensions. Hair/full registration
# remains approximate because generated views are not calibrated cameras.
sourceH=float(np.median([(data[n]["bald"]["box"][3]-data[n]["bald"]["box"][1])*data[n]["bald"]["reg"][0] for n in vertical]))
unit=H/sourceH
def project(n,p):
    d=data[n]["hair"];s,u,v,z=d["reg"];dx,dy=dirs[n]
    U=u+(dx*(p[0]-cx)+dy*(p[1]-cy))/unit/s
    V=v+(z-(p[2]-top)/unit)/s
    return U,V
support_masks={n:data[n]["hair"]["mask"].astype(np.float32) for n in vertical}
def support(n,p):
    U,V=project(n,p);return float(map_coordinates(support_masks[n],[[V],[U]],order=1,mode="constant",cval=0)[0])
# Use front inner silhouette, side and rear hair coverage as evidence of
# hairline. Constrain to upper scalp; don't allow eyebrow/neck contamination.
face_dir={"front":np.array([0,-1]),"left":np.array([-1,0]),"right":np.array([1,0]),"back":np.array([0,1])}
line=[]
for a in angles:
    hdir=np.array([math.cos(a),math.sin(a)])
    ww={n:max(0.,float(hdir@face_dir[n]))**3 for n in vertical}
    ts=np.linspace(.60,2.08,55)
    score=np.array([sum(ww[n]*support(n,interp(a,t)) for n in vertical)/max(1e-7,sum(ww.values())) for t in ts])
    score=gaussian_filter1d(score,1.4)
    front=max(0.,-math.sin(a));rear=max(0.,math.sin(a))
    default=1.42-.38*front+.50*rear
    end=default
    good=np.flatnonzero(score>.58)
    if len(good) and good[0]<12:
        last=int(good[0])
        for k in range(last+1,len(ts)):
            if k-last>5:break
            if score[k]>.58:last=k
        end=float(ts[last])
    # Conservative anatomical guard, angular ranges not character coordinates.
    line.append(float(np.clip(end,.94-.12*front,1.86-.51*front+.19*rear)))
line=gaussian_filter1d(np.asarray(line),5,mode="wrap")
A["hairline_theta"]=line.tolist()
def lim(a):
    x=(a%(2*math.pi))*NA/(2*math.pi);i=int(x);return float(line[i%NA]*(1-x+i)+line[(i+1)%NA]*(x-i))
# Source thickness estimates, smoothed angular support. No abrupt step at pole.
thick=[]
for a in angles:
    d=np.array([math.cos(a),math.sin(a)]);vals=[]
    for t in (.45,.70,.95):
        p=interp(a,t);v=(p-origin).normalized()
        for n in vertical:
            if d@face_dir[n]<.45:continue
            ss=[]
            for h in np.linspace(.012,.12,13):
                if support(n,p+v*(h*H))>.5:ss.append(h)
            if ss:vals.append(max(ss))
    thick.append(float(np.clip(np.median(vals) if vals else .035,.018,.075)))
thick=gaussian_filter1d(np.asarray(thick),6,mode="wrap")
A["hair_thickness_fraction"]=thick.tolist()
def surface(x,y,off=0):
    r=min(1.,math.hypot(x,y));a=math.atan2(y,x) if r>1e-8 else 0.
    t=r*lim(a)
    p=interp(a,t);rad=(p-origin).normalized()
    # Crown center does not depend on azimuth; continuous surface.
    k=int((a%(2*math.pi))*NA/(2*math.pi))%NA
    th=(1-r)*float(np.mean(thick))+r*thick[k]
    th*=.78+.22*math.sin(math.pi*r)
    return p+rad*(H*(th+off))
# Read actual top-view texture orientation via structure tensor; avoid
# green boundaries and accessories. Tangent sign is chosen outwards from part.
d=data["top"]["hair"];m=d["mask"];rgb=d["rgb"].astype(float)/255
y0,x0=np.where(m);xmin,xmax=int(x0.min()),int(x0.max());ymin,ymax=int(y0.min()),int(y0.max())
gray=rgb@np.array([.299,.587,.114])
clean=ndi.binary_erosion(m,iterations=7)
g=gaussian_filter(gray,1.6)
gy,gx=np.gradient(g)
Jxx=gaussian_filter(gx*gx,5);Jyy=gaussian_filter(gy*gy,5);Jxy=gaussian_filter(gx*gy,5)
ang=.5*np.arctan2(2*Jxy,Jxx-Jyy)+math.pi/2
coh=np.sqrt((Jxx-Jyy)**2+4*Jxy*Jxy)/np.maximum(Jxx+Jyy,1e-10)
# Top template has forehead at bottom. Convert normalized scalp disk to pixel.
def topcoord(x,y):
    return (xmin+xmax)/2+x*(xmax-xmin)/2,(ymin+ymax)/2-y*(ymax-ymin)/2
# Infer center part from narrow, coherent nearly vertical strand/ridge band.
# Search central 35% for a continuous path via dynamic programming; no hardcoded x.
YY=np.linspace(-.86,.86,96)
XX=np.linspace(-.34,.34,61)
cost=np.empty((len(YY),len(XX)))
for j,y in enumerate(YY):
    u,v=topcoord(XX,y)
    v=np.full_like(u,v)
    a=map_coordinates(ang,[v,u],order=1,mode="nearest")
    c=map_coordinates(coh,[v,u],order=1,mode="nearest")
    l=map_coordinates(gray,[v,u],order=1,mode="nearest")
    ok=map_coordinates(clean.astype(float),[v,u],order=1,mode="nearest")
    # Prefer coherent sagittal feature, softly centered, dark or light ridge.
    cost[j]=.65*(1-np.abs(np.sin(a))*c)+.30*np.abs(XX)+.4*(1-ok)-.08*np.abs(l-np.median(l))
dp=cost[0].copy();back=np.zeros(cost.shape,np.int32)
for j in range(1,len(YY)):
    tmp=dp[:,None]+.018*np.abs(np.arange(len(XX))[:,None]-np.arange(len(XX))[None,:])**1.6
    back[j]=np.argmin(tmp,axis=0);dp=cost[j]+tmp[back[j],np.arange(len(XX))]
ix=int(np.argmin(dp));seam=[]
for j in range(len(YY)-1,-1,-1):
    seam.append(float(XX[ix]));ix=back[j,ix]
seam=gaussian_filter1d(np.array(seam[::-1]),4)
A["part_trace_top_normalized"]=[[float(y),float(x)] for y,x in zip(YY,seam)]
A["mean_top_structure_coherence"]=float(np.mean(coh[clean]))
A["part_is_inferred"]=True
def part(y):
    return float(np.interp(y,YY,seam))*max(0,1-y*y)**.5
clean_float=clean.astype(np.float32)
def flow_slope(x,y):
    u,v=topcoord(x,y);a=float(map_coordinates(ang,[[v],[u]],order=1,mode="nearest")[0])
    c=float(map_coordinates(coh,[[v],[u]],order=1,mode="nearest")[0])
    ok=float(map_coordinates(clean_float,[[v],[u]],order=1,mode="nearest")[0])
    # dy/dx in normalized coordinates; near vertical directions are ambiguous.
    return float(np.clip(-math.sin(a)/(math.cos(a)+1e-5),-1.2,1.2)*c*ok)
# Construct an orientation-informed bijective disk warp. Streamline tracks
# distributed along sagittal part, never all rooted at crown center.
# Monotonic remapping at every column prevents overlapping strips or holes.
NR=96;NC=60
seed=np.linspace(-1,1,NR+1)
warps={}
for side in (-1,1):
    w=np.tile(seed[:,None],(1,NC+1))
    for k in range(1,NC+1):
        t=(k-1)/NC;y=w[:,k-1]
        yy=y.copy()
        for j in range(1,NR):
            edge=side*math.sqrt(max(0,1-y[j]**2));p=part(y[j]);x=p+(edge-p)*t
            sl=flow_slope(x,y[j]);yy[j]+=sl*(edge-p)/NC*.53*(1-t)*max(0,1-y[j]**2)
        yy[0]=-1;yy[-1]=1
        # Strict ordering; mild regularization prevents very thin patches.
        yy=.98*yy+.02*seed
        for j in range(1,NR):yy[j]=max(yy[j],yy[j-1]+.004)
        for j in range(NR-1,0,-1):yy[j]=min(yy[j],yy[j+1]-.004)
        w[:,k]=yy
    warps[side]=w
A["flow_path_count"]=2*(NR+1)
# Clean source colors and create a strand-aligned texture, without image projection.
samples=[]
for n in NAMES:
    d=data[n]["hair"];r=d["rgb"].astype(float)/255;m=ndi.binary_erosion(d["mask"],iterations=6)
    rr,gg,bb=np.moveaxis(r,2,0);m&=~((gg>rr+.035)&(gg>bb+.035))
    sat=(r.max(2)-r.min(2))/np.maximum(r.max(2),1e-5)
    if m.any():
        m&=sat<min(1,float(np.median(sat[m]))+.20);samples.extend(r[m][::10])
assert len(samples)>100
color=np.median(np.asarray(samples),axis=0);A["hair_color_srgb"]=color.tolist()
rng=np.random.default_rng(468)
W=256;T=512
noise=gaussian_filter1d(rng.normal(0,1,W),.70)
noise=(noise-np.mean(noise))/max(np.std(noise),1e-6)
xx=np.arange(W)[None,:];tt=np.linspace(0,1,T)[:,None]
tone=1+.037*noise[None,:]+.028*np.sin(xx*1.9+tt*4)+.025*np.sin(tt*math.pi)-.06*(1-tt)**5
texture=np.uint8(np.clip(color[None,None,:]*tone[:,:,None]*255,0,255))
p=OUT/"strand_texture.png";Image.fromarray(texture).save(p)
def material(name,factor,tex=False):
    m=bpy.data.materials.new(name);m.use_nodes=True
    bs=m.node_tree.nodes.get("Principled BSDF");bs.inputs["Base Color"].default_value=(*tuple(float(np.clip(c*factor,0,1))**2.2 for c in color),1);bs.inputs["Roughness"].default_value=.46
    m.diffuse_color=bs.inputs["Base Color"].default_value
    if tex:
        node=m.node_tree.nodes.new("ShaderNodeTexImage");node.image=bpy.data.images.load(str(p),check_existing=True);node.image.pack();node.extension="EXTEND"
        m.node_tree.links.new(node.outputs["Color"],bs.inputs["Base Color"])
    return m
base=material("Scalp hair substrate",.83);flow=material("Clean source-colour directional strands",1.,True)
hair=[]
def mesh(name,v,f,mat,uvs=None):
    me=bpy.data.meshes.new(name);me.from_pydata(v,[],f);me.update()
    o=bpy.data.objects.new(name,me);scene.collection.objects.link(o);me.materials.append(mat)
    for q in me.polygons:q.use_smooth=True
    if uvs is not None:
        uv=me.uv_layers.new(name="Along strand")
        for q in me.polygons:
            for l in q.loop_indices:uv.data[l].uv=uvs[me.loops[l].vertex_index]
    hair.append(o);return o

# Regional sculpting, not a single cap. Construct root-to-edge locks as
# independently editable surfaces in seven semantic/anatomical groups.
# Regional assignment is inferred from normalized scalp coordinates and
# source silhouettes, not from character identity.
A["revision"]="P469"
A["method"]="actual bald scalp with separate front, tendrils, lateral, occipital and nape geometry; source flow-guided regional patches"
A["region_counts"]={}
A["region_definition"]="anatomical scalp regions with image-derived flow and hairline; semantic labels are inferred"
collections={}
def group(o,region):
    if region not in collections:
        c=bpy.data.collections.new("Hair_"+region);scene.collection.children.link(c);collections[region]=c
    for c in list(o.users_collection):c.objects.unlink(o)
    collections[region].objects.link(o)
    o["hair_region"]=region
    A["region_counts"][region]=A["region_counts"].get(region,0)+1
# Refine cap elevation from actual image coverage. Curved relief varies with
# front/side/back rather than an even radial displacement. Foundation is
# split into separate flow panels; no full-head shell mesh is created.
def regional_surface(x,y,off=0,region=""):
    r=min(1.,math.hypot(x,y));a=math.atan2(y,x) if r>1e-8 else 0.
    t=r*lim(a)
    p=interp(a,t);rad=(p-origin).normalized()
    k=int((a%(2*math.pi))*NA/(2*math.pi))%NA
    measured=(1-r)*float(np.mean(thick))+r*thick[k]
    # Use scalp clearance at roots; bring ends close to the scalp instead
    # of a uniform helmet edge. Smooth transitions across patch boundaries.
    taper=.62+.38*math.sin(math.pi*min(r,.999))**.55
    profile=measured*taper
    return p+rad*(H*(profile+off))
# Partition the flow field by its distributed roots and terminal regions.
# Front/side/back sections use different sweep curvature and widths;
# rear edge is separated as the nape. All patch geometry is disjoint
# except shared edge coordinates (no stacked coincident surfaces).
bounds=[(-1.,-.38,"front"),(-.38,.35,"side"),(.35,1.,"back")]
for side in (-1,1):
    suffix="L" if side<0 else "R"
    w=warps[side]
    for aa,bb,zone in bounds:
        first=(aa+1)*NR/2;last=(bb+1)*NR/2
        nlocks=max(4,int(round((bb-aa)*13)))
        for i in range(nlocks):
            lo=first+(last-first)*i/nlocks;hi=first+(last-first)*(i+1)/nlocks
            # Split the rear terminal section as an independently editable nape.
            ranges=[(0.,.72,"back_"+suffix),(.72,1.,"nape_"+suffix)] if zone=="back" else [(0.,1.,zone+"_"+suffix)]
            for start,end,region in ranges:
                v=[];uv=[];f=[];K=13;L=max(12,round((end-start)*58))
                for j in range(L+1):
                    t=start+(end-start)*j/L
                    ck=t*NC;c0=min(NC-1,int(ck));cf=ck-c0
                    for k in range(K):
                        u=k/(K-1);ri=lo+(hi-lo)*u
                        a0=min(NR-1,int(ri));a1=a0+1;rf=ri-a0
                        y=float((1-rf)*((1-cf)*w[a0,c0]+cf*w[a0,c0+1])+rf*((1-cf)*w[a1,c0]+cf*w[a1,c0+1]))
                        edge=side*math.sqrt(max(0,1-y*y));x0=part(y)
                        x=x0+(edge-x0)*t
                        # Higher, broader lock relief near the front and sides.
                        # End taper suppresses straight cut helmet edges.
                        ridge=(.014 if zone=="front" else .010 if zone=="side" else .012)
                        bump=ridge*(math.sin(math.pi*u)**1.25)*(.25+.75*math.sin(math.pi*t)**.7)
                        v.append(tuple(regional_surface(x,y,bump,region)));uv.append((u,t))
                for j in range(L):
                    for k in range(K-1):
                        a=j*K+k;q=(a,a+1,a+K+1,a+K)
                        f.append(q if side<0 else q[::-1])
                o=mesh("Hair_%s_%02d"%(region,i),v,f,flow,uv);group(o,region)
# Forelocks and tendrils: infer the frontal inner edge and follow it
# down to the last thin supported run. Do not use broad detached bars.
d=data["front"]["hair"];m=d["mask"];s,u0,v0,z0=d["reg"];b=d["box"];height=b[3]-b[1]+1
def ribbon(name,pts,ws,region):
    pts=np.asarray(pts);ws=np.asarray(ws)
    pts=gaussian_filter1d(pts,2.2,axis=0);ws=gaussian_filter1d(ws,2.0)
    ix=np.unique(np.rint(np.linspace(0,len(pts)-1,min(96,len(pts)))).astype(int));pts=pts[ix];ws=ws[ix]
    v=[];f=[];uv=[];K=18
    for i,xyz in enumerate(pts):
        p=Vector(xyz);axis=Vector(pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)])
        if axis.length<1e-8:axis=Vector((0,0,-1))
        axis.normalize();n=Vector((0,-1,0));n-=axis*n.dot(axis)
        if n.length<1e-8:n=Vector((1,0,0));n-=axis*n.dot(axis)
        n.normalize();side=axis.cross(n)
        w=float(np.clip(ws[i]/2,.0018*H,.09*H))
        for k in range(K):
            a=2*math.pi*k/K
            q=p+side*w*math.cos(a)+n*w*.30*math.sin(a);v.append(tuple(q));uv.append((k/K,i/max(1,len(pts)-1)))
    for i in range(len(pts)-1):
        for k in range(K):f.append((i*K+k,i*K+(k+1)%K,(i+1)*K+(k+1)%K,(i+1)*K+k))
    f.extend([tuple(reversed(range(K))),tuple((len(pts)-1)*K+k for k in range(K))])
    o=mesh(name,v,f,flow,uv);group(o,region)
def front_depth(x,z):
    hit,no,_,dist=tree.ray_cast(Vector((x,cy-2*H,z)),Vector((0,1,0)),4*H)
    if hit is not None:return float(hit.y-.018*H)
    return None
for side in (-1,1):
    suffix="L" if side<0 else "R"
    # Find the separated inner silhouette; its upper edge is the source
    # for broad front lock, lower continuous narrow runs for tendril.
    rows=[]
    for j in range(b[1]+round(.16*height),b[3]+1):
        rr=[(l,r) for l,r in runs(m[j]) if ((l+r)/2-u0)*side>0 and (r<u0-2 if side<0 else l>u0+2)]
        if rr:rows.append((j,rr))
    if len(rows)<15:continue
    traces=[];last=None
    for j,rr in rows:
        # Prefer inner edge of broad fringe; when split, follow previous
        # trajectory rather than jump to other hair or accessory.
        def center(q):
            l,r=q;return (r-.24*(r-l)) if side<0 else (l+.24*(r-l))
        q=min(rr,key=lambda q:abs(center(q)-(last if last is not None else u0)))
        l,r=q;c=center(q)
        if last is not None and abs(c-last)>.055*height:continue
        last=c;x=cx+(c-u0)*s*unit;z=top+(z0-(j-v0)*s)*unit
        # Limit profile correspondence to front third; prefer actual
        # head surface for upper roots and avoid behind-eye vertices.
        yy=[]
        for n in ("left","right"):
            e=data[n]["hair"];ss,uu,vv,zz=e["reg"];row=round(vv+(zz-(z-top)/unit)/ss)
            if 0<=row<e["mask"].shape[0]:
                idx=np.flatnonzero(e["mask"][row]);t=(idx-uu)*ss*unit*(1 if n=="left" else -1)
                if len(t):yy.append(float(np.quantile(t,.10)))
        if not yy:continue
        y=cy+float(np.median(yy));fy=front_depth(x,z)
        if fy is not None:y=min(y,fy)
        w0=min((r-l+1)*s*unit*.55,.16*H)
        traces.append((j,x,y,z,w0))
    if len(traces)<16:continue
    # Broad swept forelock plus separate, narrower freely hanging tip.
    cut=next((i for i,t in enumerate(traces) if i>len(traces)*.28 and t[4]<.045*H),int(len(traces)*.66))
    cut=max(8,min(len(traces)-7,cut))
    upper=traces[:cut+1];lower=traces[max(0,cut-3):]
    # Root extends upward along the measured scalp toward distributed part.
    root=regional_surface(side*.10,-.47,.009)
    target=np.array(upper[0][1:4])
    pts=[tuple(root*(1-t)+Vector(target)*t) for t in np.linspace(0,1,9,endpoint=False)]+[t[1:4] for t in upper]
    ww=[max(.022*H,upper[0][4]*(.5+.5*t)) for t in np.linspace(0,1,9,endpoint=False)]+[t[4] for t in upper]
    ribbon("Hair_front_swept_"+suffix,pts,ww,"front_"+suffix)
    if len(lower)>=7:
        widths=[max(.003*H,min(t[4],.045*H))*min(1.,max(.16,(len(lower)-i)/8)) for i,t in enumerate(lower)]
        ribbon("Hair_tendril_"+suffix,[t[1:4] for t in lower],widths,"tendril_"+suffix)
    A["parts"].append({"role":"front inner boundary trace","side":suffix,"samples":len(traces),"split":cut})
# Gentle clearance adjustment on scalp regions only. Do not flatten
# tendrils onto the face; they must retain independent paths.
for o in hair:
    for v in o.data.vertices:
        p=o.matrix_world@v.co
        hit,no,_,dist=tree.find_nearest(p)
        if hit is not None and dist<.08*H and (p-hit).dot(no)<.0025*H:
            v.co=o.matrix_world.inverted()@(hit+no*.0035*H)
A["full_head_shell_mesh"]=False
A["regional_groups"]=list(collections)
# Check winding on every mesh, correct normals; no thickness modifier to avoid
# coincident inner shells. Preserve original face materials and shape keys.
bpy.ops.object.select_all(action="DESELECT")
for o in hair:
    o.select_set(True);bpy.context.view_layer.objects.active=o
    bpy.ops.object.mode_set(mode="EDIT");bpy.ops.mesh.select_all(action="SELECT");bpy.ops.mesh.normals_make_consistent(inside=False);bpy.ops.object.mode_set(mode="OBJECT");o.select_set(False)
    A["parts"].append({"name":o.name,"vertices":len(o.data.vertices)})
# Record actual near-surface negative signed distance, diagnostic not full test.
bad=0;tested=0
for o in hair:
    for v in o.data.vertices:
        p=o.matrix_world@v.co
        hit,no,_,dist=tree.find_nearest(p)
        if hit is not None and dist<.10*H:
            tested+=1
            if (p-hit).dot(no)<-.002*H:bad+=1
A["near_scalp_penetrating_vertices"]=bad;A["near_scalp_tested_vertices"]=tested
A["scalp_raycast_misses"]=miss
for o in list(scene.objects):
    if o.type=="MESH" and o not in faceparts+hair:bpy.data.objects.remove(o,do_unlink=True)
for o in faceparts+hair:o.hide_set(False);o.hide_render=False
bpy.ops.object.select_all(action="DESELECT")
for o in faceparts+hair:o.select_set(True)
bpy.context.view_layer.objects.active=skin
A["face_mesh_count"]=len(faceparts);A["hair_mesh_count"]=len(hair);A["geometry_generated"]=True
A["limitations"]=["Regional masks inferred from scalp coordinates and source traces, not verified semantic segmentation","Braids and ornaments not reconstructed; no dynamics","No verified complete collision or likeness gate","Other characters require matching sheet and bald head checkpoint"]
save()
out=OUT/"P469_assembled_groom.glb"
bpy.ops.export_scene.gltf(filepath=str(out),export_format="GLB",use_selection=True,export_draco_mesh_compression_enable=False,export_animations=False)
assert out.stat().st_size>10000
A["completed"]=True;save()
print("P469_COMPLETE",len(hair),bad,tested,flush=True)
