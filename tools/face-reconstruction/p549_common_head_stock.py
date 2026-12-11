"""P549 common image-driven initial head stock, running inside Blender.
P516 surface-net stock extraction retained. No fixed Lucia anatomy, no donor GLB,
no character-specific profile. Independent face surface patches are preliminary,
not complete eye/ear/oral anatomy. Orthographic calibration is estimated.
"""
import os,json,math,hashlib,gc
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy import ndimage as ndi
from PIL import Image,ImageDraw
C=os.environ["CHARACTER"];I=Path("work/p547");O=Path("work/p549");O.mkdir(parents=True,exist_ok=True)
def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n")
S=read(I/"summary.json");M=read(I/"measurements.json");N=read(I/"input/candidate_manifest.json")
assert S["character"]==M["character"]==N["character"]==C
assert S["source_manifest_verified"] and S["status"]=="MEASUREMENT_REVIEW_ONLY"
assert M["identity_reference_sha256"]==sha(Path("assets/face-jobs")/C/"source.webp")
Q=M["slots"]
status={"character":C,"status":"STOCK_STARTED","old_mesh_used":False,"manual_character_profile_used":False,"releaseApproved":False}
dump(O/"status.json",status)
# Same camera convention as P516: image right = positive projected u.
angles={"front":0,"back":math.pi,"left_profile":math.pi/2,"right_profile":-math.pi/2,"left_45":math.pi/4,"right_45":-math.pi/4}
required={"bald/"+k for k in (*angles,"top","bottom")}
assert required<=set(Q),sorted(required-set(Q))
for k in required:
    assert Q[k]["numeric_review_pass"] and Q[k]["silhouette"]["valid"],k
    assert Q[k]["input_png_sha256"]==N["slots"][k]["sha256"],k
    assert Q[k]["working_png_sha256"]==sha(I/"sr"/k/"working_rgba.png"),k
assert Q["bald/front"]["face"]["repeatability_pass"]
def load_view(n):
    with Image.open(I/"sr"/("bald/"+n)/"working_rgba.png") as im:
        a=np.asarray(im.convert("RGBA")).copy()
    assert max(a.shape[:2])==4096
    b=Q["bald/"+n]["silhouette"]["bbox"]
    x0,y0,x1,y1=b;assert x1>x0 and y1>y0
    h=y1-y0;mid=(x0+x1)/2
    return a,b,h,mid
# Normalize by measured crown-to-neck height, preserve each original aspect.
# Estimate centering from opposing silhouettes. No person-specific offsets.
# Relative view scale and orientation remain diagnostic, not calibrated fact.
V={}
for n,a in angles.items():
    q=Q["bald/"+n]["silhouette"];x0,y0,x1,y1=q["bbox"]
    V[n]={"angle":a,"bbox":q["bbox"],"size":q["working_size"],"height":y1-y0,"mid":(x0+x1)/2,"width_norm":(x1-x0)/(y1-y0),"offset":0.0}
half=max(v["width_norm"] for v in V.values())*.5+.04
assert .18<half<1.0,half
# Shared sampling pitch in normalized units; no fixed face dimensions.
step=.006
ax=[np.arange(-half,half+step,step,dtype=np.float32),np.arange(-half,half+step,step,dtype=np.float32),np.arange(-1.035,.036,step,dtype=np.float32)]
X,Y,Z=np.ix_(*ax);shape=tuple(map(len,ax))
assert np.prod(shape)<36_000_000,shape
field=np.full(shape,1.,np.float32)
for n,a in angles.items():
    im,b,h,mid=load_view(n);x0,y0,x1,y1=b
    # Work on actual 4K mask, with a black exterior beyond the crop.
    mask=im[y0:y1+1,x0:x1+1,3]>=128
    mask=np.pad(mask,4,constant_values=False)
    # Bound only one SDF in memory at a time.
    sdf=(ndi.distance_transform_edt(mask)-ndi.distance_transform_edt(~mask)).astype(np.float32)/h
    u=X*math.cos(a)+Y*math.sin(a)
    xx=u*h+(x1-x0)/2+4
    for k in range(0,shape[2],20):
        sl=slice(k,min(k+20,shape[2]));yy=-Z[:,:,sl]*h+4
        px,py=np.broadcast_arrays(xx,yy)
        q=ndi.map_coordinates(sdf,[py,px],order=1,mode="constant",cval=-.05,prefilter=False)
        field[:,:,sl]=np.minimum(field[:,:,sl],q)
    print("P549_STOCK_CUT",C,n,int((field>0).sum()),flush=True)
    del im,mask,sdf,q;gc.collect()
