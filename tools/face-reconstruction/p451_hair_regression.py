"""P451 local card repair and render-driven regression. Blender only.
Source-plane geometry, no new image generation or scalp texture projection.
"""
import math
import bpy
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from mathutils import Vector
from PIL import Image

def repair(scene,parts,records,sources,original_sources,head,tree,H,z0,mid,O,A,rgbmat,plane,coords,sample):
    v,d,m,rgb,pol=sources["front"]
    # Reconstruct each front hanging lock from measured contiguous row
    # intervals. Depth is constrained by side source and head clearance;
    # the two in-plane coordinates and UV come from the front image.
    rr,cc=np.where(m);h,w=m.shape
    zs=1-(np.arange(h)-v["top"])/v["h"]
    zstart=z0+.66*H
    step=max(1,int(v["h"]*.003))
    report=[];new=[]
    for sign,label in ((-1,"L"),(1,"R")):
        stations=[];prev=None;last=None
        for r in range(max(0,int(round(v["top"]+(1-zstart)*v["h"]))),min(h,int(rr.max())+1),step):
            row=m[r] & ((np.arange(w)-v["cx"])*sign>v["h"]*.035*H)
            b=np.flatnonzero(np.diff(np.r_[False,row,False].astype(np.int8)))
            intervals=[(int(a),int(b)-1) for a,b in zip(b[::2],b[1::2]) if b-a>=2]
            if not intervals:
                if last is not None and r-last>v["h"]*.035*H:break
                continue
            if prev is None:
                a,b=min(intervals,key=lambda ab:abs(np.mean(ab)-v["cx"]))
            else:
                a,b=min(intervals,key=lambda ab:abs(np.mean(ab)-prev))
                if abs(np.mean((a,b))-prev)>v["h"]*.06*H:break
            # At the root the neighboring braid can share the same run.
            # Limit to the inward lock rather than spanning its full width.
            cap=max(2,int(v["h"]*.065*H))
            if b-a>cap:
                if sign>0:b=a+cap
                else:a=b-cap
            prev=(a+b)/2;last=r;stations.append((r,a,b))
        if len(stations)<8 or stations[-1][0]-stations[0][0]<v["h"]*.12*H:
            report.append({"side":label,"status":"insufficient continuous evidence"});continue
        st=np.array(stations,float)
        st[:,1:]=ndi.gaussian_filter1d(st[:,1:],1.6,axis=0,mode="nearest")
        z=1-(st[:,0]-v["top"])/v["h"]
        center=(st[:,1]+st[:,2])/2
        side="left90" if sign>0 else "right90"
        sv,sd,sm,srgb,spol=sources[side]
        depth=[]
        for j,zz in enumerate(z):
            row=int(round(sv["top"]+(1-zz)*sv["h"]))
            if 0<=row<sm.shape[0]:
                px=np.flatnonzero(sm[row])
                vals=(px-sv["cx"])/sv["h"]*sv["axis"][1]
            else:vals=np.array([])
            # Frontmost hair run in the side source, not rear bun.
            cand=vals[vals<mid[1]+.03*H]
            if len(cand):
                target=depth[-1] if depth else float(np.quantile(cand,.15))
                depth.append(float(cand[np.argmin(abs(cand-target))]))
            else:depth.append(depth[-1] if depth else mid[1]-.18*H)
        depth=ndi.gaussian_filter1d(depth,2.,mode="nearest")
        C=9;vertices=[];uvs=[];quads=[]
        for j,(r,a,b) in enumerate(st):
            for k,u in enumerate(np.linspace(a,b,C)):
                co=plane(v,np.array([u]),np.array([r]),False)[0]
                f=2*k/(C-1)-1
                co[1]=depth[j]-.003*H*(1-f*f)
                hit,no,_,_=tree.ray_cast(Vector(co)+Vector((0,-3*H,0)),Vector((0,1,0)),6*H)
                if hit is not None:co[1]=min(co[1],hit.y-.007*H)
                vertices.append(tuple(co));uvs.append(((u+.5)/w,1-(r+.5)/h))
        for j in range(len(st)-1):
            for k in range(C-1):
                i=j*C+k;quad=(i,i+1,i+1+C,i+C)
                if np.cross(np.array(vertices[quad[1]])-vertices[quad[0]],np.array(vertices[quad[2]])-vertices[quad[0]])@d<0:quad=quad[::-1]
                quads.append(quad)
        name="P451_continuous_front_tendril_"+label
        me=bpy.data.meshes.new(name);me.from_pydata(vertices,[],quads);me.update()
        uv=me.uv_layers.new(name="Source-plane UV")
        for f in me.polygons:
            f.use_smooth=True
            for li in f.loop_indices:uv.data[li].uv=uvs[me.loops[li].vertex_index]
        me.materials.append(rgbmat("p451_tendril_"+label,rgb,m))
        ob=bpy.data.objects.new(name,me);scene.collection.objects.link(ob)
        mod=ob.modifiers.new("Thin curved card","SOLIDIFY");mod.thickness=.0018*H;mod.offset=0
        new.append(ob)
        # Remove only overlapping lower FRONT-source cards. Preserve rear,
        # crown, braid and upper roots. Side cards handled by local smoothing.
        for old in list(parts):
            rec=next((r for r in records if r.get("object")==old.name),{})
            if rec.get("source")!="front" or rec.get("region")!="free_front_"+label:continue
            old.hide_render=True;old.hide_set(True);parts.remove(old)
            records.remove(rec)
        records.append({"object":name,"source":"front","region":"continuous_tendril_"+label,"faces":len(quads),"independent_image_plane":True,"uv_preserved":True,"depth_inferred":True})
        report.append({"side":label,"status":"reconstructed","rows":len(st),"quads":len(quads)})
    parts.extend(new)
    # Reject crown debris whose projected footprint is unsupported in
    # multiple horizontal images; retain intentional ribbon and free tips.
    removed=[];smooth=[]
    for ob in list(parts):
        rec=next((r for r in records if r.get("object")==ob.name),{})
        if rec.get("region")=="ribbon":continue
        me=ob.data
        q=np.array([tuple(x.co) for x in me.vertices]);n=len(q)
        if n<4:continue
        support=np.zeros(n,int)
        for sn in ("front","back","left90","right90"):
            sv,sd,sm,srgb,spol=original_sources[sn]
            support+=sample(sv,ndi.binary_dilation(sm,iterations=2),q,spol)>.45
        crown=q[:,2]>z0+.85*H
        if crown.mean()>.65 and np.mean(support[crown]<2)>.50 and (len(me.polygons)<180 or np.ptp(q[:,2])<.025*H):
            removed.append({"object":ob.name,"faces":len(me.polygons),"reason":"unsupported crown scrap"})
            parts.remove(ob)
            if rec:records.remove(rec)
            bpy.data.objects.remove(ob,do_unlink=True);continue
        # Boundary-aware bounded Taubin smoothing, all card patches.
        # Retain UVs; keep displacements small and preserve roots.
        edgecount={};adj=[set() for _ in range(n)]
        for f in me.polygons:
            ids=list(f.vertices)
            for i,j in zip(ids,ids[1:]+ids[:1]):
                k=tuple(sorted((i,j)));edgecount[k]=edgecount.get(k,0)+1;adj[i].add(j);adj[j].add(i)
        boundary=np.zeros(n,bool)
        for (i,j),k in edgecount.items():
            if k==1:boundary[i]=boundary[j]=True
        original=q.copy()
        for _ in range(8):
            for strength in (.42,-.35):
                nxt=q.copy()
                for i,ns in enumerate(adj):
                    if not ns:continue
                    use=[j for j in ns if boundary[j]] if boundary[i] else list(ns)
                    if len(use)<2:continue
                    nxt[i]+=strength*(q[use].mean(axis=0)-q[i])
                delta=nxt-original;mag=np.linalg.norm(delta,axis=1)
                q=original+delta*np.minimum(1,.006*H/np.maximum(mag,1e-9))[:,None]
        for i,co in enumerate(q):
            hit,no,_,_=tree.find_nearest(Vector(co))
            if hit is not None and (Vector(co)-hit).dot(no)<.0015*H:q[i]=original[i]
        for a,b in zip(me.vertices,q):a.co=tuple(b)
        me.update()
        smooth.append({"object":ob.name,"boundary_vertices":int(boundary.sum()),"max_move":float(np.linalg.norm(q-original,axis=1).max())})
    A["p451_repair"]={"tendrils":report,"removed_crown_scraps":removed,"smoothed_parts":smooth,"head_surface_copied":False}
    print("P451_REPAIR",A["p451_repair"],flush=True)

