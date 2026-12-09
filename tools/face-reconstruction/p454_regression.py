"""Adaptive source-constrained regeneration, not repeated vertex nudges.
Real Blender six-view visible masks decide which candidate is retained.
"""
import bpy,bmesh,copy,time
import numpy as np
from scipy import ndimage as ndi
from mathutils import Vector
from PIL import Image

def cleanup(parts,H):
    stats={"merged_vertices":0,"removed_duplicate_faces":0,"removed_degenerate_faces":0,"removed_loose_vertices":0}
    for ob in parts:
        me=ob.data;bm=bmesh.new();bm.from_mesh(me)
        old=len(bm.verts)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.000035*H)
        stats["merged_vertices"]+=old-len(bm.verts)
        bm.verts.index_update();seen=set();bad=[]
        for f in bm.faces:
            key=tuple(sorted(v.index for v in f.verts))
            if key in seen:
                bad.append(f);stats["removed_duplicate_faces"]+=1
            elif f.calc_area()<1e-11*H*H:
                bad.append(f);stats["removed_degenerate_faces"]+=1
            else:seen.add(key)
        for f in bad:
            if f.is_valid:bm.faces.remove(f)
        for e in list(bm.edges):
            if not e.link_faces:bm.edges.remove(e)
        for v in list(bm.verts):
            if not v.link_edges:
                bm.verts.remove(v);stats["removed_loose_vertices"]+=1
        if bm.faces:
            bm.normal_update();bm.to_mesh(me);me.update()
        bm.free()
    return stats

