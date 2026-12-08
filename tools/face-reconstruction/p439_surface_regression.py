"""P439: protected face-band relaxation and per-part groom projection trials.
All corrections use the original source or actual Blender checkpoint.
No release approval, no replacement of production files."""
import math,json
import bpy
import numpy as np
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix,diags
from mathutils import Vector
from PIL import Image

def face(scene,skin,O,A,montage,save):
    m=skin.data;keys=list(m.shape_keys.key_blocks)
    assert keys and len(m.vertices)>1000
    def coords(data):
        x=np.empty(len(data)*3,np.float32);data.foreach_get("co",x);return x.reshape(-1,3)
    original=[coords(k.data) for k in keys];v=original[0].astype(float)
    assert np.allclose(np.asarray(skin.matrix_world),np.eye(4),atol=1e-5),"face must be in normalized world coordinates"
    e=np.array([tuple(x.vertices) for x in m.edges],int)
    src=np.r_[e[:,0],e[:,1]];dst=np.r_[e[:,1],e[:,0]]
    length=np.linalg.norm(v[src]-v[dst],axis=1)
    w=1/np.maximum(length,.003)
    G=coo_matrix((w,(src,dst)),shape=(len(v),len(v))).tocsr()
    G=diags(1/np.maximum(np.asarray(G.sum(axis=1)).ravel(),1e-9))@G
    x,y,z=v.T
    # Broad ridge heights measured from P438 actual material-free views.
    # Preserve central lips, nose and eye anatomy and the open mouth rim.
    side=np.clip((abs(x)-.075)/.095,0,1)
    rear=np.clip((y+.035)/.12,0,1)
    bands=np.maximum.reduce([np.exp(-.5*((z-c)/s)**2) for c,s in ((.572,.050),(.380,.052),(.238,.050))])
    protect=np.maximum(side,rear)*bands
    protect*=np.clip((z-.035)/.05,0,1)
    for vg in skin.vertex_groups:
        if any(t in vg.name.lower() for t in ("ear","lip","mouth","eye","lid","nose")):
            for vert in m.vertices:
                if any(g.group==vg.index and g.weight>.5 for g in vert.groups):protect[vert.index]=0
    # Pin all open boundaries and their immediate neighbours.
    m.calc_loop_triangles()
    tri=np.array([tuple(t.vertices) for t in m.loop_triangles],int)
    es=np.sort(np.concatenate((tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]])),axis=1)
    eu,cnt=np.unique(es,axis=0,return_counts=True)
    pins=np.zeros(len(v),bool);pins[np.unique(eu[cnt!=2])]=True
    pins|=(G@pins.astype(float))>0;protect[pins]=0
    before_tri=v[tri];n0=np.cross(before_tri[:,1]-before_tri[:,0],before_tri[:,2]-before_tri[:,0]);a0=np.linalg.norm(n0,axis=1);valid=a0>1e-10
    # Compare silhouettes of the actual basis mesh in all four directions.
    import cv2
    R=256
    def silhouette(p,angle):
        a=math.radians(angle);u=p[:,0]*math.cos(a)+p[:,1]*math.sin(a)
        xy=np.rint(np.stack((R/2+u*R/1.24,R/2-(p[:,2]-.55)*R/1.24),axis=1)).astype(np.int32)
        out=np.zeros((R,R),np.uint8)
        for f in xy[tri]:cv2.fillConvexPoly(out,f,1)
        return out>0
    refs=[silhouette(v,a) for a in (0,90,180,270)]
    def iou(a,b):return float((a&b).sum()/max(1,(a|b).sum()))
    def apply(p):
        delta=p-v
        for k,b in zip(keys,original):k.data.foreach_set("co",np.asarray(b+delta,np.float32).ravel())
        m.update();skin.update_tag();bpy.context.view_layer.update()
    scene.frame_set(1)
    cam=scene.camera;scene.render.engine="BLENDER_WORKBENCH"
    scene.render.resolution_x=scene.render.resolution_y=512;scene.render.resolution_percentage=100
    sh=scene.display.shading;sh.background_type="WORLD";sh.show_shadows=False;sh.show_cavity=False;sh.show_specular_highlight=False
    sh.light="STUDIO";sh.color_type="SINGLE";sh.single_color=(.62,.62,.62)
    scene.world.color=(.13,.13,.13);scene.view_settings.view_transform="Standard"
    scene.render.image_settings.file_format="JPEG";scene.render.image_settings.quality=96
    pics=[]
    def render(tag,angles=(90,270),record=True):
        scores=[]
        for angle in angles:
            a=math.radians(angle);c=Vector((0,0,.55))
            cam.location=c+Vector((math.sin(a),-math.cos(a),0))*3
            cam.rotation_euler=(c-cam.location).to_track_quat("-Z","Y").to_euler()
            cam.data.type="ORTHO";cam.data.ortho_scale=1.24
            p=O/("p439_face_"+tag+"_"+str(angle)+".jpg")
            scene.render.filepath=str(p.resolve());bpy.ops.render.render(write_still=True)
            im=Image.open(p).copy()
            if record:pics.append((im,tag+" "+str(angle)+" clay"))
            q=np.asarray(im.convert("RGB"),float)/255
            d=np.linalg.norm(np.diff(q[:,160:352],axis=0),axis=2)
            rows=np.quantile(d,.45,axis=1)
            score=float(np.mean([np.max(rows[max(0,r-9):r+10]) for r in (247,326,385)]))
            scores.append(score)
        return scores
    base=render("before");best=v.copy();bestscore=np.mean(base);trials=[]
    q=v.copy()
    # Multiple bounded strengths. Smooth geometry, not textures, and apply
    # exactly the same displacement to every shape key.
    for it in range(1,121):
        q+=.42*protect[:,None]*(G@q-q)
        delta=q-v;mag=np.linalg.norm(delta,axis=1)
        q=v+delta*np.minimum(1,.032/np.maximum(mag,1e-9))[:,None]
        if it not in (30,70,120):continue
        tt=q[tri];nn=np.cross(tt[:,1]-tt[:,0],tt[:,2]-tt[:,0]);aa=np.linalg.norm(nn,axis=1)
        flips=float(np.mean(np.sum(nn[valid]*n0[valid],axis=1)<0))
        strain=float(np.quantile(abs(np.log(np.maximum(aa[valid]/a0[valid],1e-9))),.95))
        overlap=[iou(ref,silhouette(q,a)) for ref,a in zip(refs,(0,90,180,270))]
        eligible=min(overlap)>=.985 and flips<.002 and strain<.45
        scores=None;ok=False
        if eligible:
            apply(q);scores=render(str(it))
            ok=bool(np.mean(scores)<bestscore*.995 and all(s<=b*1.03 for s,b in zip(scores,base)))
            if ok:best=q.copy();bestscore=float(np.mean(scores))
        trials.append({"iterations":it,"silhouette_vs_original":overlap,"normal_flip_fraction":flips,"area_log_strain_p95":strain,"actual_clay_band_proxy":scores,"accepted":ok})
    apply(best);final=render("selected",(0,90,270,180))
    montage(pics,"p439_face_geometry_comparison.jpg",cols=4,cell=360)
    A["p439_face_geometry"]={"before_side_band_proxy":base,"selected_side_band_proxy":final[1:3],"max_displacement":float(np.linalg.norm(best-v,axis=1).max()),"trials":trials,"changed":bool(np.any(best!=v)),"shape_key_delta_identical":True,"surface_visual_approved":False,"silhouette_guard_vs_previous_mesh_only":True,"limitations":["Local relaxation may not remove broad ridges.","Band proxy includes natural features.","Actual mouth closure and speech require separate regression."]}
    save();print("P439_FACE="+json.dumps(A["p439_face_geometry"]),flush=True)

