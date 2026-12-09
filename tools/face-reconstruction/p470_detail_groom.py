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
OUT=Path(os.environ.get("GROOM_OUT","work/p470")).resolve()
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


# P470: independently traced appendages; anatomical regions remain generic.
A["revision"]="P470";A["method"]="scalp-based regional locks plus independently measured front tendrils, temple locks and posterior nape"
A["region_counts"]={};A["detail_evidence"]={};A["full_head_shell_mesh"]=False
collections={}
def group(o,region):
    if region not in collections:
        col=bpy.data.collections.new("Hair_"+region);scene.collection.children.link(col);collections[region]=col
    for col in list(o.users_collection):col.objects.unlink(o)
    collections[region].objects.link(o);o["hair_region"]=region
    A["region_counts"][region]=A["region_counts"].get(region,0)+1
# Upper scalp patches only. Reduce uniform thickness and retain flow-guided
# surface. Lower temporal and posterior hair are independent lofts.
def upper_surface(x,y,off=0):
    r=min(1.,math.hypot(x,y));a=math.atan2(y,x) if r>1e-8 else 0.
    p=interp(a,r*lim(a));rad=(p-origin).normalized()
    k=int((a%(2*math.pi))*NA/(2*math.pi))%NA
    t=(1-r)*float(np.mean(thick))+r*thick[k]
    return p+rad*(H*(t*(.72+.18*math.sin(math.pi*r))+off))
for side in (-1,1):
    suffix="L" if side<0 else "R";w=warps[side]
    for aa,bb,zone in [(-1.,-.38,"front"),(-.38,.35,"side"),(.35,1.,"back")]:
        first=(aa+1)*NR/2;last=(bb+1)*NR/2;nlocks=max(4,int(round((bb-aa)*12)))
        for i in range(nlocks):
            lo=first+(last-first)*i/nlocks;hi=first+(last-first)*(i+1)/nlocks
            v=[];uv=[];f=[];K=11;L=48
            for j in range(L+1):
                t=j/L;ck=t*NC;c0=min(NC-1,int(ck));cf=ck-c0
                for k in range(K):
                    u=k/(K-1);ri=lo+(hi-lo)*u;a0=min(NR-1,int(ri));rf=ri-a0
                    y=float((1-rf)*((1-cf)*w[a0,c0]+cf*w[a0,c0+1])+rf*((1-cf)*w[a0+1,c0]+cf*w[a0+1,c0+1]))
                    edge=side*math.sqrt(max(0,1-y*y));x0=part(y);x=x0+(edge-x0)*t
                    bump=.008*math.sin(math.pi*u)**1.5*(.15+.85*math.sin(math.pi*t)**.65)
                    v.append(tuple(upper_surface(x,y,bump)));uv.append((u,t))
            for j in range(L):
                for k in range(K-1):
                    a=j*K+k;q=(a,a+1,a+K+1,a+K);f.append(q if side<0 else q[::-1])
            region=zone+"_"+suffix;group(mesh("Hair_"+region+"_%02d"%i,v,f,flow,uv),region)
# Remove saturated accessory candidates and chroma spill from measured
# silhouette tracks, not from the underlying supplied source images.
def cleanmask(n):
    d=data[n]["hair"];rgb=d["rgb"].astype(float)/255;m=d["mask"].copy()
    rr,gg,bb=np.moveaxis(rgb,2,0)
    sat=(rgb.max(2)-rgb.min(2))/np.maximum(rgb.max(2),1e-5)
    chroma=(gg>rr+.07)&(gg>bb+.07)
    med=np.median(sat[m]);acc=(sat>max(.40,med+.24))
    # Distinct accessory regions only when markedly unlike sampled hair colour.
    diff=np.linalg.norm(rgb-color[None,None,:],axis=2)
    return m&~chroma&~(acc&(diff>.24))
cm={n:cleanmask(n) for n in vertical}
def world_row(n,j):
    d=data[n]["hair"];s,u,v,z=d["reg"];return top+(z-(j-v)*s)*unit
def world_u(n,x):
    s,u,_,_=data[n]["hair"]["reg"];return (x-u)*s*unit
