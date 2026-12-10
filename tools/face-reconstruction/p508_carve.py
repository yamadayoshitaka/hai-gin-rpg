"""P508 fresh stock carving. No prior mesh or Blender file is imported.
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
O=Path("work/p508");O.mkdir(parents=True,exist_ok=True)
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
shape=tuple(len(a) for a in ax);print("P508_STOCK",shape,flush=True)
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
    print("P508_CUT",name,int(np.count_nonzero(field>0)),flush=True)
# Mild smoothing at voxel scale, keep cutting masks as a hard outside constraint.
raw=field.copy();field=ndi.gaussian_filter(field,.7)
field=np.minimum(field,raw+step*.45);del raw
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
# Skin mating cuts: nose, lips and ear outer regions are isolated from the
# freshly carved volume. Complementary copies share the same nominal boundary.
parts=[];specs={}
skin=field.copy()
def split(name,c,r):
    global skin
    e=ell(*c,*r);p=np.minimum(skin,e)
    skin=np.minimum(skin,-e)
    parts.append((name,p));specs[name]={"center_H":[float(v/H) for v in c],"size_H":[float(2*v/H) for v in r],"depth_estimated":True,"mode":"complementary cut"}
    print("P508_PART",name,int((p>0).sum()),flush=True)
# Nose follows silhouette depth; the mating cut leaves nose geometry attached
# only to its own mesh. Ear centers from the source views.
split("nose",(0,front_surface(0,nose_z)+.018,nose_z+.025),(.058,.095,.112))
split("lips",(0,front_surface(0,lip_z)+.005,lip_z),(.094,.053,.034))
for sign,label in [(-1,"L"),(1,"R")]:
    split("ear_"+label,(sign*.294,.035,-.553),(.090,.075,.119))
# Eye cavities cut from skin; globe is a separate stock ellipsoid fitted into
# cavity. The oval opening is constrained by eye landmarks, depth is estimated.
for sign,label in [(-1,"L"),(1,"R")]:
    x=sign*eye_x;fy=front_surface(x,eye_z)
    c=(x,fy+.020,eye_z)
    e=ell(*c,.061,.049,.036)
    skin=np.minimum(skin,-e)
    globe=ell(x,fy+.023,eye_z,.048,.046,.032)
    parts.append(("eye_"+label,globe))
    specs["eye_"+label]={"center_H":[float(v/H) for v in c],"socket_size_H":[.122/H,.098/H,.072/H],"globe_size_H":[.096/H,.092/H,.064/H],"depth_estimated":True,"mode":"socket and independent globe"}
# Recess for oral cavity, retained behind independently fitted lip block.
oral=ell(0,front_surface(0,lip_z)+.024,lip_z,.068,.046,.015)
skin=np.minimum(skin,-oral)
parts=[(n,np.minimum(p,-oral) if n=="lips" else p) for n,p in parts]
# Do not engrave a permanent hair groove in anatomical skin: record the
# mounting datum only. Hair is excluded from this head experiment.
mat=bpy.data.materials.new("P508_source_projected_skin");mat.use_nodes=True
nodes=mat.node_tree.nodes;node=nodes.new("ShaderNodeVertexColor");node.layer_name="SourceColor"
bs=nodes.get("Principled BSDF");bs.inputs["Roughness"].default_value=.56
mat.node_tree.links.new(node.outputs["Color"],bs.inputs["Base Color"])
def rgb_for(p,norm):
    result=np.zeros((len(p),3),np.float32);total=np.zeros(len(p),np.float32)
    for n,v in views.items():
        a=v["a"];r=np.array([math.cos(a),math.sin(a),0]);d=np.array([math.sin(a),-math.cos(a),0])
        u=p@r;z=p[:,2];h,w=v["rgb"].shape[:2]
        xx=(u-v["offset"])*1536+(w-1)/2;yy=-z*1536
        rgb=np.stack([ndi.map_coordinates(v["rgb"][:,:,j],[yy,xx],order=1,mode="nearest",prefilter=False) for j in range(3)],axis=1)
        weight=np.clip(norm@d,0,1)**5
        # Prioritize the actual frontal face texture and suppress side duplicates.
        front_zone=(p[:,1]<-.10)&(p[:,2]<-.31)&(p[:,2]>-.86)
        if n=="front":weight+=front_zone*.6
        elif n!="back":weight*=np.where(front_zone,.20,1)
        result+=rgb*weight[:,None];total+=weight
    result=np.where(total[:,None]>1e-8,result/np.maximum(total[:,None],1e-8),np.array([.76,.62,.57]))
    return np.where(result<=.04045,result/12.92,((result+.055)/1.055)**2.4)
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
    print("P508_MESH",name,len(me.vertices),len(me.polygons),flush=True)
    return ob
stock=obj_from_field("P508_stock_carved",field,False)
base=obj_from_field("P508_skin_sockets",skin)
del skin
objs=[base]
for name,p in parts:objs.append(obj_from_field("P508_"+name,p))
del parts,field
# Render geometry via Blender BVH with source-projected colors, and compute
# actual silhouette IoU for each cut view. Each stage is shown separately.
def tree_for(obs):
    vs=[];fs=[];cs=[]
    for ob in obs:
        me=ob.data;k=len(vs);vs.extend([v.co.copy() for v in me.vertices])
        for f in me.polygons:fs.append(tuple(k+i for i in f.vertices))
        col=me.color_attributes.get("SourceColor")
        if col:cs.extend([tuple(c.color[:3]) for c in col.data])
        else:cs.extend([(.67,.49,.40)]*len(me.vertices))
    return BVHTree.FromPolygons(vs,fs,all_triangles=False),np.array(cs),fs
trees=[tree_for([stock]),tree_for([base]),tree_for(objs)]
W=360;panel=Image.new("RGB",(W*4,(W+30)*len(angles)),(28,33,39));draw=ImageDraw.Draw(panel);scores={}
def coords(n):
    a=angles[n];r=np.array([math.cos(a),math.sin(a),0]);d=np.array([math.sin(a),-math.cos(a),0]);return r,d
for j,n in enumerate(angles):
    r,d=coords(n);v=views[n];h,w=v["mask"].shape
    u=np.linspace(-.54,.54,W);z=np.linspace(.04,-1.04,W)
    xx,yy=np.meshgrid((u-v["offset"])*1536+(w-1)/2,-z*1536)
    ref=ndi.map_coordinates(v["mask"].astype(np.uint8),[yy,xx],order=0,mode="constant",cval=0).astype(bool)
    src=np.stack([ndi.map_coordinates(v["rgb"][:,:,i],[yy,xx],order=1,mode="nearest") for i in range(3)],axis=2)
    source=np.where(ref[:,:,None],src*255,35).astype(np.uint8)
    edge=ref&~ndi.binary_erosion(ref);source[edge]=[80,240,140]
    y0=j*(W+30);panel.paste(Image.fromarray(source),(0,y0+30));draw.text((6,y0+7),n+" | SOURCE",fill="white")
    scores[n]={}
    for k,(tree,cs,fs) in enumerate(trees):
        img=np.zeros((W,W,3),np.uint8)+35;pred=np.zeros((W,W),bool)
        for iy,zz in enumerate(z):
            for ix,uu in enumerate(u):
                start=r*uu+d*2;start[2]=zz
                q,no,face,dist=tree.ray_cast(Vector(start),Vector(-d),4)
                if q is None:continue
                pred[iy,ix]=True
                c=cs[np.asarray(fs[face])].mean(0)
                c=np.clip(c*(.50+.50*max(0,no.dot(Vector(d)))),0,1)
                img[iy,ix]=np.uint8(np.where(c<=.0031308,12.92*c,1.055*c**(1/2.4)-.055)*255)
        score=float((pred&ref).sum()/max(1,(pred|ref).sum()));stage=["carved stock","sockets","assembled"][k];scores[n][stage]=score
        img[edge]=[80,240,140]
        panel.paste(Image.fromarray(img),((k+1)*W,y0+30));draw.text(((k+1)*W+6,y0+7),stage+" | %.1f%%"%(score*100),fill="white")
    print("P508_VIEW",n,scores[n],flush=True)
panel.save(O/"P508_head_comparison.jpg",quality=95)
# Source closeups and mating dimensions, normalized by anatomical H.
P=Image.new("RGB",(1350,1050),(30,34,40));dr=ImageDraw.Draw(P)
dr.text((16,12),"P508 part inputs and mating dimensions | H = crown to chin | estimated depth",fill="white")
for i,(n,rec) in enumerate(part_refs.items()):
    im=Image.open(I/manifest["slots"]["bald/"+n]["path"]).convert("RGBA")
    im.thumbnail((310,215));x=15+(i%4)*330;y=45+(i//4)*255
    P.paste(im,(x,y+20),im);dr.text((x,y),n+" | native "+str(rec["native_size"]),fill="white")
for i,(n,v) in enumerate(specs.items()):
    y=575+i*49
    dr.text((20,y),n+" | center/H "+str([round(q,3) for q in v["center_H"]]),fill="white")
    sz=v.get("size_H",v.get("socket_size_H"));dr.text((440,y),"cut size/H "+str([round(q,3) for q in sz])+" | depth estimated",fill="white")
dr.text((20,980),"No prior head mesh. Hair mount and expression rig not yet made.",fill="white")
P.save(O/"P508_part_dimensions.jpg",quality=95)
bpy.data.objects.remove(stock,do_unlink=True)
bpy.ops.object.select_all(action="DESELECT")
for ob in objs:ob.select_set(True)
bpy.context.view_layer.objects.active=base
bpy.ops.export_scene.gltf(filepath=str(O/"P508_head_assy.glb"),export_format="GLB",use_selection=True,export_animations=False)
(O/"audit.json").write_text(json.dumps({"revision":"P508","no_prior_mesh":True,"cut_views":list(angles),"top_bottom_cut":False,"working_measurements_px":4096,"volume_pitch_Hcrop":step,"source_sampling_px":1536,"part_references":part_refs,"part_specs":specs,"scores":scores,"hair_mount_cut":False,"texture_type":"source projected vertex colors","quality_pass":False,"releaseApproved":False},indent=2))
print("P508_COMPLETE",scores,flush=True)
