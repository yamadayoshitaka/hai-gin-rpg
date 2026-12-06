"""P383: measure rendered hair, fit within source masks, split and rig in Blender."""
import bpy, math, json, numpy as np
from mathutils import Vector
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from PIL import Image,ImageDraw
def fit(hair,headV,hairdata,views,render,O,scene,material,montage,spec):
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
            for i in range(len(ob.data.materials)):ob.data.materials[i]=white if ob==hair and i==0 else black
    world=tuple(scene.world.color);scene.world.color=(0,0,0)
    p=np.array([tuple(v.co) for v in hair.data.vertices]);orig=p.copy()
    strength=np.zeros(len(p))
    for s in spec:
        a,b=s["vstart"],s["vend"]
        if s["name"].startswith("ribbon_"):continue
        # Roots and fixed braids are not pulled away from the scalp.
        strength[a:b]=np.clip(np.linspace(0,1,b-a)*1.4,0,1)*(.8 if s["movable"] else .25)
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
    for it in range(4):
        if all(x>=.90 for x in bestscores.values()):break
        step=np.zeros_like(p);w=np.zeros(len(p))
        for hd in hairdata:
            n=hd["name"];a=math.radians(hd["angle"]);axis=np.array([math.cos(a),math.sin(a),0.])
            u=256+(p@axis)*512/1.24;y=np.clip(256+(.5-p[:,2])*512/1.24,0,511)
            l,r,valid=rows(bestmask[n]);tl,tr,tv=rows(targets[n]);k=np.rint(y).astype(int)
            frac=np.clip((u-l[k])/np.maximum(r[k]-l[k],1),0,1);wl=(1-frac)**5;wr=frac**5
            good=valid[k]&tv[k];dl=np.clip(tl[k]-l[k],-10,10);dr=np.clip(tr[k]-r[k],-10,10)
            step+=(good*(wl*dl+wr*dr)*1.24/512)[:,None]*axis;w+=good*(wl+wr)
        move=step/np.maximum(w,1)[:,None]*strength[:,None]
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
def split_rig(hair,scene,mesh,headV,O,render,montage,spec):
    # Preserve original mesh faces, UVs and common normals. Shell panels
    # remain fixed; independent guide locks and braids receive separate bones.
    specs={s["name"]:s for s in spec}
    V=np.array([tuple(v.co) for v in hair.data.vertices]);F=[tuple(p.vertices) for p in hair.data.polygons]
    groups={s["name"]:list(range(s["fstart"],s["fend"])) for s in spec}
    movable_names={s["name"] for s in spec if s["movable"]}
    uv=hair.data.uv_layers.active;mat=list(hair.data.materials);norm=[tuple(v.normal) for v in hair.data.vertices]
    parts=[];moving=[];report={}
    for name,fs in groups.items():
        ids=sorted(set(i for j in fs for i in F[j]));mp={i:j for j,i in enumerate(ids)}
        ob=mesh("Character_hair_"+name,V[ids],[tuple(mp[i] for i in F[j]) for j in fs])
        for m in mat:ob.data.materials.append(m)
        if uv:
            nu=ob.data.uv_layers.new(name=uv.name)
            for poly,j in zip(ob.data.polygons,fs):
                poly.material_index=hair.data.polygons[j].material_index
                for a,b in zip(poly.loop_indices,hair.data.polygons[j].loop_indices):nu.data[a].uv=uv.data[b].uv
        ob.data.normals_split_custom_set_from_vertices([norm[i] for i in ids]);parts.append(ob)
        movable=name in movable_names and specs[name]["guide_length"]>.025
        if movable:moving.append(ob)
        report[name]={"vertices":len(ids),"faces":len(fs),"movable":bool(movable),"bbox":np.ptp(V[ids],axis=0).tolist(),"material_index":int(hair.data.polygons[fs[0]].material_index)}
    bpy.data.objects.remove(hair,do_unlink=True)
    arm=bpy.data.armatures.new("Hair sway skeleton");rig=bpy.data.objects.new("Character_hair_rig",arm);scene.collection.objects.link(rig)
    bpy.ops.object.select_all(action="DESELECT");rig.select_set(True);bpy.context.view_layer.objects.active=rig;bpy.ops.object.mode_set(mode="EDIT")
    root=arm.edit_bones.new("hair_root");root.head=(0,0,.8);root.tail=(0,0,1.0)
    chains={}
    for ob in moving:
        p=np.array([tuple(v.co) for v in ob.data.vertices]);top=float(p[:,2].max());bot=float(p[:,2].min())
        s=specs[ob.name.removeprefix("Character_hair_")];sides=s["ring_sides"]
        path=p.reshape(-1,sides,3).mean(axis=1)
        q=[path[int(round(t*(len(path)-1)))] for t in (0,.33,.67,1)]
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
            sides=specs[ob.name.removeprefix("Character_hair_")]["ring_sides"];t=(v.index//sides)/max(1,len(ob.data.vertices)//sides-1);q=float(np.clip((t-.12)/.88,0,1))*3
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

def stage_reviews(hair,headV,hairdata,views,render,O,scene,material,montage,spec,mesh):
    """Actual stage renders and bounded per-stage correction against local
    source-mask evidence. Semantic isolation is inferred, not ground truth."""
    data={d["name"]:d for d in hairdata}
    V=np.array([tuple(v.co) for v in hair.data.vertices]);F=[tuple(p.vertices) for p in hair.data.polygons]
    hair.hide_render=True
    stages=[("hairline",(),"front"),("fringe",("fringe_",),"front"),("sideburn",("sideburn_","loose_"),"front"),("side_locks",("temple_","side_","occipital_"),"left90"),("braid",("braid_",),"left90"),("bun",("bun_",),"back"),("ribbon",("ribbon_",),"back"),("assembly",("",),"front")]
    reports={};overlays=[];white=material("P385 local mask",(1,1,1));black=material("P385 background mask",(0,0,0))
    for stage,prefixes,n in stages:
        if n not in data:n="front"
        hd=data[n];v=views[n];k=1.24*v["h"]/512;sc=hd["scale"];off=hd["offset"]
        af=(k/sc,0,(v["cx"]-k*256-off[0])/sc,0,k/sc,(v["q"]["top"]+v["h"]/2-k*256-off[1])/sc)
        ref=Image.fromarray(hd["rgb"]).convert("RGB").transform((512,512),Image.Transform.AFFINE,af,Image.Resampling.BICUBIC)
        target=np.asarray(Image.fromarray(hd["color_mask"].astype(np.uint8)*255).transform((512,512),Image.Transform.AFFINE,af,Image.Resampling.NEAREST))>127
        selected=[s for s in spec if s["name"].startswith(prefixes)] if prefixes else []
        ob=None;ids=[];before=None;after=None;accepted=False
        a=math.radians(hd["angle"]);axis=np.array([math.cos(a),math.sin(a),0.])
        if selected:
            fs=[j for s in selected for j in range(s["fstart"],s["fend"])]
            ids=sorted(set(i for j in fs for i in F[j]));mapping={i:j for j,i in enumerate(ids)}
            ob=mesh("P385_stage_"+stage,V[ids],[tuple(mapping[i] for i in F[j]) for j in fs])
            for m in hair.data.materials:ob.data.materials.append(m)
            uv=ob.data.uv_layers.new(name="Strand UV")
            for p,j in zip(ob.data.polygons,fs):
                p.material_index=hair.data.polygons[j].material_index
                for x,y in zip(p.loop_indices,hair.data.polygons[j].loop_indices):uv.data[x].uv=hair.data.uv_layers.active.data[y].uv
            # For distinct locks use a bounded local mask, not global hull fitting.
            saved={};world=tuple(scene.world.color);scene.world.color=(0,0,0)
            for o in scene.objects:
                if o.type=="MESH" and not o.hide_render:
                    saved[o.name]=list(o.data.materials)
                    for i in range(len(o.data.materials)):o.data.materials[i]=white if o==ob else black
            def mask(tag):
                return np.asarray(render("stage_"+stage+"_"+tag+".png",hd["angle"],kind="MATERIAL",flat=True).convert("RGB")).max(axis=2)>127
            g=mask("before")
            if stage=="ribbon":
                rgb=np.asarray(ref).astype(float);target=(rgb[:,:,2]>rgb[:,:,0]+12)&(rgb[:,:,2]>rgb[:,:,1]+5)&(rgb.mean(axis=2)<155)
            roi=ndi.binary_dilation(g,iterations=13);local=target&roi
            def score(x):return float((x&local).sum()/max(1,(x|local).sum()))
            before=score(g);after=before
            if stage not in ("assembly",) and before<.90 and local.any() and g.any():
                gy,gx=np.nonzero(g);ty,tx=np.nonzero(local)
                shift=np.clip(np.array([tx.mean()-gx.mean(),gy.mean()-ty.mean()])*1.24/512,-.009,.009)
                delta=axis*shift[0]+np.array([0,0,shift[1]])
                candidate=V[ids].copy();strength=np.zeros(len(V))
                for s in selected:
                    lo,hi=s["vstart"],s["vend"];rings=(hi-lo)//s["ring_sides"]
                    t=np.linspace(0,1,rings);weight=np.sin(np.pi*t)**2
                    if s["movable"]:weight=t*t
                    strength[lo:hi]=np.repeat(weight,s["ring_sides"])
                candidate+=strength[ids,None]*delta
                for vv,p in zip(ob.data.vertices,candidate):vv.co=Vector(p)
                ob.data.update();trial=mask("candidate");after=score(trial)
                accepted=after>before+.0001
                if accepted:V[ids]=candidate
                else:
                    for vv,p in zip(ob.data.vertices,V[ids]):vv.co=Vector(p)
                    ob.data.update()
            scene.world.color=world
            for name,ms in saved.items():
                for i,m in enumerate(ms):bpy.data.objects[name].data.materials[i]=m
        got=render("stage_"+stage+"_actual.jpg",hd["angle"])
        if stage=="hairline":
            got=got.copy();d=ImageDraw.Draw(got)
            for s in spec:
                if not s["name"].startswith(("temple_","side_","occipital_","fringe_")):continue
                p=np.array(s["root"]);x=256+(p@axis)*512/1.24;y=256+(.5-p[2])*512/1.24
                d.ellipse((x-2,y-2,x+2,y+2),fill=(255,190,65))
        pic=[(ref,"source "+n),(got,"actual "+stage),(Image.blend(ref,got,.5),"50% overlay")]
        montage(pic,stage+"_review.jpg",cols=3,cell=320);overlays.extend(pic)
        reports[stage]={"view":n,"part_count":len(selected),"local_mask_proxy_before":before,"trial":after,"accepted":bool(accepted),"semantic_source_ground_truth":False}
        if ob is not None:bpy.data.objects.remove(ob,do_unlink=True)
        (O/"stage_regression.json").write_text(json.dumps(reports,indent=2))
    for vv,p in zip(hair.data.vertices,V):vv.co=Vector(p)
    hair.data.update();hair.hide_render=False
    montage(overlays,"stage_transparent_review.jpg",cols=3,cell=240)
    return reports
