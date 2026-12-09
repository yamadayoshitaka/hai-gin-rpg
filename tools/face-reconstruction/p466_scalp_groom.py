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
OUT=Path(os.environ.get("GROOM_OUT","work/p466")).resolve()
OUT.mkdir(parents=True,exist_ok=True)
NAMES=["front","left","right","back","top","bottom"]
A={"source":str(SRC),"sha256":hashlib.sha256(SRC.read_bytes()).hexdigest(),"character":os.environ.get("CHARACTER_ID","unknown"),"review_only":True,"releaseApproved":False,"views":{},"parts":[],"method":"scalp-first measured radial surface, overlapping flow strips and independent lock candidates; no image projection","native_detail_increased":False}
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

# Build an actual measured scalp envelope, using frontal/back and side
# bald silhouettes. A smooth cross-section is estimated, not a recovered scan.
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
A["revision"]="P466"
A["source_projection_texture_used"]=False
A["background_projection_possible"]=False
def extents(n,k,z):
    d=data[n][k];s,u,v,t=d["reg"];row=int(round(v+(t-z)/s))
    m=d["mask"]
    if row<0 or row>=m.shape[0]:return None
    q=np.flatnonzero(m[row])
    if len(q)<3:return None
    a,b=(q[0]-u)*s,(q[-1]-u)*s
    if n in ("right","back"):a,b=-b,-a
    return (float((a+b)/2),float((b-a)/2))
# Z=0 is the scalp crown. Use measured rows down to upper ear/neck region.
headH=float(np.median([(data[n]["bald"]["box"][3]-data[n]["bald"]["box"][1])*data[n]["bald"]["reg"][0] for n in vertical]))
A["normalized_bald_height"]=headH
def radii(z,k="bald"):
    vals=[]
    for ns in (("front","back"),("left","right")):
        e=[extents(n,k,z) for n in ns];e=[v for v in e if v is not None]
        vals.append(np.mean(e,axis=0) if e else np.array([0.,.003]))
    return np.array([vals[0][0],vals[1][0],max(.003,vals[0][1]),max(.003,vals[1][1])])
# Infer smooth scalp radii by measured bald cross-sections. Exclude neck.
zgrid=np.linspace(-.78*headH,0,180)
rr=np.array([radii(z) for z in zgrid])
rr=gaussian_filter1d(rr,2.1,axis=0)
rr[-1,2:]=.001
R=PchipInterpolator(zgrid,rr,axis=0)
# Crown thickness measured from the full-head and bald masks at matched levels.
def hair_radius(z):
    sz=min(0,max(zgrid[0],z))
    base=R(sz)
    if z>0:
        t=np.clip(z/max(crown_top,.001),0,1)
        shoulder=R(-.085*headH)
        # smoothly rounded crown instead of a flat cutoff
        rr0=np.maximum(shoulder[2:]*.68,.045)*np.sqrt(max(.00002,1-t*t))
        return np.array([*shoulder[:2],*rr0])
    outer=radii(z,"full")
    # Keep measured head coverage and bound unreasonable inferred bulges.
    extra=np.clip(outer[2:]-base[2:],.018,.13*headH)
    return np.array([*base[:2],*(base[2:]+extra)])
crown_top=float(np.median([data[n]["hair"]["reg"][3] for n in vertical]))
crown_top=max(.045*headH,crown_top)
A["crown_height_estimate"]=crown_top
# Smooth upper join: build radii from silhouette and scalp; enforce round pole.
zs=np.linspace(zgrid[0],crown_top,240)
ar=np.array([hair_radius(z) for z in zs])
ar=gaussian_filter1d(ar,3,axis=0)
# enforce monotonic taper over top 8% only, no hole at the pole
ar[-1,2:]=.001
HR=PchipInterpolator(zs,ar,axis=0)
# Find hair coverage along the scalp for each outward direction.
# Front inner contour is evidence for the hairline, not a solid extrusion.
def pixel_support(n,p):
    d=data[n]["hair"];m=d["mask"];s,u,v,t=d["reg"];dx,dy=dirs[n]
    U=u+(dx*p[0]+dy*p[1])/s;V=v+(t-p[2])/s
    return float(ndi.map_coordinates(m.astype(np.float32),[[V],[U]],order=1,mode="constant",cval=0)[0])
