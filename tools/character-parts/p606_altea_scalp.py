"""P599: Lucia scalp cap and 100,000 independent, uncut straight strands.
Run inside Blender, in the pinned P595 source checkout. No face reshaping.
Master curves are float32 points, not 100,000 Blender objects.
"""
import bpy, sys, json, math, hashlib, struct, time
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.ndimage import map_coordinates
t0=time.monotonic()
out=Path(sys.argv[sys.argv.index("--")+1]).resolve();out.mkdir(parents=True,exist_ok=True)
src=Path("work/p516/P516_head_assy.glb")
assert src.is_file()
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(src))
# Remove only P527 hair meshes from the verified P597 assembly; retain
# every face mesh and morph. Never substitute another character.
hair=[o for o in bpy.context.scene.objects if o.type=="MESH" and "hair_" in (o.name+" "+o.data.name).lower()]
assert hair,"P597 hair mesh identification failed"
for o in hair:bpy.data.objects.remove(o,do_unlink=True)
# Ignore the detached 42-vertex rig marker in the imported assembly.
for o in list(bpy.context.scene.objects):
    if o.type=="MESH" and o.name.startswith("Icosphere") and len(o.data.vertices)==42:
        print("P606_EXCLUDED_RIG_MARKER",o.name,flush=True)
        bpy.data.objects.remove(o,do_unlink=True)
head=[o for o in bpy.context.scene.objects if o.type=="MESH"]
for o in head:
    if o.data.shape_keys:
        for k in o.data.shape_keys.key_blocks:k.value=0
    o.animation_data_clear()
bpy.context.view_layer.update()
print("P605_ALTEA_SKINHEAD",[(o.name,len(o.data.vertices)) for o in head],flush=True)
assert head and not any("hair" in o.name.lower() for o in head)
skin=[o for o in head if "skin" in o.name.lower()]
ears=[o for o in head if "ear_" in o.name.lower()]
assert skin and len(ears)==2
def coords(o):
    v=np.empty(len(o.data.vertices)*3,np.float32);o.data.vertices.foreach_get("co",v)
    m=np.array(o.matrix_world,dtype=np.float32)
    return v.reshape(-1,3)@m[:3,:3].T+m[:3,3]
def tree(obs):
    v=[];f=[];offset=0
    for o in obs:
        p=coords(o);v.extend(p.tolist())
        f.extend([tuple(offset+i for i in q.vertices) for q in o.data.polygons]);offset+=len(p)
    return BVHTree.FromPolygons([Vector(q) for q in v],f,all_triangles=False)
# Measure the actual skin, not unrelated assembly bounds. All generated
# assets retain the original world scale; do not normalize face vertices.
P=np.concatenate([coords(o) for o in skin]);lo=P.min(0);hi=P.max(0);H=float(hi[2]-lo[2])
print("P606_SKIN_BOUNDS",lo.tolist(),hi.tolist(),H,flush=True)
assert np.isfinite(P).all() and H>1e-5 and .2<float(hi[0]-lo[0])/H<1.8 and .2<float(hi[1]-lo[1])/H<1.8,"invalid skin proportions"
cx,cy=(lo[:2]+hi[:2])*.5
center=np.array([cx,cy,hi[2]-.32*H],float)
skull=tree(skin);obstacle=tree(head)
earpts=np.concatenate([coords(o) for o in ears]);ear_bounds={}
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
curves={}
ear_audit={}
for side in (-1,1):
    q=earpts[(earpts[:,0]-cx)*side>0];assert len(q)>20
    theta=np.degrees(np.arctan2(abs(q[:,0]-cx),-(q[:,1]-cy)))
    eb,et=float(q[:,2].min()),float(q[:,2].max())
    ef=float(np.clip(np.percentile(theta,4),65,110))
    er=float(np.clip(np.percentile(theta,96),ef+10,150))
    mid=(ef+er)*.5;half=(er-ef)*.5
    ear_bounds[side]=(eb,et,ef,er)
    # Round the notch around the upper helix. Broad rounded sideburn,
    # not the narrow triangular point in P601.
    ax=np.linspace(0,180,721)
    xp=[0,22,44,ef-26,ef-16,ef-7,ef+2,er+8,165,180]
    xp=np.array(xp,float)
    for i in range(1,len(xp)-1):xp[i]=max(xp[i],xp[i-1]+.15)
    assert xp[-2]<180
    tip=et-.46*(et-eb)
    yp=[hi[2]-.255*H,hi[2]-.265*H,hi[2]-.295*H,et-.025*H,tip,tip+.022*H,et-.04*H,eb-.018*H,hi[2]-.755*H,hi[2]-.78*H]
    z=PchipInterpolator(xp,yp)(ax)
    # Source angular extent of helix and ear bottom define an oval clearance.
    # Fit upper envelope to actual vertices, with an expanded angular margin.
    # Rounded transitions on either side keep the base clear of the pinna.
    margin=5.0
    d=(ax-mid)/(half+margin)
    arc=eb+(et-eb)*np.sqrt(np.maximum(0,1-d*d))
    arc+=.017*H
    z=np.where(np.abs(d)<1,np.maximum(z,arc),z)
    z=gaussian_filter1d(z,5.0,mode="nearest")
    # Enforce measured upper helix support rather than a square notch.
    for k,t in enumerate(ax):
        near=np.abs(theta-t)<2.8
        if near.sum()>5:
            upper=float(np.percentile(q[near,2],97))+.012*H
            z[k]=max(z[k],upper)
    z=gaussian_filter1d(z,2.0,mode="nearest")
    curves[side]=PchipInterpolator(ax,z)
    ear_audit[side]={"front_deg":ef,"rear_deg":er,"tip_z":tip,"arc_sample_count":len(ax)}
