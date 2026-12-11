"""P564: source-flow ribbon bundles traced over a disposable hair envelope.
The scaffold is never exported as final geometry. Short-hair review.
Actual source images supply direction and color; hidden depth is inferred.
"""
import os,json,math,hashlib
from pathlib import Path
import bpy,bmesh,numpy as np,cv2
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image,ImageDraw
from scipy.ndimage import gaussian_filter1d

O=Path("work/p527")
I=O/"intake"
manifest=json.loads((I/"candidate_manifest.json").read_text())
reg=json.loads((O/"P527_registration.json").read_text())
audit=json.loads((O/"audit.json").read_text())
assert manifest["character"]==os.environ["CHARACTER"]==reg["character"]
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
headpath=next(Path("work/p527-head").rglob("P516_head_assy.glb"))
bpy.ops.import_scene.gltf(filepath=str(headpath))
head=[o for o in bpy.context.scene.objects if o.type=="MESH"]
def mesh(obs):
    pp=[];ff=[];off=0
    for o in obs:
        p=np.asarray([tuple(o.matrix_world@v.co) for v in o.data.vertices],np.float32)
        pp.append(p);ff.extend(tuple(off+i for i in f.vertices) for f in o.data.polygons);off+=len(p)
    return np.concatenate(pp),ff
hp,hf=mesh(head);lo,hi=hp.min(0),hp.max(0);H=float(hi[2]-lo[2])
ht=BVHTree.FromPolygons([Vector(p) for p in hp],hf,all_triangles=False)
eyes=[o for o in head if "eyeball_" in o.name.lower()]
assert len(eyes)>=2
ep,_=mesh(eyes);ec=(ep.min(0)+ep.max(0))*.5
eye_top=float(ep[:,2].max());eye_width=float(np.ptp(ep[:,0]))
# The center is within the cranium, not the neck or the nose.
c=np.array([(lo[0]+hi[0])*.5,(lo[1]+hi[1])*.5,ec[2]+.11*H],float)
before={o.as_pointer() for o in bpy.data.objects}
guide=O/"P527_hair_only.glb"
assert guide.is_file()
bpy.ops.import_scene.gltf(filepath=str(guide))
temp=[o for o in bpy.context.scene.objects if o.type=="MESH" and o.as_pointer() not in before]
assert temp
gp,gf=mesh(temp);gt=BVHTree.FromPolygons([Vector(p) for p in gp],gf,all_triangles=False)
D=2.5*H

def unit(p):
    return p/max(np.linalg.norm(p),1e-9)
def radial(phi,t):
    return np.array([math.sin(phi)*math.sin(t),-math.cos(phi)*math.sin(t),math.cos(t)])
def hit(tree,n):
    p,_,_,_=tree.ray_cast(Vector(c+D*n),Vector(-n),D)
    return None if p is None else np.asarray(p,float)
def surface(phi,t):
    n=radial(phi,t);g=hit(gt,n);h=hit(ht,n)
    if g is None or h is None:return None
    if np.dot(g-h,n)<-.001*H:return None
    # Do not restore hair deliberately removed over the eyes by P563.
    if g[1]<ec[1]+.025*H and abs(g[0]-ec[0])<.56*eye_width and g[2]<eye_top+.015*H:return None
    return g,h,n

# 1. Establish the scalp/hairline baseline before generating any bundles.
N=128;phis=np.arange(N)*2*np.pi/N
theta=np.linspace(.018,2.48,112)
limit=[];baseline=[]
for phi in phis:
    good=[(float(t),surface(phi,float(t))) for t in theta]
    ids=[j for j,(_,v) in enumerate(good) if v is not None]
    if len(ids)<8:
        limit.append(np.nan);baseline.append(None);continue
    # Ignore isolated lower hits. Use the continuous crown-supported run,
    # allowing only two sampled gaps from polygon/ray precision.
    first=ids[0];last=first
    for j in ids[1:]:
        if j-last>3:break
        last=j
    if last-first<7:
        limit.append(np.nan);baseline.append(None);continue
    t,v=good[last];limit.append(t);baseline.append(v[1].tolist())
limit=np.asarray(limit,float)
valid=np.isfinite(limit)
assert valid.sum()>=N*.75,"insufficient crown-connected baseline"
idx=np.flatnonzero(valid)
limit=np.interp(np.arange(N),np.r_[idx-N,idx,idx+N],np.tile(limit[valid],3))
# Conservative smoothing: never extend a measured boundary.
limit=np.minimum(limit,gaussian_filter1d(limit,1.15,mode="wrap")+.025)
def end(phi):
    a=(phi%(2*np.pi))*N/(2*np.pi)
    j=int(a)%N;return float(limit[j]*(1-a%1)+limit[(j+1)%N]*(a%1))
(O/"P564_scalp_baseline.json").write_text(json.dumps({"character":manifest["character"],"observed_scalp_points":baseline,"angular_limits":limit.tolist(),"valid_count":int(valid.sum()),"temporary_envelope_only":True,"review_only":True},indent=2))