def audit_geometry(parts,tree,H):
    dg=bpy.context.evaluated_depsgraph_get()
    stats={"objects":len(parts),"base_vertices":0,"base_faces":0,"evaluated_triangles":0,"sampled_vertices":0,"sampled_skin_penetrations":0,"degenerate_base_faces":0,"duplicate_base_faces":0}
    for ob in parts:
        me=ob.data;stats["base_vertices"]+=len(me.vertices);stats["base_faces"]+=len(me.polygons)
        seen=set()
        for f in me.polygons:
            k=tuple(sorted(f.vertices))
            if k in seen:stats["duplicate_base_faces"]+=1
            seen.add(k)
            if f.area<1e-11*H*H:stats["degenerate_base_faces"]+=1
        ev=ob.evaluated_get(dg);em=ev.to_mesh()
        try:
            em.calc_loop_triangles();stats["evaluated_triangles"]+=len(em.loop_triangles)
            stride=max(1,len(em.vertices)//600)
            for vi in range(0,len(em.vertices),int(stride)):
                v=em.vertices[vi]
                p=ev.matrix_world@v.co;hit,no,_,dist=tree.find_nearest(p)
                if hit is not None:
                    stats["sampled_vertices"]+=1
                    if (p-hit).dot(no)<-.002*H and dist<.08*H:stats["sampled_skin_penetrations"]+=1
        finally:ev.to_mesh_clear()
    stats["collision_test"]="sampled neutral pose, not full intersection or motion test"
    stats["runtime_fps_verified"]=False
    return stats

def run(scene,parts,records,faces,tree,H,sources,original_sources,bow,render,white,black,O,A,montage,rebuild,save):
    start=time.monotonic()
    order=("front","left90","right90","back","top","underside")
    R=768;u=(np.arange(R)+.5-R/2)*1.35/R;U,V=np.meshgrid(u,-u)
    targets={};colors={}
    for n in order:
        v,d,m,rgb,pol=original_sources[n]
        if n=="back":m=m|bow
        if pol:xx=v["cx"]+v["sx"]*U;yy=v["cy"]-v["sy"]*V
        else:xx=v["cx"]+v["h"]*U;yy=v["top"]+v["h"]*(1-(.55+V))
        targets[n]=ndi.map_coordinates(m.astype(float),[yy,xx],order=0,mode="constant",cval=0)>.5
        colors[n]=np.stack([ndi.map_coordinates(rgb[:,:,i],[yy,xx],order=1,mode="nearest") for i in range(3)],axis=2)
    def measure(tag):
        scores={};masks={};details={}
        mats={o:list(o.data.materials) for o in faces+parts}
        try:
            for o,ms in mats.items():
                for i in range(len(ms)):o.data.materials[i]=white if o in parts else black
            scene.view_settings.exposure=0
            for n in order:
                got=np.asarray(render(n,tag,faces+parts,"MATERIAL")).mean(axis=2)>170
                tar=targets[n];miss=tar&~got;extra=got&~tar
                scores[n]=float((got&tar).sum()/max(1,(got|tar).sum()))
                masks[n]=got
                # Region labels are source-derived connected components,
                # not names or fixed coordinates for a particular hairstyle.
                def regions(err):
                    lab,k=ndi.label(err,structure=np.ones((3,3),int));out=[]
                    for i,sl in enumerate(ndi.find_objects(lab),1):
                        if sl is None:continue
                        yy,xx=sl;area=int(np.count_nonzero(lab[sl]==i))
                        if area<12:continue
                        out.append({"pixels":area,"bbox":[xx.start,yy.start,xx.stop,yy.stop],"elongation":max(xx.stop-xx.start,yy.stop-yy.start)/max(1,min(xx.stop-xx.start,yy.stop-yy.start))})
                    return sorted(out,key=lambda x:-x["pixels"])[:16]
                details[n]={"iou":scores[n],"missing_pixels":int(miss.sum()),"extra_pixels":int(extra.sum()),"missing_regions":regions(miss),"extra_regions":regions(extra)}
        finally:
            for o,ms in mats.items():
                for i,m in enumerate(ms):o.data.materials[i]=m
            scene.view_settings.exposure=-.35
        return scores,masks,details
    def feedback(masks):
        out={}
        for n in order:
            v,d,m,rgb,pol=sources[n];y,x=np.indices(m.shape,dtype=np.float32)
            if pol:
                uu=(x-v["cx"])/v["sx"];vv=(v["cy"]-y)/v["sy"]
            else:
                uu=(x-v["cx"])/v["h"];vv=1-(y-v["top"])/v["h"]-.55
            px=R/2+uu*R/1.35-.5;py=R/2-vv*R/1.35-.5
            miss=targets[n]&~masks[n];extra=masks[n]&~targets[n]
            # Smooth error field while preserving original target.
            # Expand missing only at source hair pixels; avoid accessory bleed.
            fm=ndi.map_coordinates(ndi.gaussian_filter(miss.astype(np.float32),2),[py,px],order=1,mode="constant",cval=0)*m
            fe=ndi.map_coordinates(ndi.gaussian_filter(extra.astype(np.float32),2),[py,px],order=1,mode="constant",cval=0)
            out[n]={"missing":fm.astype(np.float32),"extra":fe.astype(np.float32)}
        return out
    def objective(scores):return .7*np.mean(list(scores.values()))+.3*min(scores.values())
    def dispose(objects):
        for ob in objects:
            me=ob.data;bpy.data.objects.remove(ob,do_unlink=True)
            if me.users==0:bpy.data.meshes.remove(me)
    def prune():
        # Only purge unused materials and images from this reconstruction.
        for mat in list(bpy.data.materials):
            if mat.users==0 and "source plane" in mat.name:bpy.data.materials.remove(mat)
        for im in list(bpy.data.images):
            if im.users==0 and ("p454_source_" in im.name):bpy.data.images.remove(im)
    rootfile=O/"p454_root_line_review.jpg"
    selected_root=rootfile.read_bytes()
    base,masks,detail=measure("adaptive_base")
    best=base;best_detail=detail
    geom=audit_geometry(parts,tree,H);base_geom=copy.deepcopy(geom)
    selected_contour=copy.deepcopy(A["p454_contour"])
    trials=[];strategies=set()
    # Test distinct strategies. If an attempt fails, use a different
    # generation parameter set; never retry identical mesh displacement.
    for iteration in range(4):
        if min(best.values())>=.95 or time.monotonic()-start>900:break
        missing=sum(v["missing_pixels"] for v in best_detail.values());extra=sum(v["extra_pixels"] for v in best_detail.values())
        ranked=["missing","extra","balanced","fine"] if missing>=extra else ["extra","missing","balanced","fine"]
        mode=next((n for n in ranked if n not in strategies),None)
        if mode is None:break
        strategies.add(mode)
        configs={
          "missing":{"expand":.026,"shrink":.004,"base_thickness":.010,"support":.32,"field_smooth":1.0,"strip_width":.23,"outer_slack":.006,"root_shift":-.015},
          "extra":{"expand":.005,"shrink":.032,"base_thickness":.001,"support":.48,"field_smooth":1.45,"strip_width":.16,"outer_slack":0.,"root_shift":.012},
          "balanced":{"expand":.015,"shrink":.019,"base_thickness":.005,"support":.37,"field_smooth":1.18,"strip_width":.20,"outer_slack":.003,"root_shift":0.},
          "fine":{"expand":.012,"shrink":.012,"base_thickness":.003,"support":.35,"field_smooth":.8,"strip_width":.25,"outer_slack":.002,"root_shift":-.006}
        }
        cfg=configs[mode]
        prior=list(parts);prior_records=list(records);parts.clear();records.clear()
        for o in prior:o.hide_render=True
        objects_before={o.name for o in scene.objects}
        try:
            rebuild(cfg,feedback(masks))
            assert parts,"candidate generated no hair"
            repairs=cleanup(parts,H)
            bpy.context.view_layer.update()
            scores,cm,cd=measure("adaptive_"+mode)
            cg=audit_geometry(parts,tree,H)
            cost_ok=cg["evaluated_triangles"]<=max(80000,base_geom["evaluated_triangles"]*1.10)
            geom_ok=(cg["duplicate_base_faces"]==0 and cg["degenerate_base_faces"]==0 and cg["sampled_skin_penetrations"]/max(1,cg["sampled_vertices"])<=max(.005,geom["sampled_skin_penetrations"]/max(1,geom["sampled_vertices"])+.003))
            accepted=bool(objective(scores)>objective(best)+.0003 and all(scores[n]>=best[n]-.012 for n in order) and cost_ok and geom_ok)
            trials.append({"iteration":iteration+1,"strategy":mode,"parameters":cfg,"scores":scores,"accepted":accepted,"cleanup":repairs,"geometry":cg,"cost_ok":bool(cost_ok),"geometry_ok":bool(geom_ok),"regions":cd})
            if accepted:
                dispose(prior);best=scores;masks=cm;best_detail=cd;geom=cg
                selected_contour=copy.deepcopy(A["p454_contour"]);selected_root=rootfile.read_bytes()
            else:
                dispose(list(parts));parts[:]=prior;records[:]=prior_records
                A["p454_contour"]=copy.deepcopy(selected_contour);rootfile.write_bytes(selected_root)
        except Exception as exc:
            # Do not label failed candidates successful. Keep best geometry.
            # Remove any objects created before the failed candidate returned.
            for o in list(scene.objects):
                if o.type=="MESH" and o.name not in objects_before:
                    me=o.data;bpy.data.objects.remove(o,do_unlink=True)
                    if me.users==0:bpy.data.meshes.remove(me)
            parts[:]=prior;records[:]=prior_records
            A["p454_contour"]=copy.deepcopy(selected_contour);rootfile.write_bytes(selected_root)
            trials.append({"iteration":iteration+1,"strategy":mode,"parameters":cfg,"accepted":False,"error":repr(exc)})
        prune()
        print("P454_TRIAL",mode,trials[-1].get("scores"),trials[-1].get("accepted"),trials[-1].get("error",""),flush=True)
        A["p454_regression_partial"]={"selected":best,"trials":trials};save()
    assert parts
    rootfile.write_bytes(selected_root)
    A["p454_contour"]=selected_contour
    overlays=[];regions=[]
    for n in order:
        actual=np.asarray(render(n,"final_transparent",faces+parts),dtype=float)/255.
        t=targets[n];got=masks[n];c=colors[n]
        blend=actual.copy();blend[t]=.5*actual[t]+.5*c[t]
        overlays.append((Image.fromarray(np.uint8(np.clip(blend*255,0,255))),n+" original 50% + actual Blender"))
        pic=np.full((R,R,3),45,np.uint8);pic[t&got]=(170,170,170);pic[t&~got]=(230,65,60);pic[got&~t]=(55,155,230)
        regions.append((Image.fromarray(pic),n+" missing red / extra blue"))
    montage(overlays,"p454_transparent_overlap_review.jpg",cols=3,cell=768)
    montage(regions,"p454_region_error_review.jpg",cols=3,cell=640)
    A["p454_regression"]={"before":base,"selected":best,"trials":trials,"regions":best_detail,"threshold":.95,"all_six_pass":all(x>=.95 for x in best.values()),"actual_blender_masks":True,"source_overlay_opacity":.5,"regenerated_surface":True,"selected_geometry":geom,"baseline_geometry":base_geom,"motion_tested":False,"full_part_segmentation_verified":False,"releaseApproved":False}
    save()
    print("P454_REGRESSION",{k:v for k,v in A["p454_regression"].items() if k not in ("regions","trials")},flush=True)