assert (field>0).sum()>10000,"empty or near-empty multiview intersection"
# Round grid stair steps conservatively; preserve original silhouette constraints.
raw_count=int((field>0).sum())
field=ndi.gaussian_filter(field,.85)
solid=field>0
lab,n=ndi.label(solid)
counts=np.bincount(lab.ravel());counts[0]=0
largest=int(np.argmax(counts));removed=int(solid.sum()-counts[largest])
assert counts[largest]>10000
field[(lab!=largest)&solid]=-step
del lab,solid
field[[0,-1],:,:]=-1;field[:,[0,-1],:]=-1;field[:,:,[0,-1]]=-1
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


p,faces=net(field)
assert p is not None and np.isfinite(p).all() and len(faces)>1000
faces=np.asarray(faces,np.int32)
# Build real Blender mesh, repair normals, preserve exact coordinates.
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
me=bpy.data.meshes.new("Common_head_stock");me.from_pydata(p.tolist(),[],faces.tolist());me.update()
bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
boundary=sum(1 for e in bm.edges if not e.is_manifold);bm.to_mesh(me);bm.free();me.update()
assert boundary==0,("nonmanifold stock",boundary)
p=np.asarray([tuple(v.co) for v in me.vertices],np.float32)
faces=np.asarray([tuple(f.vertices) for f in me.polygons],np.int32)
norm=np.asarray([tuple(v.normal) for v in me.vertices],np.float32)
# Cylindrical texture from actual multiview projections, not a skin color preset.
# Solve radius against the current stock at each atlas point. Unobserved inner
# anatomy is not synthesized. Color agreement is reviewed, not certified.
zaxis=np.linspace(ax[2][0],ax[2][-1],len(ax[2]));centers=[]
for k in range(len(ax[2])):
    ij=np.argwhere(field[:,:,k]>0)
    centers.append([float((ax[0][ij[:,0]].min()+ax[0][ij[:,0]].max())*.5),float((ax[1][ij[:,1]].min()+ax[1][ij[:,1]].max())*.5)] if len(ij) else [np.nan,np.nan])
centers=np.asarray(centers);ok=np.isfinite(centers[:,0]);assert ok.sum()>20
for j in range(2):centers[:,j]=ndi.gaussian_filter1d(np.interp(zaxis,zaxis[ok],centers[ok,j]),2)
# Use true mesh/field rather than assumed ellipse for cylindrical UV.
R=720;theta=np.linspace(-np.pi,np.pi,R,endpoint=False)
rr=np.arange(0,half*1.55+step,step*.6)
rad=np.zeros((len(ax[2]),R),np.float32)
for k in np.flatnonzero(ok):
    xx=(centers[k,0]+np.sin(theta[:,None])*rr-ax[0][0])/step
    yy=(centers[k,1]-np.cos(theta[:,None])*rr-ax[1][0])/step
    s=ndi.map_coordinates(field[:,:,k],[xx,yy],order=1,mode="constant",cval=-1,prefilter=False)
    idx=np.max(np.where(s>0,np.arange(len(rr))[None,:],0),axis=1)
    rad[k]=rr[idx]