# 2. Read real 4K hair-only images and their registered camera transforms.
# Local structure tensors provide measured 2D flow candidates, not
# hand-invented strand direction or a fixed Lucia hairstyle.
order=["front","right_45","right","right_rear_45","back","left_rear_45","left","left_45","top","bottom"]
views=[]
for k,n in enumerate(order):
    r=manifest["slots"]["hair/"+n];a=np.asarray(Image.open(r["working_rgba"]).convert("RGBA"))
    assert max(a.shape[:2])==4096
    fac=min(1.,896/max(a.shape[:2]))
    im=cv2.resize(a,None,fx=fac,fy=fac,interpolation=cv2.INTER_AREA)
    rgb=im[:,:,:3].astype(np.float32)/255.;alpha=im[:,:,3]>=220
    gray=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY)
    gray=cv2.GaussianBlur(gray,(0,0),1.0)
    gx=cv2.Sobel(gray,cv2.CV_32F,1,0,ksize=3);gy=cv2.Sobel(gray,cv2.CV_32F,0,1,ksize=3)
    A=cv2.GaussianBlur(gx*gx,(0,0),3.0);B=cv2.GaussianBlur(gx*gy,(0,0),3.0);C=cv2.GaussianBlur(gy*gy,(0,0),3.0)
    coherence=np.sqrt((A-C)**2+4*B*B)/np.maximum(A+C,1e-8)
    angle=.5*np.arctan2(2*B,A-C)+np.pi/2
    if k<8:
        a0=-k*np.pi/4;d=np.array([np.sin(a0),-np.cos(a0),0]);r0=np.array([np.cos(a0),np.sin(a0),0]);u=np.array([0,0,1.])
    else:
        d=np.array([0,0,1. if n=="top" else -1.]);r0=np.array([1.,0,0]);u=np.array([0,1. if n=="top" else -1.,0])
    q=reg["views"][n];bb=q["source_bbox_4k"]
    views.append((d,r0,u,fac,q["source_scale"],q["target_center_u"],q["target_top"],(bb[0]+bb[2])*.5,bb[1],rgb,alpha,coherence,angle))
def observed(p,n):
    result=[]
    for d,r,u,fac,scale,rc,uc,cx,cy,rgb,alpha,coh,angle in views:
        facing=float(n@d)
        if facing<.24:continue
        x=int(round(((p@r-rc)/scale+cx)*fac));y=int(round((cy+(uc-p@u)/scale)*fac))
        if not (2<=y<alpha.shape[0]-2 and 2<=x<alpha.shape[1]-2 and alpha[y,x]):continue
        ang=float(angle[y,x]);w=facing**3
        result.append((w,float(coh[y,x]),math.cos(ang)*r-math.sin(ang)*u,rgb[y,x]))
    return result
fallback=np.median(np.concatenate([v[9][v[10]][::100] for v in views],axis=0),axis=0)
def flow(phi,t,p,n):
    obs=observed(p,n)
    if not obs:return 0.,fallback,0.
    a=unit(np.array([math.sin(phi)*math.cos(t),-math.cos(phi)*math.cos(t),-math.sin(t)]))
    b=unit(np.array([math.cos(phi),math.sin(phi),0.]))
    slopes=[];weights=[]
    for w,coh,v,color in obs:
        if coh<.18:continue
        v=unit(v-n*(v@n))
        along=float(v@a)
        if abs(along)<.22:continue
        slopes.append(np.clip(float(v@b)/along,-.7,.7));weights.append(w*coh)
    w=np.asarray([o[0] for o in obs]);color=np.average([o[3] for o in obs],axis=0,weights=w)
    return float(np.average(slopes,weights=weights)) if weights else 0.,color,float(sum(weights))

