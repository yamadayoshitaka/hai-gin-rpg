"""P383: measure rendered hair, fit within source masks, split and rig in Blender."""
import bpy, math, json, numpy as np
from mathutils import Vector
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from PIL import Image,ImageDraw
def fit(hair,headV,hairdata,views,render,O,scene,material,montage):
    # Source mask is an estimated hair segmentation, not hand-traced truth.
    targets={}
    for hd in hairdata:
        n=hd["name"];v=views[n];k=1.24*v["h"]/512;sc=hd["scale"];off=hd["offset"]
        af=(k/sc,0,(v["cx"]-k*256-off[0])/sc,0,k/sc,(v["q"]["top"]+v["h"]/2-k*256-off[1])/sc)
        targets[n]=np.asarray(Image.fromarray(hd["color_mask"].astype(np.uint8)*255).transform((512,512),Image.Transform.AFFINE,af,Image.Resampling.NEAREST))>127
    white=material("P383 mask white",(1,1,1));black=material("P383 mask black",(0,0,0))
    saved={}
    for ob in scene.objects:
        if ob.type=="MESH" and not ob.hide_render:
            saved[ob.name]=list(ob.data.materials)
            for i in range(len(ob.data.materials)):ob.data.materials[i]=white if ob==hair else black
    world=tuple(scene.world.color);scene.world.color=(0,0,0)
    p=np.array([tuple(v.co) for v in hair.data.vertices]);orig=p.copy()
    def apply(v):
        for x,q in zip(hair.data.vertices,v):x.co=Vector(q)
        # Keep the legacy sway keys consistent until they are replaced by bones.
        if hair.data.shape_keys:
            for key in hair.data.shape_keys.key_blocks:
                for i,x in enumerate(key.data):x.co=Vector(v[i])
        hair.data.update()
    def observe(tag):
        data={};scores={}
        for hd in hairdata:
            n=hd["name"];a=hd["angle"]
            g=np.asarray(render("hair_fit_"+tag+"_"+n+".png",a,kind="MATERIAL",flat=True).convert("RGB")).max(axis=2)>127
            r=targets[n];scores[n]=float((r&g).sum()/max(1,(r|g).sum()));data[n]=g
        return data,scores
    def rows(mask):
        L=[];R=[];ys=[]
        for y in range(512):
            x=np.flatnonzero(mask[y])
            if len(x)>3:ys.append(y);L.append(x.min());R.append(x.max())
        if len(ys)<5:return np.zeros(512),np.zeros(512),np.zeros(512,bool)
        yy=np.arange(512);return ndi.gaussian_filter1d(np.interp(yy,ys,L),3),ndi.gaussian_filter1d(np.interp(yy,ys,R),3),(yy>=min(ys))&(yy<=max(ys))
    trials=[];review=[];bestmask,bestscores=observe("initial");baseline=bestscores.copy()
    for it in range(8):
        if all(x>=.90 for x in bestscores.values()):break
        step=np.zeros_like(p);w=np.zeros(len(p))
        for hd in hairdata:
            n=hd["name"];a=math.radians(hd["angle"]);axis=np.array([math.cos(a),math.sin(a),0.])
            u=256+(p@axis)*512/1.24;y=np.clip(256+(.5-p[:,2])*512/1.24,0,511)
            l,r,valid=rows(bestmask[n]);tl,tr,tv=rows(targets[n]);k=np.rint(y).astype(int)
            frac=np.clip((u-l[k])/np.maximum(r[k]-l[k],1),0,1);wl=(1-frac)**5;wr=frac**5
            good=valid[k]&tv[k];dl=np.clip(tl[k]-l[k],-10,10);dr=np.clip(tr[k]-r[k],-10,10)
            step+=(good*(wl*dl+wr*dr)*1.24/512)[:,None]*axis;w+=good*(wl+wr)
        move=step/np.maximum(w,1)[:,None]
        # Protect the scalp contact. Limit total displacement to 3% head height.
        cand=p+(.65 if it%2==0 else .32)*move;delta=cand-orig;mag=np.linalg.norm(delta,axis=1);cand=orig+delta*np.minimum(1,.03/np.maximum(mag,1e-9))[:,None]
        apply(cand);m,s=observe(str(it+1));ok=np.mean(list(s.values()))>np.mean(list(bestscores.values())) and all(s[n]>=bestscores[n]-.006 for n in s)
        region={}
        for n,r in targets.items():
            g=m[n];zs=(.5-(np.arange(512)-256)*1.24/512)
            region[n]={}
            for label,lo,hi in (("crown",.90,1.30),("upper",.75,.90),("temple",.55,.75),("nape",.35,.55),("tips",.0,.35)):
                mask=(zs>=lo)&(zs<hi);x=r[mask];y=g[mask];union=int((x|y).sum())
                region[n][label]={"iou":float((x&y).sum()/union) if union else None,"source_area_px":int(x.sum()),"actual_area_px":int(y.sum())}
        trials.append({"iteration":it+1,"actual_visible_mask_iou":s,"regional_measurements":region,"accepted":bool(ok)})
        (O/"hair_regression_audit.json").write_text(json.dumps({"baseline":baseline,"trials":trials},indent=2))
        if ok:p=cand;bestmask=m;bestscores=s
        else:apply(p)
        for n,r in targets.items():
            g=m[n];rgb=np.zeros((512,512,3),np.uint8);rgb[r&g]=[70,225,145];rgb[r&~g]=[255,70,70];rgb[g&~r]=[70,150,255]
            review.append((Image.fromarray(rgb),str(it+1)+" "+n+" "+("accepted" if ok else "rejected")))
        montage(review,"hair_regression_iterations.jpg",cols=5,cell=240)
    apply(p)
    scene.world.color=world
    for name,ms in saved.items():
        for i,m in enumerate(ms):bpy.data.objects[name].data.materials[i]=m
    return {"baseline":baseline,"final":bestscores,"trials":trials,"mask_is_proxy":True}