def row_for(n,z):
    s,u,v,t=data[n]["hair"]["reg"];return int(round(v+(t-(z-top)/unit)/s))
def spans(n,z):
    j=row_for(n,z);m=cm[n]
    if j<0 or j>=m.shape[0]:return []
    return [(world_u(n,l),world_u(n,r)) for l,r in runs(m[j]) if r-l>=1]
def surface_depth(x,z,back=False):
    direction=-1 if back else 1
    hit,no,_,_=tree.ray_cast(Vector((x,cy-direction*2*H,z)),Vector((0,direction,0)),4*H)
    return None if hit is None else float(hit.y+(-direction)*.018*H)
def profile_depth(z,front=True):
    q=[]
    for n in ("left","right"):
        a=spans(n,z)
        if a:
            p=np.array(a).ravel()*(1 if n=="left" else -1)
            q.append(float(np.quantile(p,.12 if front else .88)))
    return cy+float(np.median(q)) if q else None
# Parallel-transport cross section: stable orientation, no abrupt flips.
# Smooth 3D trajectory, tapered thickness and curved cross-section.
def loft(name,pts,widths,region,normal=(0,-1,0),depth_ratio=.28):
    pts=np.asarray(pts,float);ws=np.asarray(widths,float)
    if len(pts)<6:return None
    keep=np.r_[True,np.linalg.norm(np.diff(pts,axis=0),axis=1)>1e-6*H]
    pts=pts[keep];ws=ws[keep]
    if len(pts)<6:return None
    ar=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]
    if ar[-1]<.025*H:return None
    ts=np.linspace(0,ar[-1],min(100,max(30,len(pts))))
    pts=np.column_stack([np.interp(ts,ar,pts[:,k]) for k in range(3)])
    pts=gaussian_filter1d(pts,2.1,axis=0,mode="nearest")
    ws=gaussian_filter1d(np.interp(ts,ar,ws),2,mode="nearest")
    v=[];uv=[];f=[];K=18;prev=None
    for i,p0 in enumerate(pts):
        p=Vector(p0);tangent=Vector(pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)])
        if tangent.length<1e-8:tangent=Vector((0,0,-1))
        tangent.normalize()
        n=Vector(normal) if prev is None else prev.copy();n-=tangent*n.dot(tangent)
        if n.length<1e-5:n=tangent.cross(Vector((1,0,0)))
        if n.length<1e-5:n=tangent.cross(Vector((0,1,0)))
        n.normalize();prev=n.copy();side=tangent.cross(n).normalized()
        t=i/(len(pts)-1);taper=min(1.,max(.10,(1-t)/.13))
        w=float(np.clip(ws[i]/2,.0015*H,.085*H))*taper
        for k in range(K):
            a=2*math.pi*k/K
            v.append(tuple(p+side*w*math.cos(a)+n*w*depth_ratio*math.sin(a)));uv.append((k/K,t))
    for i in range(len(pts)-1):
        for k in range(K):f.append((i*K+k,i*K+(k+1)%K,(i+1)*K+(k+1)%K,(i+1)*K+k))
    f.extend([tuple(reversed(range(K))),tuple((len(pts)-1)*K+k for k in range(K))])
    o=mesh(name,v,f,flow,uv);group(o,region)
    A["detail_evidence"].setdefault(region,[]).append({"length_over_head_height":float(ar[-1]/H),"samples":len(pts),"width_over_head_height":float(np.max(ws)/H)})
    return o