angles=np.linspace(0,2*math.pi,120,endpoint=False)
hairline=[]
facing={"front":np.array([0,-1]),"left":np.array([-1,0]),"right":np.array([1,0]),"back":np.array([0,1])}
# Project a point slightly outside scalp, choose facing views.
for a in angles:
    vec=np.array([math.cos(a),math.sin(a)])
    weights={n:max(0.,float(vec@facing[n]))**4 for n in vertical}
    test=np.linspace(-.08*headH,-.68*headH,100)
    support=[]
    for z in test:
        cx,cy,rx,ry=HR(z);p=(cx+rx*vec[0],cy+ry*vec[1],z)
        support.append(sum(weights[n]*pixel_support(n,p) for n in vertical)/max(1e-8,sum(weights.values())))
    smooth=gaussian_filter1d(support,2)
    good=np.where(smooth>.56)[0]
    # Only continuous coverage from near crown counts; detached tips do not
    # pull the whole cap down. Estimate frontal/occipital hairline if ambiguous.
    end=0
    if len(good):
        start=int(good[0]);end=start
        for j in range(start+1,len(test)):
            if j-end>7:break
            if smooth[j]>.56:end=j
    fallback=-headH*(.26+.22*max(0.,vec[1])+.08*abs(vec[0]))
    h=float(test[end]) if len(good) and good[0]<18 else fallback
    # Frontal forehead remains open; rear scalp is covered.
    front=max(0.,-vec[1]);back=max(0.,vec[1])
    hairline.append(float(np.clip(h,-headH*(.61-.26*front),-headH*(.19+.13*back))))
hairline=gaussian_filter1d(np.array(hairline),3,mode="wrap")
A["hairline_samples"]=[[float(a),float(z)] for a,z in zip(angles,hairline)]
def line(a):
    t=(a%(2*math.pi))*len(angles)/(2*math.pi);i=int(t)
    return float(hairline[i%len(angles)]*(1-t+i)+hairline[(i+1)%len(angles)]*(t-i))
def pos(a,t,offset=0):
    z=crown_top*(1-t)+line(a)*t
    cx,cy,rx,ry=HR(z)
    return Vector((cx+(rx+offset)*math.cos(a),cy+(ry+offset)*math.sin(a),z))
# Source color only from eroded, non-chroma foreground. No UV projection.
pixels=[]
for n in vertical:
    d=data[n]["hair"];rgb=d["rgb"].astype(float)/255;m=ndi.binary_erosion(d["mask"],iterations=5)
    r,g,b=np.moveaxis(rgb,2,0)
    m&=~((g>r+.035)&(g>b+.035))
    sat=(rgb.max(2)-rgb.min(2))/np.maximum(rgb.max(2),.001)
    if m.any():
        # Exclude chromatically distinct accessories only if atypical.
        med=np.median(sat[m]);m&=sat<min(1,med+.23)
        pixels.extend(rgb[m][::8])
assert len(pixels)>100
pix=np.asarray(pixels);color=np.median(pix,axis=0)
A["sampled_color_srgb"]=color.tolist()
def lin(x):return x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4
def material(name,scale):
    rgb=tuple(lin(float(np.clip(c*scale,0,1))) for c in color)
    m=bpy.data.materials.new(name);m.diffuse_color=(*rgb,1);m.use_nodes=True
    bs=m.node_tree.nodes.get("Principled BSDF");bs.inputs["Base Color"].default_value=(*rgb,1);bs.inputs["Roughness"].default_value=.48
    return m
base=material("Clean source hair base",.81)
mats=[material("Hair flow tone "+str(i),s) for i,s in enumerate((.93,.98,1.02,1.07,1.12))]
def mesh(name,v,f,mat):
    me=bpy.data.meshes.new(name);me.from_pydata(v,[],f);me.update()
    ob=bpy.data.objects.new(name,me);scene.collection.objects.link(ob);me.materials.append(mat)
    for p in me.polygons:p.use_smooth=True
    # Recalculate normals on all connected geometry.
    bpy.context.view_layer.objects.active=ob;ob.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT");bpy.ops.mesh.select_all(action="SELECT");bpy.ops.mesh.normals_make_consistent(inside=False);bpy.ops.object.mode_set(mode="OBJECT");ob.select_set(False)
    return ob
# Continuous hair foundation with closed crown pole; intentional underside.
N=160;M=54;v=[tuple(pos(0,0))];f=[]
for j in range(1,M+1):
    for i in range(N):v.append(tuple(pos(2*math.pi*i/N,j/M)))