def split_rig(hair,scene,mesh,headV,O,render,montage):
    # Preserve original mesh faces, UVs and common normals. Shell panels
    # remain fixed; independent guide locks and braids receive separate bones.
    V=np.array([tuple(v.co) for v in hair.data.vertices]);F=[tuple(p.vertices) for p in hair.data.polygons]
    edges=np.array([tuple(e.vertices) for e in hair.data.edges],int);ee=np.concatenate((edges,edges[:,::-1]))
    _,lab=connected_components(coo_matrix((np.ones(len(ee)),(ee[:,0],ee[:,1])),shape=(len(V),len(V))).tocsr(),directed=False)
    counts=np.bincount(lab);largest=int(counts.argmax());center=np.median(V[lab==largest],axis=0)
    groups={}
    for j,f in enumerate(F):
        component=int(lab[f[0]]);p=V[list(f)].mean(axis=0);d=p-center
        if component==largest:
            if p[2]>.91:k="crown"
            elif d[1]<-abs(d[0])*.8:k="front"
            elif d[1]>abs(d[0])*.8:k="back"
            else:k="side_L" if d[0]<0 else "side_R"
        else:k="lock_"+str(component)
        groups.setdefault(k,[]).append(j)
    uv=hair.data.uv_layers.active;mat=list(hair.data.materials);norm=[tuple(v.normal) for v in hair.data.vertices]
    parts=[];moving=[];report={}
    for name,fs in groups.items():
        ids=sorted(set(i for j in fs for i in F[j]));mp={i:j for j,i in enumerate(ids)}
        ob=mesh("Character_hair_"+name,V[ids],[tuple(mp[i] for i in F[j]) for j in fs])
        for m in mat:ob.data.materials.append(m)
        if uv:
            nu=ob.data.uv_layers.new(name=uv.name)
            for poly,j in zip(ob.data.polygons,fs):
                for a,b in zip(poly.loop_indices,hair.data.polygons[j].loop_indices):nu.data[a].uv=uv.data[b].uv
        ob.data.normals_split_custom_set_from_vertices([norm[i] for i in ids]);parts.append(ob)
        movable=name.startswith("lock_") and np.ptp(V[ids,2])>.045
        if movable:moving.append(ob)
        report[name]={"vertices":len(ids),"faces":len(fs),"movable":bool(movable),"bbox":np.ptp(V[ids],axis=0).tolist()}
    bpy.data.objects.remove(hair,do_unlink=True)
    arm=bpy.data.armatures.new("Hair sway skeleton");rig=bpy.data.objects.new("Character_hair_rig",arm);scene.collection.objects.link(rig)
    bpy.ops.object.select_all(action="DESELECT");rig.select_set(True);bpy.context.view_layer.objects.active=rig;bpy.ops.object.mode_set(mode="EDIT")
    root=arm.edit_bones.new("hair_root");root.head=(0,0,.8);root.tail=(0,0,1.0)
    chains={}
    for ob in moving:
        p=np.array([tuple(v.co) for v in ob.data.vertices]);top=float(p[:,2].max());bot=float(p[:,2].min())
        q=[]
        for t in (0,.33,.67,1):
            z=top+(bot-top)*t;sel=np.argsort(abs(p[:,2]-z))[:max(4,len(p)//20)];v=p[sel].mean(axis=0);v[2]=z;q.append(v)
        names=[];parent=root
        for i in range(3):
            b=arm.edit_bones.new(ob.name+"_sway_"+str(i));b.head=q[i];b.tail=q[i+1];b.parent=parent;b.use_connect=i>0;names.append(b.name);parent=b
        chains[ob.name]=(names,top,bot)
    bpy.ops.object.mode_set(mode="OBJECT")
    for ob in parts:
        ob.parent=rig;mod=ob.modifiers.new("Hair sway bones","ARMATURE");mod.object=rig
        rootvg=ob.vertex_groups.new(name="hair_root")
        if ob.name not in chains:rootvg.add(list(range(len(ob.data.vertices))),1.,"REPLACE");continue
        names,top,bot=chains[ob.name];vg=[ob.vertex_groups.new(name=n) for n in names]
        for v in ob.data.vertices:
            t=float(np.clip((top-v.co.z)/max(top-bot,1e-6),0,1));q=t*3
            i=min(2,int(q));f=q-i
            if i==0:rootvg.add([v.index],1-f,"REPLACE");vg[0].add([v.index],f,"REPLACE")
            else:vg[i-1].add([v.index],1-f,"REPLACE");vg[i].add([v.index],f,"REPLACE")
    # Actual evaluated posed geometry and conservative nearest-surface
    # distance check. No physics simulation or shoulder mesh is available.
    def pose(s):
        for name,(names,_,_) in chains.items():
            for i,n in enumerate(names):
                b=rig.pose.bones[n];b.rotation_mode="XYZ";b.rotation_euler=(0,0,s*(.035+.025*i))
        bpy.context.view_layer.update()
    items=[]
    # Check the actual deformed mesh against the bald head/neck surface.
    # Nearest oriented-surface test is only a penetration proxy; no shoulder.
    from mathutils.bvhtree import BVHTree
    sv=[];sf=[]
    for ob in scene.objects:
        if ob.type=="MESH" and ob not in parts and ob.name.startswith(("Character_skin","Character_neck","Character_ear","Character_nose","Character_lid","Character_lip")):
            off=len(sv);sv.extend([ob.matrix_world@v.co for v in ob.data.vertices]);sf.extend([tuple(off+i for i in p.vertices) for p in ob.data.polygons])
    tree=BVHTree.FromPolygons(sv,sf,all_triangles=False) if sf else None
    def penetration():
        if tree is None:return {}
        dg=bpy.context.evaluated_depsgraph_get();out={}
        for ob in moving:
            ev=ob.evaluated_get(dg);m=ev.to_mesh()
            try:
                count=0;worst=0.;sampled=0
                stride=max(1,len(m.vertices)//600)
                for i in range(0,len(m.vertices),stride):
                    v=m.vertices[i]
                    p=ev.matrix_world@v.co;hit,n,_,d=tree.find_nearest(p)
                    if hit is None:continue
                    sampled+=1;dep=-float((p-hit).dot(n))
                    if dep>.003:count+=1;worst=max(worst,dep)
                out[ob.name]={"sampled":sampled,"penetration_proxy_count":count,"max_depth":worst}
            finally:ev.to_mesh_clear()
        return out
    pose(0);base=penetration();items.append((render("hair_sway_neutral.jpg"),"neutral"))
    trial=[];safe=0.
    for amp in (1.,.7,.4,.2):
        checks=[]
        for sign in (-1,1):
            pose(sign*amp);checks.append(penetration())
        ok=bool(base) and all(all(d["penetration_proxy_count"]<=base[n]["penetration_proxy_count"]+1 and d["max_depth"]<=base[n]["max_depth"]+.002 for n,d in check.items()) for check in checks)
        trial.append({"amplitude":amp,"poses":checks,"nonregression_proxy":ok})
        if ok:safe=amp;break
    # If no safe amplitude exists, retain the diagnostic pose but do not
    # claim collision clearance. Runtime movement amplitude stays zero.
    review_amp=safe if safe else .2
    pose(-review_amp);items.append((render("hair_sway_left.jpg"),"left pose"))
    pose(review_amp);items.append((render("hair_sway_right.jpg"),"right pose"))
    (O/"hair_sway_audit.json").write_text(json.dumps({"baseline":base,"trials":trial,"selected_amplitude":safe,"collision_proxy_only":True,"shoulder_unavailable":True},indent=2))
    rig["safe_sway_amplitude_proxy"]=safe
    pose(0);montage(items,"hair_sway_review.jpg",cols=3)
    return parts,rig,chains,report