# Front view: trace each side from the lower end upwards. Keep a continuous
# path even when the thin lock breaks into small disconnected runs.
d=data["front"]["hair"];m=cm["front"];b=bbox(m);hh=b[3]-b[1]+1;u0=d["reg"][1];s=d["reg"][0]
for side in (-1,1):
    suffix="L" if side<0 else "R"
    last=None;track=[];gap=0
    for j in range(b[3],b[1]+int(.28*hh),-1):
        cand=[]
        for l,r in runs(m[j]):
            if ((l+r)/2-u0)*side<=0:continue
            if r-l+1>max(6,.35*(b[2]-b[0]+1)):continue
            center=(l+r)/2
            if last is not None and abs(center-last)>.10*hh:continue
            cand.append((l,r,center))
        if not cand:
            gap+=1
            if track and gap>max(9,.065*hh):break
            continue
        l,r,x=min(cand,key=lambda p:abs(p[2]-(last if last is not None else u0+side*.27/s)))
        last=x;gap=0;track.append((j,x,r-l+1))
    track=track[::-1]
    if len(track)<12:continue
    # Separate an inner swept front lock and lower tip at source width transition.
    pts=[];ws=[]
    for j,x,width in track:
        z=world_row("front",j);x=cx+world_u("front",x)
        y=profile_depth(z,True);fy=surface_depth(x,z)
        if y is None:y=fy if fy is not None else cy-.50*ry
        if fy is not None:y=min(y,fy)
        # Keep inferred profile depth bounded and smooth.
        y=float(np.clip(y,cy-1.50*ry,cy+.10*ry))
        pts.append((x,y,z));ws.append(width*s*unit)
    pts=np.asarray(pts);ws=np.asarray(ws)
    if np.ptp(pts[:,2])<.055*H:continue
    # Root follows front scalp, then source track. No discontinuous corner.
    cut=int(np.clip(len(pts)*.56,7,len(pts)-7))
    root=upper_surface(side*.17,-.61,.008)
    join=np.linspace(np.array(root),pts[0],12,endpoint=False)
    loft("Hair_front_sweep_"+suffix,np.vstack((join,pts[:cut+1])),np.r_[np.linspace(max(.025*H,ws[0]),max(.022*H,ws[0]),12),np.clip(ws[:cut+1],.012*H,.12*H)],"front_"+suffix)
    # Lower lock is its own geometry, root overlaps only short joint.
    loft("Hair_tendril_"+suffix,pts[max(0,cut-4):],np.clip(ws[max(0,cut-4):],.003*H,.042*H),"tendril_"+suffix)
    A["detail_evidence"].setdefault("front_trace_"+suffix,[]).append({"native_rows_traced":len(track),"source_bottom":int(track[-1][0]),"source_top":int(track[0][0])})
# Sideburns: use each actual profile, not a mirrored copy. Find front
# edge of connected hair below the upper temple, and map its visible
# height to the lateral head near the ear. Source evidence is required.
for side,n in ((-1,"left"),(1,"right")):
    suffix="L" if side<0 else "R";d=data[n]["hair"];bb=bbox(cm[n]);height=bb[3]-bb[1]+1
    pts=[];ws=[]
    for j in range(bb[1]+round(.37*height),bb[1]+round(.70*height)):
        z=world_row(n,j);rs=runs(cm[n][j])
        if not rs:continue
        # profile front coordinate is opposite for the two source views.
        l,r=min(rs,key=lambda q:q[0]) if n=="left" else max(rs,key=lambda q:q[1])
        px=l+.10*(r-l) if n=="left" else r-.10*(r-l)
        y=cy+world_u(n,px)*(1 if n=="left" else -1)
        # Use front silhouette lateral extent at corresponding height.
        fs=spans("front",z)
        fs=[p for p in fs if (p[0]+p[1])*side>0]
        if not fs:continue
        xx=(min(p[0] for p in fs) if side<0 else max(p[1] for p in fs))
        x=cx+xx*.94
        # Anchor sideburn to lateral head, not in front of eyeball.
        hit,no,_,_=tree.ray_cast(Vector((cx+side*2*H,y,z)),Vector((-side,0,0)),4*H)
        if hit is not None:x=float(hit.x+side*.016*H)
        x=float(np.clip(x,cx-1.25*rx,cx+1.25*rx))
        pts.append((x,y,z));ws.append(float(np.clip(abs(r-l)*d["reg"][0]*unit*.18,.009*H,.041*H)))
    if len(pts)>=10:
        pts=np.array(pts);ws=np.array(ws)
        # Connect with same-side scalp patch, not other side.
        root=upper_surface(side*.82,-.17,.004)
        join=np.linspace(np.array(root),pts[0],12,endpoint=False)
        loft("Hair_sideburn_"+suffix,np.vstack((join,pts)),np.r_[np.linspace(ws[0]*1.2,ws[0],12),ws],"sideburn_"+suffix,normal=(side,0,0))