for j in range(R):rad[:,j]=np.interp(zaxis,zaxis[ok],rad[ok,j])
TW,TH=4096,2048
acc=np.zeros((TH,TW,3),np.float32);ws=np.zeros((TH,TW),np.float32)
za=np.linspace(ax[2][-1],ax[2][0],TH);ta=np.linspace(-np.pi,np.pi,TW,endpoint=False)
ti=np.arange(TW)*R/TW
for n,a in angles.items():
    im,b,h,mid=load_view(n);x0,y0,x1,y1=b
    # Nearest source samples are weighted by visibility and viewing angle.
    # Keep full 4K source coordinates, avoid projected background contamination.
    normal_weight=np.maximum(np.cos(ta-a),0)**5
    for j in range(0,TH,48):
        z=za[j:j+48,None];rows=(z-ax[2][0])/step
        ri,tt=np.broadcast_arrays(rows,ti[None,:])
        radius=ndi.map_coordinates(rad,[ri,tt],order=1,mode="wrap",prefilter=False)
        cx=np.interp(z,zaxis,centers[:,0]);cy=np.interp(z,zaxis,centers[:,1])
        x=cx+radius*np.sin(ta);y=cy-radius*np.cos(ta)
        u=x*np.cos(a)+y*np.sin(a)
        px=u*h+mid;py=np.broadcast_to(y0-z*h,px.shape)
        mask=ndi.map_coordinates(im[:,:,3], [py,px],order=0,mode="constant",cval=0,prefilter=False)>=128
        w=mask*normal_weight[None,:]
        rgb=np.stack([ndi.map_coordinates(im[:,:,k],[py,px],order=1,mode="nearest",prefilter=False) for k in range(3)],axis=2)
        acc[j:j+len(z)]+=rgb*w[:,:,None];ws[j:j+len(z)]+=w
    del im;gc.collect()
known=ws>.0001;assert known.mean()>.55,("texture coverage",float(known.mean()))
tex=np.uint8(np.clip(acc/np.maximum(ws[:,:,None],.0001),0,255))
del acc,ws
# Only nearest observed source pixels fill tiny unsampled texels; record estimate.
near=ndi.distance_transform_edt(~known,return_distances=False,return_indices=True)
tex[~known]=tex[near[0][~known],near[1][~known]]
coverage=float(known.mean());del near,known
texpath=O/"P549_skin_atlas.png";Image.fromarray(tex).save(texpath)
mat=bpy.data.materials.new("Common_source_skin_UV");mat.use_nodes=True
nodes=mat.node_tree.nodes;bs=nodes.get("Principled BSDF");bs.inputs["Roughness"].default_value=.58
node=nodes.new("ShaderNodeTexImage");node.image=bpy.data.images.load(str(texpath.resolve()));node.image.pack()
mat.node_tree.links.new(node.outputs["Color"],bs.inputs["Base Color"]);nodes.active=node
def uv_for(pp):
    z=pp[:,2];x=pp[:,0]-np.interp(z,zaxis,centers[:,0]);y=pp[:,1]-np.interp(z,zaxis,centers[:,1])
    return np.column_stack((np.arctan2(x,-y)/(2*np.pi)+.5,(z-ax[2][0])/(ax[2][-1]-ax[2][0])))
uv=uv_for(p)
# Split source-detected visible facial areas; these are skin surface patches,
# not independently recovered deep anatomy. No fabricated ear or eye contours.
front=Q["bald/front"];f=front["face"]["features_normalized"]
x0,y0,x1,y1=front["silhouette"]["bbox"];w,h=front["silhouette"]["working_size"];H=y1-y0;mid=(x0+x1)/2
def feature(k):
    q=np.asarray(f[k],float)
    return np.column_stack(((q[:,0]*w-mid)/H,-(q[:,1]*h-y0)/H))
def inside(x,y,poly):
    hit=np.zeros(len(x),bool)
    for a,b in zip(poly,np.roll(poly,-1,axis=0)):
        if abs(b[1]-a[1])<1e-10:continue
        hit^=((a[1]>y)!=(b[1]>y))&(x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0])
    return hit
cc=p[faces].mean(1);isfront=cc[:,1]<np.interp(cc[:,2],zaxis,centers[:,1])
labels=np.zeros(len(faces),np.int8);contours={}
for j,k in enumerate(("nose_outline","lip_outer","eye_image_left","eye_image_right"),1):
    poly=feature(k)
    if k.startswith("eye_"):
        c=poly.mean(0);poly=c+(poly-c)*[1.18,1.65]
    contours[k]=poly.tolist()
    labels[inside(cc[:,0],cc[:,2],poly)&isfront]=j
