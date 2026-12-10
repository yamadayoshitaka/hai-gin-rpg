"""P504 source-only hair trial: independently closed locks on fitted bald head.
No old hair geometry or P489 tracks. Cameras and part depths are estimates."""
import os,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy import ndimage as ndi
from PIL import Image,ImageDraw,ImageOps
R=Path("work/p504");O=R/"result";O.mkdir(parents=True,exist_ok=True)
records=json.loads((R/"sources.json").read_text())
bpy.ops.wm.open_mainfile(filepath=os.environ["GROOM_FACE_BLEND"])
sc=bpy.context.scene;sc.frame_set(1);bpy.context.view_layer.update()
face=[o for o in sc.objects if o.type=="MESH" and o.name.startswith("Character_") and not o.name.startswith("Character_hair_")]
skin=next(o for o in face if o.name=="Character_skin_continuous")
for o in list(sc.objects):
    if o.type=="MESH" and o not in face:bpy.data.objects.remove(o,do_unlink=True)
def mesh_tree(obs):
    vs=[];fs=[]
    for ob in obs:
        dg=bpy.context.evaluated_depsgraph_get();ev=ob.evaluated_get(dg);me=ev.to_mesh();k=len(vs)
        vs.extend([ev.matrix_world@v.co for v in me.vertices]);fs.extend([tuple(k+i for i in p.vertices) for p in me.polygons]);ev.to_mesh_clear()
    return BVHTree.FromPolygons(vs,fs,all_triangles=False)
tree=mesh_tree([skin]);pts=np.array([tuple(skin.matrix_world@v.co) for v in skin.data.vertices]);lo=pts.min(0);hi=pts.max(0);H=float(hi[2]-lo[2]);C=(lo+hi)/2;G=np.array([C[0],C[1],lo[2]+.69*H])
def unit(v):return v/max(np.linalg.norm(v),1e-10)
def surface(d,lift=.009):
    d=unit(np.array(d));q,_,_,_=tree.ray_cast(Vector(G+d*2*H),Vector(-d),4*H)
    return G+d*.25*H if q is None else np.array(q)+d*lift*H
def source(key):return Image.open(R/"source"/key/"working.png").convert("RGBA")
def load(key,n=768):
    im=source(key);im.thumbnail((n,n),Image.Resampling.LANCZOS);return np.array(im)
names=["front","right_45","right","right_rear_45","back","left_rear_45","left","left_45","top","bottom"]
V={}
for k,n in enumerate(names):
    a=load("hair/"+n);m=a[:,:,3]>=128;ys,xs=np.where(m);h,w=m.shape
    if k<8:
        angle=k*np.pi/4;d=np.array([-np.sin(angle),-np.cos(angle),0]);r=np.array([np.cos(angle),-np.sin(angle),0]);u=np.array([0,0,1])
        upper=m.copy();upper[int(np.quantile(ys,.65)):]=False;_,xx=np.where(upper)
        skull=pts[pts[:,2]>lo[2]+.56*H]@r
        scale=float(np.ptp(skull))*1.15/max(1,np.quantile(xx,.99)-np.quantile(xx,.01))
        cx=(np.quantile(xx,.99)+np.quantile(xx,.01))/2;cy=float(np.quantile(ys,.01));rc=(skull.max()+skull.min())/2;uc=hi[2]+.035*H
    else:
        d=np.array([0,0,1 if n=="top" else -1]);r=np.array([1,0,0]);u=np.array([0,1 if n=="top" else -1,0])
        scale=max(hi[0]-lo[0],hi[1]-lo[1])*1.16/max(1,np.ptp(xs),np.ptp(ys))
        cx=(xs.min()+xs.max())/2;cy=(ys.min()+ys.max())/2;rc=C@r;uc=C@u
    V[n]={"a":a,"m":m,"sdf":ndi.distance_transform_edt(m)-ndi.distance_transform_edt(~m),"d":d,"r":r,"u":u,"scale":scale,"cx":cx,"cy":cy,"rc":rc,"uc":uc}
