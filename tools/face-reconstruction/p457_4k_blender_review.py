"""P457: six genuine source views, 4K mask registration and actual 4K
Blender review after P456 reconstruction. No claim of native detail recovery.
Use conservative source-supported pruning, local seam correction and rollback.
The inherited baseline registration/mesh search still uses its original grids.
"""
import json, math
from pathlib import Path
import bpy,bmesh,cv2
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
from mathutils import Vector

R=4096;W=1.35
ORDER=("front","left90","right90","back","top","underside")
LABEL={"front":"front","left90":"left_facing","right90":"right_facing","back":"back","top":"top","underside":"underside"}
P=Path("work/p457");F=P/"final_4k"
def bbox_mask(mask):
    x,y,w,h=cv2.boundingRect(np.uint8(mask))
    return x,y,w,h
def run(scene,parts,records,faces,tree,H,sources,original_sources,views,polar,bow,render,white,black,O,A,montage,save):
    F.mkdir(parents=True,exist_ok=True)
    cv2.setNumThreads(2)
    intake=json.loads((P/"audit.json").read_text())
    assert intake["four_k_intake_complete"]
    report={"revision":"P457","actual_blender_render":False,"render_resolution":[R,R],
            "baseline_native_registration_reused":True,"baseline_mesh_search_resolution":768,
            "face_checkpoint_reused":True,"face_4k_rebuilt":False,"releaseApproved":False,
            "quality_pass":False,"views":{},"candidate_accepted":False,"source_alignment_is_inferred":True}
    def write():
        (P/"blender_audit.json").write_text(json.dumps(report,indent=2,allow_nan=False))
    write()
    targets={};skin_masks={};sources_jpg={}
    def rgbmask(n):
        v,d,m,rgb,pol=original_sources[n]
        name="groom_"+LABEL[n]
        orig=tuple(int(i) for i in intake["cells"][name]["native_size"])
        src=cv2.imread(str(P/"png_4k"/(name+".png")),cv2.IMREAD_COLOR)
        gm=cv2.imread(str(P/"masks"/(name+".png")),cv2.IMREAD_GRAYSCALE)
        assert src is not None and gm is not None and max(gm.shape)==R
        scale=np.array([src.shape[1]/orig[0],src.shape[0]/orig[1]])
        if pol:
            tf=np.asarray(polar[n]["p457_native_groom_affine"],float)
            vx,vy=float(v["sx"]),float(v["sy"])
            target_to_registered=np.array([[vx*W/R,0,v["cx"]+vx*W*(.5/R-.5)],
                [0,v["sign"]*0+vy*W/R,v["cy"]+vy*W*(.5/R-.5)]])
        else:
            reg=A["registration"][n];factor=float(reg["scale"])
            tx,ty=np.asarray(reg["offset"],float)+float(reg["padding_native_px"])
            tf=np.array([[factor,0,tx],[0,factor,ty]])
            h=float(v["h"])
            target_to_registered=np.array([[h*W/R,0,v["cx"]+h*W*(.5/R-.5)],
                [0,h*W/R,v["top"]+h*(1-.55-W*(.5-.5/R))]])
        # Transform directly from the 4K source into the actual 4K render
        # camera. No upscaling of a 768px render or reference mask.
        inv=cv2.invertAffineTransform(tf)
        t=inv@np.vstack((target_to_registered,[0,0,1]))
        t[:,:2]*=scale[:,None];t[:,2]=(t[:,2]+.5)*scale-.5
        mask=cv2.warpAffine(gm,t,(R,R),flags=cv2.INTER_NEAREST|cv2.WARP_INVERSE_MAP)>127
        color=cv2.warpAffine(src,t,(R,R),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP)
        assert .001<float(mask.mean())<.95,(n,"4K registered target invalid")
        color[~mask]=(65,65,65)
        path=F/(n+"_source.jpg");cv2.imwrite(str(path),color,[cv2.IMWRITE_JPEG_QUALITY,94])
        sources_jpg[n]=path
        return mask
    for n in ORDER:
        targets[n]=rgbmask(n)
        report["views"][n]={"source_4k_pixels":int(targets[n].sum())}
        write()
    old_res=(scene.render.resolution_x,scene.render.resolution_y)
    old_settings=(scene.render.image_settings.file_format,scene.render.image_settings.color_mode)
    scene.render.resolution_x=scene.render.resolution_y=R
    mats={o:list(o.data.materials) for o in faces+parts}
    def restore_materials():
        for o,ms in mats.items():
            for i,m in enumerate(ms):o.data.materials[i]=m
        scene.view_settings.exposure=-.35
    def draw(n,tag,obs,mode="TEXTURE"):
        im=render(n,tag,obs,mode)
        assert im.size==(R,R),(n,im.size)
        return im
    def masks(tag,include_skin=False):
        out={}
        try:
            scene.view_settings.exposure=0
            for o,ms in mats.items():
                for i in range(len(ms)):o.data.materials[i]=white if o in parts else black
            for n in ORDER:
                im=draw(n,tag+"_mask",faces+parts,"MATERIAL")
                out[n]=np.asarray(im)[:,:,0]>170
            if include_skin:
                for o in faces:
                    for i in range(len(mats[o])):o.data.materials[i]=white
                for n in ORDER:
                    skin_masks[n]=np.asarray(draw(n,tag+"_skin",faces,"MATERIAL"))[:,:,0]>170
        finally:restore_materials()
        return out
    def stats(got):
        out={}
        for n in ORDER:
            t=targets[n];g=got[n];extra=g&~t;miss=t&~g
            protect=skin_masks[n]&~cv2.dilate(np.uint8(t),np.ones((9,9),np.uint8)).astype(bool)
            out[n]={"iou":float((t&g).sum()/max(1,(t|g).sum())),
                "missing":int(miss.sum()),"extra":int(extra.sum()),"unexpected_skin":int((g&protect).sum())}
        return out
    def project(n,p):
        d=original_sources[n][1]
        if abs(d[2])>.9:u=p[:,0];v=p[:,1]*d[2]
        else:u=-p[:,0]*d[1]+p[:,1]*d[0];v=p[:,2]-.55
        return np.rint(R/2+u*R/W-.5).astype(int),np.rint(R/2-v*R/W-.5).astype(int)
    def pixel(m,n,p):
        x,y=project(n,p);good=(x>=0)&(x<R)&(y>=0)&(y<R)
        r=np.zeros(len(x),bool);r[good]=m[y[good],x[good]]
        return r
    # Candidate: reject small geometry supported only by false-positive
    # pixels. Preserve a true narrow lock whenever another view supports it.
    base=masks("p457_base",True);before=stats(base);report["before"]=before;write()
    extra_masks={n:base[n]&~targets[n] for n in ORDER}
    backup={o:o.data.copy() for o in parts}
    removed=0;seam_moved=0
    whole=next((o for o in parts if "whole_hair" in o.name),None)
    try:
        for ob in parts:
            if "ribbon" in ob.name.lower():continue
            me=ob.data;verts=np.asarray([tuple(ob.matrix_world@v.co) for v in me.vertices],float)
            if not len(verts):continue
            doomed=[]
            for f in me.polygons:
                q=verts[list(f.vertices)];pts=np.vstack((q.mean(axis=0),q,(q+np.roll(q,1,axis=0))/2))
                pos=neg=0;normal=np.asarray(tuple(ob.matrix_world.to_3x3()@f.normal))
                for n in ORDER:
                    d=original_sources[n][1]
                    if float(np.dot(normal,d))<.12:continue
                    if pixel(targets[n],n,pts).mean()>.25:pos+=1
                    if pixel(extra_masks[n],n,pts).mean()>.70:neg+=1
                if pos==0 and neg>=2:doomed.append(f.index)
            if doomed and len(doomed)<.25*len(me.polygons):
                bm=bmesh.new();bm.from_mesh(me);bm.faces.ensure_lookup_table()
                for f in [bm.faces[i] for i in doomed]:
                    if f.is_valid:bm.faces.remove(f)
                for e in list(bm.edges):
                    if not e.link_faces:bm.edges.remove(e)
                for v in list(bm.verts):
                    if not v.link_edges:bm.verts.remove(v)
                bm.normal_update();bm.to_mesh(me);bm.free();me.update()
                removed+=len(doomed)
        # Re-fit near-contact boundaries of free hair pieces to the main
        # continuous surface. Do not weld away movable parts or shift tips.
        if whole is not None:
            wv=np.array([tuple(whole.matrix_world@v.co) for v in whole.data.vertices])
            if len(wv):
                kd=cKDTree(wv)
                for ob in parts:
                    if ob==whole or "ribbon" in ob.name.lower():continue
                    me=ob.data;bm=bmesh.new();bm.from_mesh(me)
                    boundary=[v for v in bm.verts if v.is_boundary]
                    for v in boundary:
                        world=ob.matrix_world@v.co
                        dist,k=kd.query(tuple(world))
                        if not .0015*H<dist<.010*H:continue
                        target=Vector(wv[k]);delta=(target-world)*.45
                        new=world+delta
                        hit,no,_,dd=tree.find_nearest(new)
                        if hit is None or (new-hit).dot(no)<.0015*H:continue
                        v.co=ob.matrix_world.inverted()@new;seam_moved+=1
                    bm.normal_update();bm.to_mesh(me);bm.free();me.update()
        bpy.context.view_layer.update()
        candidate=masks("p457_candidate") if (removed or seam_moved) else base
        after=stats(candidate)
        objective=lambda x:float(np.mean([v["iou"] for v in x.values()]))
        noise=lambda x:sum(v["unexpected_skin"] for v in x.values())
        accepted=bool((removed or seam_moved) and objective(after)>=objective(before)-.001 and
            all(after[n]["iou"]>=before[n]["iou"]-.005 for n in ORDER) and
            noise(after)<=noise(before) and (noise(after)<noise(before) or objective(after)>objective(before)))
        if not accepted:
            for o,old in backup.items():
                new=o.data;o.data=old
                if new.users==0:bpy.data.meshes.remove(new)
            got=base;selected=before
        else:
            for o,old in backup.items():
                if old.users==0:bpy.data.meshes.remove(old)
            got=candidate;selected=after
        report.update({"actual_blender_render":True,"candidate_accepted":accepted,"candidate":after,
            "faces_removed_candidate":removed,"seam_vertices_moved_candidate":seam_moved,
            "selected":selected,"base_faces":sum(len(o.data.polygons) for o in parts),
            "geometry_density_independent_of_4k":True})
        # Restore material slots before rendering source-colored review.
        restore_materials();bpy.context.view_layer.update()
        assembly=[];hair=[];compare=[];error=[];seams=[]
        # Boundaries marked green for close joins. This is a geometric
        # proximity diagnostic, not a claim that all seams are repaired.
        seam_points=[]
        if whole is not None:
            wv=np.array([tuple(whole.matrix_world@v.co) for v in whole.data.vertices])
            if len(wv):
                kd=cKDTree(wv)
                for ob in parts:
                    if ob==whole or "ribbon" in ob.name.lower():continue
                    bm=bmesh.new();bm.from_mesh(ob.data)
                    points=np.array([tuple(ob.matrix_world@v.co) for v in bm.verts if v.is_boundary])
                    bm.free()
                    if len(points):
                        dist,_=kd.query(points);seam_points.extend(points[(dist>.0015*H)&(dist<.015*H)].tolist())
        seam_points=np.asarray(seam_points,float).reshape(-1,3)
        report["near_seam_boundary_samples"]=len(seam_points)
        for n in ORDER:
            a=draw(n,"p457_assembly",faces+parts);h=draw(n,"p457_hair",parts)
            a.save(F/(n+"_assembly.jpg"),quality=94);h.save(F/(n+"_hair.jpg"),quality=94)
            assembly.append((a.resize((768,768)),n));hair.append((h.resize((768,768)),n))
            with Image.open(sources_jpg[n]) as src:compare.extend([(src.resize((768,768)),n+" source"),(a.resize((768,768)),n+" actual Blender")])
            t=targets[n];g=got[n];miss=t&~g;ex=g&~t;on=ex&skin_masks[n]
            crown=np.zeros_like(t);crown[:int(R*.34)]=True
            img=np.full((R,R,3),45,np.uint8);img[t&g]=(155,155,155);img[miss]=(235,60,55);img[ex]=(60,165,230);img[on]=(240,170,40);img[miss&crown]=(220,70,210)
            ep=Image.fromarray(img);ep.save(F/(n+"_error.jpg"),quality=94);error.append((ep.resize((768,768)),n))
            seam=np.asarray(a).copy()
            if len(seam_points):
                x,y=project(n,seam_points);ok=(x>=0)&(x<R)&(y>=0)&(y<R)
                for xx,yy in zip(x[ok],y[ok]):cv2.circle(seam,(int(xx),int(yy)),4,(55,230,90),-1)
            si=Image.fromarray(seam);si.save(F/(n+"_seam.jpg"),quality=94);seams.append((si.resize((768,768)),n))
            report["views"][n].update(selected[n]);report["views"][n]["crown_missing"]=int((miss&crown).sum())
            write()
        from PIL import ImageDraw
        def contact(items,label,cols=3):
            cell=768;out=Image.new("RGB",(cols*cell,math.ceil(len(items)/cols)*(cell+24)),(35,35,39));dr=ImageDraw.Draw(out)
            for i,(im,n) in enumerate(items):
                x=i%cols*cell;y=i//cols*(cell+24);out.paste(im,(x,y));dr.text((x+4,y+cell+3),n,fill="white")
            out.save(P/("p457_"+label+"_review.jpg"),quality=94)
        for items,label,cols in ((assembly,"assembly",3),(hair,"hair_only",3),(compare,"six_view_comparison",2),(error,"error_map",3),(seams,"seam",3)):
            contact(items,label,cols)
        report["quality_pass"]=all(x["iou"]>=.95 for x in selected.values()) and noise(selected)==0 and accepted
        # Export the same selected geometry and restored textured materials
        # used by the review, without changing the modeling algorithm.
        import runpy
        report["glb_preview"]=runpy.run_path("tools/face-reconstruction/p457_export_preview.py")["export"](scene,faces,parts,P)
        report["status"]="review_complete";report["motion_tested"]=False
        report["seam_overlay_is_proximity_diagnostic"]=True;write()
        A["p457_review"]={"actual_blender_render":True,"resolution":R,"views":selected,"candidate_accepted":accepted,"quality_pass":report["quality_pass"],"releaseApproved":False}
        save()
    finally:
        restore_materials()
        scene.render.resolution_x,scene.render.resolution_y=old_res
        scene.render.image_settings.file_format,scene.render.image_settings.color_mode=old_settings
