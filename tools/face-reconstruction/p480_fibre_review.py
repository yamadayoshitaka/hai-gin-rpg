"""P480 review-only scalp-anchored continuous locks from 10 source masks.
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
A={"revision":"P480","review_only":True,"releaseApproved":False,"quality_pass":False,"completed":False,"source_sha256":D["source_sha256"],"native_source_size":D["source_size"],"source_views":names,"mask_size":[32,56],"actual_rgb_used":False,"geometry_generated":False,"limitations":["Low-resolution measured masks; no RGB or depth fusion","Right profile direction corrected for test; not calibrated","Crown lock and braid topology are parametric hypotheses inferred from design, not automatic semantic reconstruction","No physics, no animation; not production approval"]}
def save(): (O/"audit.json").write_text(json.dumps(A,indent=2,allow_nan=False))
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
fib+=.18*np.sin(2*np.pi*(u*5+v*.18))
fib+=.10*np.sin(2*np.pi*(u*13-v*.32))
root=.77+.23*np.sin(np.pi*np.clip(v*1.45,0,1)/2)
shade=np.clip(root*(.86+fib*.33),.42,1.12)
def tex(name,pixels,noncolor=False):
    im=bpy.data.images.new(name,width=W,height=Htex,alpha=True)
    if noncolor:im.colorspace_settings.name="Non-Color"
    rgba=np.concatenate((np.clip(pixels,0,1).astype(np.float32),np.ones((Htex,W,1),np.float32)),axis=2)
    im.pixels.foreach_set(rgba.ravel());im.update();im.pack()
    return im
# Values assigned in linear light; convert to encoded sRGB for image bytes.
lin=shade[:,:,None]*np.array([.46,.38,.32],np.float32)
rgb=np.where(lin<=.0031308,lin*12.92,1.055*np.maximum(lin,0)**(1/2.4)-.055)
base=tex("P480 silver longitudinal colour",rgb)
height=fib*.035
dy,dx=np.gradient(height)
nx=-dx*12;ny=-dy*12;nz=np.ones_like(nx)
norm=np.sqrt(nx*nx+ny*ny+nz*nz)
normaltex=tex("P480 fibre tangent normal",np.stack((nx/norm,ny/norm,nz/norm),axis=-1)*.5+.5,True)
hairmat=material("Silver hair UV PBR",(.46,.38,.32),.43)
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
    path=smooth_path(path);N=len(path);sides=16 if region in ("crown","braid","nape") else 12;verts=[];faces=[]
    widths=np.broadcast_to(np.asarray(width,float),(N,));thicks=np.broadcast_to(np.asarray(thick,float),(N,))
    for i,p in enumerate(path):
        t=i/(N-1);axis=unit(path[min(i+1,N-1)]-path[max(i-1,0)])
        normal=unit(p-C-axis*np.dot(p-C,axis));lat=unit(np.cross(axis,normal))
        if np.linalg.norm(lat)<.01:lat=unit(np.cross(axis,[0,1,0]));normal=unit(np.cross(lat,axis))
        # Smooth root and tip, no abruptly cut rock-shaped segments.
        f=(.28+.72*min(1,t/.09,(1-t)/.23)) if taper else 1.
        if region=="crown":f*=1+.09*math.sin(2*math.pi*t+len(hair)*.71)
        if region=="fringe":f*=.95+.15*math.sin(math.pi*t)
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
    import bmesh
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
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
    ob=bpy.data.objects.new(name,me);scene.collection.objects.link(ob);ob["hair_region"]=region;hair.append(ob);groups[region]=groups.get(region,0)+1
    return ob
# Long overlapping continuous crown locks from the central part down to
# the side and nape. Each is an independent root-to-tip mesh.
# A parting and gathered-braid style profile is a trial heuristic, not a
# claim that the hairstyle's semantic topology has been recovered.
for side in (-1,1):
    for j,a in enumerate(np.linspace(69,-82,31)):
        aa=math.radians(a);q=(69-a)/151
        root=np.array([side*(.009+.006*math.sin(j*1.7)),-math.sin(aa),math.cos(aa)])
        # The long locks fan laterally and sweep toward the back.
        beta=math.radians(-52+134*q+3.5*math.sin(j*.83));el=math.radians(-2-40*q+3*math.sin(j*1.37))
        end=np.array([side*math.cos(beta)*math.cos(el),math.sin(beta)*math.cos(el),math.sin(el)])
        mid=unit(root+end+np.array([side*(.55+.12*math.sin(j*.62)),.22+.09*math.cos(j*.8),.32]))
        path=[]
        for t in np.linspace(0,1,90):
            d=unit((1-t)**2*root+2*t*(1-t)*mid+t*t*end)
            path.append(surface(d,.004+(.010+.006*math.cos(j*.88))*math.sin(math.pi*t)**1.5))
        sweep("P480_crown_%s_%02d"%(side,j),path,(.026+.014*math.sin(math.pi*q)+.003*math.cos(j*1.1))*H,(.013+.003*math.cos(j*.88))*H,"crown")
    # Front fringe follows the hairline and turns around the cheek,
    # with the hanging ends positioned from the measured front mask.
    f=M["front"];last=np.flatnonzero(f.any(axis=1))[-1]
    tip_z=max(lo[2]+.20*H,views["front"]["uc"]-(last-views["front"]["y0"])*views["front"]["sy"])
    for j in range(7):
        a=math.radians(37+3.0*j)
        p0=surface(np.array([side*.045,-math.sin(a),math.cos(a)]),.016)
        p1=surface(unit(np.array([side*(.52+.035*j),-.82,.30])),.025)
        p2=surface(unit(np.array([side*.91,-.63,-.18])),.012)
        p3=np.array([C[0]+side*(.225+.009*j)*H,p2[1]-.020*H+.012*H*math.cos(j),tip_z+(j%3)*.037*H])
        # Narrow tendrils and broader front sweep share a continuous path.
        path=[(1-t)**3*p0+3*t*(1-t)**2*p1+3*t*t*(1-t)*p2+t**3*p3+np.array([side*.018*H*math.sin(2*math.pi*t)*t, .010*H*math.sin(math.pi*t),0]) for t in np.linspace(0,1,95)]
        w=(.016 if j<4 else .0075)*H
        sweep("P480_fringe_%s_%02d"%(side,j),path,w,w*.38,"fringe")
# Three continuous interwoven strands across the rear. Use observed rear
# mask width and lower volume as scale, not detached blue/grey fragments.
for phase in range(3):
    path=[]
    for t in np.linspace(0,1,150):
        a=math.radians(-92+184*t);w=2*math.pi*(4.2*t+phase/3)
        el=math.radians(-7-8*math.cos(math.pi*(t-.5)))+.095*math.sin(w)
        d=np.array([math.sin(a)*math.cos(el),math.cos(a)*math.cos(el),math.sin(el)])
        path.append(surface(d,.027+.019*math.cos(w)))
    sweep("P480_braid_%d"%phase,path,.039*H,.021*H,"braid")
# Gathered lower rear locks, continuous from sides into the nape.
for side in (-1,1):
    for j in range(9):
        path=[]
        for t in np.linspace(0,1,88):
            a=side*math.radians(68-63*t+j*1.2)
            el=math.radians(-22-28*math.sin(math.pi*t*.70)+j*2.2)
            d=np.array([math.sin(a)*math.cos(el),math.cos(a)*math.cos(el),math.sin(el)])
            path.append(surface(d,.026+.007*j/9))
        sweep("P480_nape_%s_%d"%(side,j),path,.030*H,.013*H,"nape")
# Ribbon is a single coherent accessory assembly (not colour fragments).
# Its approximate bow geometry is derived from the visible rear design.
anchor=surface(unit(np.array([0,1.,-.63])),.045);x,y,z=anchor
for side in (-1,1):
    path=[]
    for t in np.linspace(0,1,70):
        a=math.pi*t
        path.append(np.array([x+side*.145*H*math.sin(a),y+.022*H*math.sin(a),z+.025*H*math.sin(2*a)]))
    sweep("P480_bow_%s"%side,path,.040*H,.007*H,"ribbon",[ribbon],False)
    path=[np.array([x+side*(.018+.082*t+.012*math.sin(math.pi*t))*H,y+.014*H+.024*H*t,z-(.024+.245*t)*H]) for t in np.linspace(0,1,75)]
    sweep("P480_ribbon_tail_%s"%side,path,.037*H,.004*H,"ribbon",[ribbon],False)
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
    print("P480_FIT",n,A["quality_views"][n],flush=True)
for ob in list(scene.objects):
    if ob.type=="MESH" and ob not in faceparts+hair:bpy.data.objects.remove(ob,do_unlink=True)
bpy.ops.object.select_all(action="DESELECT")
for ob in faceparts+hair:ob.hide_set(False);ob.hide_render=False;ob.select_set(True)
bpy.context.view_layer.objects.active=skin
A.update({"geometry_generated":True,"hair_components":len(hair),"regions":groups,"whole_head_shell_exported":False,"head_height":H,"head_checkpoint":os.environ["GROOM_FACE_BLEND"],"quality_pass":False})
save()
bpy.ops.export_scene.gltf(filepath=str(O/"P480_assembled_review.glb"),export_format="GLB",use_selection=True,export_animations=False,export_draco_mesh_compression_enable=False)
A["completed"]=True;A["uv_fibre_textures"]=["procedural base color","procedural tangent normal"];A["source_texture_used"]=False;A["hair_style_generalization_verified"]=False;save()
print("P480_REVIEW_COMPLETE",len(hair),flush=True)
