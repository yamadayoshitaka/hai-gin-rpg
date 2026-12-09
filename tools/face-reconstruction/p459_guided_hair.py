"""P459 experimental source-driven guide meshes inside Blender.

P458 axial directions, relative depth, region labels and traced paths are
sampled from their 4K source grid. Camera registration is inherited, depth is
not metric, and cross-view identity of locks is not solved. The old shell is
a geometric prior; separate guide meshes are trialed against real renders.
"""
import json, math
from pathlib import Path
import bpy, cv2
import numpy as np
from scipy import ndimage as ndi
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
ORDER=("front","left90","right90","back","top","underside")
LABEL={"front":"front","left90":"left_facing","right90":"right_facing","back":"back","top":"top","underside":"underside"}
R=768; W=1.35
P=Path("work/p459"); Q=Path("work/p458")
def run(scene,parts,records,faces,tree,H,sources,original_sources,polar,coords,sample,render,white,black,O,A,montage,save):
    P.mkdir(parents=True,exist_ok=True)
    cv2.setNumThreads(2)
    a=json.loads((Q/"audit.json").read_text())
    assert a["source_sha256"]==A["input"]["sha256"]
    report={"revision":"P459","source_sha256":a["source_sha256"],"used_maps":["axis","confidence","relative_depth","region_id","paths"],"geometry_candidate_executed":False,"actual_render_comparison":False,"candidate_accepted":False,"releaseApproved":False,"semantic_part_identity_verified":False,"cross_view_lock_correspondence_verified":False,"relative_depth_is_not_metric":True,"face_checkpoint_reused":True,"views":{}}
    def write():(P/"audit.json").write_text(json.dumps(report,indent=2,allow_nan=False))
    write()
    base=list(parts)
    shell=next((o for o in base if "whole_hair" in o.name),None);assert shell is not None
    me=shell.data;me.calc_loop_triangles()
    hull=BVHTree.FromPolygons([shell.matrix_world@v.co for v in me.vertices],[tuple(t.vertices) for t in me.loop_triangles],all_triangles=True)
    xyz=np.array([tuple(shell.matrix_world@v.co) for v in me.vertices]);lo=xyz.min(axis=0)-.045*H;hi=xyz.max(axis=0)+.045*H
    def plane(v,xy,pol):
        u,y=xy
        if pol:return np.array([(u-v["cx"])/v["sx"],(v["cy"]-y)/(v["sign"]*v["sy"]),0.])
        return (u-v["cx"])/v["h"]*v["axis"]+np.array([0.,0.,1-(y-v["top"])/v["h"]])
    def affine(n,pol):
        if pol:return np.asarray(polar[n]["p457_native_groom_affine"],float)
        reg=A["registration"][n];s=float(reg["scale"]);x,y=np.asarray(reg["offset"],float)+float(reg["padding_native_px"])
        return np.array([[s,0,x],[0,s,y]])
    # Actual camera silhouettes. Match both baseline and candidate to the
    # same independent registered source, not the AI region map itself.
    u=(np.arange(R)+.5-R/2)*W/R;U,V=np.meshgrid(u,-u)
    targets={}
    for n in ORDER:
        v,d,m,rgb,pol=original_sources[n]
        if pol:xx=v["cx"]+v["sx"]*U;yy=v["cy"]-v["sy"]*V
        else:xx=v["cx"]+v["h"]*U;yy=v["top"]+v["h"]*(1-(.55+V))
        targets[n]=ndi.map_coordinates(m.astype(np.float32),[yy,xx],order=0,mode="constant",cval=0)>.5
    def measure(obs,tag,visual=False):
        mats={o:list(o.data.materials) for o in faces+obs}
        scores={};pics=[]
        try:
            for o,ms in mats.items():
                for i in range(len(ms)):o.data.materials[i]=white if o in obs else black
            scene.view_settings.exposure=0
            for n in ORDER:
                im=render(n,"p459_"+tag+"_mask",faces+obs,"MATERIAL")
                got=np.asarray(im).mean(axis=2)>170;t=targets[n]
                scores[n]=float((got&t).sum()/max(1,(got|t).sum()))
        finally:
            for o,ms in mats.items():
                for i,m in enumerate(ms):o.data.materials[i]=m
            scene.view_settings.exposure=-.35
        if visual:
            for n in ORDER:pics.append((render(n,"p459_"+tag+"_texture",faces+obs),n+" "+tag))
        return scores,pics
    baseline,_=measure(base,"baseline")
    report["baseline_scores"]=baseline;write()
    generated=[];newrecords=[];ribbons=[]
    # Precompute dilated cross-view evidence in registered coordinates.
    support_masks={n:ndi.binary_dilation(sources[n][2],iterations=3).astype(np.float32) for n in ORDER}
    def supports(n,d,q):
        p=np.asarray(q,float).reshape(-1,3);votes=np.zeros(len(p),int)
        for sn in ORDER:
            if sn==n:continue
            sv,sd,sm,_,sp=sources[sn]
            if abs(float(sd@d))>.95:continue
            votes+=sample(sv,support_masks[sn],p,sp)>.35
        return votes
    def safe(q,margin=.0018):
        h,no,_,_=tree.find_nearest(Vector(q))
        return h is None or (Vector(q)-h).dot(no)>=margin*H
    for n in ORDER:
        v,d,m,rgb,pol=sources[n];label=LABEL[n]
        def read(t):
            im=cv2.imread(str(Q/(label+"_"+t+".png")),cv2.IMREAD_UNCHANGED)
            assert im is not None and max(im.shape)==4096
            return im
        axis=read("axis");confidence=read("confidence");depth=read("relative_depth");regions=read("region_id")
        pathdoc=json.loads((Q/(label+"_paths.json")).read_text())
        h,w=regions.shape;assert pathdoc["size_xy"]==[w,h]
        assert axis.shape==confidence.shape==depth.shape==regions.shape
        native=np.asarray(json.loads(Path("work/p457/audit.json").read_text())["cells"]["groom_"+label]["native_size"],float)
        scale=np.array([w,h])/native;tf=affine(n,pol)
        def reg(p):return tf@np.r_[((np.asarray(p)+.5)/scale-.5),1.]
        def raw(p):return (np.asarray(p)+.5)*scale-.5
        mask_path=Q/"intake"/"masks"/("groom_"+label+".png")
        mask=cv2.imread(str(mask_path),0)>127
        assert mask.shape==(h,w)
        # Distance from the actual source boundary; region-specific distance
        # is computed locally for each path, not by treating all hair as one.
        foreground_dist=cv2.distanceTransform(mask.astype(np.uint8),cv2.DIST_L2,5)
        # Source material is the actual 4K corrected crop. Outside pixels
        # are never used for UVs; keep geometry and texture size independent.
        mat=bpy.data.materials.new("P459 guide texture "+n);mat.use_nodes=True
        tex=mat.node_tree.nodes.new("ShaderNodeTexImage")
        tex.image=bpy.data.images.load(str((Q/"intake"/"source_4k"/("groom_"+label+".jpg")).resolve()),check_existing=True);tex.image.pack()
        bs=mat.node_tree.nodes.get("Principled BSDF");bs.inputs["Roughness"].default_value=.56
        mat.node_tree.nodes.active=tex;mat.node_tree.links.new(tex.outputs["Color"],bs.inputs["Base Color"])
        count=0;rejected=0;pts_total=0
        for entry in pathdoc["paths"]:
            rid=int(entry["segment_id"]);p=np.asarray(entry["points_normalized_xy"],float)*[w-1,h-1]
            if len(p)<4:continue
            # At most 64 centerline samples; actual tessellation independent of 4K.
            ar=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
            if ar[-1]<45:continue
            ts=np.linspace(0,ar[-1],min(64,max(6,int(ar[-1]/30))))
            p=np.column_stack([np.interp(ts,ar,p[:,i]) for i in (0,1)])
            ix=np.clip(np.rint(p[:,0]).astype(int),0,w-1);iy=np.clip(np.rint(p[:,1]).astype(int),0,h-1)
            good=(regions[iy,ix]==rid)&mask[iy,ix]&(confidence[iy,ix]>=20)
            if good.sum()<5:rejected+=1;continue
            # A single per-region relative-depth reference prevents an
            # arbitrary per-view offset being treated as physical depth.
            local=depth[iy,ix].astype(float)/65535.;med=float(np.median(local[good]))
            xmin=max(0,int(ix.min())-180);xmax=min(w,int(ix.max())+181)
            ymin=max(0,int(iy.min())-180);ymax=min(h,int(iy.max())+181)
            region=regions[ymin:ymax,xmin:xmax]==rid
            rd=cv2.distanceTransform(region.astype(np.uint8),cv2.DIST_L2,5)
            # Lift path along camera rays to prior shell or a cross-view
            # supported depth interval. NN depth modulation is bounded.
            xyzpath=[];radii=[];uvpath=[];valid=[]
            for i,(x,y) in enumerate(zip(ix,iy)):
                q=plane(v,reg(p[i]),pol);hit,no,_,_=hull.ray_cast(Vector(q+2*H*d),Vector(-d),4*H)
                skinhit,_,_,_=tree.ray_cast(Vector(q+2*H*d),Vector(-d),4*H)
                if hit is not None:
                    q=np.asarray(tuple(hit))+.0025*H*d
                else:
                    ax=int(np.argmax(abs(d)));vals=np.linspace(lo[ax],hi[ax],42)
                    test=np.repeat(q[None,:],len(vals),axis=0);test[:,ax]=vals
                    ok=supports(n,d,test)>=2
                    if skinhit is not None:ok&=((test-np.asarray(tuple(skinhit)))@d)>=.0025*H
                    choices=test[ok]
                    if len(choices):
                        rank=np.argsort(choices@d);k=int(np.clip(round((.30+.50*local[i])*(len(rank)-1)),0,len(rank)-1));q=choices[rank[k]]
                    else:good[i]=False
                q=q+np.clip((local[i]-med)*.022*H,-.006*H,.012*H)*d
                if good[i]:
                    good[i]=safe(q) and supports(n,d,q)[0]>=1
                theta=float(axis[y,x])*np.pi/65535.
                direction=np.array([math.cos(theta),math.sin(theta)])
                # Axial tangent is sign ambiguous: choose direction along
                # traced centerline, then derive source-plane side vector.
                tangent=p[min(i+1,len(p)-1)]-p[max(i-1,0)]
                if np.dot(tangent,direction)<0:direction=-direction
                side=np.array([-direction[1],direction[0]])
                world_scale=float(np.linalg.norm(plane(v,reg(p[i]+side),pol)-plane(v,reg(p[i]),pol)))
                width=float(min(foreground_dist[y,x]*.65,max(2.,rd[y-ymin,x-xmin]*.80),90.))
                radius=float(np.clip(width*world_scale,.0009*H,.020*H))
                xyzpath.append(q);radii.append(radius);uvpath.append((p[i],side,width));valid.append(bool(good[i]))
            # Do not connect across an occluded or rejected interval.
            idx=np.flatnonzero(valid);splits=np.split(idx,np.where(np.diff(idx)>1)[0]+1)
            for seq in splits:
                if len(seq)<5:continue
                center=np.array([xyzpath[i] for i in seq])
                if np.linalg.norm(np.diff(center,axis=0),axis=1).max()>.10*H:rejected+=1;continue
                if np.linalg.norm(np.diff(center,axis=0),axis=1).sum()<.015*H:continue
                verts=[];uvs=[];rings=6
                for j,i in enumerate(seq):
                    q=center[j];t=center[min(j+1,len(seq)-1)]-center[max(j-1,0)]
                    t=t/max(1e-9,np.linalg.norm(t));s=np.cross(t,d)
                    if np.linalg.norm(s)<.1:s=np.cross(t,np.array([0.,1.,0.]))
                    s=s/max(1e-9,np.linalg.norm(s));normal=np.cross(s,t)
                    radius=radii[i]*(.50+.50*math.sin(math.pi*(j+.5)/len(seq))**.4)
                    source,side,width=uvpath[i]
                    for k in range(rings):
                        angle=2*math.pi*k/rings
                        qv=q+s*(radius*math.cos(angle))+normal*(radius*.22*math.sin(angle))
                        if not safe(qv,.0008):qv=q
                        uv=source+side*width*.65*math.cos(angle)
                        px,py=np.clip(np.rint(uv).astype(int),[0,0],[w-1,h-1])
                        if not mask[py,px]:uv=source
                        verts.append(qv.tolist());uvs.append(((uv[0]+.5)/w,1-(uv[1]+.5)/h))
                ff=[]
                for j in range(len(seq)-1):
                    for k in range(rings):
                        f=(j*rings+k,j*rings+(k+1)%rings,(j+1)*rings+(k+1)%rings,(j+1)*rings+k)
                        q=np.array([verts[t] for t in f])
                        if np.linalg.norm(np.cross(q[1]-q[0],q[2]-q[0]))>1e-10:ff.append(f)
                ff += [tuple(range(rings-1,-1,-1)),tuple((len(seq)-1)*rings+k for k in range(rings))]
                if len(ff)<12:continue
                name="P459_guide_"+n+"_"+str(rid)+"_"+str(count)
                gm=bpy.data.meshes.new(name);gm.from_pydata(verts,[],ff);gm.validate();gm.update()
                ob=bpy.data.objects.new(name,gm);scene.collection.objects.link(ob)
                uv=gm.uv_layers.new(name="P458 source UV")
                for f in gm.polygons:
                    f.use_smooth=True
                    for l in f.loop_indices:uv.data[l].uv=uvs[gm.loops[l].vertex_index]
                gm.materials.append(mat)
                generated.append(ob);newrecords.append({"object":ob.name,"source":n,"region":"recognized_guide_lock","source_region_id":rid,"faces":len(gm.polygons),"uv_preserved":True,"root_identity_verified":False})
                count+=1;pts_total+=len(seq)
                if count>=24:break
            if count>=24:break
        report["views"][n]={"candidate_meshes":count,"centerline_samples":pts_total,"rejected_paths":rejected}
        write()
        del axis,confidence,depth,regions,foreground_dist,mask
    assert generated,"P458 recognition did not yield valid 3D guide geometry"
    # Trial genuine distinct guide objects, keeping the old continuous shell.
    # Do not replace unsupported regions or hide original geometry to inflate IoU.
    trial=base+generated
    report["geometry_candidate_executed"]=True;report["candidate_objects"]=len(generated);write()
    bpy.context.view_layer.update()
    candidate,pics=measure(trial,"candidate",True)
    montage(pics,"../p459/p459_candidate_review.jpg",cols=3,cell=640)
    objective=lambda a:.7*float(np.mean(list(a.values())))+.3*min(a.values())
    accepted=objective(candidate)>objective(baseline)+.0002 and all(candidate[n]>=baseline[n]-.006 for n in ORDER)
    if accepted:
        parts.extend(generated);records.extend(newrecords);selected=candidate
    else:
        for ob in generated:
            mesh=ob.data;bpy.data.objects.remove(ob,do_unlink=True)
            if mesh.users==0:bpy.data.meshes.remove(mesh)
        selected=baseline
    bpy.context.view_layer.update()
    final,pics=measure(list(parts),"selected",True)
    montage(pics,"../p459/p459_selected_review.jpg",cols=3,cell=640)
    report.update({"actual_render_comparison":True,"candidate_scores":candidate,"selected_scores":final,"candidate_accepted":bool(accepted),"selected_guide_objects":len(generated) if accepted else 0,"review_only":True,"quality_pass":min(final.values())>=.95,"hair_motion_verified":False})
    write();A["p459_recognition_guides"]=report;save()
    print("P459_GUIDES",json.dumps(report),flush=True)
