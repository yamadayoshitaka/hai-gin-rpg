"""P391: source-projected hair atlas, collision correction and independent rendered audits."""
import bpy, math,json
import numpy as np
from PIL import Image,ImageDraw,ImageOps
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pathlib import Path
def atlas(hair,spec,data,views,O,material):
    # Actual native image pixels, never procedural stripes. Nearest padding
    # only supplies unobserved UV texels; it does not create observed detail.
    nms=list(data);tile=640;W=2048;H=2048
    img=Image.new("RGB",(W,H),(118,103,91));rects={};coverage={}
    for i,n in enumerate(nms):
        hd=data[n];rgb=np.array(hd["rgb"],dtype=np.uint8);m=hd["color_mask"]
        assert m.any(),n
        inds=ndi.distance_transform_edt(~m,return_distances=False,return_indices=True)
        filled=rgb[inds[0],inds[1]]
        x=(i%3)*tile;y=(i//3)*tile
        img.paste(Image.fromarray(filled).resize((tile,tile),Image.Resampling.LANCZOS),(x,y))
        rects[n]=(x,y);coverage[n]={"native":list(m.shape[::-1]),"observed_fraction":float(m.mean())}
    # Ribbon detail derives from the dedicated sheet, not flat navy.
    rp=Path("work/p389/ribbon_detail.png");assert rp.is_file()
    ribbon=Image.open(rp).convert("RGB");img.paste(ribbon.resize((tile,tile),Image.Resampling.LANCZOS),(2*tile,2*tile))
    path=O/"hair_projected_uv.png";img.save(path)
    mat=material("P391 photographic hair and ribbon atlas",(.65,.54,.45));bs=mat.node_tree.nodes.get("Principled BSDF");bs.inputs["Roughness"].default_value=.58
    tx=mat.node_tree.nodes.new("ShaderNodeTexImage");tx.image=bpy.data.images.load(str(path.resolve()),check_existing=False);tx.image.pack();tx.interpolation="Linear";mat.node_tree.links.new(tx.outputs["Color"],bs.inputs["Base Color"]);mat.node_tree.nodes.active=tx
    uv=hair.data.uv_layers.active;assert uv is not None
    olduv=np.array([tuple(q.uv) for q in uv.data]);hair.data.materials.append(mat);idx=len(hair.data.materials)-1
    hair.data.update()
    count={n:0 for n in nms};count["ribbon"]=0;fallback=0
    for part in spec:
        for j in range(part["fstart"],part["fend"]):
            p=hair.data.polygons[j];normal=np.array(p.normal);center=np.array(p.center)
            if part["name"].startswith("ribbon"):
                for li in p.loop_indices:
                    u,v=olduv[li];uv.data[li].uv=((2*tile+3+u*(tile-6))/W,1-(2*tile+3+(1-v)*(tile-6))/H)
                count["ribbon"]+=1;p.material_index=idx;continue
            options=[]
            for n in nms:
                hd=data[n];v=views[n];a=math.radians(hd["angle"]);axis=np.array([math.cos(a),math.sin(a),0]);direction=np.array([math.sin(a),-math.cos(a),0])
                xx=(v["cx"]+float(center@axis)*v["h"]-hd["offset"][0])/hd["scale"];yy=(v["q"]["top"]+(1-center[2])*v["h"]-hd["offset"][1])/hd["scale"]
                m=hd["color_mask"];inside=0<=round(yy)<m.shape[0] and 0<=round(xx)<m.shape[1] and m[int(round(yy)),int(round(xx))]
                options.append((float(normal@direction)+2*int(inside),n,axis,bool(inside)))
            _,n,axis,inside=max(options,key=lambda q:q[0]);fallback+=not inside
            hd=data[n];v=views[n];h,w=hd["color_mask"].shape;X,Y=rects[n];count[n]+=1
            for li in p.loop_indices:
                q=np.array(hair.data.vertices[hair.data.loops[li].vertex_index].co)
                u=(v["cx"]+float(q@axis)*v["h"]-hd["offset"][0])/hd["scale"]/max(1,w-1)
                z=(v["q"]["top"]+(1-q[2])*v["h"]-hd["offset"][1])/hd["scale"]/max(1,h-1)
                uv.data[li].uv=((X+3+np.clip(u,0,1)*(tile-6))/W,1-(Y+3+np.clip(z,0,1)*(tile-6))/H)
            p.material_index=idx
    rec={"atlas_size":[W,H],"native_views":coverage,"faces_by_source":count,"fallback_faces":int(fallback),"ribbon_actual_source":str(rp),"hidden_texels_inferred":True}
    (O/"p391_texture_audit.json").write_text(json.dumps(rec,indent=2));return rec
def correct_collision(hair,skin,O):
    # Neutral vertex-to-oriented-surface correction. Roots may touch skin;
    # protruding facial/ear/neck surfaces must not be penetrated.
    sv=[skin.matrix_world@v.co for v in skin.data.vertices]
    sf=[tuple(p.vertices) for p in skin.data.polygons]
    tree=BVHTree.FromPolygons(sv,sf,all_triangles=False)
    def scan(apply=False):
        count=0;worst=0.;changed=0
        for v in hair.data.vertices:
            p=hair.matrix_world@v.co;hit,n,_,d=tree.find_nearest(p)
            if hit is None:continue
            signed=float((p-hit).dot(n))
            if signed<-.001:
                count+=1;worst=max(worst,-signed)
                if apply:
                    q=hit+n*.0015
                    v.co=hair.matrix_world.inverted()@q;changed+=1
        return {"penetrating_vertices_proxy":count,"max_depth":worst,"corrected":changed}
    before=scan();trials=[]
    for _ in range(3):
        r=scan(True);hair.data.update();trials.append(r)
        if not r["corrected"]:break
    after=scan();rec={"before":before,"trials":trials,"after":after,"oriented_surface_proxy":True,"not_exact_volume_collision":True}
    (O/"p391_hair_collision.json").write_text(json.dumps(rec,indent=2));return rec
def measured_hair_mask(hd):
    # P398 stores the registered, face/ear-excluded source mask under
    # clean_mask; older P391 callers provide color_mask. Preserve the
    # current source evidence, never substitute an empty or generated mask.
    for key in ("clean_mask","color_mask","mask"):
        value=hd.get(key)
        if value is None:continue
        mask=np.asarray(value,dtype=bool)
        if mask.ndim!=2 or mask.shape!=hd["rgb"].shape[:2] or not mask.any():
            raise ValueError(str(hd.get("name","unknown"))+": invalid "+key)
        return mask,key
    raise ValueError(str(hd.get("name","unknown"))+": no registered hair mask")

def target_mask(hd,v):
    k=1.24*v["h"]/512;sc=hd["scale"];off=hd["offset"]
    af=(k/sc,0,(v["cx"]-k*256-off[0])/sc,0,k/sc,(v["q"]["top"]+v["h"]/2-k*256-off[1])/sc)
    m=np.asarray(Image.fromarray(measured_hair_mask(hd)[0].astype(np.uint8)*255).transform((512,512),Image.Transform.AFFINE,af,Image.Resampling.NEAREST))>127
    ref=Image.fromarray(hd["rgb"]).convert("RGB").transform((512,512),Image.Transform.AFFINE,af,Image.Resampling.BICUBIC)
    return m,ref
def hair360(parts,data,views,scene,render,material,montage,O):
    # Hair-only: hide every non-hair mesh (no face occlusion); independent
    # observed angles are scored; intermediate rotations are visual only.
    prev={ob:ob.hide_render for ob in scene.objects if ob.type=="MESH"}
    for ob in prev:ob.hide_render=ob not in parts
    stored={ob:list(ob.data.materials) for ob in parts}
    world=tuple(scene.world.color);pics=[];over=[];scores={};mask_keys={n:measured_hair_mask(hd)[1] for n,hd in data.items()}
    white=material("P391 silhouette white",(1,1,1));black=material("P391 ribbon mask exclusion",(0,0,0))
    try:
        for deg in range(0,360,30):
            pics.append((render("hair360_%03d.jpg"%deg,deg),"hair %03d deg"%deg))
        for n,hd in data.items():
            for ob,ms in stored.items():
                for i,m in enumerate(ms):ob.data.materials[i]=white if not ob.name.startswith("Character_hair_ribbon_") else black
            scene.world.color=(0,0,0)
            got=np.asarray(render("hair360_mask_"+n+".png",hd["angle"],kind="MATERIAL",flat=True).convert("RGB")).max(axis=2)>127
            for ob,ms in stored.items():
                for i,m in enumerate(ms):ob.data.materials[i]=m
            scene.world.color=world
            expected,ref=target_mask(hd,views[n]);iou=float((got&expected).sum()/max(1,(got|expected).sum()))
            diag=np.zeros((512,512,3),np.uint8);diag[got&expected]=[70,220,140];diag[expected&~got]=[255,60,60];diag[got&~expected]=[60,150,255]
            actual=render("hair360_source_"+n+".jpg",hd["angle"],flat=True)
            over.extend([(ref,n+" isolated source"),(actual,n+" hair only"),(Image.blend(ref,actual,.5),"50% overlay"),(Image.fromarray(diag),"IoU %.1f%%"%(100*iou))])
            scores[n]=iou
        for e in (-89,89):pics.append((render("hair360_elev_%d.jpg"%e,0,e),"bottom" if e<0 else "top"))
    finally:
        for ob,val in prev.items():ob.hide_render=val
        for ob,ms in stored.items():
            for i,m in enumerate(ms):ob.data.materials[i]=m
        scene.world.color=world
    montage(pics,"hair_overlay_360_review.jpg",cols=4,cell=300);montage(over,"hair_isolated_overlay_review.jpg",cols=4,cell=300)
    rec={"observed_iou":scores,"source_mask_keys":mask_keys,"azimuth_visual_samples":12,"elevation_visual_samples":2,"unobserved_angles_not_scored":True,"all_observed_90":bool(scores and all(x>=.9 for x in scores.values()))}
    (O/"p391_hair360.json").write_text(json.dumps(rec,indent=2));return rec
def close_mouth(headV,morphs,slit_boundary,midx,half,slit_mid,mouth_y):
    # A dedicated closure target on the same outer skin. Runtime combines
    # with expression-specific cancellation keys, not a generic additive jaw.
    v=headV;d=np.zeros_like(v);mid=slit_mid(v[:,0])
    w=np.exp(-((v[:,2]-mid)/.018)**2-((v[:,1]-mouth_y)/.035)**2)*np.clip(1-((v[:,0]-midx)/max(half,1e-6))**2,0,1)
    d[:,2]=(mid-v[:,2])*w
    if slit_boundary:
        ids=np.asarray(slit_boundary,int);d[ids,2]=mid[ids]-v[ids,2]
    morphs["M"]=d
    # Corrective keys cancel only the lip region of each expression, at
    # full closure. No change to brows/eyes when closing the mouth.
    for n in ("joy","anger","sadness","fun"):
        if n in morphs:morphs["close_"+n]=-morphs[n]*w[:,None]
    return w
def pose_metrics(skin,morphs,O,scene,render,montage,material,N,actions,D):
    # Compare using native detected landmarks, not independently zoomed crops.
    anim=[o for o in scene.objects if o.type=="MESH" and o.data.shape_keys]
    def setpose(weights):
        for o in anim:
            for k in o.data.shape_keys.key_blocks:
                if k.name!="Basis":k.value=float(weights.get(k.name,0))
        bpy.context.view_layer.update()
    white=material("P391 audit white",(1,1,1));black=material("P391 audit black",(0,0,0));world=tuple(scene.world.color)
    def mask(tag,prefix):
        saved={o:list(o.data.materials) for o in scene.objects if o.type=="MESH" and not o.hide_render}
        try:
            for o,ms in saved.items():
                for i,m in enumerate(ms):o.data.materials[i]=white if o.name.startswith(prefix) else black
            scene.world.color=(0,0,0)
            return int((np.asarray(render(tag+".png",kind="MATERIAL",flat=True).convert("RGB")).max(axis=2)>127).sum())
        finally:
            for o,ms in saved.items():
                for i,m in enumerate(ms):o.data.materials[i]=m
            scene.world.color=world
    setpose({});baseeye=mask("p391_neutral_eye",("Character_eye_",));basemouth=mask("p391_neutral_mouth",("Character_oral_","Character_teeth_","Character_tongue"))
    pics=[];scores={};deform={};overlay=[]
    for emo in ("joy","anger","sadness","fun"):
        if emo not in morphs:continue
        setpose({emo:1});actual=render("p391_"+emo+".jpg",center=(0,-.02,.60),zoom=.86)
        if emo in actions:
            src=Image.open(N/(actions[emo]+".png")).convert("RGB");src=ImageOps.pad(src,actual.size,color=(32,32,35))
            overlay.extend([(src,emo+" source (unregistered)"),(actual,emo+" actual"),(Image.blend(src,actual,.5),"rough overlay, not score")])
        setpose({emo:1,"A":1});pics.append((render("p391_"+emo+"_A.jpg"),emo+" + A"))
        setpose({emo:1,"M":1,"close_"+emo:1});mouth=mask("p391_"+emo+"_closed_mouth",("Character_oral_","Character_teeth_","Character_tongue"));pics.append((render("p391_"+emo+"_M.jpg"),emo+" + M"))
        setpose({emo:1,"A":1,"blink":1,"blink_fix_"+emo:1,"blink_fix_A":1});eyes=mask("p391_"+emo+"_closed_eye",("Character_eye_",));pics.append((render("p391_"+emo+"_blink.jpg"),emo+" + A + blink"))
        scores[emo]={"closed_mouth_visible_pixels":mouth,"neutral_mouth_pixels":basemouth,"closed_eye_ratio":eyes/max(1,baseeye)}
        # Edge-strain metrics on actual evaluated skin, not a visual assertion.
        setpose({emo:1,"A":1});dg=bpy.context.evaluated_depsgraph_get();ev=skin.evaluated_get(dg);me=ev.to_mesh()
        try:
            a=np.array([tuple(v.co) for v in skin.data.vertices]);b=np.array([tuple(v.co) for v in me.vertices]);edges=np.array([tuple(e.vertices) for e in skin.data.edges]);L=np.linalg.norm(a[edges[:,0]]-a[edges[:,1]],axis=1);T=np.linalg.norm(b[edges[:,0]]-b[edges[:,1]],axis=1);valid=L>1e-5
            ratio=np.abs(np.log(np.maximum(T[valid],1e-6)/L[valid]));deform[emo]={"edge_log_strain_p95":float(np.quantile(ratio,.95)),"max":float(ratio.max()),"visual_streaks_verified":False}
        finally:ev.to_mesh_clear()
    setpose({});montage(pics,"combined_expression_open_review.jpg",cols=3,cell=300);montage(overlay,"expression_overlay_review.jpg",cols=3,cell=300)
    rec={"poses":scores,"deformation":deform,"neutral_eye_px":baseeye,"neutral_mouth_px":basemouth,"expression_overlay_registered":False,"return_to_neutral":True}
    (O/"p391_combined_audit.json").write_text(json.dumps(rec,indent=2));return rec