# Posterior nape: actual rear lower silhouette after chroma/accessory
# filtering. Unlike P469 this is a separate descending volume, not a
# terminal subdivision of the upper scalp patch. Trace across columns.
d=data["back"]["hair"];bm=cm["back"];bb=bbox(bm);h=bb[3]-bb[1]+1
s,u0,_,_=d["reg"]
# Posterior central band, avoid outer hanging wisps and accessory tails.
for side in (-1,1):
    suffix="L" if side<0 else "R"
    # back view horizontal is reversed in world space.
    centerpix=(bb[0]+bb[2])/2
    for k,frac in enumerate((.12,.23,.34)):
        xpix=centerpix-side*frac*(bb[2]-bb[0])
        col=int(np.clip(round(xpix),0,bm.shape[1]-1))
        evidence=np.flatnonzero(bm[:,max(0,col-3):col+4].mean(1)>.55)
        evidence=evidence[(evidence>=bb[1]+.40*h)&(evidence<=bb[1]+.91*h)]
        if len(evidence)<8:continue
        groups=np.split(evidence,np.where(np.diff(evidence)>4)[0]+1)
        run=max(groups,key=len)
        if len(run)<8:continue
        j0=int(run[0]);j1=int(run[-1]);x=cx-world_u("back",xpix)
        z1=world_row("back",j1)
        # The fitted rear scalp terminates high in earlier versions.
        # Join to posterior scalp and descend toward observed lower bound.
        a=math.atan2(.8,side*.38);p0=interp(a,min(lim(a)*.70,1.40))
        zstart=float(p0.z)
        # Require measured extension; do not invent long nape on cropped cut.
        if z1>=zstart-.025*H:continue
        pts=[];ws=[]
        for t in np.linspace(0,1,40):
            z=zstart+(z1-zstart)*t;xx=float(p0.x)*(1-t)+x*t
            depth=profile_depth(z,False);skin_y=surface_depth(xx,z,True)
            if depth is None:depth=skin_y if skin_y is not None else float(p0.y)
            if skin_y is not None:depth=max(depth,skin_y)
            depth=float(np.clip(depth,cy+.12*ry,cy+1.50*ry))
            y=float(p0.y)*(1-t)+depth*t+.018*H*math.sin(math.pi*t)
            pts.append((xx,y,z));ws.append((.078-.042*t)*H)
        loft("Hair_nape_"+suffix+"_%02d"%k,pts,ws,"nape_"+suffix,normal=(0,1,0),depth_ratio=.38)
# Correct local penetration while preserving smooth independently lofted
# geometry; leave any residuals in diagnostics.
for o in hair:
    inv=o.matrix_world.inverted()
    for v in o.data.vertices:
        p=o.matrix_world@v.co;hit,no,_,dist=tree.find_nearest(p)
        if hit is not None and dist<.065*H and (p-hit).dot(no)<.0015*H:
            v.co=inv@(hit+no*.0025*H)
    o.data.update()
A["regional_groups"]=list(collections)
required=[x.strip() for x in os.environ.get("GROOM_REQUIRED_REGIONS","").split(",") if x.strip()]
A["required_regions"]=required
A["missing_required_regions"]=[x for x in required if not A["region_counts"].get(x,0)]
save()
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
A["limitations"]=["Regional and detail traces are approximate anatomical inference, not verified semantic hair segmentation","Braids, ornaments and hair dynamics not reconstructed","Presence checks do not establish appearance or complete collision quality","Other characters require matching sheet and bald head checkpoint; expected parts are configurable"]
save()
out=OUT/"P470_assembled_groom.glb"
bpy.ops.export_scene.gltf(filepath=str(out),export_format="GLB",use_selection=True,export_draco_mesh_compression_enable=False,export_animations=False)
assert out.stat().st_size>10000
A["completed"]=True;save()
print("P470_COMPLETE",len(hair),bad,tested,flush=True)