def project(v,p):
    p=np.atleast_2d(p);return np.column_stack(((p@v["r"]-v["rc"])/v["scale"]+v["cx"],v["cy"]+(v["uc"]-p@v["u"])/v["scale"]))
def sample(v,p):
    xy=project(v,p);return ndi.map_coordinates(v["sdf"],[xy[:,1],xy[:,0]],order=1,mode="constant",cval=-100)
def ray(v,x,y):
    q=v["r"]*(v["rc"]+(x-v["cx"])*v["scale"])+v["u"]*(v["uc"]-(y-v["cy"])*v["scale"])+v["d"]*(G@v["d"]+2*H)
    return Vector(q),Vector(-v["d"])
def support(p):
    p=np.atleast_2d(p);normal=p-G;normal/=np.maximum(np.linalg.norm(normal,axis=1)[:,None],1e-8)
    a=np.zeros(len(p));b=np.zeros(len(p))
    for n,v in V.items():
        w=np.clip(normal@v["d"],0,1)
        a+=w*np.clip(sample(v,p)/7,-2,1);b+=w
    return a/np.maximum(b,1e-8)
def mat(key,name,metal=0):
    rgb=np.array(records["hair/"+key]["rgb_median"])/255
    rgb=np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
    m=bpy.data.materials.new(name);m.use_nodes=True;s=m.node_tree.nodes.get("Principled BSDF");s.inputs["Base Color"].default_value=(*rgb,1);s.inputs["Roughness"].default_value=.42;s.inputs["Metallic"].default_value=metal;m.diffuse_color=(*rgb,1);return m
materials={k:mat(k,"P504_"+k,.65 if k=="clasp" else 0) for k in ["fringe","side_left","side_right","rear_base","nape","braid","bun","ribbon","clasp","roots"]}
hair=[];counts={}
def lock(name,p,width,region,depth=.26,colors=None):
    p=np.asarray(p);width=np.broadcast_to(width,(len(p),)).copy()
    if len(p)<5:return
    p=ndi.gaussian_filter1d(p,2.0,axis=0,mode="nearest")
    t=np.linspace(0,1,len(p));width*=.42+.58*np.minimum(1,np.minimum(t/.08,(1-t)/.20))
    tang=np.gradient(p,axis=0);verts=[];faces=[];K=24
    for i,q in enumerate(p):
        z=unit(tang[i]);n=q-G;n=unit(n-z*(z@n))
        if np.linalg.norm(n)<.1:n=unit(np.cross(z,[1,0,0]))
        if np.linalg.norm(n)<.1:n=unit(np.cross(z,[0,1,0]))
        x=unit(np.cross(z,n))
        for j in range(K):
            a=j*2*np.pi/K;groove=1+.012*np.cos(6*a)
            verts.append(tuple(q+groove*width[i]*(x*np.sin(a)+depth*n*np.cos(a))))
    for i in range(len(p)-1):
        for j in range(K):faces.append((i*K+j,i*K+(j+1)%K,(i+1)*K+(j+1)%K,(i+1)*K+j))
    faces.extend([tuple(range(K-1,-1,-1)),tuple((len(p)-1)*K+j for j in range(K))])
    me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update()
    import bmesh
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
    ob=bpy.data.objects.new(name,me);sc.collection.objects.link(ob);me.materials.append(materials[region]);ob["groom_region"]=region
    if colors is not None:
        rgba=np.asarray(colors,float)/255
        rgba=np.where(rgba<=.04045,rgba/12.92,((rgba+.055)/1.055)**2.4)
        col=me.color_attributes.new(name="SourceHairColor",type="FLOAT_COLOR",domain="POINT")
        col.data.foreach_set("color",np.column_stack((np.repeat(rgba,K,axis=0),np.ones(len(p)*K))).astype(np.float32).ravel())
        m=materials[region];nodes=m.node_tree.nodes
        if not nodes.get("SourceHairColor"):
            node=nodes.new("ShaderNodeVertexColor");node.name="SourceHairColor";node.layer_name="SourceHairColor"
            m.node_tree.links.new(node.outputs["Color"],nodes.get("Principled BSDF").inputs["Base Color"])
    for f in me.polygons:f.use_smooth=True
    hair.append(ob);counts[region]=counts.get(region,0)+1