# Keep exact shared border vertices. Preserve one full stock separately in BLEND
# data only if needed; export the split stock so inspection is honest.
objects=[];part_stats={}
for j,name in enumerate(("skin_stock","nose_surface","lip_surface","eye_region_L","eye_region_R")):
    ff=faces[labels==j]
    if not len(ff):
        part_stats[name]={"faces":0,"status":"not_detected_on_stock"};continue
    ids=np.unique(ff);lookup=np.full(len(p),-1,np.int32);lookup[ids]=np.arange(len(ids))
    mesh=bpy.data.meshes.new("P549_"+name);mesh.from_pydata(p[ids].tolist(),[],lookup[ff].tolist());mesh.update()
    ob=bpy.data.objects.new("P549_"+name,mesh);bpy.context.collection.objects.link(ob);mesh.materials.append(mat)
    layer=mesh.uv_layers.new(name="UVMap");loop=np.empty((len(mesh.loops),2),np.float32)
    for face in mesh.polygons:
        face.use_smooth=True;q=uv[ids[np.asarray(face.vertices)]].copy()
        if np.ptp(q[:,0])>.5:q[q[:,0]<.5,0]+=1
        loop[face.loop_start:face.loop_start+face.loop_total]=q
    layer.data.foreach_set("uv",loop.ravel())
    mesh.normals_split_custom_set_from_vertices(norm[ids].tolist());mesh.update()
    objects.append(ob);part_stats[name]={"vertices":len(ids),"faces":len(ff),"status":"source_detected_surface_patch","shared_boundary":True}
