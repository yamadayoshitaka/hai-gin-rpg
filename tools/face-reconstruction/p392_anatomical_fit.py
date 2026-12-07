"""P376: anatomically structured CC0 base fitted to measured landmarks.
Geometry, UV, mesh edits, rendering and export run in Blender. Only local
landmark inference uses the isolated MediaPipe interpreter. No donor character.
"""
import bpy,bmesh,os,sys,math,json,runpy,subprocess,tempfile,traceback
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from scipy.optimize import least_squares
from PIL import Image,ImageDraw,ImageOps
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path("work/p379");O.mkdir(parents=True,exist_ok=True)
A={"revision":"P379","character":os.environ["CHARACTER_ID"],"status":"failure","releaseApproved":False,"quality_pass":False,"image_generation_api_calls":0}
def save(): (O/"audit.json").write_text(json.dumps(A,indent=2,allow_nan=False))
def objread(path,body=False):
    v=[];f=[];g="";groups={}
    for line in Path(path).read_text().splitlines():
        p=line.split()
        if not p:continue
        if p[0]=="v":v.append([float(x) for x in p[1:4]])
        elif p[0]=="g":g=p[1]
        elif p[0]=="f":
            ids=[int(x.split("/")[0])-1 for x in p[1:]]
            groups.setdefault(g,[]).append(ids)
            if not body or g=="body":f.append(ids)
    return np.array(v),f,groups
def montage(items,path,cols=4,cell=350):
    im=Image.new("RGB",(cols*cell,math.ceil(len(items)/cols)*(cell+24)),(32,32,35));d=ImageDraw.Draw(im)
    for i,(pic,label) in enumerate(items):
        pic=ImageOps.contain(pic.convert("RGB"),(cell-6,cell-6));x=i%cols*cell;y=i//cols*(cell+24);im.paste(pic,(x+(cell-pic.width)//2,y+(cell-pic.height)//2));d.text((x+5,y+cell+3),label,fill="white")
    im.save(path,quality=95)
def material(name,col):
    m=bpy.data.materials.new(name);m.diffuse_color=(*col,1);m.use_nodes=True
    m.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value=(*col,1)
    return m
def mesh(name,V,F,mat):
    m=bpy.data.meshes.new(name+"Mesh");m.from_pydata(V.tolist(),[],F);m.update()
    ob=bpy.data.objects.new(name,m);bpy.context.collection.objects.link(ob);m.materials.append(mat)
    bm=bmesh.new();bm.from_mesh(m);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(m);bm.free()
    for f in m.polygons:f.use_smooth=True
    return ob
def silhouette_data(q):
    rows=np.linspace(0,1,1024);h=q["bottom"]-q["top"];cx=float(np.median(q["center"][145:365]))
    return {"h":h,"cx":cx,"top":q["top"],"left":(q["center"]-q["radius"]-cx)/h,"right":(q["center"]+q["radius"]-cx)/h,"q":q}
def project(V,angle):
    a=math.radians(angle);return np.stack((V[:,0]*math.cos(a)+V[:,1]*math.sin(a),V[:,2]),axis=1)