def part_ratio(k):
    return float(np.clip(records["hair/"+k]["aspect"],.25,3.))
# Source silhouette tracing and image-derived tangent tracking.
trace_log={}
def trace_field(key):
    meta=json.loads((R/"source"/key/"trace.json").read_text())
    a=load(key,768);m=a[:,:,3]>=128
    gray=np.asarray(Image.fromarray(a[:,:,:3]).convert('L'),dtype=np.float32)/255
    gray=ndi.gaussian_filter(gray,1.2)
    gx=ndi.sobel(gray,axis=1,mode='nearest');gy=ndi.sobel(gray,axis=0,mode='nearest')
    jxx=ndi.gaussian_filter(gx*gx,4);jyy=ndi.gaussian_filter(gy*gy,4);jxy=ndi.gaussian_filter(gx*gy,4)
    angle=.5*np.arctan2(2*jxy,jxx-jyy)+np.pi/2
    conf=np.sqrt((jxx-jyy)**2+4*jxy*jxy)/(jxx+jyy+1e-8)
    return a,m,angle,conf,ndi.distance_transform_edt(m),len(meta["loops"])
def tracks(key,limit,field=None):
    a,m,angle,conf,dist,loops=field if field is not None else trace_field(key)
    yy,xx=np.where(m);y0,y1=yy.min(),yy.max();x0,x1=xx.min(),xx.max()
    occ=np.zeros(m.shape,np.uint8);out=[];candidates=[]
    for frac in (.08,.18,.30,.42,.55,.68,.80):
        y=int(y0+frac*(y1-y0));xs=np.flatnonzero(m[y]&(dist[y]>2))
        if len(xs):
            for x in xs[np.linspace(0,len(xs)-1,min(14,len(xs))).astype(int)]:
                candidates.append((float(x),float(y)))
    def follow(seed,sign):
        pos=np.array(seed,float);prev=np.array([0.,float(sign)]);path=[]
        for _ in range(320):
            x,y=np.rint(pos).astype(int)
            if not (1<=x<m.shape[1]-1 and 1<=y<m.shape[0]-1 and m[y,x]):break
            path.append(pos.copy())
            tangent=np.array([np.cos(angle[y,x]),np.sin(angle[y,x])])
            if tangent@prev<0:tangent=-tangent
            c=float(np.clip(conf[y,x],0,1))
            v=unit((.25+.60*c)*tangent+(.75-.60*c)*prev)
            if np.linalg.norm(v)<.1:break
            pos+=v*3.0;prev=v
        return path
    for x,y in candidates:
        if len(out)>=limit:break
        if occ[round(y),round(x)]:continue
        path=np.asarray(follow((x,y),-1)[::-1]+follow((x,y),1)[1:])
        if len(path)<13 or np.linalg.norm(path[-1]-path[0])<18:continue
        path=ndi.gaussian_filter1d(path,1.5,axis=0)
        xy=np.rint(path).astype(int);xy[:,0]=np.clip(xy[:,0],0,m.shape[1]-1);xy[:,1]=np.clip(xy[:,1],0,m.shape[0]-1)
        if np.mean(occ[xy[:,1],xy[:,0]]>0)>.40:continue
        rad=max(3,int((x1-x0)/45))
        for xx0,yy0 in xy:
            xl,xr=max(0,xx0-rad),min(occ.shape[1],xx0+rad+1)
            yl,yr=max(0,yy0-rad),min(occ.shape[0],yy0+rad+1)
            Y,X=np.ogrid[yl:yr,xl:xr]
            occ[yl:yr,xl:xr]|=((X-xx0)**2+(Y-yy0)**2<=rad**2).astype(np.uint8)
        out.append((path,dist[xy[:,1],xy[:,0]],a[xy[:,1],xy[:,0],:3]))
    trace_log[key]={"contour_loops_4k":loops,"trace_count":len(out),"field_max_px":768}
    return out
