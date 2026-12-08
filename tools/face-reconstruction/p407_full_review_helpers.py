"""P407 full-review helpers: calibrated fixed references, observed-view
mesh regression, original image UV textures, rig and pose checks.
No generated reference images. Numerical success is not release approval.
"""
import math,time,json
from pathlib import Path
import bpy
import numpy as np
from PIL import Image,ImageDraw
from scipy import ndimage as ndi
from scipy.optimize import minimize
from scipy.spatial import cKDTree
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def iou(a,b):return float((a&b).sum()/max(1,(a|b).sum()))
def vertices(ob):
    p=np.empty(len(ob.data.vertices)*3,np.float32);ob.data.vertices.foreach_get("co",p)
    return p.reshape(-1,3).astype(float)
def setv(ob,p):
    ob.data.vertices.foreach_set("co",np.asarray(p,np.float32).ravel());ob.data.update()
def projection(P,a):
    a=math.radians(a);ax=np.array([math.cos(a),math.sin(a),0.]);dr=np.array([math.sin(a),-math.cos(a),0.])
    return 256+(P@ax)*512/1.24,256+(.5-P[:,2])*512/1.24,P@dr,ax,dr
def warp(m,s,dx,dy,order=0):
    return ndi.affine_transform(m.astype(float),np.eye(2)/s,offset=[256-(256+dy)/s,256-(256+dx)/s],order=order,mode="constant",cval=0.)
def calibrate(bald,refs,parts,ribbon,source,ears,views,render,O):
    # Calibration is measured ONLY using the bald model and bald source,
    # never hair overlap; freeze references before hair optimization.
    out={};pics=[]
    for n,v in views.items():
        got=np.asarray(render(O/(n+"_bald_calibration.png"),v["a"],mask="skin").convert("RGB")).max(axis=2)>127
        ref=bald[n];roi=np.indices(ref.shape)[0]<430
        base=iou(got&roi,ref&roi)
        def loss(q):
            s,dx,dy=q;m=warp(ref,s,dx,dy)>.5
            return 1-iou(got&roi,m&roi)+.04*abs(s-1)+.0002*(abs(dx)+abs(dy))
        fit=minimize(loss,[1.,0.,0.],method="Powell",bounds=[(.94,1.06),(-15,15),(-15,15)],options={"maxiter":14,"xtol":.25})
        s,dx,dy=map(float,fit.x)
        new=warp(ref,s,dx,dy)>.5;score=iou(got&roi,new&roi)
        if score<base+.002:s,dx,dy=1.,0.,0.;score=base
        def wm(m):return warp(m,s,dx,dy)>.5
        refs[n]=wm(refs[n]);ribbon[n]=wm(ribbon[n]);parts[n]={k:wm(m) for k,m in parts[n].items()}
        if n in ears:ears[n]=wm(ears[n])
        arr=np.asarray(source[n]);source[n]=Image.fromarray(np.uint8(np.clip(np.stack([warp(arr[:,:,k],s,dx,dy,1) for k in range(3)],axis=-1),0,255)))
        bald[n]=wm(ref)
        out[n]={"scale":s,"dx":dx,"dy":dy,"bald_iou_before":base,"bald_iou_after":score}
        im=np.array(source[n],float)
        for m,c in ((got&bald[n],(40,210,110)),(got&~bald[n],(50,130,240)),(bald[n]&~got,(235,70,55))):im[m]=im[m]*.55+np.array(c)*.45
        pics.append((Image.fromarray(np.uint8(im)),n+" bald calibration %.2f%%"%(score*100)))
    return out,pics

