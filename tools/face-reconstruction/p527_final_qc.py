"""P527 post-export QA: real evaluated mesh ray visibility and smooth zone
diagnostics. Diagnostic runs retain failures; strict production rejects them."""
import bpy,math,json,os
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np
from PIL import Image,ImageDraw
O=Path("work/p527")
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(O/"P527_full_face_motion.glb"))
objects=[o for o in bpy.context.scene.objects if o.type=="MESH"]
def role(o):
    n=o.name.lower()
    if "hair_" in n:return "hair"
    if "eyeball" in n:return "eye"
    if any(k in n for k in ("tooth","teeth")):return "teeth"
    if "tongue" in n:return "tongue"
    if "oral" in n:return "oral"
    if "lip" in n:return "lip"
    if "lid_cover" in n:return "cover"
    return "skin"
face=[o for o in objects if role(o)!="hair"]
lips=[o for o in face if role(o)=="lip"];eyes=[o for o in face if role(o)=="eye"]
assert len(lips)>=2 and len(eyes)>=2
def points(o):
    return np.array([tuple(o.matrix_world@v.co) for v in o.data.vertices],np.float32)
hp=np.concatenate([points(o) for o in face if role(o) in ("skin","eye","lip")])
lo,hi=hp.min(0),hp.max(0);H=float(hi[2]-lo[2])
lp=np.concatenate([points(o) for o in lips]);ml,mh=lp.min(0),lp.max(0);mc=(ml+mh)*.5
ep=np.concatenate([points(o) for o in eyes]);el,eh=ep.min(0),ep.max(0);ec=(el+eh)*.5
# Three orthographic views, same physical ROIs for each pose. This tests
# actual visible surfaces, rather than merely shape-key existence.
def scene_tree():
    dg=bpy.context.evaluated_depsgraph_get();p=[];f=[];labels=[];off=0
    for o in face:
        e=o.evaluated_get(dg);me=e.to_mesh()
        try:
            p.extend(e.matrix_world@v.co for v in me.vertices)
            f.extend(tuple(off+i for i in q.vertices) for q in me.polygons)
            labels.extend([role(o)]*len(me.polygons));off+=len(me.vertices)
        finally:e.to_mesh_clear()
    return BVHTree.FromPolygons(p,f,all_triangles=False),labels
def posed_lips():
    dg=bpy.context.evaluated_depsgraph_get();out=[]
    for o in lips:
        e=o.evaluated_get(dg);m=e.to_mesh()
        try:out.extend(tuple(e.matrix_world@v.co) for v in m.vertices)
        finally:e.to_mesh_clear()
    return np.asarray(out)
def sample(tree,labels,center,half,az,N=128):
    a=math.radians(az);d=Vector((math.sin(a),-math.cos(a),0));right=Vector((math.cos(a),math.sin(a),0));up=Vector((0,0,1))
    grid=np.empty((N,N),np.uint8);cols={"skin":1,"lip":2,"oral":3,"eye":4,"cover":5,"hair":6,"teeth":7,"tongue":8}
    for j,z in enumerate(np.linspace(half[1],-half[1],N)):
        for i,x in enumerate(np.linspace(-half[0],half[0],N)):
            origin=Vector(tuple(float(v) for v in center))+float(x)*right+float(z)*up+2.0*d
            q,no,idx,dist=tree.ray_cast(origin,-d,4.)
            grid[j,i]=cols[labels[idx]] if q is not None else 0
    return grid
def pose(name,weight=1.0):
    for o in face:
        if o.data.shape_keys:
            for k in o.data.shape_keys.key_blocks:k.value=float(k.name==name)*weight
    bpy.context.view_layer.update()