def make_path(v,xy,width,colors,region,name,width_factor=1.,crown=False):
    m=v["m"];points=[];wid=[];rgb=[]
    for k,(x,y) in enumerate(xy):
        xi,yi=int(round(x)),int(round(y))
        if not (0<=xi<m.shape[1] and 0<=yi<m.shape[0] and m[yi,xi]):continue
        o,d=ray(v,x,y);hit,no,_,_=tree.ray_cast(o,d,4*H)
        if hit is not None:
            q=np.array(hit)
            if crown and q[2]<lo[2]+.64*H:continue
            q+=np.array(no)*.022*H+v["d"]*.008*H
        elif points and not crown:
            q=np.array(o)-v["d"]*(np.array(o)@v["d"]-points[-1]@v["d"])
        else:continue
        if points and np.linalg.norm(q-points[-1])>.035*H:
            if len(points)>=10:break
            points=[];wid=[];rgb=[]
        points.append(q);wid.append(np.clip(width[k]*width_factor*v["scale"]*.45,.004*H,.022*H));rgb.append(colors[k])
    if len(points)<10:return
    pp=np.asarray(points)
    # Scale signed distance tolerance to the 768px reference.
    if np.mean(support(pp)>-.7)<.55:return
    lock(name,pp,np.array(wid),region,colors=np.array(rgb))
def part_to_view(region,n):
    key="hair/"+region;v=V[n];m=v["m"];field=trace_field(key);pm=field[1]
    py,px=np.where(pm);lo2=np.array([px.min(),py.min()]);span=np.maximum([np.ptp(px),np.ptp(py)],1)
    yy,xx=np.where(m);l,r,t,b=xx.min(),xx.max(),yy.min(),yy.max()
    bounds={"fringe":(.12,.88,.10,.65),"side_left":(.04,.70,.15,.94),"side_right":(.30,.96,.15,.94),"rear_base":(.06,.94,.02,.85),"nape":(.08,.92,.56,1.0),"roots":(.12,.88,.0,.80)}
    x0,x1,y0,y1=bounds[region]
    L=l+(r-l)*x0;T=t+(b-t)*y0;W=(r-l)*(x1-x0);HH=(b-t)*(y1-y0)
    crop=pm[py.min():py.max()+1,px.min():px.max()+1]
    small=np.asarray(Image.fromarray(crop.astype(np.uint8)*255).resize((48,48),Image.Resampling.NEAREST))>0
    sy,sx=np.where(small);pts2=np.column_stack((sx/47,sy/47));best=None
    for scale in (.75,.9,1.0,1.12):
        for dx in (-.10,0,.10):
            for dy in (-.08,0,.08):
                xy=np.column_stack((L+W*(dx+pts2[:,0]*scale),T+HH*(dy+pts2[:,1]*scale)))
                xi=np.clip(np.rint(xy[:,0]).astype(int),0,m.shape[1]-1);yi=np.clip(np.rint(xy[:,1]).astype(int),0,m.shape[0]-1)
                score=float(m[yi,xi].mean())-.05*(abs(dx)+abs(dy)+abs(scale-1))
                if best is None or score>best[0]:best=(score,dx,dy,scale)
    score,dx,dy,scale=best
    trace_log.setdefault("registration",{})[region]={"view":n,"alpha_support":score,"estimated":True}
    for j,(path,width,colors) in enumerate(tracks(key,28,field)):
        uv=(path-lo2)/span
        xy=np.column_stack((L+W*(dx+uv[:,0]*scale),T+HH*(dy+uv[:,1]*scale)))
        make_path(v,xy,width,colors,region,"P505_%s_%03d"%(region,j),W/span[0])
for reg,n in [("roots","top"),("fringe","front"),("side_left","left"),("side_right","right"),("rear_base","back"),("nape","back")]:
    part_to_view(reg,n)
for n in ("front","left_45","right_45","left_rear_45","right_rear_45","back"):
    for j,(path,width,colors) in enumerate(tracks("hair/"+n,12)):
        make_path(V[n],path,width,colors,"roots","P505_crown_%s_%03d"%(n,j),.70,True)