def boundary(a):
    side=1 if math.sin(a)>=0 else -1
    deg=abs(math.degrees(math.atan2(math.sin(a),math.cos(a))))
    return float(curves[side](deg))
def radial_ray(a,e):
    d=np.array([math.sin(a)*math.sin(e),-math.cos(a)*math.sin(e),math.cos(e)])
    hit,n,_,_=skull.ray_cast(Vector(center+d*2*H),Vector(-d),4*H)
    if hit is None:return None
    n=np.array(n,float)
    if np.dot(n,d)<0:n=-n
    return np.array(hit,float),n
def section_ray(a,z):
    d=np.array([math.sin(a),-math.cos(a),0.])
    origin=np.array([cx,cy,z])+d*2*H
    hit,n,_,_=skull.ray_cast(Vector(origin),Vector(-d),4*H)
    if hit is None:return None
    n=np.array(n,float)
    if np.dot(n,d)<0:n=-n
    return np.array(hit,float),n
A=160;R=48;angles=np.arange(A)*2*math.pi/A
vertices=[];normals=[]
crown=radial_ray(0,0)
if crown is None:
    # Crown measured directly from the skin rather than a ray through a hole.
    near=P[P[:,2]>=hi[2]-.003*H];q=near.mean(0)
    crown=(q,np.array([0.,0.,1.]))
p,n=crown;vertices.append(p);normals.append(n)
boundary_actual=[];edge_heights=[]
for a in angles:
    z=boundary(a);h=section_ray(a,z)
    if h is None:
        for dz in (.002,-.002,.005,-.005,.01,-.01,.02,-.02):
            h=section_ray(a,z+dz*H)
            if h is not None:break
    if h is None:raise RuntimeError("missing scalp edge at "+str(a))
    q=h[0]-center
    boundary_actual.append(math.atan2(np.linalg.norm(q[:2]),q[2]))
    edge_heights.append(h[0][2])
grid=np.full((R,A,3),np.nan);ngrid=grid.copy()
radial_miss=0;section_recovered=0
for j in range(1,R+1):
    for i,(a,e) in enumerate(zip(angles,boundary_actual)):
        h=radial_ray(a,e*j/R)
        if h is None:
            radial_miss+=1
            # Switch to a horizontal section at the expected crown-to-edge
            # height. It samples the actual skin, not an invented sphere.
            z=hi[2]-(hi[2]-edge_heights[i])*(1-math.cos(math.pi*.5*j/R))
            for dz in (0,-.002,.002,-.006,.006,-.012,.012):
                h=section_ray(a,z+dz*H)
                if h is not None:
                    section_recovered+=1;break
        if h is not None:grid[j-1,i],ngrid[j-1,i]=h
missing=~np.isfinite(grid[:,:,0]);holes=int(missing.sum())
print("P606_SCALP_RAYS",{"radial_miss":radial_miss,"section_recovered":section_recovered,"remaining":holes,"samples":R*A},flush=True)
if holes:
    # Fill bounded local holes using nearby measured grid samples with
    # periodic azimuth, then project back to the closest skin triangle.
    from scipy.spatial import cKDTree
    good=np.argwhere(~missing)
    assert holes < R*A*.12 and len(good)>0,"too many missing scalp measurements"
    tiled=np.concatenate([good+[0,-A],good,good+[0,A]],axis=0)
    lookup=np.tile(np.arange(len(good)),3)
    tree2=cKDTree(tiled)
    for j,i in np.argwhere(missing):
        dist,ix=tree2.query([j,i],k=8)
        assert dist[0]<=4,"nonlocal scalp gap"
        ij=good[lookup[ix]];w=1/np.maximum(dist,.1)**2;w/=w.sum()
        q=(grid[ij[:,0],ij[:,1]]*w[:,None]).sum(0)
        n=(ngrid[ij[:,0],ij[:,1]]*w[:,None]).sum(0)
        hit,hn,_,dd=skull.find_nearest(Vector(q),.045*H)
        if hit is not None:q=np.array(hit,float);n=np.array(hn,float)
        n/=max(np.linalg.norm(n),1e-9)
        if np.dot(n,q-center)<0:n=-n
        grid[j,i]=q;ngrid[j,i]=n