def optimize(meshes,skin,views,refs,ears,render,O,save,A,params,seconds=420):
    hair=[o for o in meshes if "ribbon" not in o.name];start={o:vertices(o) for o in hair};P={o:p.copy() for o,p in start.items()}
    # Dense signed source boundary field, subpixel interpolation. Fixed
    # reference, no moving target, use source contour points directly.
    fields={};dense_counts={}
    for n in views:
        mask=refs[n];sd=ndi.distance_transform_edt(~mask)-ndi.distance_transform_edt(mask)
        sd=ndi.gaussian_filter(sd,.7);gy,gx=np.gradient(sd)
        from skimage.measure import find_contours
        points=[]
        for c in find_contours(mask.astype(float),.5):
            if len(c)<4:continue
            t=np.arange((len(c)-1)*10+1)/10
            points.append(np.stack([np.interp(t,np.arange(len(c)),c[:,k]) for k in (1,0)],axis=1))
        dense=np.concatenate(points);dense_counts[n]=len(dense)
        fields[n]=(sd,gx,gy,cKDTree(dense))
    W=[skin.matrix_world@v.co for v in skin.data.vertices]
    tree=BVHTree.FromPolygons(W,[tuple(p.vertices) for p in skin.data.polygons],all_triangles=False)
    E={};roots={};base_clear={}
    for ob,p in P.items():
        e=np.array([tuple(x.vertices) for x in ob.data.edges],int)
        E[ob]=np.concatenate([e,e[:,::-1]],axis=0).T
        t=np.asarray(params[ob]);roots[ob]=np.clip((t-.06)/.25,0,1)
        # Growth surface is a fixed root shell; gentle deformation allowed.
        if "growth_surface" in ob.name:roots[ob]=np.full(len(p),.30)
        def clearance(q):
            h,no,_,dist=tree.find_nearest(Vector(q))
            return float((Vector(q)-h).dot(no)) if h is not None and dist<.065 else .065
        ids=np.arange(0,len(p),max(1,len(p)//1500))
        base_clear[ob]=(ids,np.array([clearance(p[j]) for j in ids]))
    def measure(tag):
        got={}
        for n,v in views.items():
            im=render(O/(tag+"_"+n+".png"),v["a"],mask=True)
            got[n]=np.asarray(im.convert("RGB")).max(axis=2)>127
        return got,{n:iou(m,refs[n]) for n,m in got.items()}
    def earerr(g):return {n:float((g[n]&m).sum()/max(1,m.sum())) for n,m in ears.items()}
    got,scores=measure("fit_baseline");base=dict(scores);base_got={n:m.copy() for n,m in got.items()};ear0=earerr(got)
    A["regression"]={"baseline":base,"dense_boundary_samples":dense_counts,"trials":[],"milestones":{}}
    R=A["regression"];save();deadline=time.monotonic()+seconds
    for it in range(1,13):
        if time.monotonic()>deadline or min(scores.values())>=.95:break
        allp=np.concatenate(list(P.values()));D={o:np.zeros_like(p) for o,p in P.items()};weights={o:np.zeros(len(p)) for o,p in P.items()}
        for n,v in views.items():
            x,y,depth,ax,dr=projection(allp,v["a"]);ix=np.clip(np.rint(x).astype(int),0,511);iy=np.clip(np.rint(y).astype(int),0,511)
            dep=np.full(512*512,-10.,np.float32);np.maximum.at(dep,iy*512+ix,depth);dep=ndi.maximum_filter(dep.reshape(512,512),size=7)
            sd,gx,gy,kdt=fields[n]
            edge=ndi.distance_transform_edt(~got[n])-ndi.distance_transform_edt(got[n])
            for ob,p in P.items():
                x,y,z,ax,dr=projection(p,v["a"]);ix=np.clip(np.rint(x).astype(int),0,511);iy=np.clip(np.rint(y).astype(int),0,511)
                dist,nn=kdt.query(np.stack([x,y],axis=1));target=kdt.data[nn]
                err=ndi.map_coordinates(sd,[y,x],order=1,mode="nearest")
                ed=ndi.map_coordinates(edge,[y,x],order=1,mode="nearest")
                vis=np.exp(-np.maximum(0,dep[iy,ix]-z)/.025)
                # Current visible silhouette vertices only. Missing and
                # excess both seek nearest dense reference boundary.
                w=vis*np.exp(-.5*(ed/7.)**2)*(dist<70)
                w*=1.4 if scores[n]==min(scores.values()) else 1.
                dx=np.clip(target[:,0]-x,-18,18);dy=np.clip(target[:,1]-y,-18,18)
                delta=(dx[:,None]*ax-dy[:,None]*np.array([0.,0.,1.]))*1.24/512
                D[ob]+=delta*w[:,None];weights[ob]+=w
        strength=(1.,.55,1.4,.28)[(it-1)%4];candidate={};strain={};coll={}
        for ob,p in P.items():
            d=D[ob]/np.maximum(.8,weights[ob])[:,None];aa,bb=E[ob];deg=np.maximum(1,np.bincount(aa,minlength=len(p)))[:,None]
            # Smooth along connected hair bundle topology; no whole-head
            # voxel sculpt, preserve the guide's natural round cross-section.
            for _ in range(5):
                avg=np.zeros_like(d);np.add.at(avg,aa,d[bb]);d=.55*d+.45*avg/deg
            d*=roots[ob][:,None]*strength
            d*=np.minimum(1,.018/np.maximum(1e-9,np.linalg.norm(d,axis=1)))[:,None]
            q=p+d
            for j in np.flatnonzero(np.linalg.norm(d,axis=1)>.0004):
                h,no,_,dist=tree.find_nearest(Vector(q[j]))
                if h is not None and dist<.06:
                    clearance=float((Vector(q[j])-h).dot(no))
                    if clearance<-.0005:
                        # Do not make existing penetration worse.
                        ho,nn,_,dd=tree.find_nearest(Vector(p[j]))
                        prev=float((Vector(p[j])-ho).dot(nn)) if ho is not None else 0.
                        if clearance<min(prev,-.0005)-.0001:q[j]=p[j]
            oldlen=np.linalg.norm(start[ob][aa]-start[ob][bb],axis=1)
            newlen=np.linalg.norm(q[aa]-q[bb],axis=1)
            strain[ob.name]=float(np.quantile(abs(np.log(np.maximum(newlen,1e-8)/np.maximum(oldlen,1e-8))),.95))
            ids,prior=base_clear[ob];bad=0
            for j,before in zip(ids,prior):
                h,no,_,dist=tree.find_nearest(Vector(q[j]));cl=float((Vector(q[j])-h).dot(no)) if h is not None and dist<.065 else .065
                bad+=int(cl<min(before,-.001)-.0005)
            coll[ob.name]=bad
            candidate[ob]=q
        if max(strain.values())>.65 or sum(coll.values())>0:
            R["trials"].append({"iteration":it,"accepted":False,"reason":"mesh strain or penetration guard","strain":strain,"new_sampled_penetrations":coll});save();continue
        for ob,q in candidate.items():setv(ob,q)
        bpy.context.view_layer.update()
        ng,ns=measure("fit_%02d"%it);ne=earerr(ng)
        ok=sum(ns.values())>sum(scores.values())+.0005 and all(ns[n]>=scores[n]-.002 for n in ns) and all(ne[n]<=ear0[n]+.002 for n in ne)
        R["trials"].append({"iteration":it,"strength":strength,"before":scores,"after":ns,"accepted":bool(ok),"ear_error":ne})
        if ok:P=candidate;got=ng;scores=ns
        else:
            for ob,p in P.items():setv(ob,p)
        bpy.context.view_layer.update()
        for threshold in (.80,.85,.90,.95):R["milestones"][str(threshold)]=min(scores.values())>=threshold
        save()
    R["retained"]=scores;R["stop_reason"]="target" if min(scores.values())>=.95 else "iteration_or_time_budget";save()
    return base_got,base,got,scores

def texture(meshes,views,refs,ribbon,source,O):
    # Original view texture atlas, no generated mock-up. Dilate nearest
    # valid source texels to avoid sampling face/background at UV seams.
    names=list(views);size=512;pad=4;tile=size+2*pad;W=3*tile;H=2*tile
    atlas=Image.new("RGB",(W,H));rib_atlas=Image.new("RGB",(W,H));stats={}
    for i,n in enumerate(names):
        for m,im in ((refs[n],atlas),(ribbon[n],rib_atlas)):
            rgb=np.asarray(source[n]);assert m.any()
            idx=ndi.distance_transform_edt(~m,return_distances=False,return_indices=True)
            fill=rgb[tuple(idx)];fill=np.pad(fill,((pad,pad),(pad,pad),(0,0)),mode="edge")
            im.paste(Image.fromarray(fill),((i%3)*tile,(i//3)*tile))
    materials={}
    for name,im in (("hair",atlas),("ribbon",rib_atlas)):
        file=O/(name+"_original_atlas.png");im.save(file)
        tex=bpy.data.images.load(str(file.resolve()),check_existing=False);tex.pack()
        mat=bpy.data.materials.new("P407 original "+name);mat.use_nodes=True
        nodes=mat.node_tree.nodes;bs=nodes.get("Principled BSDF");bs.inputs["Roughness"].default_value=.47 if name=="hair" else .7
        node=nodes.new("ShaderNodeTexImage");node.image=tex;node.interpolation="Linear";mat.node_tree.links.new(node.outputs["Color"],bs.inputs["Base Color"]);nodes.active=node
        mat.diffuse_color=(.48,.36,.29,1) if name=="hair" else (.10,.12,.25,1)
        materials[name]=mat
    for ob in meshes:
        kind="ribbon" if "ribbon" in ob.name else "hair";masks=ribbon if kind=="ribbon" else refs
        me=ob.data;P=vertices(ob);N=np.array([tuple(p.normal) for p in me.polygons]);C=np.array([tuple(p.center) for p in me.polygons])
        scores=[]
        for n in names:
            x,y,d,ax,dr=projection(C,views[n]["a"]);dist=ndi.distance_transform_edt(~masks[n])
            error=ndi.map_coordinates(dist,[y,x],order=1,mode="constant",cval=512)
            scores.append(2*np.maximum(0,N@dr)-.035*error)
        choice=np.argmax(np.stack(scores),axis=0)
        loopids=np.array([l.vertex_index for l in me.loops]);polyids=np.empty(len(me.loops),int)
        for p in me.polygons:polyids[p.loop_start:p.loop_start+p.loop_total]=p.index
        uv=np.zeros((len(me.loops),2),np.float32)
        for i,n in enumerate(names):
            use=np.flatnonzero(choice[polyids]==i)
            if not len(use):continue
            x,y,_,_,_=projection(P[loopids[use]],views[n]["a"])
            uv[use,0]=((i%3)*tile+pad+np.clip(x,0,511)+.5)/W
            uv[use,1]=1-((i//3)*tile+pad+np.clip(y,0,511)+.5)/H
        layer=me.uv_layers.new(name="P407 original multi-view UV");layer.data.foreach_set("uv",uv.ravel());me.uv_layers.active=layer;layer.active_render=True
        me.materials.clear();me.materials.append(materials[kind])
        stats[ob.name]={"uv_loops":len(uv),"source_view_faces":{n:int((choice==i).sum()) for i,n in enumerate(names)}}
    return stats

def rig_and_pose(meshes,skin,params,helper,scene,render,O,montage):
    rig=next((ob for ob in scene.objects if ob.type=="ARMATURE" and "hair_root" in ob.data.bones),None)
    assert rig is not None,"missing original hair armature"
    if rig.animation_data:rig.animation_data.action=None
    for b in rig.pose.bones:b.rotation_mode="XYZ";b.rotation_euler=(0,0,0)
    moving=[o for o in meshes if any(x in o.name for x in ("sideburn","ear_back","ribbon","nape","rear_base"))]
    # Existing rig root is kept. Add missing bones for independently
    # reconstructed moving locks and both ribbon tails.
    bpy.ops.object.select_all(action="DESELECT");rig.select_set(True);bpy.context.view_layer.objects.active=rig
    bpy.ops.object.mode_set(mode="EDIT")
    root=rig.data.edit_bones["hair_root"]
    for ob in moving:
        p=vertices(ob);t=np.asarray(params[ob]);parent=root
        for i in range(3):
            name=ob.name+"_sway_"+str(i);bone=rig.data.edit_bones.get(name)
            if bone is None:bone=rig.data.edit_bones.new(name)
            a=.30+i*.22;b=min(.99,a+.22)
            def center(q):return np.mean(p[np.argsort(abs(t-q))[:max(5,len(p)//20)]],axis=0)
            h=rig.matrix_world.inverted()@Vector(center(a));tail=rig.matrix_world.inverted()@Vector(center(b))
            if (tail-h).length<.002:tail=h+Vector((0,0,-.01))
            bone.head=h;bone.tail=tail;bone.parent=parent;bone.use_connect=False;parent=bone
    bpy.ops.object.mode_set(mode="OBJECT")
    for ob in meshes:
        mod=ob.modifiers.new("P407 hair armature","ARMATURE");mod.object=rig
        helper["install"](ob,ob.data,np.asarray(params[ob]))
    morphs=["joy","anger","sadness","fun","surprise","confusion","shy","resolve",*list("AIUEO")]
    anim=[ob for ob in scene.objects if ob.type=="MESH" and ob.data.shape_keys]
    for ob in anim:
        keys=ob.data.shape_keys
        if keys.animation_data:keys.animation_data.action=None
    def pose(name=None,sway=0):
        for ob in anim:
            for k in list(ob.data.shape_keys.key_blocks)[1:]:k.value=1. if k.name==name else 0.
        for ob in moving:
            for i in range(3):
                b=rig.pose.bones[ob.name+"_sway_"+str(i)];b.rotation_mode="XYZ";b.rotation_euler=(0,0,sway*(.025+.018*i))
        bpy.context.view_layer.update()
    def clearance():
        dg=bpy.context.evaluated_depsgraph_get();ev=skin.evaluated_get(dg);me=ev.to_mesh()
        try:tree=BVHTree.FromPolygons([ev.matrix_world@v.co for v in me.vertices],[tuple(p.vertices) for p in me.polygons],all_triangles=False)
        finally:ev.to_mesh_clear()
        result={}
        for ob in moving:
            ev=ob.evaluated_get(dg);m=ev.to_mesh()
            try:
                t=np.asarray(params[ob]);ids=np.flatnonzero(t>.30);ids=ids[::max(1,len(ids)//500)];bad=0
                for j in ids:
                    p=ev.matrix_world@m.vertices[int(j)].co;h,no,_,d=tree.find_nearest(p)
                    bad+=int(h is not None and d<.065 and (p-h).dot(no)<-.001)
                result[ob.name]={"sampled":len(ids),"penetrations":bad}
            finally:ev.to_mesh_clear()
        return result
    pose();neutral=clearance();checks={};pics=[]
    for name in morphs:
        assert skin.data.shape_keys and skin.data.shape_keys.key_blocks.get(name),("missing morph",name)
        pose(name);checks[name]=clearance()
        pics.append((render(O/("pose_"+name+".jpg"),0),name))
    for n,s in (("sway_left",-1),("sway_right",1)):
        pose(None,s);checks[n]=clearance();pics.append((render(O/(n+".jpg"),45),n))
    pose();montage(pics,"expression_sway_review.jpg",cols=5)
    # Export preview timeline and named shape keys for runtime voice sync.
    scene.timeline_markers.clear();scene.render.fps=30;frame=1
    clips={}
    for n in morphs:
        clips[n]=[frame,frame+6,frame+12];scene.timeline_markers.new(n,frame=frame)
        for ob in anim:
            kb=ob.data.shape_keys.key_blocks.get(n)
            if kb:
                for f,val in ((frame,0.),(frame+6,1.),(frame+12,0.)):kb.value=val;kb.keyframe_insert(data_path="value",frame=f)
        frame+=14
    for n,s in (("sway_left",-1),("sway_right",1)):
        clips[n]=[frame,frame+6,frame+12];scene.timeline_markers.new(n,frame=frame)
        for ob in moving:
            for i in range(3):
                b=rig.pose.bones[ob.name+"_sway_"+str(i)]
                for f,val in ((frame,0.),(frame+6,s),(frame+12,0.)):
                    b.rotation_euler=(0,0,val*(.025+.018*i));b.keyframe_insert(data_path="rotation_euler",frame=f)
        frame+=14
    scene.frame_start=1;scene.frame_end=frame;scene.frame_set(1)
    (O/"viseme_mapping.json").write_text(json.dumps({"vowels":{n:clips[n] for n in "AIUEO"},"fps":30,"runtime":"audio phoneme timing drives named shape keys; no actual audio input"},indent=2))
    return {"morphs":morphs,"moving_parts":[o.name for o in moving],"neutral":neutral,"pose_collision_samples":checks,"clips":clips,"actual_voice_audio_test":False,"sampled_collision_free":all(v["penetrations"]==0 for d in [neutral,*checks.values()] for v in d.values())}