# Rear gather, independent braid and bun with part reference proportions.
anchor=surface([0,1,-.26],.025);bw=H*np.clip(.115*part_ratio("bun")**.5,.09,.19);bh=H*np.clip(.115/part_ratio("bun")**.5,.075,.16)
for sign in (-1,1):
    t=np.linspace(0,1,100);path=[]
    for q in t:
        a=sign*(1.35*(1-q));d=[np.sin(a),np.cos(a),.20-.47*q]
        path.append(surface(d,.035))
    p=np.array(path);p+=(t**5)[:,None]*(anchor-p[-1]);axis=np.gradient(p,axis=0)
    for j in range(3):
        phase=2*np.pi*(4*t+j/3);off=np.column_stack((np.zeros(len(t)),np.cos(phase),np.sin(phase)))*H*.017
        lock("P504_braid_%s_%s"%(sign,j),p+off,H*np.clip(.019*part_ratio("braid")**.15,.013,.027),"braid",.65)
for j in range(18):
    t=np.linspace(0,1,100);a=(j/18)*2*np.pi;theta=t*np.pi
    p=anchor+np.column_stack((bw*np.sin(theta)*np.cos(a+.9*t),.07*H*np.sin(theta),bh*np.cos(theta)))
    lock("P504_bun_%02d"%j,p,.020*H,"bun",.60)
# Ribbon and clasp actual source alpha contours mapped to separate
# thick meshes; use shape from the new standalone accessory image.
def accessory(key):
    a=load("hair/"+key,512);m=a[:,:,3]>=128;ys,xs=np.where(m)
    if not len(xs):return
    x0,x1,y0,y1=xs.min(),xs.max(),ys.min(),ys.max()
    targetw=H*(.23 if key=="ribbon" else .052)
    scale=targetw/max(1,x1-x0);cx=(x0+x1)/2
    # contour-derived transverse strips; preserve gaps by split runs.
    verts=[];faces=[];idx={}
    for y in range(y0,y1+1,2):
        for x in range(x0,x1+1,2):
            if not m[y,x]:continue
            idx[(x,y)]=len(verts);u=(x-cx)*scale;z=anchor[2]+bh*.43-(y-y0)*scale
            verts.append((anchor[0]+u,anchor[1]+.085*H+.012*H*np.cos(u/max(targetw,1e-7)*np.pi*3),z))
    for x,y in idx:
        q=[(x,y),(x+2,y),(x+2,y+2),(x,y+2)]
        if all(v in idx for v in q):faces.append(tuple(idx[v] for v in q))
    if not faces:return
    me=bpy.data.meshes.new("P504_"+key);me.from_pydata(verts,[],faces);me.update()
    ob=bpy.data.objects.new("P504_"+key,me);sc.collection.objects.link(ob);me.materials.append(materials[key]);ob["groom_region"]=key
    mod=ob.modifiers.new("physical thickness","SOLIDIFY");mod.thickness=.003*H;hair.append(ob);counts[key]=1
accessory("ribbon");accessory("clasp")
assert hair,"no hair geometry"
clearance={}
for ob in hair:
    if not ob.name.startswith("P505_"):continue
    corrected=0;inside=0;inv=ob.matrix_world.inverted()
    for vert in ob.data.vertices:
        q=ob.matrix_world@vert.co
        near,no,_,dist=tree.find_nearest(q)
        if near is None or dist>.06*H:continue
        signed=(q-near).dot(no)
        if signed<0:inside+=1
        if signed<.0015*H:
            vert.co=inv@(q+no*(.0015*H-signed));corrected+=1
    ob.data.update();clearance[ob.name]={"inside_before":inside,"vertices_adjusted":corrected}