assert np.isfinite(grid).all() and np.isfinite(ngrid).all()
vertices.extend(grid.reshape(-1,3));normals.extend(ngrid.reshape(-1,3))
v=np.asarray(vertices,np.float32);n=np.asarray(normals,np.float32)
f=[]
for i in range(A):f.append((0,1+i,1+(i+1)%A))
for j in range(R-1):
    for i in range(A):
        a=1+j*A+i;b=1+j*A+(i+1)%A;c=b+A;d=a+A
        f.extend(((a,d,c),(a,c,b)))
f=np.asarray(f,np.int32)
# Consistent outward normals (head center is only used for this orientation).
cross=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
flip=np.sum(cross*n[f].mean(1),axis=1)<0
f[flip]=f[flip][:,::-1]
cap_v=v+n*.0012*H
mesh=bpy.data.meshes.new("P599_scalp_base");mesh.from_pydata(cap_v.tolist(),[],f.tolist());mesh.update()
cap=bpy.data.objects.new("P599_hair_base",mesh);bpy.context.collection.objects.link(cap)
mat=bpy.data.materials.new("P599_silver_root");mat.diffuse_color=(.28,.30,.33,1);mesh.materials.append(mat)
for poly in mesh.polygons:poly.use_smooth=True
def export(obs,path):
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:o.select_set(True)
    bpy.context.view_layer.objects.active=obs[0]
    bpy.ops.export_scene.gltf(filepath=str(path),export_format="GLB",use_selection=True,export_animations=False,export_morph=True,export_skins=True)
export(head,out/"lucia_skinhead.glb");export([cap],out/"lucia_hair_base.glb")
# Root density is uniform in true scalp triangle area.
rng=np.random.default_rng(599);N=100000;K=17
area=np.linalg.norm(cross,axis=1)*.5;assert area.sum()>0
ix=rng.choice(len(f),size=N,p=area/area.sum());u=np.sqrt(rng.random(N));w=rng.random(N)
weights=np.column_stack((1-u,u*(1-w),u*w)).astype(np.float32)
ids=f[ix];roots=np.einsum("ni,nij->nj",weights,v[ids])
rn=np.einsum("ni,nij->nj",weights,n[ids]);rn/=np.maximum(np.linalg.norm(rn,axis=1)[:,None],1e-8)
a=np.arctan2(roots[:,0]-cx,-(roots[:,1]-cy))
# 2D radial collision lookup includes ears, eyelids and face; no massive 3D voxel field.
NA=360;NZ=180;za=np.linspace(lo[2]-.025*H,hi[2]+.015*H,NZ)
envelope=np.zeros((NA+1,NZ),np.float32)
for i in range(NA):
    ang=2*math.pi*i/NA;d=np.array([math.sin(ang),-math.cos(ang),0.])
    for j,z in enumerate(za):
        origin=np.array([cx,cy,z])+d*2*H
        hit,_,_,_=obstacle.ray_cast(Vector(origin),Vector(-d),4*H)
        if hit is not None:envelope[i,j]=max(0,np.dot(np.array(hit)-[cx,cy,z],d))
envelope[-1]=envelope[0]
points=np.empty((N,K,3),np.float32)
points[:,0]=roots-rn*.0015*H;points[:,1]=roots+rn*.004*H
# Near-root guide bends to clear the scalp. Below the skull the fibers
# run vertically at a constant radius, with no curl or haircut.
rad=np.linalg.norm(points[:,1,:2]-[cx,cy],axis=1)
aa=(a%(2*math.pi))*NA/(2*math.pi)
length=1.45*H
for k in range(2,K):
    t=(k-1)/(K-2)
    z=points[:,1,2]-length*t
    zidx=(z-za[0])/(za[-1]-za[0])*(NZ-1)
    bound=map_coordinates(envelope,[aa,zidx],order=1,mode="constant",cval=0,prefilter=False)
    # Clearance of a few mm in head-normalized coordinates; retain layers
    # through the per-root radial separation.
    extra=(.010+.025*rng.random(N))*H if k==2 else extra
    rad=np.maximum(rad,bound+extra)
    points[:,k,0]=cx+np.sin(a)*rad
    points[:,k,1]=cy-np.cos(a)*rad
    points[:,k,2]=z
