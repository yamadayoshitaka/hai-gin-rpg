"""P482 review-only scalp-anchored continuous locks from 10 source masks.
The masks are measured from an actual supplied hair-only sheet. RGB/true depth
are unavailable in this run; camera alignment and braid are hypotheses.
"""
import os,base64,json,math
from pathlib import Path
import bpy,numpy as np
from scipy import ndimage as ndi
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
O=Path(os.environ["GROOM_OUT"]);O.mkdir(parents=True,exist_ok=True)
D=json.loads(Path(os.environ["GROOM_MASKS"]).read_text())
names=["front","right_45","right","right_rear_45","back","left_rear_45","left","left_45","top","bottom"]
assert set(names)==set(D["masks"])
M={n:np.unpackbits(np.frombuffer(base64.b64decode(D["masks"][n]),np.uint8)).reshape(56,32).astype(bool) for n in names}
M["right"]=M["right"][:,::-1].copy()
A={"revision":"P482","review_only":True,"releaseApproved":False,"quality_pass":False,"completed":False,"source_sha256":D["source_sha256"],"native_source_size":D["source_size"],"source_views":names,"mask_size":[32,56],"actual_rgb_used":False,"geometry_generated":False,"limitations":["Low-resolution measured masks; no RGB or depth fusion","Right profile direction corrected for test; not calibrated","Crown lock and braid topology are parametric hypotheses inferred from design, not automatic semantic reconstruction","No physics, no animation; not production approval"]}
def save(): (O/"audit.json").write_text(json.dumps(A,indent=2,allow_nan=False))
# Classify actual silhouette input before any geometry.
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from p481_structure import measure
structure=measure(M)
(O/"hair_structure.json").write_text(json.dumps(structure,indent=2))
A["hair_structure"]=structure
spec=json.loads(Path(os.environ["GROOM_SEMANTICS"]).read_text())
assert spec["schema"]=="groom-semantic-review-v1" and spec["review_only"]
style=spec["style"];params=spec["parameters"]
A["semantic_source"]=spec
A["semantic_detection_automatic"]=False
save()
bpy.ops.wm.open_mainfile(filepath=os.environ["GROOM_FACE_BLEND"])
scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update()
skin=bpy.data.objects[os.environ.get("GROOM_SKIN_OBJECT","Character_skin_continuous")]
faceparts=[o for o in scene.objects if o.type=="MESH" and o.name.startswith("Character_") and not o.name.startswith("Character_hair_")]
dg=bpy.context.evaluated_depsgraph_get();ev=skin.evaluated_get(dg);me=ev.to_mesh()
head=np.array([tuple(ev.matrix_world@v.co) for v in me.vertices],float)
tree=BVHTree.FromPolygons([Vector(p) for p in head.tolist()],[tuple(p.vertices) for p in me.polygons]);ev.to_mesh_clear()
lo=head.min(0);hi=head.max(0);H=float(hi[2]-lo[2]);assert H>.1
C=np.array([(lo[0]+hi[0])/2,(lo[1]+hi[1])/2,lo[2]+.70*H])
# Fit each source view to upper skull extent. Camera parameters are only
# estimated because source hair is isolated and lacks a face landmark.
views={}
for i,n in enumerate(names):
    if i<8:
        ang=i*math.pi/4;d=np.array([-math.sin(ang),-math.cos(ang),0.]);r=np.array([math.cos(ang),-math.sin(ang),0.]);u=np.array([0.,0.,1.])
    else:
        d=np.array([0.,0.,1. if n=="top" else -1.]);r=np.array([1.,0.,0.]);u=np.array([0.,1. if n=="top" else -1.,0.])
    m=M[n];yy,xx=np.where(m);assert len(xx)>50
    # A shared crown anchor plus independent silhouette width scales.
    skull=head[head[:,2]>lo[2]+.55*H];pr=skull@r
    width=float(np.quantile(pr,.995)-np.quantile(pr,.005));scale=width*1.10/max(1,xx.max()-xx.min())
    xcenter=float((xx.min()+xx.max())/2);y0=float(yy.min())
    if i<8:
        offset_u=hi[2]+.035*H;scale_y=scale*6.25/(D["panel_inner_widths"][i]/32.)
    else:
        pu=skull@u;offset_u=float(pu.max()+.025*H);scale_y=float((pu.max()-pu.min())*1.12/max(1,yy.max()-yy.min()))
    # Bound width profiles from actual masks, using outer silhouette only
    # for carving. The hole in front view is respected in visibility check.
    bounds=[]
    for row in m:
        a=np.flatnonzero(row);bounds.append([int(a.min()),int(a.max())] if len(a) else [-1,-1])
    views[n]={"d":d,"r":r,"u":u,"scale":scale,"sy":scale_y,"xc":xcenter,"y0":y0,"uc":offset_u,"bounds":np.array(bounds),"mask":m}