def export(obs,name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:o.hide_set(False);o.hide_render=False;o.select_set(True)
    bpy.context.view_layer.objects.active=obs[0]
    bpy.ops.export_scene.gltf(filepath=str(O/name),export_format="GLB",use_selection=True,export_animations=False)
bpy.context.view_layer.update()
export(hair,"P504_hair_only_review.glb");export(face+hair,"P504_assembled_review.glb")
bpy.ops.wm.save_as_mainfile(filepath=str(O/"P504_review.blend"))
ht=mesh_tree(hair);ft=mesh_tree(face);scores={}
def compare(group,n,v,tree2=None):
    a=v["a"] if group=="hair" else load("assy/"+n)
    # Assy views use separately framed PNG; same camera estimate
    # normalized to source dimensions; score not claimed calibrated.
    vv=dict(v)
    if group=="assy":
        h,w=a.shape[:2];oh,ow=v["m"].shape;rat=w/ow
        vv.update(cx=v["cx"]*rat,cy=v["cy"]*h/oh,scale=v["scale"]/rat)
    if max(a.shape[:2])>384:
        oldh,oldw=a.shape[:2];fac=384/max(oldh,oldw)
        a=np.array(Image.fromarray(a).resize((round(oldw*fac),round(oldh*fac)),Image.Resampling.LANCZOS))
        vv=dict(vv);vv.update(cx=vv["cx"]*fac,cy=vv["cy"]*fac,scale=vv["scale"]/fac)
    h,w=a.shape[:2];rgb=np.zeros((h,w,3),np.uint8)+38;pred=np.zeros((h,w),bool)
    for y in range(h):
        for x in range(w):
            p,d=ray(vv,x,y);q,no,_,dist=ht.ray_cast(p,d,4*H)
            s=sn=sd=None
            if tree2:s,sn,_,sd=tree2.ray_cast(p,d,4*H)
            if q is not None or s is not None:
                pred[y,x]=True
                color=np.array([186,174,162]);normal=no
                if s is not None and (q is None or sd<dist):normal=sn;color=np.array([208,170,151])
                rgb[y,x]=np.uint8(color*(.45+.55*abs(normal.dot(-d))))
    target=a[:,:,3]>=128
    iou=float((pred&target).sum()/max(1,(pred|target).sum()))
    bg=Image.new("RGB",(w,h),(38,38,38));im=Image.fromarray(a);bg.paste(im,(0,0),im)
    pair=Image.new("RGB",(w*2,h+24),(38,38,38));pair.paste(bg,(0,24));pair.paste(Image.fromarray(rgb),(w,24))
    ImageDraw.Draw(pair).text((4,4),group+"/"+n+"  SOURCE PNG | BLENDER  IoU %.3f"%iou,fill="white")
    pair.save(O/(group+"_"+n+"_comparison.jpg"),quality=95)
    diff=np.zeros((h,w,3),np.uint8)+35
    diff[target&pred]=[90,180,110];diff[target&~pred]=[230,65,65];diff[pred&~target]=[65,120,235]
    Image.fromarray(diff).save(O/(group+"_"+n+"_error.png"))
    return iou,pair
for group,ns in [("hair",names),("assy",[n for n in names if "assy/"+n in records])]:
    panels=[]
    for n in ns:
        score,p=compare(group,n,V[n],ft if group=="assy" else None);scores[group+"/"+n]=score;panels.append(p)
    cw=max(p.width for p in panels);ch=max(p.height for p in panels)
    sheet=Image.new("RGB",(cw*2,ch*math.ceil(len(panels)/2)),(38,38,38))
    for i,p in enumerate(panels):sheet.paste(p,(i%2*cw,i//2*ch))
    sheet.save(O/("P504_"+group+"_source_comparison.jpg"),quality=95)
a={"revision":"P505a","review_only":True,"releaseApproved":False,"candidate_count":len(records),"source_hair_views":10,"part_counts":counts,"scores_estimated_camera":scores,"old_hair_used":False,"bald_prior":"P430 refit using P503 PNG contours","source_detail_recovered":False,"render_type":"actual Blender BVH shaded geometry, not photorealistic textured render","limitations":["4K alpha contour traces; 768px tangent fields; 384px ray comparison","independent source views not camera calibrated","face detail and expression slots measured but not independently fit","no hair physics","accessory depth estimated"],"quality_pass":False,"trace_log":trace_log,"clearance":clearance,"texture_seam_rebake_completed":False,"part_registration_calibrated":False,"head_source_views_available":8,"assy_source_views_available":8,"braid_bun_depth_estimated":True}
(O/"audit.json").write_text(json.dumps(a,indent=2));print("P504_REVIEW_EXPORTED",json.dumps(a),flush=True)
# Never publish unapproved candidates or claim production quality.
