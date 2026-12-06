"""Source-guided hair, texture and review support. All hairline estimates remain estimates."""
import json, math
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
def hair_source(o,design):
    refs={}
    for name in ("front","left90","back","right90","left45","right45"):
        im=np.asarray(Image.open(o/"native"/("hair_"+name+".png")).convert("RGB"))
        h,w=im.shape[:2];poly=design["maps"]["hair_"+name]["mask_polygon"]
        mask=Image.new("L",(w,h));ImageDraw.Draw(mask).polygon([(x*(w-1),y*(h-1)) for x,y in poly],fill=255)
        m=np.asarray(mask)>0
        core=ndi.binary_erosion(m,iterations=2)
        if not core.any():core=m
        # Exclude light skin/background outliers using robust source guide color.
        vals=im[core].astype(float);median=np.median(vals,axis=0);dist=np.linalg.norm(im.astype(float)-median,axis=2)
        limit=max(18.,float(np.percentile(dist[core],80)))
        # Preserve the observed dark braid and hair highlights; only reject extreme color outliers.
        safe=core&(dist<=max(limit*1.55,45.))
        if not safe.any():safe=core
        refs[name]={"im":im,"mask":m,"safe":safe,"median":np.median(im[safe],axis=0)}
    base=np.median([v["median"] for v in refs.values()],axis=0)/255.
    return base,refs
def hairline_profile(design,refs):
    angles=np.linspace(0,2*math.pi,361);old=np.interp(angles,np.deg2rad([q[0] for q in design["hairline_samples"]]),[q[1] for q in design["hairline_samples"]])
    # Rear lower extent from guide mask at centre, excluding lateral dangling locks.
    m=refs["back"]["mask"];h,w=m.shape
    cols=np.arange(int(.40*w),max(int(.40*w)+1,int(.60*w)))
    bottom=np.median([np.flatnonzero(m[:,x])[-1]/max(1,h-1) for x in cols if m[:,x].any()])
    # Height mapping approximate: hair view top to lower neck spans about two model units.
    target=float(np.clip(2.05-1.9*bottom,.88,1.30))
    rear=np.exp(-((angles-math.pi)/.72)**4)
    adjusted=old+rear*np.clip(target-old[180],-.30,.06)
    adjusted[0]=adjusted[-1]=old[0]
    return angles,adjusted,{"rear_mask_bottom_fraction":float(bottom),"old_nape_z":float(old[180]),"new_nape_z":float(adjusted[180]),"inferred_scale":True,"independent_hairline_verified":False,"angles":360}
def hair_atlas(refs,path):
    # Sample source hair colors along original masked columns; no background pixels.
    strips=[]
    for name in ("front","left90","back","right90"):
        r=refs[name];im=r["im"];m=r["safe"]
        near=ndi.distance_transform_edt(~m,return_distances=False,return_indices=True)
        fill=im[near[0],near[1]]
        med=r["median"];target=np.median([v["median"] for v in refs.values()],axis=0)
        gain=np.clip(target/np.maximum(med,1),.8,1.25)
        fill=np.uint8(np.clip(fill*gain,0,255))
        strips.append(np.asarray(Image.fromarray(fill).resize((512,2048),Image.Resampling.BICUBIC)))
    out=np.concatenate(strips,axis=1).astype(float)
    # Blend periodic seam columns without changing central strand detail.
    for seam in (0,512,1024,1536):
        for j in range(16):
            a=(seam-1-j)%2048;b=(seam+j)%2048;f=.5*(1-j/16)
            x=out[:,a].copy();y=out[:,b].copy();out[:,a]=x+f*(y-x);out[:,b]=y+f*(x-y)
    Image.fromarray(np.uint8(np.clip(out,0,255))).save(path)
    return {"size":[2048,2048],"source_views":4,"native_detail_added":False,"seam_mean":float(np.mean(abs(out[:,0]-out[:,-1])))}
def studio(sc):
    import bpy
    from mathutils import Vector
    for ob in list(bpy.data.objects):
        if ob.type=="LIGHT":bpy.data.objects.remove(ob,do_unlink=True)
    try:sc.render.engine="BLENDER_EEVEE_NEXT"
    except TypeError:sc.render.engine="BLENDER_EEVEE"
    sc.view_settings.view_transform="AgX"
    sc.view_settings.exposure=.3
    if sc.world is None:sc.world=bpy.data.worlds.new("P334 neutral studio")
    sc.world.use_nodes=True
    sc.world.node_tree.nodes.get("Background").inputs["Color"].default_value=(.22,.22,.22,1)
    sc.world.node_tree.nodes.get("Background").inputs["Strength"].default_value=.35
    for name,loc,power,size in [("key",(3,-4,4),450,4),("fill",(-3,-3,2),300,4),("rear",(0,4,3),500,3)]:
        l=bpy.data.lights.new(name,"AREA");l.energy=power;l.shape="DISK";l.size=size
        ob=bpy.data.objects.new(name,l);sc.collection.objects.link(ob);ob.location=loc
        ob.rotation_euler=(Vector((0,0,1))-ob.location).to_track_quat("-Z","Y").to_euler()
def stage_evidence(o,f,reg,coverage):
    src=json.loads((o/"source_correction.json").read_text())
    return {"source":{"views":src["views"]},"head":{"continuous_surface":f["continuous_surface"]},"parts":{"iterations":f["global_parts_recovery"]},"hair":{"iterations":f["global_hair_recovery"],"coverage":coverage},"texture":{"skin":f["texture"],"hair":f["hair_texture"],"visual_comparison_required":True},"motion":{"attempts":reg["attempts"],"combinations":len(reg["combination_tests"])},"final":{"complete_collision_and_rollback":False}}