# 3. Trace flattened, closed-section locks. Actual scalp roots, guide
# centerlines and tapered tips; no generated cylindrical hair tubes.
verts=[];faces=[];colors=[];records=[];flow_support=0;total_steps=0
K=10;dt=.033
for j,phi0 in enumerate(phis):
    phi=float(phi0);t=.024+.018*(j%3);path=[];normals=[];skin=[];cols=[];supports=[]
    for k in range(90):
        stop=end(phi)-(.006 if j%2 else .024)
        if t>=stop:break
        q=surface(phi,t)
        if q is None:
            if path:break
            t+=dt;continue
        p,h,n=q;slope,col,support=flow(phi,t,p,n)
        path.append(p);skin.append(h);normals.append(n);cols.append(col);supports.append(support)
        # Smoothly follow source strand slope, with bounded azimuth drift
        # to prevent crossing adjacent strips and leaving crown holes.
        desired=.18*slope*dt/max(math.sin(t),.28)
        phi+=float(np.clip(desired,-.009,.009))
        phi=float(phi0+np.clip(phi-phi0,-.075,.075))
        t+=dt
    if len(path)<9:continue
    path=np.asarray(path);skin=np.asarray(skin);normals=np.asarray(normals)
    cols=gaussian_filter1d(np.asarray(cols),1.45,axis=0,mode="nearest")
    flow_support+=sum(x>0 for x in supports);total_steps+=len(supports)
    M=len(path);base=len(verts)
    for k in range(M):
        n=normals[k];tangent=unit(path[min(M-1,k+1)]-path[max(0,k-1)])
        side=unit(np.cross(tangent,n));normal=unit(np.cross(side,tangent))
        if normal@n<0:normal=-normal
        # Width follows real arc spacing on the outer guide, not a fixed
        # strand radius. Flat, wide lenticular section with rounded edges.
        radial_dist=np.linalg.norm(path[k]-c)
        sint=np.linalg.norm(n[:2])
        halfwidth=max(.0015*H,radial_dist*sint*np.pi/N*1.48)
        f=k/max(1,M-1)
        taper=min(1.,.38+f*9.,.18+(1-f)*12.)
        halfwidth*=taper
        thick=min(.0035*H,max(.00065*H,halfwidth*.30))
        # Root begins at the measured scalp then rises to the guide.
        rootblend=min(1.,k/3.)
        center=skin[k]*(1-rootblend)+(path[k]-normal*thick*.72)*rootblend
        for m in range(K):
            ang=2*np.pi*m/K
            p=center+side*(halfwidth*math.cos(ang))+normal*(thick*math.sin(ang))
            # Keep the front opening invariant even across the strip width.
            if p[1]<ec[1]+.025*H and abs(p[0]-ec[0])<.56*eye_width:
                p[2]=max(p[2],eye_top+.018*H)
            # Avoid inward crossings of the actual head, except tiny root contact.
            h0,no,_,dist=ht.find_nearest(Vector(p))
            if h0 is not None:
                signed=float((Vector(p)-h0).dot(no))
                if signed<-.0012*H:p=np.asarray(h0)+np.asarray(no)*.0006*H
            verts.append(p.tolist())
            # Longitudinal source color, continuous across rings; subtle
            # widthwise fiber variation rather than horizontal baked bands.
            shade=.94+.065*math.sin(ang)+.025*math.cos(j*1.618)
            rgb=np.clip(cols[k]*shade,0,1)
            lin=np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
            colors.append([*lin.tolist(),1.])
        if k:
            a=base+(k-1)*K;b=base+k*K
            for m in range(K):faces.append((a+m,a+(m+1)%K,b+(m+1)%K,b+m))
    faces.append(tuple(base+m for m in range(K-1,-1,-1)))
    faces.append(tuple(base+(M-1)*K+m for m in range(K)))
    records.append({"bundle":j,"samples":M,"root":skin[0].tolist(),"tip":path[-1].tolist(),"flow_supported_steps":sum(x>0 for x in supports)})
assert len(records)>=N*.70,"too few independent rooted hair bundles"
# 4. Remove every provisional object. Export the independent closed locks
# only. A single object is an efficient container for disconnected bundles.
for ob in temp:bpy.data.objects.remove(ob,do_unlink=True)
me=bpy.data.meshes.new("P564_independent_ribbon_bundles");me.from_pydata(verts,[],faces);me.update()
bm=bmesh.new();bm.from_mesh(me)
bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
ob=bpy.data.objects.new("P564_hair_bundles",me);bpy.context.collection.objects.link(ob)
for f in me.polygons:f.use_smooth=True
attr=me.color_attributes.new(name="Color",type="BYTE_COLOR",domain="POINT")
attr.data.foreach_set("color",np.asarray(colors,np.float32).ravel());me.color_attributes.active_color=attr
mat=bpy.data.materials.new("P564_hair_source_fiber_color");mat.use_nodes=True
v=mat.node_tree.nodes.new("ShaderNodeVertexColor");v.layer_name="Color"
bs=mat.node_tree.nodes.get("Principled BSDF");bs.inputs["Roughness"].default_value=.7
mat.node_tree.links.new(v.outputs["Color"],bs.inputs["Base Color"]);me.materials.append(mat)
me.update()
# Retain no old guide GLB in the final export. Private review separately
# records the scaffold and new mesh counts, not a false quality assertion.
guide.unlink()
(O/"P527_head_hair_assy.glb").unlink(missing_ok=True)
bpy.ops.object.select_all(action="DESELECT");ob.select_set(True);bpy.context.view_layer.objects.active=ob
bpy.ops.export_scene.gltf(filepath=str(guide),export_format="GLB",use_selection=True,export_animations=False)
assert guide.stat().st_size>10000
result={"revision":"P564","method":"scalp baseline -> source structure-tensor flow -> flattened closed ribbon bundles -> delete guide","bundle_count":len(records),"vertices":len(verts),"faces":len(faces),"source_flow_supported_fraction":flow_support/max(1,total_steps),"scaffold_deleted":True,"scaffold_exported":False,"baseline_points":int(valid.sum()),"semantic_review_required":True,"releaseApproved":False}
(O/"P564_bundle_audit.json").write_text(json.dumps({**result,"bundles":records},indent=2))
audit.update({"hair_method":"P564 independent traced bundles","bundle_count":len(records),"temporary_stock_deleted":True,"quality_pass":False})
(O/"audit.json").write_text(json.dumps(audit,indent=2))
print("P564_BUNDLES",json.dumps(result),flush=True)