frames=["neutral","M","A","I","U","E","O","blink","joy","anger","sad","surprise","fun"]+[f"{v}:{w}" for v in "AIUEO" for w in (.25,.50,.75)]
palette=np.array([[20,24,30],[205,172,155],[225,109,117],[220,55,50],[70,130,250],[90,205,140],[160,145,110],[245,235,205],[205,100,125]],np.uint8)
sheet=Image.new("RGB",(6*176,len(frames)*116),(25,30,38));dr=ImageDraw.Draw(sheet)
baseline={};report={}
for row,name in enumerate(frames):
    mode,_,weight=name.partition(":");pose(mode,float(weight) if weight else 1.0);tree,labels=scene_tree();ll=posed_lips()
    # Aperture must lie within the actual posed lip envelope. Teeth or
    # dark cavity outside this envelope count as cheek protrusion.
    for az in (0,-30,30):
        a=math.radians(az);r=np.array([math.cos(a),math.sin(a),0])
        center=mc
        local=ll-center;px=local@r;pz=local[:,2]
        mouth=sample(tree,labels,center,(.17*H,.13*H),az)
        eye=sample(tree,labels,ec,(.20*H,.092*H),az)
        X,Z=np.meshgrid(np.linspace(-.17*H,.17*H,128),np.linspace(.13*H,-.13*H,128))
        envelope=(X>=px.min()-.004*H)&(X<=px.max()+.004*H)&(Z>=pz.min()-.004*H)&(Z<=pz.max()+.004*H)
        key=str(az)
        if name=="neutral":baseline[key]={"mouth":mouth.copy(),"eye":eye.copy()}
        ref=baseline[key]
        # Restrict holes to the neutral occupied interior; one pixel
        # erosion avoids counting harmless changes to the outer silhouette.
        from scipy.ndimage import binary_erosion
        safe=binary_erosion(ref["mouth"]!=0,iterations=2)
        holes=int(np.count_nonzero(safe&(mouth==0)))
        internal=np.isin(mouth,[3,7,8]);leak=int(np.count_nonzero(internal&~envelope))
        oral=int(np.count_nonzero(internal));eye_n=int(np.count_nonzero(eye==4))
        refeye=int(np.count_nonzero(ref["eye"]==4))
        eye_fraction=eye_n/max(1,refeye)
        result={"unintended_background_pixels":holes,"oral_outside_lip_envelope_pixels":leak,"oral_visible_pixels":oral,"teeth_visible_pixels":int(np.count_nonzero(mouth==7)),"tongue_visible_pixels":int(np.count_nonzero(mouth==8)),"eye_visible_pixels":eye_n,"eye_fraction_of_neutral":eye_fraction}
        result["pass"]=bool(holes==0 and leak==0 and (name not in ("neutral","M","blink") or oral==0) and (name!="blink" or eye_n==0))
        report.setdefault(name,{})[key]=result
        # Color-coded diagnostic image, not fabricated source overlay.
        for k,grid in enumerate((mouth,eye)):
            x=((0,-30,30).index(az)*2+k)*176;y=row*116
            im=Image.fromarray(palette[grid]).resize((100,100),Image.Resampling.NEAREST)
            sheet.paste(im,(x+38,y+15));dr.text((x+3,y+2),f"{name} {az:+d} {'mouth' if k==0 else 'eyes'}",fill="white")
    del tree,labels
sheet.save(O/"P527_open_close_geometry_review.jpg",quality=94)
# Distinguish execution success from quality approval. Do not claim all
# hidden holes or collisions are measured by a limited camera raster.
zone=json.loads((O/"P527_hair_zone_audit.json").read_text());skin=json.loads((O/"P527_skin_zone_audit.json").read_text());seam=json.loads((O/"P527_face_seam_audit.json").read_text())
def reduced(r):
    a=r["before"]["normal_step_p95_deg"];b=r["after"]["normal_step_p95_deg"]
    return a is not None and b is not None and b<=a and b<=5 and r["after"]["normal_step_over_5_count"]==0
fail=[f"{name}@{a}" for name,views in report.items() for a,v in views.items() if not v["pass"]]
dims=json.loads((O/"P527_mouth_dimension_audit.json").read_text())
checks={"source_mouth_dimensions_pass":all(q["opening_error_H"]<=.001 and q["width_error_H"]<=.0015 and q["profile_max_error_H"]<=.002 for q in dims.values()),"vowel_symmetry_pass":all(dims[v]["symmetry_error_H"]<=.001 for v in "AIUEO"),"source_aperture_profiles_detected":all(dims[v]["source_profile_detected"] for v in "AIUEO"),"visible_open_close_pass":not fail,"head_smooth_pass":reduced(skin),"hair_smooth_pass":reduced(zone),"coincident_seam_pass":seam["max_gap_after"]<=.0001*H,"source_semantic_masks_approved":False,"manual_pbr_approved":False}
(O/"P527_final_quality_audit.json").write_text(json.dumps({"sample_resolution":128,"head_height":H,"views":[0,-30,30],"frames":report,"failed_frames":fail,"checks":checks,"releaseApproved":False,"limitations":"front/oblique ray samples, not exhaustive manifold or self-intersection certification; semantic detail candidates are provisional"},indent=2))
print("P527_FINAL_QA",checks,"failed",fail,flush=True)