def hair(parts,head,neutral,views,A,save):
    import cv2
    R=176;W=1.4;CZ=.55
    def raster(p,t,angle,depthmap=None):
        a=math.radians(angle);axis=np.array([math.cos(a),math.sin(a),0]);cam=np.array([math.sin(a),-math.cos(a),0])
        uv=np.rint(np.stack((R/2+(p@axis)*R/W,R/2-(p[:,2]-CZ)*R/W),axis=1)).astype(np.int32)
        out=np.zeros((R,R),np.uint8)
        if depthmap is not None:
            c=uv[t].mean(axis=1).astype(int);d=(p@cam)[t].mean(axis=1)
            j=np.clip(c[:,0],0,R-1);k=np.clip(c[:,1],0,R-1)
            t=t[d>=depthmap[k,j]-.014]
        for f in uv[t]:cv2.fillConvexPoly(out,f,1)
        return out>0
    names=list(views)
    # Exact head raycasts in the common camera frame, not a new image.
    dep={};targets={};attached={}
    for n,v in views.items():
        a=math.radians(v["a"]);axis=np.array([math.cos(a),math.sin(a),0]);cam=np.array([math.sin(a),-math.cos(a),0])
        d=np.full((R,R),-10.,np.float32)
        for j in range(R):
            z=CZ+(R/2-j-.5)*W/R
            for i in range(R):
                u=(i+.5-R/2)*W/R;origin=axis*u+cam*3+np.array([0,0,z])
                hit,_,_,_=neutral.ray_cast(Vector(origin),Vector(-cam),6.)
                if hit is not None:d[j,i]=float(np.array(hit)@cam)
        dep[n]=d
        k=W*v["h"]/R;tr=(k,0,v["cx"]-k*R/2,0,k,v["top"]+(1-CZ)*v["h"]-k*R/2)
        targets[n]=np.asarray(Image.fromarray(np.uint8(v["mask"])*255).transform((R,R),Image.Transform.AFFINE,tr,Image.Resampling.NEAREST))>127
        attached[n]=np.asarray(Image.fromarray(np.uint8(v["assembly_mask"])*255).transform((R,R),Image.Transform.AFFINE,tr,Image.Resampling.NEAREST))>127
    def project(p,t):return {n:raster(p,t,views[n]["a"],dep[n]) for n in names}
    def iou(a,b):return float((a&b).sum()/max(1,(a|b).sum()))
    data={};masks={}
    for ob in parts:
        ob.data.calc_loop_triangles();p=np.array([tuple(x.co) for x in ob.data.vertices]);t=np.array([tuple(x.vertices) for x in ob.data.loop_triangles],int)
        data[ob.name]=(p,t);masks[ob.name]=project(p,t)
    def union(except_name=None):
        return {n:np.logical_or.reduce([q[n] for k,q in masks.items() if k!=except_name]) for n in names}
    def score(m):
        return {n:iou(m[n],targets[n]) for n in names}
    def objective(m):
        q=score(m);return .60*np.mean(list(q.values()))+.20*min(q.values())+.20*np.mean([iou(m[n],attached[n]) for n in names])
    initial=score(union());report=[]
    # Keep shapes connected: vary each complete part around its anchor,
    # not independently cut voxels. Use only improvement in source masks.
    for ob in parts:
        name=ob.name;short=name.removeprefix("Character_hair_")
        if short=="ribbon":continue
        p,t=data[name];zmax=float(p[:,2].max());zmin=float(p[:,2].min())
        anchor=p[p[:,2]>=zmax-.035].mean(axis=0)
        f=np.clip((zmax-p[:,2])/max(.04,zmax-zmin),0,1)
        fixed=union(name);baseline={n:fixed[n]|masks[name][n] for n in names}
        old=score(baseline);bestobj=objective(baseline);best=None;attempts=[]
        old_pen=sum(1 for co in p[::max(1,len(p)//1800)] if clearance(neutral,co)<-.0015)
        candidates=[(1.18,1.,1.),(.86,1.,1.),(1.,1.16,1.),(1.,.86,1.),(1.,1.,1.15),(1.,1.,.88)]
        for sx,sy,sz in candidates:
            q=p.copy()
            if short in ("crown","rear_base","braid_L","braid_R","bun"):
                center=p.mean(axis=0);q=center+(p-center)*np.array([sx,sy,sz])
            else:q=p+(p-anchor)*(np.array([sx,sy,sz])-1)*f[:,None]
            # Project penetrations out locally, retaining the existing
            # vertex connectivity and root anchor.
            for j,co in enumerate(q):
                hit,no,_,_=neutral.find_nearest(Vector(co))
                if hit is not None and float((Vector(co)-hit).dot(no))<.004:q[j]=np.array(hit+no*.004)
            delta=np.linalg.norm(q-p,axis=1)
            if delta.max()>.075:continue
            pen=sum(1 for co in q[::max(1,len(q)//1800)] if clearance(neutral,co)<-.0015)
            mm=project(q,t);combined={n:fixed[n]|mm[n] for n in names};ss=score(combined);o=objective(combined)
            ok=bool(pen<=old_pen and all(ss[n]>=old[n]-.006 for n in names) and o>bestobj+.001)
            attempts.append({"scale":[sx,sy,sz],"iou":ss,"objective":float(o),"penetration_samples":pen,"accepted":ok})
            if ok:best=(q,mm);bestobj=o
        if best is not None:
            q,mm=best
            for v,co in zip(ob.data.vertices,q):v.co=Vector(co)
            ob.data.update();masks[name]=mm
        report.append({"part":short,"baseline":old,"selected":score(union()),"changed":best is not None,"trials":attempts})
    A["p439_hair_regression"]={"baseline_visible_projection_proxy":initial,"selected_visible_projection_proxy":score(union()),"parts":report,"actual_blender_render_gate_retained":True,"limitations":["Triangle centroid occlusion is approximate.","Only bounded part scaling is tested.","Full-resolution actual render and animation checks remain necessary."]}
    save();print("P439_GROOM="+json.dumps(A["p439_hair_regression"]),flush=True)

def clearance(tree,p):
    hit,n,_,_=tree.find_nearest(Vector(p))
    return float((Vector(p)-hit).dot(n)) if hit is not None else 1.