A["registration"]={n:{"scale":v["scale"],"scale_y":v["sy"],"estimated":True} for n,v in views.items()}
def project(v,p):
    return np.column_stack(((p-C)@v["r"]/v["scale"]+v["xc"],v["y0"]+(v["uc"]-p@v["u"])/v["sy"]))
def unit(x):return x/max(1e-9,np.linalg.norm(x))
def scalp_radius(d):
    hit,_,_,_=tree.ray_cast(Vector(C+d*2*H),Vector(-d),4*H)
    if hit is None:return .20*H
    return max(.07*H,float(np.dot(np.array(hit)-C,d)))
# Radius lookup: smooth the scalp geometry rather than conforming every
# vertex to the raw high-frequency depth surface.
nt,np_=100,160
polars=np.linspace(0,math.pi,nt);azs=np.arange(np_)*2*math.pi/np_
R=np.empty((nt,np_))
for j,p in enumerate(polars):
    for k,a in enumerate(azs):
        d=np.array([math.sin(p)*math.cos(a),math.sin(p)*math.sin(a),math.cos(p)])
        R[j,k]=scalp_radius(d)
R=ndi.gaussian_filter(R,(1.65,2.1),mode=("nearest","wrap"))
def rad(d):
    p=math.acos(float(np.clip(d[2],-1,1)));a=math.atan2(d[1],d[0])%(2*math.pi)
    return float(ndi.map_coordinates(R,[[p/math.pi*(nt-1)],[a/(2*math.pi)*np_]],order=1,mode="grid-wrap")[0])
# Fit outward radial allowance using all ten measured silhouettes, never
# by projecting a noisy voxel surface directly onto individual locks.
def surface(d,layer=0.):
    d=unit(d);base=rad(d);floor=base+.018*H
    allowed=base+.070*H
    for extra in np.linspace(.070,.018,12):
        p=C+d*(base+extra*H);valid=0;tests=0
        for n,v in views.items():
            xy=project(v,p[None])[0];x,y=xy
            if y<0 or y>55:continue
            a,b=v["bounds"][int(np.clip(round(y),0,55))]
            if a<0:continue
            tests+=1
            if a-1.7<=x<=b+1.7:valid+=1
        if tests>=4 and valid/tests>=.85:
            allowed=base+extra*H;break
        allowed=floor
    return C+d*(max(floor,allowed)+layer*H)
hair=[];groups={}
def material(n,c,rough):
    m=bpy.data.materials.new(n);m.diffuse_color=(*c,1);m.use_nodes=True
    bs=m.node_tree.nodes.get("Principled BSDF");bs.inputs["Base Color"].default_value=(*c,1);bs.inputs["Roughness"].default_value=rough
    return m
# Explicit UV textures embedded into GLB. Blender-only procedural shaders
# would otherwise disappear in a browser. Generate coherent longitudinal
# fibre variation, not independent random face colours.
rng=np.random.default_rng(480)
W,Htex=1024,1024
u=np.arange(W)[None,:]/W;v=np.arange(Htex)[:,None]/Htex
warp=u+.003*np.sin(2*np.pi*(v*1.4+u*2))+.0015*np.sin(2*np.pi*(v*4-u*3))
fib=np.zeros((Htex,W),np.float32)
for freq,amp in [(32,.23),(65,.18),(119,.13),(207,.08)]:
    phase=rng.uniform(0,2*np.pi)
    fib+=amp*np.sin(2*np.pi*freq*warp+phase)
