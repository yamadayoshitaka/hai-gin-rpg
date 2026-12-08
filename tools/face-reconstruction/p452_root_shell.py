"""P452: build one continuous hair outer surface from a measured scalp root.
The scalp is a dimensional/collision reference; hair is new geometry.
Whole surface first, then source ownership and free-part cards.
No character-specific hardcoded image pixel contours in this module.
"""
import bpy,math
import numpy as np
from scipy import ndimage as ndi
from mathutils import Vector
from PIL import Image,ImageDraw

def build(scene,skin,parts,records,sources,original_sources,head,tree,H,z0,mid,O,A,rgbmat,coords,sample,add_card,bow,raw,montage,save):
    # Coordinate frame: -Y front, +Y nape, X lateral. Infer actual
    # head width and ear-side level from the evaluated head, not a prior character.
    center=np.array([mid[0],mid[1],z0+.72*H])
    az=np.linspace(0,2*np.pi,192,endpoint=False)
    ph=np.linspace(.025,2.20,110)
    ca,sa=np.cos(az),np.sin(az)
    dirs=np.stack((np.sin(ph)[None,:]*sa[:,None],-np.sin(ph)[None,:]*ca[:,None],np.broadcast_to(np.cos(ph),(len(az),len(ph)))),axis=2)
    surface=np.zeros_like(dirs);rad=np.zeros(dirs.shape[:2])
    for i in range(len(az)):
        for j in range(len(ph)):
            d=dirs[i,j];hit,_,_,_=tree.ray_cast(Vector(center+d*2*H),Vector(-d),4*H)
            if hit is not None:rad[i,j]=np.dot(np.asarray(hit)-center,d)
    assert np.count_nonzero(rad>0)>.85*rad.size,"scalp ray coverage insufficient"
    _,ix=ndi.distance_transform_edt(rad<=0,return_indices=True)
    rad[rad<=0]=rad[ix[0][rad<=0],ix[1][rad<=0]]
    rad=ndi.gaussian_filter(rad,(1.2,.9),mode=("wrap","nearest"))
    surface=center+dirs*rad[:,:,None]
    # Infer hairline from the registered isolated hair masks along scalp rays.
    # Only adjacent upper scalp is root; facial aperture and ears stay open.
    # Directional lower bounds are anatomical priors, not measured hairlines.
    support=np.zeros(rad.shape);weight=np.zeros(rad.shape)
    for n,(v,d,m,rgb,pol) in sources.items():
        if n=="underside":continue
        facing=np.maximum(0,dirs@d)**3
        hit=sample(v,ndi.binary_dilation(m,iterations=2),surface.reshape(-1,3),pol).reshape(rad.shape)
        support+=hit*facing;weight+=facing
    support/=np.maximum(weight,1e-8)
    ear_points=[]
    for vg in skin.vertex_groups:
        if "ear" in vg.name.lower():
            ear_points.extend(tuple(skin.matrix_world@p.co) for p in skin.data.vertices if any(g.group==vg.index and g.weight>.5 for g in p.groups))
    ear_points=np.array(ear_points,float)
    ear_top=float(np.quantile(ear_points[:,2],.88)) if len(ear_points) else z0+.60*H
    ear_top=float(np.clip(ear_top,z0+.48*H,z0+.75*H))
    limit=[];root_evidence=[]
    for i,a in enumerate(az):
        # Front high, ear around sides, nape lower; derive actual height
        # from mesh z range and image support, with conservative bounds.
        front=max(0.,float(ca[i]));rear=max(0.,float(-ca[i]))
        floor=z0+H*(.59+.13*front-.13*rear)
        floor=max(floor,ear_top*(abs(sa[i])**4)+floor*(1-abs(sa[i])**4)+.008*H*abs(sa[i])**4)
        allowed=np.flatnonzero(surface[i,:,2]>=floor)
        end=int(allowed[-1]) if len(allowed) else 50
        hit=np.flatnonzero((support[i]>.47)&(np.arange(len(ph))<=end))
        end=min(end,max(22,int(hit[-1])+2)) if len(hit) else min(end,55)
        limit.append(ph[end]);root_evidence.append(float(support[i,end]))
    limit=ndi.gaussian_filter1d(limit,3.0,mode="wrap")
    T=80
    theta=ph[0]+(limit[:,None]-ph[0])*np.linspace(0,1,T)[None,:]
    d=np.stack((np.sin(theta)*sa[:,None],-np.sin(theta)*ca[:,None],np.cos(theta)),axis=2)
    base=np.stack([np.interp(theta[i],ph,rad[i]) for i in range(len(az))])
    roots=center+d[:,-1]*base[:,-1,None]
    # Measure thickness in all registered directions. Choose the longest
    # supported contiguous radial run, not the outermost unrelated fragment.
    # Retain a small minimum clearance only on the bounded root surface.
    thick=np.full(base.shape,.009*H);alive=np.ones(base.shape,bool)
    for t in np.linspace(.012,.115,28)*H:
        q=center+d*(base+t)[:,:,None]
        score=np.zeros(base.shape);den=np.zeros(base.shape)
        for n,(v,sd,m,rgb,pol) in sources.items():
            if n=="underside":continue
            f=np.maximum(0,d@sd)**2
            visible=sample(v,ndi.binary_dilation(m,iterations=1),q.reshape(-1,3),pol).reshape(base.shape)
            score+=f*visible;den+=f
        valid=score/np.maximum(den,1e-8)>.62
        alive &= valid
        thick[alive]=t
    thick=ndi.gaussian_filter(thick,(2.2,1.7),mode=("wrap","nearest"))
    thick=np.clip(thick,.009*H,.115*H)
    # Smooth whole surface before choosing textures or splitting parts.
    q=center+d*(base+thick)[:,:,None]
    q[:,0]=q[:,0].mean(axis=0)  # collapse the tiny pole ring into a shared point below
    verts=[q[0,0].tolist()]
    verts.extend(q[:,1:].reshape(-1,3).tolist())
    def idx(i,j):return 0 if j==0 else 1+(i%len(az))*(T-1)+j-1
    ff=[]
    for i in range(len(az)):
        ff.append((0,idx(i,1),idx(i+1,1)))
        for j in range(1,T-1):
            ff.append((idx(i,j),idx(i,j+1),idx(i+1,j+1),idx(i+1,j)))
    # Fix winding against radial outward direction.
    vv=np.asarray(verts)
    fixed=[]
    for f in ff:
        a,b,c=vv[list(f[:3])]
        if np.dot(np.cross(b-a,c-a),a-center)<0:f=f[::-1]
        fixed.append(f)
    name="P452_whole_rooted_hair"
    me=bpy.data.meshes.new(name);me.from_pydata(verts,[],fixed);me.update()
    ob=bpy.data.objects.new(name,me);scene.collection.objects.link(ob)
    # Whole shell is continuous geometry. One source per polygon, with
    # nearest valid fallback on unobserved areas explicitly counted.
    uv=me.uv_layers.new(name="Registered source UV")
    names=[n for n in sources if n!="underside"]
    for n in names:
        v,sd,m,rgb,pol=sources[n]
        # Opaque continuous root shell, unlike transparent free cards.
        mat=rgbmat("p452_root_"+n,rgb,m)
        bs=mat.node_tree.nodes.get("Principled BSDF")
        for link in list(bs.inputs["Alpha"].links):mat.node_tree.links.remove(link)
        bs.inputs["Alpha"].default_value=1.
        me.materials.append(mat)
    centers=np.array([tuple(f.center) for f in me.polygons])
    normals=np.array([tuple(f.normal) for f in me.polygons])
    best=np.full(len(fixed),-1e6);owner=np.zeros(len(fixed),int)
    supported=np.zeros(len(fixed),bool)
    for k,n in enumerate(names):
        v,sd,m,rgb,pol=sources[n]
        valid=sample(v,m,centers,pol)>.5
        facing=normals@sd
        score=facing+2*valid.astype(float)
        take=score>best;best[take]=score[take];owner[take]=k;supported[take]=valid[take]
    for f in me.polygons:
        n=names[owner[f.index]];v,sd,m,rgb,pol=sources[n]
        f.material_index=int(owner[f.index]);f.use_smooth=True
        ids=[me.loops[li].vertex_index for li in f.loop_indices]
        x,y=coords(v,vv[ids],pol);h,w=m.shape
        for li,u,t in zip(f.loop_indices,x,y):uv.data[li].uv=((u+.5)/w,1-(t+.5)/h)
    sol=ob.modifiers.new("Root shell thin wall","SOLIDIFY");sol.thickness=.004*H;sol.offset=-1
    parts.append(ob);records.append({"object":name,"region":"whole_root_shell","faces":len(fixed),"source":"multi_view","uv_preserved":True})
    # The root surface cannot supply detached locks, long hair, bun or bow.
    # Only after constructing the whole hair shell, use the image-plane
    # cards for source pixels not covered by that shell in each view.
    import cv2
    me.calc_loop_triangles()
    tri=np.array([tuple(t.vertices) for t in me.loop_triangles])
    previews=[]
    for n in ("front","left90","right90","back"):
        v,sd,m,rgb,pol=sources[n]
        x,y=coords(v,vv,pol);xy=np.rint(np.column_stack((x,y))).astype(np.int32)
        cover=np.zeros(m.shape,np.uint8)
        for tr in tri:cv2.fillConvexPoly(cover,xy[tr],1)
        # Retain a narrow shared root overlap, but no duplicate upper cap.
        free=m&~ndi.binary_erosion(cover.astype(bool),iterations=3)
        rowz=1-(np.arange(m.shape[0])-v["top"])/v["h"]
        free &= (rowz<z0+.79*H)[:,None]
        lab,num=ndi.label(free);cnt=np.bincount(lab.ravel());cnt[0]=0
        free &= cnt[lab]>=max(12,int(m.size*.00007))
        if free.sum()>20:add_card(n,free,rgb,True,False)
        canvas=np.uint8(np.clip(rgb*255,0,255)).copy()
        canvas[~m]=[65,65,65]
        # Diagnostic root projection and shell extent, no invented render.
        rx,ry=coords(v,roots,False)
        pic=Image.fromarray(canvas);draw=ImageDraw.Draw(pic)
        pts=[(float(x),float(y)) for x,y in zip(rx,ry)]
        draw.line(pts+[pts[0]],fill=(30,220,120),width=2)
        previews.append((pic,n+" inferred root line"))
    if bow.any():add_card("back",bow,raw,False,True)
    montage(previews,"p452_root_line_review.jpg",cols=2,cell=640)
    A["p452_root"]={"method":"anatomical root from evaluated bald mesh and registered masks; continuous radial outer shell before free parts","root_vertices":len(roots),"root_xyz":roots.tolist(),"root_support_mean":float(np.mean(root_evidence)),"root_line_inferred":True,"ear_group_samples":len(ear_points),"ear_top_world":ear_top,"shell_vertices":len(verts),"shell_faces":len(fixed),"thickness_min":float(thick.min()),"thickness_max":float(thick.max()),"source_supported_faces":int(supported.sum()),"head_faces_copied":0,"full_strand_segmentation_done":False,"smooth_normals":True,"subdivision_modifier_used":False,"opaque_shell_edge_rgb_extrapolation":True,"unsupported_texture_faces":int((~supported).sum())}
    save()
    print("P452_ROOT", {k:v for k,v in A["p452_root"].items() if k!="root_xyz"},flush=True)