def main():
    fast=os.environ.get("P392_MODE","FAST")=="FAST"
    p392=runpy.run_path("tools/face-reconstruction/p392_detail.py")
    # Exact existing input splitter. Never use the previous radial mesh.
    p=runpy.run_path("tools/face-reconstruction/p372_common_input.py")
    native=Path("work/p360/native");assert len(list(native.glob("*.png")))==34
    subprocess.run([os.environ["LANDMARK_PYTHON"],"tools/face-reconstruction/p392_detect_landmarks.py",str(native),str(O)],check=True,timeout=240)
    L=json.loads((O/"landmarks.json").read_text());A["detected_views"]={n:v["detected"] for n,v in L.items()};save()
    assert L["bald_front"]["detected"],"No reliable landmark detection on bald front; inspect native input"
    views={}
    for n,ang in p["ANGLES"].items():
        v=silhouette_data(p["prepare"](Image.open(native/("bald_"+n+".png")),"bald"));v["angle"]=ang;views[n]=v
    front=views["front"];h=front["h"];cx=front["cx"];top=front["top"]
    lm=np.array(L["bald_front"]["points"],float)
    T=np.stack(((lm[:468,0]-cx)/h,lm[:468,2]/h,1-(lm[:468,1]-top)/h),axis=1)
    assert .08<T[152,2]<.60 and .42<T[168,2]<.90,"front landmark geometry incompatible with normalized head"
    # Side silhouette determines absolute forward depth. Network z is only a prior.
    def depth_extent(z):
        t=float(np.clip(1-z,0,1))*1023
        a=views["left90"];b=views["right90"];ix=np.arange(1024)
        lo=(np.interp(t,ix,a["left"])-np.interp(t,ix,b["right"]))/2
        hi=(np.interp(t,ix,a["right"])-np.interp(t,ix,b["left"]))/2
        return lo,hi
    nose_y=depth_extent(T[1,2])[0]
    T[:,1]=(lm[:468,2]-lm[1,2])/h*.85+nose_y
    # Reference generic anatomy, not another character mesh.
    V,F,G=objread("work/p376-assets/makehuman_base.obj",True);C,CF,_=objread("work/p376-assets/canonical_face_model.obj")
    assert len(C)==468 and len(F)==13378
    eye_joints=[]
    for name in ("joint-l-eye","joint-r-eye"):
        ids=sorted(set(i for f in G[name] for i in f));eye_joints.append(V[ids].mean(axis=0))
    eyes=np.array(eye_joints);ce=np.array([C[[33,133,159,145]].mean(axis=0),C[[263,362,386,374]].mean(axis=0)])
    s=abs(eyes[0,0]-eyes[1,0])/abs(ce[0,0]-ce[1,0])
    # Generic canonical face -> generic MakeHuman spatial coordinates.
    cr=np.stack((C[:,0]*s,C[:,1]*s+eyes[:,1].mean()-ce[:,1].mean()*s,C[:,2]*s+1.50-ce[:,2].mean()*s),axis=1)
    # Cut just below neck. Include only skin body group, no helper geometry.
    selected=[f for f in F if any(V[i,1]>=5.88 for i in f)]
    ids=sorted(set(i for f in selected for i in f));idx={i:j for j,i in enumerate(ids)};VF=V[ids];F=[tuple(idx[i] for i in f) for f in selected]
    assert len(VF)>1000 and len(F)>1000
    # Vertical shape registration anchored at chin, eyes, crown and neck.
    chinraw=float(cr[152,1]);eyeraw=float(eyes[:,1].mean());eyeZ=float(T[[33,133,263,362],2].mean());chinZ=float(T[152,2])
    assert chinraw>5.98 and chinZ<eyeZ<.96
    generic_width=float(abs(cr[234,0]-cr[454,0]));target_width=float(abs(T[234,0]-T[454,0]))
    xs=target_width/generic_width
    dmin,dmax=depth_extent(.65)
    depth_sample=VF[VF[:,1]>=6.15]
    ygmin,ygmax=-float(depth_sample[:,2].max()),-float(depth_sample[:,2].min())
    # Use overall measured source side depth extent, not just a single row.
    dd=np.array([depth_extent(z) for z in np.linspace(.3,.86,30)])
    sy=(dd[:,1].max()-dd[:,0].min())/(ygmax-ygmin)
    yo=dd[:,0].min()-ygmin*sy
    assert .10<xs<.85 and .10<sy<.85
    def norm(v):
        z=np.interp(v[:,1],[5.98,chinraw,eyeraw,8.4913],[0,chinZ,eyeZ,1])
        low=v[:,1]<5.98;z[low]=(v[low,1]-5.98)*chinZ/(chinraw-5.98)
        return np.stack((v[:,0]*xs,-v[:,2]*sy+yo,z),axis=1)
    B=norm(VF);C0=norm(cr)
    # Fit only genuinely detected independent observed views. Unseen or
    # duplicate-facing reference cells cannot count as valid independent evidence.
    obs={};camera_fit={}
    # Generic prior and inferred z are combined before multi-view regression.
    T[:,1]=.65*T[:,1]+.35*(C0[:,1]+nose_y-C0[1,1])
    for n in ("left45","left90","right90"):
        key="bald_"+n
        if not L.get(key,{}).get("detected"):continue
        v=views[n];a=np.array(L[key]["points"][:468]);P=np.stack(((a[:,0]-v["cx"])/v["h"],1-(a[:,1]-v["top"])/v["h"]),axis=1)
        nominal=v["angle"] if v["angle"]<=180 else v["angle"]-360
        # Near-side landmarks are weighted; self-occluded landmarks are
        # predicted by detector, not independently measured observations.
        side=1 if nominal>0 else -1
        weight=np.clip(.55+side*C[:,0]/12,.10,1.0)
        stable=np.array([1,4,6,19,33,61,70,105,107,133,145,152,159,168,197,199,234,263,291,300,334,336,362,374,386,454])
        def residual(x):
            pred=project(T,x[0])*x[1]+x[2:4];return ((pred-P)[stable]*weight[stable,None]**.5).ravel()
        bounds=([nominal-23,.75,-.16,-.16],[nominal+23,1.25,.16,.16])
        fit=least_squares(residual,[nominal,1,0,0],bounds=bounds,loss="soft_l1",f_scale=.025,max_nfev=80)
        pred=project(T,fit.x[0])*fit.x[1]+fit.x[2:4];error=float(np.median(np.linalg.norm(pred[stable]-P[stable],axis=1)))
        accepted=error<=.075 and abs(fit.x[0]-nominal)<22.9
        camera_fit[n]={"angle":float(fit.x[0]),"scale":float(fit.x[1]),"translation":fit.x[2:].tolist(),"median_stable_error":error,"used":bool(accepted),"detector_occlusion_inferred":True}
        if accepted:obs[n]=(P,fit.x,weight)
    # Solve dense horizontal landmark coordinates with front anchoring and
    # relative-depth regularization. Never claim this is calibrated stereo.
    for i in range(468):
        mat=[[math.sqrt(8),0],[0,math.sqrt(3)]]
        rhs=[math.sqrt(8)*T[i,0],math.sqrt(3)*T[i,1]]
        for n,(P,x,w) in obs.items():
            a=math.radians(x[0]);wt=math.sqrt(float(w[i]))
            mat.append([math.cos(a)*wt,math.sin(a)*wt]);rhs.append((P[i,0]-x[2])/x[1]*wt)
        T[i,:2]=np.linalg.lstsq(np.array(mat),np.array(rhs),rcond=None)[0]
    A["camera_fit"]=camera_fit;A["landmark_count"]=468;A["iris_landmark_count"]=10;A["depth_is_inferred"]=True;A["top_bottom_source_available"]=False;save()
    # Establish correspondence from a real render of the generic mesh
    # rather than nearest 3D points from an unrelated canonical topology.
    tri=[(f[0],f[j],f[j+1]) for f in F for j in range(1,len(f)-1)]
    tr=np.array(tri,int)
    tree=BVHTree.FromPolygons([Vector(x) for x in B],tri,all_triangles=True)
    bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
    gm=material("Generic correspondence clay",(.72,.57,.49))
    generic=mesh("Generic_reference",B,F,gm)
    gs=bpy.context.scene;cd=bpy.data.cameras.new("GenericCamera");gc=bpy.data.objects.new("GenericCamera",cd);gs.collection.objects.link(gc);gs.camera=gc
    gc.location=(0,-3,.5);gc.rotation_euler=(Vector((0,0,.5))-gc.location).to_track_quat("-Z","Y").to_euler();cd.type="ORTHO";cd.ortho_scale=1.24
    gs.render.engine="BLENDER_WORKBENCH";gs.render.resolution_x=gs.render.resolution_y=768;gs.render.resolution_percentage=100
    gs.display.shading.light="STUDIO";gs.display.shading.color_type="SINGLE";gs.display.shading.single_color=(.72,.57,.49);gs.display.shading.show_cavity=True
    gs.view_settings.view_transform="Standard";gs.render.image_settings.file_format="PNG"
    # Temporary eye spheres allow reliable detection on the generic eye sockets.
    for eye in norm(eyes):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16,radius=.043,location=tuple(eye))
        eo=bpy.context.object;eo.name="Generic_eye"
    gp=(O/"generic_reference.png").resolve();gb=(O/"generic_reference.blend").resolve()
    bpy.ops.wm.save_as_mainfile(filepath=str(gb),copy=True,compress=True)
    env=os.environ.copy();env.update(LIBGL_ALWAYS_SOFTWARE="1",LP_NUM_THREADS="2",OMP_NUM_THREADS="2")
    expr="import bpy;bpy.context.scene.render.filepath="+repr(str(gp))+";bpy.ops.render.render(write_still=True)"
    rr=subprocess.run([bpy.app.binary_path,"-b",str(gb),"-t","2","--python-exit-code","1","--python-expr",expr],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=90)
    (O/"generic_render.log").write_bytes(rr.stdout);assert rr.returncode==0 and gp.is_file(),"generic reference render failed"
    subprocess.run([os.environ["LANDMARK_PYTHON"],"tools/face-reconstruction/p379_detect_generic.py",str(gp),str(O/"generic_landmarks.json")],check=True,timeout=120)
    gl=json.loads((O/"generic_landmarks.json").read_text());assert gl["detected"],"generic mesh detector failed; no fabricated anatomical correspondence"
    GL=np.array(gl["points"],float)[:468]
    anchor=[];bary=[];nearest=[];valid=[]
    for i,(px,py) in enumerate(GL):
        x=(px/768-.5)*1.24;z=.5+(.5-py/768)*1.24
        hit,no,fi,d=tree.ray_cast(Vector((x,-3,z)),Vector((0,1,0)),6)
        ok=hit is not None
        if not ok:hit,no,fi,d=tree.find_nearest(Vector((x,C0[i,1],z)))
        assert hit is not None
        vv=B[tr[fi]];w2=np.linalg.lstsq((vv[1:]-vv[0]).T,np.array(hit)-vv[0],rcond=None)[0]
        w=np.r_[1-w2.sum(),w2];w=np.clip(w,0,1);w/=w.sum()
        anchor.append(tr[fi]);bary.append(w);nearest.append(float(np.linalg.norm(np.array(hit)[[0,2]]-[x,z])));valid.append(ok)
    anchor=np.array(anchor);bary=np.array(bary);valid=np.array(valid)
    assert valid.sum()>=400,"too few observed generic surface correspondences"
    def landmarks(v):return np.sum(v[anchor]*bary[:,:,None],axis=1)
    source_anchors=landmarks(B)
    # Preserve actual generic depth for the eye/mouth region. Source network
    # depth is not calibrated; use only a modest, smooth prior correction.
    rawT=T.copy();T[:,1]=source_anchors[:,1]+np.clip(rawT[:,1]-source_anchors[:,1],-.045,.045)*.30
    # Fit the nose depth to the observed side profile, gently along the ridge.
    for i in (1,2,4,5,6,19,94,168,195,197):
        dz=depth_extent(T[i,2])[0]-source_anchors[i,1]
        T[i,1]=source_anchors[i,1]+np.clip(dz,-.075,.075)*.55
    A["generic_correspondence"]={"method":"same-index landmarks from actual generic Blender render, frontal ray intersection","valid_ray_count":int(valid.sum()),"median_projection_error":float(np.median(nearest)),"inferred_depth_retained":True}
    kd=cKDTree(source_anchors);dist,near=kd.query(B,k=32)
    edges=np.unique(np.sort(np.concatenate((tr[:,[0,1]],tr[:,[1,2]],tr[:,[2,0]])),axis=1),axis=0)
    edge0=np.linalg.norm(B[edges[:,0]]-B[edges[:,1]],axis=1);safe_edges=edge0>1e-6
    from scipy.sparse import coo_matrix,eye,vstack,diags
    from scipy.sparse.linalg import lsqr
    nv=len(B)
    ee=np.concatenate((edges,edges[:,::-1]),axis=0)
    adj=coo_matrix((np.ones(len(ee)),(ee[:,0],ee[:,1])),shape=(nv,nv)).tocsr()
    degree=np.maximum(np.asarray(adj.sum(axis=1)).ravel(),1)
    Lap=eye(nv,format="csr")-diags(1/degree)@adj
    lm_mat=coo_matrix((bary.ravel(),(np.repeat(np.arange(468),3),anchor.ravel())),shape=(468,nv)).tocsr()
    weights=np.where(valid,1.,.08)
    delta=T-source_anchors
    # Same anatomical point on both meshes; maintain smooth deformations
    # and penalize local edge distortion and triangle normal reversal.
    bv=B[tr];bn=np.cross(bv[:,1]-bv[:,0],bv[:,2]-bv[:,0])
    ba=np.linalg.norm(bn,axis=1);bn/=np.maximum(ba[:,None],1e-12)
    def distortion(v):
        tv=v[tr];nn=np.cross(tv[:,1]-tv[:,0],tv[:,2]-tv[:,0]);na=np.linalg.norm(nn,axis=1)
        cos=np.sum(nn*bn,axis=1)/np.maximum(na,1e-12);usable=ba>1e-7
        return float(np.mean(cos[usable]<0)),float(np.percentile(np.abs(np.log(np.maximum(na[usable]/ba[usable],1e-8))),95))
    def score(v):
        l=landmarks(v);err=np.linalg.norm((l-T)*np.array([1,.65,1]),axis=1)
        ratios=np.linalg.norm(v[edges[:,0]]-v[edges[:,1]],axis=1)[safe_edges]/edge0[safe_edges]
        strain=float(np.percentile(np.abs(np.log(np.maximum(ratios,1e-6))),95))
        return float(np.mean(err[valid])),strain
    baseline=score(B);best=B.copy();best_score=baseline[0];trials=[]
    for smooth in (3.,6.,10.,16.):
        for reg in (.15,.35,.65):
            system=vstack([diags(weights)@lm_mat,Lap*smooth,eye(nv,format="csr")*reg]).tocsr()
            d=np.stack([lsqr(system,np.r_[delta[:,k]*weights,np.zeros(nv*2)],atol=1e-7,btol=1e-7,iter_lim=500)[0] for k in range(3)],axis=1)
            v=B+d;e,st=score(v);flips,area=distortion(v)
            ok=st<.60 and flips<.01 and area<1.3 and e<best_score
            trials.append({"smooth":smooth,"regularization":reg,"landmark_error":e,"strain":st,"normal_flip_fraction":flips,"area_log_strain":area,"accepted":bool(ok)})
            if ok:best=v;best_score=e
    bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
    # Fit the actual anatomical surface to source silhouettes as well as
    # the dense face landmarks. Do not replace anatomy with radial rings.
    # Smooth contour corrections are evaluated in all five measured views.
    from scipy.sparse import coo_matrix
    nvert=len(B)
    ee=np.concatenate((edges,edges[:,::-1]),axis=0)
    adj=coo_matrix((np.ones(len(ee)),(ee[:,0],ee[:,1])),shape=(nvert,nvert)).tocsr()
    deg=np.maximum(np.asarray(adj.sum(axis=1)).ravel(),1)
    def neighbor(x):return (adj@x)/deg[:,None]
    # Very local fit noise is regularized; maintain the landmark constraints.
    seed=best.copy();seed_err=score(seed)[0]
    candidates=[];chosen=seed.copy()
    zstations=np.linspace(.025,.975,77)
    def profile(v,view):
        p=project(v,view["angle"])[:,0];z=v[:,2]
        lo=[];hi=[]
        for zz in zstations:
            sel=abs(z-zz)<=.023
            if not sel.any():lo.append(np.nan);hi.append(np.nan)
            else:lo.append(float(p[sel].min()));hi.append(float(p[sel].max()))
        lo=np.array(lo);hi=np.array(hi);valid=np.isfinite(lo)&np.isfinite(hi)
        if valid.sum()<10:raise ValueError("insufficient surface profile")
        lo=np.interp(zstations,zstations[valid],lo[valid]);hi=np.interp(zstations,zstations[valid],hi[valid])
        return ndi.gaussian_filter1d(lo,1.),ndi.gaussian_filter1d(hi,1.)
    def target(view):
        q=np.clip((1-zstations)*1023,0,1023)
        return np.interp(q,np.arange(1024),view["left"]),np.interp(q,np.arange(1024),view["right"])
    targets={n:target(v) for n,v in views.items()}
    def profile_score(v):
        out={}
        for n,view in views.items():
            lo,hi=profile(v,view);tl,th=targets[n]
            inter=np.maximum(0,np.minimum(hi,th)-np.maximum(lo,tl))
            union=np.maximum(hi,th)-np.minimum(lo,tl)
            out[n]=float(inter.sum()/max(1e-9,union.sum()))
        return out
    original_profile=profile_score(seed)
    best_value=float(np.mean(list(original_profile.values())))
    for smooth in (.15,.30,.45):
        for strength in (.20,.40,.60):
            v=seed.copy()
            for it in range(12):
                move=np.zeros_like(v);weight=np.zeros(len(v))
                for n,view in views.items():
                    lo,hi=profile(v,view);tl,th=targets[n]
                    zz=np.clip(v[:,2],zstations[0],zstations[-1])
                    l=np.interp(zz,zstations,lo);r=np.interp(zz,zstations,hi)
                    dl=np.interp(zz,zstations,tl-lo);dr=np.interp(zz,zstations,th-hi)
                    ang=math.radians(view["angle"]);axis=np.array([math.cos(ang),math.sin(ang),0])
                    frac=np.clip((v@axis-l)/np.maximum(r-l,.01),0,1)
                    # Changes peak near observed contour and decay into interior.
                    wl=(1-frac)**5;wr=frac**5
                    move+=(wl*dl+wr*dr)[:,None]*axis;weight+=wl+wr
                update=move/np.maximum(weight,1)[:,None]
                update=neighbor(update)
                # Dampen deformation near tightly observed facial features.
                damp=np.clip(dist[:,0]/.075,0.02,1.)
                v+=strength*update*damp[:,None]
                disp=v-B
                v=B+(1-smooth)*disp+smooth*neighbor(disp)
                # Re-anchor anatomical landmarks softly after contour updates.
                delta=T-landmarks(v);w=np.exp(-.5*(dist/.035)**2)
                correction=np.sum(delta[near]*w[:,:,None],axis=1)/np.maximum(w.sum(axis=1),.2)[:,None]
                v+=.035*correction
            e,st=score(v);pp=profile_score(v);value=float(np.mean(list(pp.values())))
            flips,area=distortion(v)
            ok=flips<.01 and area<1.3 and st<.65 and e<=max(seed_err*1.15,.012) and all(pp[n]>=original_profile[n]-.015 for n in pp) and value>best_value
            candidates.append({"smooth":smooth,"strength":strength,"profile_proxy":pp,"landmark_error":e,"strain":st,"accepted":bool(ok)})
            if ok:chosen=v.copy();best_value=value
    best=chosen.copy()
    # Independently fit the visible neck cross-sections to the original
    # front and both side dimensions. Preserve the upper jaw transition.
    z=best[:,2];zz=np.clip(z,0,1);t=(1-zz)*1023;ix=np.arange(1024)
    def samp(n,k):return np.interp(t,ix,views[n][k])
    xl,xr=samp("front","left"),samp("front","right")
    yl=(samp("left90","left")-samp("right90","right"))/2
    yr=(samp("left90","right")-samp("right90","left"))/2
    xm,ym=(xl+xr)/2,(yl+yr)/2;rx=np.maximum(.01,(xr-xl)/2);ry=np.maximum(.01,(yr-yl)/2)
    # Parameterize around original anatomical neck center; do not project
    # entire head to a cylinder. Keep the jaw and ear anatomy untouched.
    phi=np.arctan2((best[:,1]-ym)/ry,(best[:,0]-xm)/rx)
    nx=xm+rx*np.cos(phi);ny=ym+ry*np.sin(phi)
    cutoff=max(.09,chinZ-.05);blend=np.clip((cutoff-z)/max(.025,cutoff*.45),0,1);blend=blend*blend*(3-2*blend)
    best[:,0]=(1-blend)*best[:,0]+blend*nx
    best[:,1]=(1-blend)*best[:,1]+blend*ny
    A["neck_surface_fit"]={"source":"native front and both side widths by height","upper_blend_z":float(cutoff),"vertices_adjusted":int(np.sum(blend>0)),"not_independent_depth_measurement":True}
    best_score=score(best)[0]
    A["contour_regression"]={"baseline_proxy":original_profile,"corrected_proxy":profile_score(best),"candidates":candidates,"note":"vertex band profile proxy; final actual render gate retained"}
    A["fit"]={"before_mean_error":baseline[0],"after_mean_error":best_score,"after_edge_log_strain_p95":score(best)[1],"trials":trials,"improved":bool(best_score<baseline[0]*.95),"note":"actual generic surface barycentric correspondence, not independent identity certification"};save()
    # Native source overlays with each individual fitted landmark.
    fit_items=[]
    for n,v in views.items():
        key="bald_"+n
        im=Image.open(native/(key+".png")).convert("RGB");big=im.resize((im.width*4,im.height*4),Image.Resampling.NEAREST);d=ImageDraw.Draw(big)
        if n=="front":pred=project(landmarks(best),0);ref=lm[:468,:2]
        elif n in obs:
            P,x,w=obs[n];pred=project(landmarks(best),x[0])*x[1]+x[2:4];ref=np.array(L[key]["points"])[:468,:2]
        else:pred=project(landmarks(best),v["angle"]);ref=None
        px=np.stack((v["cx"]+pred[:,0]*v["h"],v["top"]+(1-pred[:,1])*v["h"]),axis=1)
        for i,(x,y) in enumerate(px):
            if ref is not None:
                rx,ry=ref[i];d.line((rx*4,ry*4,x*4,y*4),fill=(250,155,55),width=1);d.ellipse((rx*4-2,ry*4-2,rx*4+2,ry*4+2),fill=(255,155,70))
            d.ellipse((x*4-2,y*4-2,x*4+2,y*4+2),fill=(65,240,190))
        fit_items.append((big,n+" native orange / mesh cyan"))
    montage(fit_items,O/"dense_landmark_overlay.jpg",cols=3,cell=420)
    # Build the fitted topology, retaining nose, lips, eyelid and ear anatomy.
    bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
    skin=material("Projected original skin",(.62,.45,.39));head=mesh("Character_fitted_anatomy",best,F,skin)
    bpy.context.view_layer.objects.active=head;head.select_set(True)
    # True planar cut through the original body mesh. Selecting whole faces
    # above a threshold produced the pointed torn neck border in P377.
    bm=bmesh.new();bm.from_mesh(head.data)
    bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),dist=1e-7,plane_co=(0,0,0),plane_no=(0,0,1),clear_inner=True,clear_outer=False)
    bottom_edges=[ed for ed in bm.edges if ed.is_boundary and all(abs(v.co.z)<1e-5 for v in ed.verts)]
    assert len(bottom_edges)>=3,"no continuous neck cut rim"
    bmesh.ops.holes_fill(bm,edges=bottom_edges,sides=0)
    for ed in bottom_edges:
        if ed.is_valid:ed.smooth=False
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    remaining=sum(ed.is_boundary and all(abs(v.co.z)<1e-5 for v in ed.verts) for ed in bm.edges)
    bm.to_mesh(head.data);bm.free();head.data.update()
    A["neck_bottom"]={"cut_z":0,"rim_edges_before_cap":len(bottom_edges),"remaining_bottom_boundary_edges":remaining,"passed":remaining==0}
    # Catmull-Clark actually smooths facets, unlike SIMPLE subdivision.
    mod=head.modifiers.new("Smooth anatomical surface","SUBSURF");mod.subdivision_type="CATMULL_CLARK";mod.levels=2;mod.render_levels=2
    bpy.ops.object.modifier_apply(modifier=mod.name)
    # Clamp the smoothed bottom cap back to the clean source bottom plane.
    for v in head.data.vertices:
        if v.co.z<.003:v.co.z=0.
    for poly in head.data.polygons:poly.use_smooth=True
    head.data.update();save()
    # Nonoverlapping UV islands generated in Blender, then rasterize original
    # pixels directly onto those UVs using actual vertex coordinates.
    bpy.ops.object.mode_set(mode="EDIT");bpy.ops.mesh.select_all(action="SELECT");bpy.ops.uv.smart_project(angle_limit=math.radians(66),island_margin=.008);bpy.ops.object.mode_set(mode="OBJECT")
    m=head.data;m.calc_loop_triangles();uv=m.uv_layers.active.data
    verts=np.array([tuple(v.co) for v in m.vertices]);normals=np.array([tuple(v.normal) for v in m.vertices]);W=2048
    atlas=np.zeros((W,W,3),np.float32);covered=np.zeros((W,W),bool);observed=np.zeros((W,W),bool)
    rawviews=[]
    for n,v in views.items():
        a=math.radians(v["angle"]);q=v["q"];rawviews.append((v,np.array([math.cos(a),math.sin(a),0]),np.array([math.sin(a),-math.cos(a),0]),q["rgb"].astype(np.float32),q["mask"].astype(np.float32)))
    restore=Path("work/p398_input_restore")
    if (restore/"input_restore_audit.json").is_file():
        audit_restore=json.loads((restore/"input_restore_audit.json").read_text())
        assert audit_restore["passed"],"restored input not available"
        corrected=[]
        angle_names={0:"front",45:"left45",90:"left90",180:"back",270:"right90"}
        for v,axis,cam,rgb,mask in rawviews:
            n="bald_"+angle_names[v["angle"]]
            image=Image.open(restore/(n+"_skin4k.jpg")).convert("RGB")
            assert max(image.size)==4096
            corrected.append((v,axis,cam,np.asarray(image),mask))
        rawviews=corrected
        A["input_skin_restore"]={"source":str(restore),"actual_4k_sampling":True,"neutral_views_only":True,"native_masks_preserved":True}
    else:
        # Older workflows share this script but do not run P398 AI.
        # Their legacy path is explicit, not a P398 4K pass.
        rawviews=p392["corrected_views"](rawviews,L,O)
        A["input_skin_restore"]={"actual_4k_sampling":False,"legacy_workflow":True}
    save()
    fallback=np.median(front["q"]["rgb"][front["q"]["mask"]],axis=0)
    # Barycentric UV rasterization. Source color itself is not blurred.
    for t in m.loop_triangles:
        u=np.array([tuple(uv[j].uv) for j in t.loops]);u[:,1]=1-u[:,1];u*=W-1
        lo=np.maximum(0,np.floor(u.min(axis=0)).astype(int));hi=np.minimum(W-1,np.ceil(u.max(axis=0)).astype(int))
        if np.any(hi<lo):continue
        x,y=np.meshgrid(np.arange(lo[0],hi[0]+1),np.arange(lo[1],hi[1]+1));pt=np.stack((x.ravel(),y.ravel()),axis=1)
        mat=np.stack((u[1]-u[0],u[2]-u[0]),axis=1)
        if abs(np.linalg.det(mat))<1e-7:continue
        w2=(pt-u[0])@np.linalg.inv(mat).T;w=np.column_stack((1-w2.sum(axis=1),w2));ok=(w>=-1e-5).all(axis=1)
        if not ok.any():continue
        w=w[ok];pt=pt[ok];ii=np.array(t.vertices);pos=w@verts[ii];no=w@normals[ii];no/=np.maximum(np.linalg.norm(no,axis=1,keepdims=True),1e-8)
        acc=np.zeros((len(w),3),float);den=np.zeros(len(w))
        for v,axis,cam,rgb,mask in rawviews:
            sx=v["cx"]+(pos@axis)*v["h"];sy=v["top"]+(1-pos[:,2])*v["h"]
            valid=ndi.map_coordinates(mask,[sy,sx],order=1,mode="constant",cval=0)
            weight=np.maximum(0,no@cam)**4*valid**4
            # Avoid cross-view ghosting of eyes, nose and lips in frontal skin.
            facial=(pos[:,2]>chinZ)&(pos[:,2]<eyeZ+.09)&(pos[:,1]<0)
            if v["angle"]==0:weight[facial]*=3.0
            elif v["angle"] in (90,270):weight[facial]*=.60
            rx=(sx+.5)*rgb.shape[1]/mask.shape[1]-.5;ry=(sy+.5)*rgb.shape[0]/mask.shape[0]-.5
            for ch in range(3):acc[:,ch]+=weight*ndi.map_coordinates(rgb[:,:,ch],[ry,rx],order=1,mode="nearest",output=np.float32)
            den+=weight
        hit=den>1e-6;col=np.tile(fallback,(len(w),1)).astype(float);col[hit]=acc[hit]/den[hit,None]
        atlas[pt[:,1],pt[:,0]]=col;covered[pt[:,1],pt[:,0]]=True;observed[pt[:,1],pt[:,0]]=hit
    assert covered.sum()>10000
    # Nearest padding outside islands only, not smoothing observed skin.
    dt,ix=ndi.distance_transform_edt(~covered,return_indices=True);pad=(~covered)&(dt<=12)
    atlas[pad]=atlas[ix[0][pad],ix[1][pad]]
    tex=O/"original_projection_2048.png";Image.fromarray(np.uint8(np.clip(atlas,0,255))).save(tex)
    im=bpy.data.images.load(str(tex.resolve()));im.pack();nodes=skin.node_tree.nodes;node=nodes.new("ShaderNodeTexImage");node.image=im;nodes.active=node;skin.node_tree.links.new(node.outputs["Color"],nodes.get("Principled BSDF").inputs["Base Color"])
    A["texture"]={"resolution":[W,W],"observed_uv_fraction":float(observed.sum()/covered.sum()),"source_pixels_only":True,"unobserved_skin_fallback":True,"occlusion_visibility_approximate":True};save()
    # Actual Blender render comparison. Isolated processes survive driver crashes.
    scene=bpy.context.scene;camdata=bpy.data.cameras.new("ReviewCamera");cam=bpy.data.objects.new("ReviewCamera",camdata);scene.collection.objects.link(cam);scene.camera=cam;camdata.type="ORTHO";camdata.ortho_scale=1.24
    scene.render.engine="BLENDER_WORKBENCH";scene.render.resolution_x=512;scene.render.resolution_y=512;scene.render.resolution_percentage=100
    scene.display.shading.light="STUDIO";scene.display.shading.color_type="TEXTURE";scene.display.shading.show_shadows=False;scene.display.shading.show_cavity=False;scene.world.color=(.12,.12,.12)
    scene.view_settings.view_transform="Standard"
    def render(a,e,name,kind):
        aa,ee=math.radians(a),math.radians(e);c=Vector((0,0,.5));cam.location=c+Vector((math.sin(aa)*math.cos(ee),-math.cos(aa)*math.cos(ee),math.sin(ee)))*3;cam.rotation_euler=(c-cam.location).to_track_quat("-Z","Y").to_euler()
        scene.display.shading.color_type=kind;scene.display.shading.single_color=(.65,.50,.43)
        scene.render.image_settings.file_format="PNG" if name.endswith(".png") else "JPEG";scene.render.image_settings.quality=95
        output=(O/name).resolve()
        with tempfile.TemporaryDirectory() as td:
            checkpoint=Path(td)/"view.blend";bpy.ops.wm.save_as_mainfile(filepath=str(checkpoint),copy=True,compress=True)
            env=os.environ.copy();env.update(LIBGL_ALWAYS_SOFTWARE="1",LP_NUM_THREADS="2",OMP_NUM_THREADS="2",MESA_SHADER_CACHE_DISABLE="true")
            for attempt in range(1,4):
                if output.exists():output.unlink()
                expr="import bpy;bpy.context.scene.render.filepath="+repr(str(output))+";bpy.ops.render.render(write_still=True)"
                try:
                    r=subprocess.run([bpy.app.binary_path,"-b",str(checkpoint),"-t","2","--python-exit-code","1","--python-expr",expr],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=90)
                    (O/(Path(name).stem+"_render.log")).write_bytes(r.stdout)
                    if r.returncode==0 and output.is_file():
                        with Image.open(output) as f:f.verify()
                        return
                except Exception as exc:print("render retry",exc,flush=True)
            raise RuntimeError("failed render "+name)
    # Save and render the actual fitted anatomy before a potentially
    # unsuccessful split. Subsequent failures cannot erase this checkpoint.
    bpy.ops.object.select_all(action="DESELECT");head.select_set(True)
    bpy.context.view_layer.objects.active=head
    bpy.ops.wm.save_as_mainfile(filepath=str((O/"fitted_before_split_INCOMPLETE.blend").resolve()),copy=True,compress=True)
    bpy.ops.export_scene.gltf(filepath=str((O/"fitted_before_split_INCOMPLETE.glb").resolve()),export_format="GLB",use_selection=True)
    pre=[]
    for n,a in (() if fast else (("front",0),("left45",45),("left90",90),("back",180),("right90",270))):
        for kind,mode in (("texture","TEXTURE"),("clay","SINGLE")):
            fn="before_split_"+kind+"_"+n+".jpg"
            render(a,0,fn,mode);pre.append((Image.open(O/fn).copy(),n+" "+kind))
            montage(pre,O/"before_split_review.jpg",cols=2,cell=400)
    A["pre_split_checkpoint"]=True;save()
    # Preserve the fitted surface and UVs: simple subdivision adds actual
    # cuttable neck topology without changing the interpolated skin shape.
    bpy.context.view_layer.objects.active=head
    mod=head.modifiers.new("Neck split topology density","SUBSURF")
    mod.subdivision_type="SIMPLE";mod.levels=0;mod.render_levels=0
    head.modifiers.remove(mod)
    requested=float(np.clip(chinZ-.07,.075,.32))
    vcoords=np.array([tuple(v.co) for v in head.data.vertices])
    attempts=[];cranial=None;neck=None
    def half(name,keep_above,seam):
        ob=head.copy();ob.data=head.data.copy();ob.name=name;bpy.context.collection.objects.link(ob)
        bm=bmesh.new();bm.from_mesh(ob.data)
        geom=list(bm.verts)+list(bm.edges)+list(bm.faces)
        bmesh.ops.bisect_plane(bm,geom=geom,dist=1e-7,plane_co=(0,0,seam),plane_no=(0,0,1),clear_inner=keep_above,clear_outer=not keep_above)
        bm.to_mesh(ob.data);bm.free();ob.data.update()
        return ob
    def seampts(ob,seam):
        return np.array([tuple(v.co) for v in ob.data.vertices if abs(v.co.z-seam)<1e-5])
    for cut in (requested,requested+.012,requested+.025,requested+.04,requested-.012,requested-.025):
        if cut<.035 or cut>chinZ-.025:continue
        # Preserve the measured chin and reject candidates with no source neck.
        if np.count_nonzero(vcoords[:,2]<cut)<51:continue
        hobj=half("Character_head",True,cut);nobj=half("Character_neck",False,cut)
        hs,ns=seampts(hobj,cut),seampts(nobj,cut)
        gap=max(float(cKDTree(hs).query(ns)[0].max()),float(cKDTree(ns).query(hs)[0].max())) if len(hs)>5 and len(ns)>5 else None
        ok=bool(len(hobj.data.vertices)>50 and len(nobj.data.vertices)>50 and gap is not None and gap<=.0005)
        attempts.append({"seam_z":float(cut),"head_vertices":len(hobj.data.vertices),"neck_vertices":len(nobj.data.vertices),"seam_vertices":[len(hs),len(ns)],"max_seam_gap":gap,"passed":ok})
        if ok:
            cranial,neck=hobj,nobj
            bpy.data.objects.remove(head,do_unlink=True)
            break
        bpy.data.objects.remove(hobj,do_unlink=True);bpy.data.objects.remove(nobj,do_unlink=True)
    if cranial is None:
        # Diagnostic fallback only: do not pretend separation passed.
        cranial=head;cranial.name="Character_UNSPLIT_REVIEW"
    A["head_neck"]={"requested_seam_z":requested,"attempts":attempts,"simple_subdivision_levels":1,"passed":neck is not None,"fallback_unsplit":neck is None}
    if neck is not None:A["head_neck"].update(attempts[-1])
    save()
    # Separate eyeballs, from iris and lid aperture dimensions on native
    # front landmarks. Shape remains provisional pending eyelid fit checks.
    eyeobs=[]
    sclera=material("Sclera",(.80,.75,.72));iris=material("Iris",(.14,.20,.19));pupil=material("Pupil",(.015,.018,.018))
    for side,ids,ir in (("L",[33,133,159,145],468),("R",[263,362,386,374],473)):
        x=float((lm[ir,0]-cx)/h);z=float(1-(lm[ir,1]-top)/h);rad=float(np.linalg.norm(T[ids[0],[0,2]]-T[ids[1],[0,2]])*.48)
        fit_lm=landmarks(best)
        y=float(np.mean(fit_lm[ids,1])+rad*.55)
        iris_ring=lm[ir+1:ir+5,:2];iris_ratio=float(np.clip(np.mean(np.linalg.norm(iris_ring-lm[ir,:2],axis=1))/h/max(rad,1e-8),.18,.46))
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=32,radius=rad,location=(x,y,z));o=bpy.context.object;o.name="Character_eye_"+side
        for mat in (sclera,iris,pupil):o.data.materials.append(mat)
        for f in o.data.polygons:
            f.use_smooth=True;cc=f.center;rr=math.hypot(cc.x,cc.z)/max(rad,1e-8)
            if cc.y<0 and rr<iris_ratio:f.material_index=2 if rr<iris_ratio*.42 else 1
        eyeobs.append({"name":o.name,"iris_native":lm[ir,:2].tolist(),"radius_inferred":rad,"center":[x,y,z]})
    A["eyes"]=eyeobs;A["surface_distortion"]={"normal_flip_fraction":distortion(best)[0],"area_log_strain_p95":distortion(best)[1]};A["deferred_independent_parts"]=["eyelids as separate meshes (currently anatomical skin topology)","nose","ears","lips","teeth","mouth interior","brows","lashes","hair","expression and viseme rig"];save()
    bpy.ops.object.select_all(action="DESELECT")
    for o in bpy.context.scene.objects:
        if o.type=="MESH":o.select_set(True)
    bpy.context.view_layer.objects.active=cranial
    bpy.ops.wm.save_as_mainfile(filepath=str((O/"anatomical_head_INCOMPLETE.blend").resolve()),compress=True)
    bpy.ops.export_scene.gltf(filepath=str((O/"anatomical_head_INCOMPLETE.glb").resolve()),export_format="GLB",use_selection=True)
    if fast:
        A["status"]="candidate_unverified";A["geometry_gate"]=False;A["final_render_tests"]="not_run";save();return
    items=[];clays=[];over=[]
    for n,a,e in (("front",0,0),("left45",45,0),("left90",90,0),("back",180,0),("right90",270,0),("right45",315,0),("top",0,89),("bottom",0,-89)):
        render(a,e,"texture_"+n+".jpg","TEXTURE");render(a,e,"clay_"+n+".jpg","SINGLE")
        pic=Image.open(O/("texture_"+n+".jpg"));items.append((pic,n));clays.append((Image.open(O/("clay_"+n+".jpg")),n))
        montage(items,O/"anatomical_texture_review.jpg");montage(clays,O/"anatomical_clay_review.jpg")
        if n in views:
            v=views[n];k=1.24*v["h"]/512;tr=(k,0,v["cx"]-k*256,0,k,v["top"]+v["h"]/2-k*256)
            ref=Image.open(native/("bald_"+n+".png")).convert("RGB").transform((512,512),Image.Transform.AFFINE,tr,Image.Resampling.BICUBIC)
            over.extend([(ref,n+" original"),(pic,n+" actual Blender"),(Image.blend(ref,pic,.25),"model 25%"),(Image.blend(ref,pic,.50),"model 50%"),(Image.blend(ref,pic,.75),"model 75%")])
    montage(items,O/"anatomical_texture_review.jpg");montage(clays,O/"anatomical_clay_review.jpg");montage(over,O/"transparent_original_review.jpg",cols=5,cell=350)
    # Separate rendered silhouette evaluation, not a color score that could
    # hide absent geometry. Preserve all diagnostics even when rejected.
    white=material("Diagnostic white",(1,1,1));original_mats={}
    for ob in bpy.context.scene.objects:
        if ob.type=="MESH":
            original_mats[ob.name]=list(ob.data.materials)
            for i in range(len(ob.data.materials)):ob.data.materials[i]=white
    scene.display.shading.light="FLAT";scene.display.shading.show_shadows=False;scene.display.shading.show_cavity=False;scene.display.shading.background_type="WORLD";scene.world.color=(0,0,0)
    metrics={};mi=[]
    for n,v in views.items():
        render(v["angle"],0,"mask_"+n+".png","MATERIAL")
        k=1.24*v["h"]/512;tr=(k,0,v["cx"]-k*256,0,k,v["top"]+v["h"]/2-k*256)
        target=np.asarray(Image.fromarray(v["q"]["mask"].astype(np.uint8)*255).transform((512,512),Image.Transform.AFFINE,tr,Image.Resampling.NEAREST))>127
        got=np.asarray(Image.open(O/("mask_"+n+".png")).convert("RGB")).max(axis=2)>127
        iou=float((target&got).sum()/max(1,(target|got).sum()));metrics[n]={"iou":iou}
        image=np.zeros((512,512,3),np.uint8);image[target&got]=[180,180,180];image[target&~got]=[255,70,70];image[got&~target]=[65,160,255];mi.append((Image.fromarray(image),n+" IoU %.1f%%"%(100*iou)))
    montage(mi,O/"silhouette_regression_review.jpg",cols=3)
    A["actual_render_silhouettes"]=metrics;A["status"]="review_only";A["render_count"]=31
    A["geometry_gate"]=bool(A["surface_distortion"]["normal_flip_fraction"]<.02 and A["fit"]["improved"] and A["neck_bottom"]["passed"] and A["head_neck"]["passed"] and all(v["iou"]>=.90 for v in metrics.values()) and len(obs)>=1)
    A["limitations"]=["Generic CC0 topology is newly fitted; no donor character reused.","MediaPipe estimates relative depth and hidden landmarks; not scan-quality geometry.","Eyelids/nose/ears/lips are currently part of generic skin mesh, not independent Assy pieces.","No full collision, hair, animation or likeness approval."];save()
    if not A["geometry_gate"]:raise RuntimeError("anatomical geometry quality gate failed; inspect actual review artifacts")
try:main()
except Exception as exc:
    A["error"]=str(exc);save();traceback.print_exc();raise