assert points.shape==(100000,17,3) and np.isfinite(points).all()
np.savez_compressed(out/"lucia_straight_100000_master.npz",center=np.array([cx,cy,hi[2]],np.float32),head_height=np.float32(H),envelope=envelope,heights=za,scalp_normals=n,ear_angles=np.array([ear_bounds[-1][2:],ear_bounds[1][2:]],np.float32),points=points,root_triangle=ix.astype(np.int32),barycentric=weights,scalp_vertices=cap_v,scalp_triangles=f,head_sha256=hashlib.sha256(src.read_bytes()).hexdigest())
# Native GLB line primitive, 100k independent strands (16 edges each).
# Blender coordinate conversion matches the exporter: X,Z,-Y.
def gltfcoords(p):return np.ascontiguousarray(p[..., [0,2,1]]*[1,1,-1],dtype="<f4")
def write_glb(path,verts,indices,mode,color):
    verts=np.ascontiguousarray(verts,dtype="<f4");indices=np.ascontiguousarray(indices,dtype="<u4").ravel()
    b=verts.tobytes()+indices.tobytes()
    j={"asset":{"version":"2.0","generator":"P599"},"scene":0,"scenes":[{"nodes":[0]}],"nodes":[{"mesh":0,"name":path.stem}],"meshes":[{"primitives":[{"attributes":{"POSITION":0},"indices":1,"mode":mode,"material":0}]}],"materials":[{"pbrMetallicRoughness":{"baseColorFactor":color,"metallicFactor":0,"roughnessFactor":.7},"doubleSided":True,"extensions":{"KHR_materials_unlit":{}}}],"extensionsUsed":["KHR_materials_unlit"],"buffers":[{"byteLength":len(b)}],"bufferViews":[{"buffer":0,"byteOffset":0,"byteLength":verts.nbytes,"target":34962},{"buffer":0,"byteOffset":verts.nbytes,"byteLength":indices.nbytes,"target":34963}],"accessors":[{"bufferView":0,"componentType":5126,"count":len(verts),"type":"VEC3","min":verts.min(0).tolist(),"max":verts.max(0).tolist()},{"bufferView":1,"componentType":5125,"count":len(indices),"type":"SCALAR"}]}
    jj=json.dumps(j,separators=(",",":")).encode();jj+=b" "*((-len(jj))%4)
    path.write_bytes(struct.pack("<4sII",b"glTF",2,12+8+len(jj)+8+len(b))+struct.pack("<I4s",len(jj),b"JSON")+jj+struct.pack("<I4s",len(b),b"BIN\0")+b)
i=np.arange(N*K,dtype=np.uint32).reshape(N,K)
idx=np.stack((i[:,:-1],i[:,1:]),axis=-1)
write_glb(out/"lucia_straight_100000.glb",gltfcoords(points).reshape(-1,3),idx,1,[.65,.68,.74,1])
# 12k strands for mobile preview, still independent and exact subset.
pick=np.sort(rng.choice(N,12000,replace=False))
i=np.arange(len(pick)*K,dtype=np.uint32).reshape(len(pick),K)
write_glb(out/"lucia_straight_preview.glb",gltfcoords(points[pick]).reshape(-1,3),np.stack((i[:,:-1],i[:,1:]),axis=-1),1,[.65,.68,.74,1])
report={"revision":"P602","character":"lucia","strand_count":N,"points_per_strand":K,"line_segments":N*(K-1),"preview_strands":len(pick),"scalp_vertices":len(v),"scalp_triangles":len(f),"root_embedding_H":.0015,"uncut_growth_drop_H":1.45,"hair_color":"neutral silver preview","head_sha256":hashlib.sha256(src.read_bytes()).hexdigest(),"ear_bounds":ear_bounds,"base_hairline":"ear front/back angular bounds, tapered sideburns, smooth ear notch and nape","scalp_sampling":{"radial_miss":radial_miss,"section_recovered":section_recovered,"local_interpolated":holes},"collision_method":"sampled radial head envelope; not continuous collision proof","base_and_hair_coordinate_system":"same glTF X,Y,Z as exported skinhead; no per-part normalization","seconds":round(time.monotonic()-t0,2),"review_only":True,"releaseApproved":False}
(out/"manifest.json").write_text(json.dumps(report,indent=2,ensure_ascii=False))
print("P599_COMPLETE",json.dumps(report),flush=True)