for i in range(N):f.append((0,1+i,1+(i+1)%N))
for j in range(M-1):
    for i in range(N):
        a=1+j*N+i;b=1+j*N+(i+1)%N;f.append((a,b,b+N,a+N))
foundation=mesh("Scalp conforming hair foundation",v,f,base)
mod=foundation.modifiers.new("Hair shell thickness","SOLIDIFY");mod.thickness=.009;mod.offset=-1
# Overlapping flattened swept locks follow the scalp, close the top visually.
# Each strip follows root-to-tip curvature; width derived from scalp radius.
# No generic braid invention; detected topology remains a review candidate.
count=36
for i in range(count):
    a0=2*math.pi*i/count;v=[];f=[];L=42;K=13
    # mild sweep toward the back, dependent only on head axes
    for j in range(L+1):
        t=.035+.965*j/L
        sweep=.20*math.sin(a0)*math.sin(math.pi*t)*(-1 if math.cos(a0)>0 else 1)
        a=a0+sweep
        width=(2*math.pi/count)*(.8+.20*math.sin(math.pi*t))*(.45+.55*math.sin(math.pi*min(t,.93))**.3)
        for k in range(K):
            w=2*k/(K-1)-1
            off=(.009+.025*math.sin(math.pi*t)**.65)*max(0,1-w*w)**.7
            v.append(tuple(pos(a+w*width,t,off)))
    for j in range(L):
        for k in range(K-1):
            a=j*K+k;f.append((a,a+1,a+K+1,a+K))
    o=mesh("Scalp flow lock %02d"%i,v,f,mats[i%len(mats)])
    mod=o.modifiers.new("Thin flattened lock","SOLIDIFY");mod.thickness=.004;mod.offset=-1
# Trace frontal detached/lower thin segments and infer depth using matched
# profile support, rather than extruding image rows into long bars.
d=data["front"]["hair"];m=d["mask"];s,u0,v0,z0=d["reg"]
def tube(name,points,widths):
    if len(points)<6:return
    pts=np.array(points);ws=np.asarray(widths)
    pts=gaussian_filter1d(pts,2,axis=0);ws=gaussian_filter1d(ws,2)
    take=np.unique(np.rint(np.linspace(0,len(pts)-1,min(80,len(pts)))).astype(int));pts=pts[take];ws=ws[take]
    v=[];f=[];K=14
    for i,p in enumerate(pts):
        p=Vector(p);axis=Vector(pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)])
        if axis.length<1e-7:axis=Vector((0,0,-1))
        axis.normalize();normal=Vector((0,-1,0));normal-=axis*normal.dot(axis)
        if normal.length<1e-7:normal=axis.cross(Vector((1,0,0)))
        normal.normalize();side=axis.cross(normal)
        w=float(np.clip(ws[i]/2,.002,.065*headH))*min(1,max(.15,(len(pts)-i)/6))
        for k in range(K):
            a=2*math.pi*k/K;v.append(tuple(p+side*w*math.cos(a)+normal*w*.30*math.sin(a)))
    for i in range(len(pts)-1):
        for k in range(K):f.append((i*K+k,i*K+(k+1)%K,(i+1)*K+(k+1)%K,(i+1)*K+k))
    f.extend([tuple(reversed(range(K))),tuple((len(pts)-1)*K+k for k in range(K))])
    mesh(name,v,f,mats[2])
for side in (-1,1):
    pts=[];width=[];last=None;skips=0
    for j in range(m.shape[0]):
        z=z0-(j-v0)*s
        if z>-.27*headH:continue
        seg=[(l,r) for l,r in runs(m[j]) if ((l+r)/2-u0)*side>0 and (r-l+1)*s<.20*headH]
        if not seg:
            skips+=1
            if pts and skips>8:break
            continue
        if last is None:
            l,r=min(seg,key=lambda t:abs(((t[0]+t[1])/2-u0)*s-side*.36))
        else:l,r=min(seg,key=lambda t:abs((t[0]+t[1])/2-last))
        cx=(l+r)/2
        if last is not None and abs(cx-last)*s>.045*headH:
            skips+=1
            if skips>8:break
            continue
        skips=0;last=cx;x=(cx-u0)*s
        # Estimate y from front-most supported profile pixels at the same z.
        yy=[]
        for n in ("left","right"):
            q=data[n]["hair"];ss,uu,vv,zz=q["reg"];row=round(vv+(zz-z)/ss)
            if 0<=row<q["mask"].shape[0]:
                idx=np.flatnonzero(q["mask"][row])
                if len(idx):
                    t=(idx-uu)*ss*(1 if n=="left" else -1)
                    yy.append(float(np.quantile(t,.04)))
        if not yy:continue
        y=float(np.median(yy))
        pts.append((x,y,z));width.append((r-l+1)*s)
    if len(pts)>=6:
        tube("Measured lower lock "+str(side),pts,width)
        A["parts"].append({"role":"profile constrained lower lock","side":side,"sample_count":len(pts)})