assert sum(x["faces"] for x in part_stats.values())==len(faces)
bpy.data.meshes.remove(me)
# Output diagnostic comparisons before rendering/export; all use same stock.
# Actual mesh BVH ray cast against 6 known directions plus 2 uncalibrated
# vertical references. Source IoU is meaningful only for the stated alignment.
tree=BVHTree.FromPolygons([Vector(v) for v in p],faces.tolist(),all_triangles=False)
W=320;span=max(1.12,2*half+step);center=np.array([0.,0.,-.5])
panel=Image.new("RGB",(3*W,8*(W+24)),(27,31,38));dr=ImageDraw.Draw(panel);scores={}
def render_view(n,a,vertical=0):
    if vertical:
        d=np.array([0.,0.,float(vertical)]);right=np.array([1.,0.,0.]);up=np.array([0.,float(vertical),0.])
    else:
        d=np.array([math.sin(a),-math.cos(a),0.]);right=np.array([math.cos(a),math.sin(a),0.]);up=np.array([0.,0.,1.])
    xyz0=np.linspace(-span/2,span/2,W);img=np.zeros((W,W,3),np.uint8)+35;clay=img.copy();pred=np.zeros((W,W),bool)
    light=Vector((-.3,-.55,.72)).normalized();dv=Vector(-d)
    for iy,yy in enumerate(xyz0[::-1]):
        for ix,xx in enumerate(xyz0):
            q,no,idx,dist=tree.ray_cast(Vector(center+right*xx+up*yy+d*3),dv,6)
            if q is None:continue
            pred[iy,ix]=True
            v=uv_for(np.asarray([q],np.float32))[0]
            col=tex[int(np.clip((1-v[1])*(TH-1),0,TH-1)),int(v[0]*TW)%TW]
            shade=.65+.35*max(0.,no.dot(light));img[iy,ix]=np.uint8(np.clip(col*shade,0,255));clay[iy,ix]=np.uint8(np.array([190,182,172])*shade)
    im,b,h,mid=load_view(n);x0,y0,x1,y1=b
    if vertical:
        # Vertical sources lack camera calibration, display for visual review only.
        src=Image.fromarray(im);src.thumbnail((W,W));board=Image.new("RGB",(W,W),(35,35,35));board.paste(src,((W-src.width)//2,(W-src.height)//2),src)
        score=None
    else:
        xx,yy=np.meshgrid(xyz0,xyz0[::-1]);px=xx*h+mid;py=y0-(yy-.5)*h
        ref=ndi.map_coordinates(im[:,:,3],[py,px],order=0,mode="constant",cval=0,prefilter=False)>=128
        rgb=np.stack([ndi.map_coordinates(im[:,:,k],[py,px],order=1,mode="nearest",prefilter=False) for k in range(3)],axis=2)
        board=Image.fromarray(np.where(ref[:,:,None],rgb,35).astype(np.uint8))
        score=float((ref&pred).sum()/max(1,(ref|pred).sum()))
    return board,Image.fromarray(clay),Image.fromarray(img),score
for j,(n,a) in enumerate(list(angles.items())+[("top",0),("bottom",0)]):
    src,clay,img,score=render_view(n,a,1 if n=="top" else -1 if n=="bottom" else 0)
    y=j*(W+24);scores[n]=score
    for k,(pic,label) in enumerate([(src,n+" source"),(clay,"stock / "+("uncalibrated" if score is None else "IoU %.1f%%"%(score*100))),(img,"source UV preview")]):
        panel.paste(pic,(k*W,y+24));dr.text((k*W+5,y+5),label,fill="white")
    print("P549_COMPARISON",C,n,score,flush=True)
panel.save(O/"P549_head_comparison.jpg",quality=94)
# Export and save actual Blender scene. Do not claim release or completed anatomy.
bpy.ops.object.select_all(action="DESELECT")
for ob in objects:ob.select_set(True)
bpy.context.view_layer.objects.active=objects[0]
out=O/(C+"_P549_head_stock_REVIEW.glb")
bpy.ops.export_scene.gltf(filepath=str(out.resolve()),export_format="GLB",use_selection=True,export_animations=False)
bpy.ops.wm.save_as_mainfile(filepath=str((O/(C+"_P549_head_stock.blend")).resolve()),compress=True)
report={"character":C,"status":"STOCK_EXPORTED","source_scope":S["source_scope"],"identity_sha256":M["identity_reference_sha256"],"geometry_started":True,"old_mesh_used":False,"manual_character_profile_used":False,"source_4k_verified":sorted(required),"source_front_landmark_repeatability":front["face"]["median_repeatability_normalized"],"camera_registration":"independent crown-to-neck normalized silhouettes; approximate","vertical_views":"review only; scale not calibrated","grid_pitch":step,"grid_shape":shape,"raw_stock_voxels":raw_count,"disconnected_voxels_removed":removed,"combined_stock_nonmanifold_edges":boundary,"vertices":len(p),"faces":len(faces),"part_stats":part_stats,"source_contours":contours,"source_iou":scores,"mean_iou":float(np.mean([v for v in scores.values() if v is not None])),"texture_atlas":[TW,TH],"texture_projected_fraction":coverage,"texture_unobserved_fill":"nearest measured color; inferred","source_comparison":"BVH actual mesh diagnostic, not beauty render","ears":"not isolated; unresolved anatomical trace","eyes":"surface regions only; no independent eyeball","oral":"lip surface only; no cavity/teeth","hair_attached":False,"expression_morphs":False,"quality_pass":False,"releaseApproved":False,"glb_sha256":sha(out),"glb_bytes":out.stat().st_size}
dump(O/"audit.json",report);dump(O/"status.json",report)
# Re-import generated GLB in a clean Blender scene and verify mesh/material/UV.
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(out.resolve()))
obs=[o for o in bpy.context.scene.objects if o.type=="MESH"]
assert len(obs)==len(objects) and all(len(o.data.vertices)>0 and len(o.data.uv_layers)>0 and len(o.data.materials)>0 for o in obs)
assert all(math.isfinite(co) for o in obs for v in o.data.vertices for co in v.co)
report.update(status="STOCK_REIMPORTED_REVIEW_ONLY",glb_reimport_meshes=len(obs),blender_version=bpy.app.version_string)
dump(O/"audit.json",report);dump(O/"status.json",report)
print("P549_COMPLETE",json.dumps({k:report[k] for k in ("character","status","mean_iou","glb_bytes","glb_reimport_meshes","quality_pass","releaseApproved")}),flush=True)