fib+=.34*np.sin(2*np.pi*(u*5+v*.18))
fib+=.10*np.sin(2*np.pi*(u*13-v*.32))
root=.77+.23*np.sin(np.pi*np.clip(v*1.45,0,1)/2)
shade=np.clip(root*(.81+fib*.50),.30,1.15)
def tex(name,pixels,noncolor=False):
    im=bpy.data.images.new(name,width=W,height=Htex,alpha=True)
    if noncolor:im.colorspace_settings.name="Non-Color"
    rgba=np.concatenate((np.clip(pixels,0,1).astype(np.float32),np.ones((Htex,W,1),np.float32)),axis=2)
    im.pixels.foreach_set(rgba.ravel());im.update();im.pack()
    return im
# Values assigned in linear light; convert to encoded sRGB for image bytes.
srgb=np.asarray(params.get("hair_srgb",[.68,.63,.59]),np.float32)
lin=shade[:,:,None]*np.where(srgb<=.04045,srgb/12.92,((srgb+.055)/1.055)**2.4)
rgb=np.where(lin<=.0031308,lin*12.92,1.055*np.maximum(lin,0)**(1/2.4)-.055)
base=tex("P482 silver longitudinal colour",rgb)
height=fib*.035
dy,dx=np.gradient(height)
nx=-dx*12;ny=-dy*12;nz=np.ones_like(nx)
norm=np.sqrt(nx*nx+ny*ny+nz*nz)
normaltex=tex("P482 fibre tangent normal",np.stack((nx/norm,ny/norm,nz/norm),axis=-1)*.5+.5,True)
hairmat=material("Source profile hair UV PBR",(.36,.31,.27),.48)
nodes=hairmat.node_tree.nodes;links=hairmat.node_tree.links;bs=nodes.get("Principled BSDF")
# UV map is aligned to the longitudinal centerline and wraps around each bundle.
uvnode=nodes.new("ShaderNodeUVMap");uvnode.uv_map="HairUV"
bi=nodes.new("ShaderNodeTexImage");bi.image=base;links.new(uvnode.outputs["UV"],bi.inputs["Vector"]);links.new(bi.outputs["Color"],bs.inputs["Base Color"])
ni=nodes.new("ShaderNodeTexImage");ni.image=normaltex;links.new(uvnode.outputs["UV"],ni.inputs["Vector"])
nm=nodes.new("ShaderNodeNormalMap");nm.uv_map="HairUV";nm.inputs["Strength"].default_value=.7;links.new(ni.outputs["Color"],nm.inputs["Color"]);links.new(nm.outputs["Normal"],bs.inputs["Normal"])
mats=[hairmat]
ribbon=material("Navy cloth",(.018,.037,.095),.57);gold=material("Gold piping",(.49,.30,.12),.34)
def smooth_path(path):
    return ndi.gaussian_filter1d(np.asarray(path),2.0,axis=0,mode="nearest")