def regress(scene,parts,faces,tree,H,sources,original_sources,bow,render,white,black,O,A,montage):
    # Render real visible hair masks in all six directions. Compare
    # candidate geometry against ORIGINAL source, never a cleaned target.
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
    mats={o:list(o.data.materials) for o in faces+parts}
    def measure(tag):
        scores={};masks={}
        try:
            for o,ms in mats.items():
                for i in range(len(ms)):o.data.materials[i]=white if o in parts else black
            scene.view_settings.exposure=0
            for n in order:
                got=np.asarray(render(n,tag,faces+parts,"MATERIAL")).mean(axis=2)>170
                tar=targets[n];scores[n]=float((got&tar).sum()/max(1,(got|tar).sum()))
                masks[n]=got
        finally:
            for o,ms in mats.items():
                for i,m in enumerate(ms):o.data.materials[i]=m
            scene.view_settings.exposure=-.35
        return scores,masks
    def project(n,q):
        d=np.asarray(sources[n][1])
        if abs(d[2])>.9:uu=q[:,0];vv=q[:,1]*d[2]
        else:uu=q[:,0]*(-d[1])+q[:,1]*d[0];vv=q[:,2]-.55
        return np.column_stack((R/2+uu*R/1.35,R/2-vv*R/1.35))
    def objective(s):return .65*np.mean(list(s.values()))+.35*min(s.values())
    base,masks=measure("regression_base");best=base;trials=[]
    # Use actual render false-positive/false-negative contours to calculate
    # bounded mesh displacements; retain only measured six-view improvement.
    for iteration in range(3):
        if min(best.values())>=.95:break
        old={o:np.array([tuple(v.co) for v in o.data.vertices]) for o in parts}
        for o,q in old.items():
            if "ribbon" in o.name:continue
            delta=np.zeros_like(q);weight=np.zeros(len(q))
            for n in order:
                tar=targets[n];got=masks[n]
                # Nearest source and current silhouette boundaries.
                tb=tar&~ndi.binary_erosion(tar);gb=got&~ndi.binary_erosion(got)
                if not tb.any() or not gb.any():continue
                _,idx=ndi.distance_transform_edt(~tb,return_indices=True)
                gdist=ndi.distance_transform_edt(~gb)
                pix=project(n,q)
                x=np.clip(np.rint(pix[:,0]).astype(int),0,R-1);y=np.clip(np.rint(pix[:,1]).astype(int),0,R-1)
                # Only adjust vertices near observed rendered contour.
                use=(gdist[y,x]<5)&(abs(idx[0,y,x]-y)+abs(idx[1,y,x]-x)>1)
                du=(idx[1,y,x]-pix[:,0])*1.35/R;dv=-(idx[0,y,x]-pix[:,1])*1.35/R
                d=np.asarray(sources[n][1])
                if abs(d[2])>.9:move=np.column_stack((du,dv*d[2],np.zeros(len(q))))
                else:move=np.column_stack((-d[1]*du,d[0]*du,dv))
                delta[use]+=move[use];weight[use]+=1
            delta/=np.maximum(weight,1)[:,None]
            mag=np.linalg.norm(delta,axis=1)
            delta*=np.minimum(.45,.006*H/np.maximum(mag,1e-9))[:,None]
            cand=q+delta
            for i,co in enumerate(cand):
                hit,no,_,_=tree.find_nearest(Vector(co))
                if hit is not None and (Vector(co)-hit).dot(no)<.002*H:cand[i]=q[i]
            for v,co in zip(o.data.vertices,cand):v.co=tuple(co)
            o.data.update()
        bpy.context.view_layer.update()
        scores,cm=measure("regression_try"+str(iteration))
        accepted=bool(objective(scores)>objective(best)+.0002 and all(scores[n]>=best[n]-.003 for n in order))
        trials.append({"iteration":iteration+1,"scores":scores,"accepted":accepted})
        if accepted:best=scores;masks=cm
        else:
            for o,q in old.items():
                for v,co in zip(o.data.vertices,q):v.co=tuple(co)
                o.data.update()
            bpy.context.view_layer.update()
    # Actual final assembly with source at 50% opacity only in source
    # foreground; never substitute an image-generated mockup.
    overlays=[]
    for n in order:
        actual=np.asarray(render(n,"final_transparent",faces+parts),dtype=float)/255.
        t=targets[n];c=colors[n]
        blend=actual.copy();blend[t]=.5*actual[t]+.5*c[t]
        overlays.append((Image.fromarray(np.uint8(np.clip(blend*255,0,255))),n+" original 50% + actual Blender"))
    montage(overlays,"p451_transparent_overlap_review.jpg",cols=3,cell=768)
    A["p451_regression"]={"before":base,"selected":best,"trials":trials,"threshold":.95,"all_six_pass":all(x>=.95 for x in best.values()),"actual_blender_masks":True,"source_overlay_opacity":.5}
    print("P451_REGRESSION",A["p451_regression"],flush=True)