# Source board and measurement scalp preview. The scalp stays out of GLB.
sv=[(float(rr[-1,0]),float(rr[-1,1]),0.)];sf=[]
for j,z in enumerate(zgrid[::-1][1:]):
    cx,cy,rx,ry=R(z)
    for i in range(96):
        a=2*math.pi*i/96;sv.append((cx+rx*math.cos(a),cy+ry*math.sin(a),z))
for i in range(96):sf.append((0,1+i,1+(i+1)%96))
for j in range(len(zgrid)-2):
    for i in range(96):
        a=1+j*96+i;b=1+j*96+(i+1)%96;sf.append((a,b,b+96,a+96))
skin=mesh("Measured bald scalp reference - not exported",sv,sf,material("Scalp reference",.72));skin.hide_render=True;skin.hide_set(True)
meshes=[o for o in scene.objects if o.type=="MESH" and o!=skin]
for o in meshes:A["parts"].append({"name":o.name,"vertices":len(o.data.vertices)})
coords=np.array([tuple(o.matrix_world@v.co) for o in meshes for v in o.data.vertices])
center=Vector(tuple((coords.min(0)+coords.max(0))/2));scale=float(max(np.ptp(coords,axis=0))*1.19)
scene.render.engine="BLENDER_WORKBENCH";scene.display.shading.light="STUDIO";scene.display.shading.color_type="MATERIAL";scene.display.shading.show_cavity=True;scene.display.shading.show_shadows=True
scene.world=bpy.data.worlds.new("Review");scene.world.color=(.12,.12,.12);scene.display.shading.background_type="WORLD"
scene.render.resolution_x=640;scene.render.resolution_y=640;scene.render.resolution_percentage=100;scene.render.image_settings.file_format="JPEG"
bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.type="ORTHO";cam.data.ortho_scale=scale;scene.camera=cam
views=[("front",(0,-1,0)),("left",(-1,0,0)),("right",(1,0,0)),("back",(0,1,0)),("top",(0,0,1)),("bottom",(0,0,-1)),("diagonal",(1,-1,.55))]
def camera(vec):
    cam.location=center+Vector(vec).normalized()*5;cam.rotation_euler=(center-cam.location).to_track_quat("-Z","Y").to_euler()
camera(views[0][1]);A["blender"]=bpy.app.version_string;A["mesh_count"]=len(meshes);A["geometry_generated"]=True
A["limitations"]=["Scalp is inferred from bald image silhouettes; no calibrated depth","No projected texture or recovered braid/ribbon topology; first coverage and surface trial","Color sampled from clean source hair; 4K is interpolation","No collision or likeness certification"]
save()
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"groom_review.blend"))
for n,vec in views:
    camera(vec);scene.render.filepath=str(OUT/(n+".jpg"));bpy.ops.render.render(write_still=True)
board=Image.new("RGB",(4*640,2*665),(40,40,40));draw=ImageDraw.Draw(board)
for i,(n,_) in enumerate(views):
    im=Image.open(OUT/(n+".jpg"));x=i%4*640;y=i//4*665;board.paste(im,(x,y));draw.text((x+8,y+642),n,fill="white")
board.save(OUT/"review.jpg",quality=93)
board=Image.new("RGB",(6*384,3*407),(40,40,40));draw=ImageDraw.Draw(board)
for j,key in enumerate(("bald","hair","full")):
    for i,n in enumerate(NAMES):
        d=data[n][key];im=Image.fromarray(d["rgb"]);im.thumbnail((384,384));x=i*384;y=j*407
        board.paste(im,(x,y));draw.text((x+5,y+386),key+" "+n,fill="white")
board.save(OUT/"input_review.jpg",quality=93)
bpy.ops.object.select_all(action="DESELECT")
for o in meshes:o.select_set(True)
bpy.context.view_layer.objects.active=meshes[0]
bpy.ops.export_scene.gltf(filepath=str(OUT/"groom_review.glb"),export_format="GLB",use_selection=True,export_draco_mesh_compression_enable=False)
A["completed"]=True;save()
