"""P456 distinguish geometric artifacts from UV/material artifacts.
Use actual visible masks, skin-only baseline, source projection of face
interiors, and a measured rollback. No character-specific coordinates.
"""
import bpy,bmesh,copy
import numpy as np
from scipy import ndimage as ndi
from PIL import Image
from mathutils import Vector

def run(scene,parts,records,faces,tree,H,sources,original_sources,bow,render,white,black,O,A,montage,coords,sample,save):
    order=("front","left90","right90","back","top","underside")
    R=768;u=(np.arange(R)+.5-R/2)*1.35/R;U,V=np.meshgrid(u,-u)
    targets={};colors={};source_pics=[]
    for n in order:
        v,d,m,rgb,pol=original_sources[n]
        if n=="back":m=m|bow
        if pol:xx=v["cx"]+v["sx"]*U;yy=v["cy"]-v["sy"]*V
        else:xx=v["cx"]+v["h"]*U;yy=v["top"]+v["h"]*(1-(.55+V))
        targets[n]=ndi.map_coordinates(m.astype(float),[yy,xx],order=0,mode="constant",cval=0)>.5
        colors[n]=np.stack([ndi.map_coordinates(rgb[:,:,i],[yy,xx],order=1,mode="nearest") for i in range(3)],axis=2)
        src=np.uint8(np.clip(colors[n]*255,0,255));src[~targets[n]]=65
        source_pics.append((Image.fromarray(src),n+" original cutout"))
    montage(source_pics,"p456_source_cutouts_review.jpg",cols=3,cell=640)
    def measure(tag):
        mats={o:list(o.data.materials) for o in faces+parts};got={};skin={}
        try:
            scene.view_settings.exposure=0
            for o,ms in mats.items():
                for i in range(len(ms)):o.data.materials[i]=white if o in parts else black
            for n in order:
                got[n]=np.asarray(render(n,tag+"_hairmask",faces+parts,"MATERIAL")).mean(axis=2)>170
            for o in faces:
                for i in range(len(mats[o])):o.data.materials[i]=white
            for n in order:
                skin[n]=np.asarray(render(n,tag+"_skinmask",faces,"MATERIAL")).mean(axis=2)>170
        finally:
            for o,ms in mats.items():
                for i,m in enumerate(ms):o.data.materials[i]=m
            scene.view_settings.exposure=-.35
        stat={}
        for n in order:
            t=targets[n];g=got[n];extra=g&~t;miss=t&~g
            # Skin that is visible in the bare head and absent from source
            # hair, eroded to avoid ambiguous near-edge registration pixels.
            protect=skin[n]&~ndi.binary_dilation(t,iterations=3)
            stat[n]={"iou":float((g&t).sum()/max(1,(g|t).sum())),"missing":int(miss.sum()),"extra":int(extra.sum()),"unexpected_on_skin":int((g&protect).sum())}
        return stat,got,skin
    before,gots,skins=measure("noise_before")
    def project(n,p):
        d=sources[n][1]
        if abs(d[2])>.9:uu=p[:,0];vv=p[:,1]*d[2]
        else:uu=-p[:,0]*d[1]+p[:,1]*d[0];vv=p[:,2]-.55
        return R/2+uu*R/1.35-.5,R/2-vv*R/1.35-.5
    # Face interiors and edges, not just vertices. Conservative pruning:
    # actual rendered false positives must agree with source absence.
    ref_masks={n:(original_sources[n][2]|bow if n=='back' else original_sources[n][2]).astype(np.float32) for n in order}
    backup={o:o.data.copy() for o in parts};removed=0;skipped=0;affected=[]
    for ob in parts:
        if "ribbon" in ob.name.lower():continue
        me=ob.data;me.calc_loop_triangles()
        verts=np.array([tuple(ob.matrix_world@v.co) for v in me.vertices])
        if len(verts)==0:continue
        cand=[]
        for f in me.polygons:
            p=verts[list(f.vertices)];center=p.mean(axis=0)
            pts=np.vstack((center,p,(p+np.roll(p,1,axis=0))/2))
            neg=0;pos=0;skinneg=0
            normal=np.array(tuple(ob.matrix_world.to_3x3()@f.normal))
            for n in order:
                v,d,m,rgb,pol=original_sources[n]
                sx,sy=coords(v,pts,pol)
                ok=ndi.map_coordinates(ref_masks[n],[sy,sx],order=1,mode="constant",cval=0)
                if np.mean(ok>.5)>.35:pos+=1
                if abs(np.dot(normal,d))<.18:continue
                x,y=project(n,pts)
                x=np.rint(x).astype(int);y=np.rint(y).astype(int)
                if np.any((x<0)|(x>=R)|(y<0)|(y>=R)):continue
                extra=gots[n][y,x]&~targets[n][y,x]
                if np.mean(extra)>.60 and np.mean(ok)<.12:
                    neg+=1
                    if np.mean(skins[n][y,x]&~targets[n][y,x])>.6:skinneg+=1
            # Keep fine locks if any other view supplies strong evidence.
            if (neg>=2 and pos==0) or (skinneg>=1 and neg>=1 and pos==0):cand.append(f.index)
        if not cand:continue
        if len(cand)>=len(me.polygons)*.75:skipped+=len(cand);continue
        bm=bmesh.new();bm.from_mesh(me);bm.faces.ensure_lookup_table()
        # Resolve face references before mutating the BMesh lookup table.
        doomed=[bm.faces[i] for i in cand]
        for f in doomed:
            if f.is_valid:bm.faces.remove(f)
        for e in list(bm.edges):
            if not e.link_faces:bm.edges.remove(e)
        for v in list(bm.verts):
            if not v.link_edges:bm.verts.remove(v)
        bm.normal_update();bm.to_mesh(me);bm.free();me.update()
        removed+=len(cand);affected.append({"name":ob.name,"faces":len(cand)})
    bpy.context.view_layer.update()
    after,gm,sm=measure("noise_candidate") if removed else (before,gots,skins)
    score=lambda a:np.mean([v["iou"] for v in a.values()])
    noise=lambda a:sum(v["unexpected_on_skin"] for v in a.values())
    accepted=bool(removed and noise(after)<noise(before) and score(after)>=score(before)-.002 and all(after[n]["iou"]>=before[n]["iou"]-.008 for n in order))
    if not accepted:
        for ob,old in backup.items():
            new=ob.data;ob.data=old
            if new.users==0:bpy.data.meshes.remove(new)
        final=before;gm=gots;sm=skins
    else:
        for ob,old in backup.items():
            if old.users==0:bpy.data.meshes.remove(old)
        final=after
        for rec in records:
            ob=next((x for x in parts if x.name==rec.get("object")),None)
            if ob is not None:rec["faces"]=len(ob.data.polygons)
    bpy.context.view_layer.update()
    # Same camera, same mesh, separate texture and neutral solid renders.
    # Workbench texture is not a definitive shader/alpha test.
    clay=bpy.data.materials.new("P456 neutral clay");clay.diffuse_color=(.65,.65,.65,1)
    mats={o:list(o.data.materials) for o in faces+parts}
    comparison=[];errors=[];baseline=[];texture_stats={}
    for n in order:
        textured=render(n,"noise_textured",faces+parts,"TEXTURE")
        bare=render(n,"noise_bare",faces,"TEXTURE")
        try:
            for o,ms in mats.items():
                for i in range(len(ms)):o.data.materials[i]=clay
            scene.display.shading.single_color=(.65,.65,.65)
            neutral=render(n,"noise_neutral",faces+parts,"SINGLE")
        finally:
            for o,ms in mats.items():
                for i,m in enumerate(ms):o.data.materials[i]=m
        comparison.extend([(neutral,n+" neutral geometry"),(textured,n+" textured assembly")])
        baseline.append((bare,n+" skin only"))
        tar=targets[n];g=gm[n];protect=sm[n]&~ndi.binary_dilation(tar,iterations=3)
        ar=np.asarray(textured,dtype=float);br=np.asarray(bare,dtype=float)
        changed=(np.max(abs(ar-br),axis=2)>25)&protect
        # Texture changes without corresponding flat mask signal: diagnostic
        # candidates only, not proof of a UV defect.
        suspect=changed&~ndi.binary_dilation(g,iterations=2)
        texture_stats[n]={"unexpected_geometry_on_skin":int((g&protect).sum()),"textured_difference_without_mask":int(suspect.sum())}
        pic=np.full((R,R,3),45,np.uint8);pic[tar&g]=(170,170,170);pic[tar&~g]=(230,65,60);pic[g&~tar]=(55,155,230);pic[suspect]=(240,200,60)
        errors.append((Image.fromarray(pic),n+" red missing / blue extra / yellow appearance only"))
    montage(comparison,"p456_geometry_texture_review.jpg",cols=2,cell=640)
    montage(errors,"p456_noise_classification_review.jpg",cols=3,cell=640)
    montage(baseline,"p456_skin_only_review.jpg",cols=3,cell=640)
    A["p456_noise_audit"]={"before":before,"candidate":after,"selected":final,"candidate_faces_removed":removed,"accepted":accepted,"affected":affected,"skipped":skipped,"appearance_diagnostics":texture_stats,"real_blender_renders":True,"uv_defect_proven":False,"motion_tested":False,"releaseApproved":False}
    save()
    print("P456_NOISE_AUDIT",A["p456_noise_audit"],flush=True)