def sweep(name,path,width,thick,region,materials=mats,taper=True):
    path=smooth_path(path);N=len(path);sides=8 if region not in ("ribbon","ornament") else 12;verts=[];faces=[]
    widths=np.broadcast_to(np.asarray(width,float),(N,));thicks=np.broadcast_to(np.asarray(thick,float),(N,))
    for i,p in enumerate(path):
        t=i/(N-1);axis=unit(path[min(i+1,N-1)]-path[max(i-1,0)])
        normal=unit(p-C-axis*np.dot(p-C,axis));lat=unit(np.cross(axis,normal))
        if np.linalg.norm(lat)<.01:lat=unit(np.cross(axis,[0,1,0]));normal=unit(np.cross(lat,axis))
        # Smooth root and tip, no abruptly cut rock-shaped segments.
        f=(.12+.88*min(1,t/.10,(1-t)/.25)) if taper else 1.
        if region=="crown":f*=1+.09*math.sin(2*math.pi*t+len(hair)*.71)
        if region=="fringe":f*=.95+.15*math.sin(math.pi*t)
        # Move only the individual curve centre, not every vertex of a
        # dense sheet. Preserve cross section and remove skin penetration.
        if region not in ("ribbon","ornament"):
            hit,no,_,ds=tree.find_nearest(Vector(p))
            if hit is not None:
                signed=float((Vector(p)-hit).dot(no))
                safe=max(thicks[i]*f,widths[i]*f*.30)+.0012*H
                if signed<safe:p=p+np.array(no)*(safe-signed)
        for j in range(sides):
            a=2*math.pi*j/sides
            # Subtle longitudinal ridges only, not random surface noise.
            groove=1+.065*math.cos(5*a+.24*math.sin(2*math.pi*t))
            q=p+lat*(widths[i]*f*math.cos(a))+normal*(thicks[i]*f*math.sin(a)*groove)
            verts.append(tuple(q))
    for i in range(N-1):
        for j in range(sides):faces.append((i*sides+j,i*sides+(j+1)%sides,(i+1)*sides+(j+1)%sides,(i+1)*sides+j))
    faces.extend([tuple(reversed(range(sides))),tuple((N-1)*sides+j for j in range(sides))])
    me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update()
    for m in materials:me.materials.append(m)
    uv=me.uv_layers.new(name="HairUV")
    for j,f in enumerate(me.polygons):
        f.use_smooth=True;f.material_index=0
        ringids=[me.loops[k].vertex_index%sides for k in f.loop_indices]
        seam=(0 in ringids and sides-1 in ringids and len(ringids)<=4)
        for k in f.loop_indices:
            vi=me.loops[k].vertex_index;ring=vi%sides
            U=(1. if seam and ring==0 else ring/sides)
            uv.data[k].uv=(U,(vi//sides)/(N-1))
    import bmesh
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
    ob=bpy.data.objects.new(name,me);scene.collection.objects.link(ob);ob["hair_region"]=region;hair.append(ob);groups[region]=groups.get(region,0)+1
    return ob

# Multi-layer bundles of individual tapered fibres. The semantic profile
# is separate from geometry functions, and can be provided for any character.
# It is manually annotated for this review; automatic RGB interpretation
# remains future work. Never claim that binary masks detect braids.
rear=structure["rear"];front=structure["front_fringe"]
num=int(np.clip(params.get("crown_locks_per_side",25),12,42))
nf=int(np.clip(params.get("fibres_per_lock",7),3,11))
assert style["part"] in ("center_front_only","center_full","side","none")
assert style["rear"] in ("gathered_bun","loose","short")
rng=np.random.default_rng(482)
def curve(a,b,c,d,steps=65):
    return np.asarray([(1-t)**3*a+3*t*(1-t)**2*b+3*t*t*(1-t)*c+t**3*d for t in np.linspace(0,1,steps)])
def direction(a,e):
    a,e=np.radians([a,e])
    return np.array([math.sin(a)*math.cos(e),math.cos(a)*math.cos(e),math.sin(e)])
def bundle(name,points,width,region,n=nf):
    points=smooth_path(points)
    m=len(points);tt=np.linspace(0,1,m)
    axes=np.gradient(points,axis=0);axes/=np.maximum(1e-9,np.linalg.norm(axes,axis=1,keepdims=True))
    normal=points-C;normal-=axes*np.sum(normal*axes,axis=1)[:,None]
    normal/=np.maximum(1e-9,np.linalg.norm(normal,axis=1,keepdims=True))
    lat=np.cross(axes,normal)
    # Main fibres staggered across a rounded lock. No solid wide sheet.
    for j in range(n):
        s0=(j-(n-1)*.5)/max(1,(n-1)*.5)
        phase=float(rng.uniform(0,2*math.pi))
        lateral=width*(.78*s0*(.30+.70*np.sin(np.pi*tt/2))+.075*np.sin(2*np.pi*tt+phase)*np.sin(np.pi*tt))
        lift=width*(.27*np.sqrt(max(0,1-s0*s0))+.05*np.sin(2*np.pi*tt+phase))
        p=points+lat*lateral[:,None]+normal*lift[:,None]
        # Fine continuous tubes with near-round cross sections; alternate
        # radius, tapered tips and slightly independent strand directions.
        r=width*(1.15/n)*float(rng.uniform(.92,1.18))
        sweep("%s_f%02d"%(name,j),p,r,max(r*.70,.0005*H),region)
# Front and lateral crown flow swept to the back, not vertical fringe
# segments uniformly terminating at the temple. A front-only part ends
# at the crown; overlapping rear roots cross the previous centre gap.
for side in (-1,1):
    for j,t0 in enumerate(np.linspace(0,1,num)):
        angle=67-108*t0
        aa=math.radians(angle)
        part_offset=.012 if style["part"]!="none" else .045
        if style["part"]=="side":part_offset+=.05*side
        root=unit(np.array([side*(part_offset+.014*math.sin(j*1.14)),-math.sin(aa),math.cos(aa)]))
        if style["crown_flow"]=="swept_back":
            end=direction(side*(85-65*t0),-18-17*t0)
            mid=unit(root+end+np.array([side*.70,.30,.18]))
        else:
            end=direction(side*(135-50*t0),-15 if style["rear"]=="short" else -32)
            mid=unit(root+end+np.array([side*.60,.05,.30]))
        path=[]
        for t in np.linspace(0,1,64):
            d=unit((1-t)**2*root+2*t*(1-t)*mid+t*t*end)
            lift=.002+(.010+.004*math.sin(j*.9))*math.sin(math.pi*t)
            path.append(surface(d,lift))
        width=(.021+.006*math.sin(math.pi*t0)+.004*math.cos(j*.73))*H
        bundle("P482_crown_%s_%02d"%(side,j),path,width,"crown")
# Rear crown fills the split behind the part with swept-back hair.
if style["part"]!="center_full":
    for j,a in enumerate(np.linspace(-48,48,15)):
        d0=direction(a*.55,80-abs(a)*.22)
        d1=direction(a*.90,35)
        d2=direction(a*.65,-10)
        path=[surface(unit((1-t)**2*d0+2*t*(1-t)*d1+t*t*d2),.009+.009*math.sin(math.pi*t)) for t in np.linspace(0,1,62)]
        bundle("P482_rear_crown_%02d"%j,path,.022*H,"rear_crown",5)
# Curved, fine face-framing strands. The source profile supplies style
# and tip range; the measured left/right front silhouette sets position.
if style.get("face_framing",False):
    for side,side_name in [(-1,"left"),(1,"right")]:
        fs=front[side_name];box=structure["views"]["front"]["bbox"]
        bx=box[0]+fs["center_fraction"]*(box[2]-box[0])
        measured_x=(bx-views["front"]["xc"])*views["front"]["scale"]+C[0]
        tx=float(np.clip(abs(measured_x-C[0]),.155*H,.225*H))
        za,zb=params.get("fringe_tip_fraction",[.28,.38])
        for j in range(5):
            a=math.radians(36+5*j)
            p0=surface(np.array([side*.025,-math.sin(a),math.cos(a)]),.016)
            p1=surface(unit(np.array([side*(.43+.05*j),-.92,.37])),.022)
            # A sweep across the temple then inward and outward again:
            # no straight pole from the forehead down to the neck.
            p2=surface(unit(np.array([side*.82,-.78,-.05])),.014)
            p3=np.array([C[0]+side*(tx+.008*H*math.sin(j)),p2[1]-.025*H,lo[2]+H*(za+(zb-za)*(j/4))])
            path=curve(p0,p1,p2,p3,76)
            t=np.linspace(0,1,len(path))
            path[:,0]+=side*H*(.035*np.sin(2*np.pi*t)*t+.012*np.sin(3*np.pi*t))
            path[:,1]+=.021*H*np.sin(np.pi*t)**2
            bundle("P482_face_lock_%s_%02d"%(side,j),path,(.012-.0011*j)*H,"fringe",5)
# Rear bundle routes. A gathered style is built as a small compact mass
# of interwoven curves, rather than P481's broad flattened side plates.
if style["rear"]=="gathered_bun":
    anchor=surface(direction(0,-27),.025)
    for side in (-1,1):
        for j in range(13):
            t0=j/12
            p0=surface(direction(side*(82-48*t0),-8-16*t0),.008)
            p1=surface(direction(side*(48-15*t0),-21-12*t0),.024)
            p2=anchor+np.array([side*(.105-.035*t0)*H,.045*H,(-.05+.075*t0)*H])
            p3=anchor+np.array([side*.010*H,.020*H,(.050-.08*t0)*H])
            bundle("P482_nape_%s_%02d"%(side,j),curve(p0,p1,p2,p3,66),.017*H,"nape",5)
    # A rear coiled knot with layered curved fibre groups and no sphere.
    for j in range(14):
        phase=2*math.pi*j/14
        path=[]
        for t in np.linspace(0,1,72):
            a=phase+math.pi*1.30*t
            r=(.06+.06*math.sin(math.pi*t))*H
            path.append(anchor+np.array([r*math.cos(a),(.021+.070*math.sin(math.pi*t))*H,.80*r*math.sin(a)]))
        bundle("P482_knot_%02d"%j,path,.018*H,"bun",5)
elif style["rear"]=="loose":
    ztip=lo[2]+max(-.65, .24 if rear["length_class"]=="medium_candidate" else -.30)*H
    for j,a in enumerate(np.linspace(-105,105,26)):
        p0=surface(direction(a,58),.012);p1=surface(direction(a,-10),.015)
        p2=np.array([p1[0],p1[1]+.024*H,ztip+.13*H]);p3=np.array([p1[0],p1[1]+.016*H,ztip])
        bundle("P482_loose_%02d"%j,curve(p0,p1,p2,p3),.019*H,"rear",5)
else:
    for j,a in enumerate(np.linspace(-85,85,19)):
        p=[surface(direction(a,42-65*t),.008) for t in np.linspace(0,1,56)]
        bundle("P482_short_%02d"%j,p,.018*H,"nape",5)
if style.get("braid",False):
    # 3 interleaved continuous rounded bundles, their crossing phase
    # rotates along the braid axis. The shared guide follows the skull.
    # Separate strands keep braid relief and avoid a flat plate.
    for side in (-1,1):
        ctr=np.array([surface(direction(side*(115-113*t),-6-12*t),.030) for t in np.linspace(0,1,125)])
        ctr=smooth_path(ctr)
        ax=np.gradient(ctr,axis=0);ax/=np.maximum(1e-9,np.linalg.norm(ax,axis=1,keepdims=True))
        n=ctr-C;n-=ax*np.sum(n*ax,axis=1)[:,None];n/=np.maximum(1e-9,np.linalg.norm(n,axis=1,keepdims=True))
        l=np.cross(ax,n)
        t=np.linspace(0,1,len(ctr))
        for j in range(3):
            phase=2*np.pi*(params.get("braid_crossings",6)*.53*t+j/3)
            r=.020*H*(.75+.25*np.sin(np.pi*t))
            p=ctr+l*(r*np.sin(phase))[:,None]+n*(r*np.cos(phase))[:,None]
            bundle("P482_braid_%s_%d"%(side,j),p,.017*H,"braid",7)
if style.get("ribbon",False):
    anchor=surface(direction(0,-40),.060);x,y,z=anchor
    # Bow loops and loose cloth tails; independently grouped for future rig.
    for side in (-1,1):
        path=[np.array([x+side*.105*H*math.sin(math.pi*t),y+.018*H*math.sin(math.pi*t),z+.021*H*math.sin(2*math.pi*t)]) for t in np.linspace(0,1,65)]
        sweep("P482_bow_%s"%side,path,.030*H,.006*H,"ribbon",[ribbon],False)
        p=[np.array([x+side*(.018+.058*t+.012*math.sin(math.pi*t))*H,y+.012*H+.025*H*t,z-(.019+.18*t)*H]) for t in np.linspace(0,1,65)]
        sweep("P482_ribbon_tail_%s"%side,p,.025*H,.003*H,"ribbon",[ribbon],False)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,radius=.016*H,location=(x,y+.011*H,z))
    knot=bpy.context.object;knot.name="P482_bow_clasp";knot.scale=(1,.45,1);knot.data.materials.append(gold);hair.append(knot);groups["ornament"]=1
# All measurements remain based on the previously registered low-res
# silhouettes. Do not conflate manual annotations with automation.
A["routes"]={"semantic_profile":style,"crown_locks_per_side":num,"fibres_per_lock":nf,"engine":"layered rounded continuous fibres"}
A["limitations"].append("Manual reference semantic annotation used for this character; automated RGB hair-flow/semantic detection unavailable. Geometry, source color and camera calibration remain approximate. Not a validated 100x realism improvement.")
# Quality: compare true visible mesh ray intersections with each actual
# measured mask. Report calibration limitation, never certify low-res.
hv=[];hf=[]
for ob in hair:
    off=len(hv);hv.extend([ob.matrix_world@v.co for v in ob.data.vertices]);hf.extend([tuple(off+i for i in f.vertices) for f in ob.data.polygons])
ht=BVHTree.FromPolygons(hv,hf)
A["quality_views"]={}
for n,v in views.items():
    pred=np.zeros((56,32),bool)
    for j in range(56):
        for i in range(32):
            rr=(i-v["xc"])*v["scale"]+C@v["r"];uu=v["uc"]-(j-v["y0"])*v["sy"]
            p=Vector(rr*v["r"]+uu*v["u"]+v["d"]*(C@v["d"]+2*H));d=Vector(-v["d"])
            hit,_,_,dh=ht.ray_cast(p,d,4*H)
            if hit is None:continue
            sh,_,_,ds=tree.ray_cast(p,d,4*H)
            pred[j,i]=sh is None or dh<ds
    target=v["mask"];iou=float((pred&target).sum()/max(1,(pred|target).sum()))
    A["quality_views"][n]={"visible_hair_iou_uncalibrated":iou,"missing_pixels":int((target&~pred).sum()),"extra_pixels":int((pred&~target).sum())}
    img=np.zeros((56,32,3),np.uint8)+35;img[pred&target]=[170,170,170];img[target&~pred]=[230,70,50];img[pred&~target]=[60,130,220]
    Image.fromarray(img).resize((192,336),Image.Resampling.NEAREST).save(O/(n+"_fit.png"))
    print("P482_FIT",n,A["quality_views"][n],flush=True)
for ob in list(scene.objects):
    if ob.type=="MESH" and ob not in faceparts+hair:bpy.data.objects.remove(ob,do_unlink=True)
bpy.ops.object.select_all(action="DESELECT")
for ob in faceparts+hair:ob.hide_set(False);ob.hide_render=False;ob.select_set(True)
bpy.context.view_layer.objects.active=skin
A.update({"geometry_generated":True,"hair_components":len(hair),"regions":groups,"whole_head_shell_exported":False,"head_height":H,"head_checkpoint":os.environ["GROOM_FACE_BLEND"],"quality_pass":False})
save()
bpy.ops.export_scene.gltf(filepath=str(O/"P482_assembled_review.glb"),export_format="GLB",use_selection=True,export_animations=False,export_draco_mesh_compression_enable=False)
A["completed"]=True;A["uv_fibre_textures"]=["procedural base color","procedural tangent normal"];A["source_texture_used"]=False;A["hair_style_generalization_verified"]=False;A["semantic_detection_automatic"]=False;save()
print("P482_REVIEW_COMPLETE",len(hair),flush=True)
