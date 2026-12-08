"""P449 independent image-plane trial.
No scalp face copying, no scalp hair color, no P444 parametric groom.
Registered image-plane XY and UV remain fixed; only depth is estimated.
Cross-view silhouette evidence is approximate, not strand-level ground truth.
"""
import bpy, math, json
import numpy as np
from scipy import ndimage as ndi
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image

def run(scene,skin,views,polar,projector,O,A,montage,save):
    scene.frame_set(1);bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get();ev=skin.evaluated_get(dg);me=ev.to_mesh()
    try:
        head=np.array([tuple(ev.matrix_world@v.co) for v in me.vertices])
        tree=BVHTree.FromPolygons([Vector(tuple(v)) for v in head],[tuple(f.vertices) for f in me.polygons])
    finally:ev.to_mesh_clear()
    H=float(np.ptp(head[:,2]));z0=float(head[:,2].min());assert H>.5
    mid=np.array([np.median(head[:,0]),(np.quantile(head[:,1],.05)+np.quantile(head[:,1],.95))/2,z0+.73*H])
    sources={n:(v,np.asarray(d,float),m>.5,rgb,pol) for n,v,d,m,rgb,pol in projector.sources}
    order=("front","left90","right90","back","top","underside")
    assert set(sources)==set(order)
    parts=[];records=[]
    def coords(v,q,pol):
        if pol:return v["cx"]+v["sx"]*q[:,0],v["cy"]-v["sign"]*v["sy"]*q[:,1]
        return v["cx"]+v["h"]*(q@v["axis"]),v["top"]+v["h"]*(1-q[:,2])
    def sample(v,m,q,pol):
        x,y=coords(v,q,pol)
        return ndi.map_coordinates(m.astype(np.float32),[y,x],order=1,mode="constant",cval=0)
    def plane(v,u,w,pol):
        if pol:return np.column_stack(((u-v["cx"])/v["sx"],(v["cy"]-w)/(v["sign"]*v["sy"]),np.zeros_like(u)))
        return ((u-v["cx"])/v["h"])[:,None]*v["axis"]+np.column_stack((np.zeros_like(u),np.zeros_like(u),1-(w-v["top"])/v["h"]))
    def rgbmat(n,rgb,mask):
        # Preserve registered source texels; extend edge colors only outside mask.
        good=mask & ((rgb[:,:,1]-np.maximum(rgb[:,:,0],rgb[:,:,2]))<.08)
        if not good.any():good=mask
        _,ix=ndi.distance_transform_edt(~good,return_indices=True)
        color=rgb.copy();color[~good]=color[ix[0][~good],ix[1][~good]]
        f=O/("p449_source_"+n+".png")
        Image.fromarray(np.uint8(np.clip(color*255,0,255))).save(f)
        im=bpy.data.images.load(str(f.resolve()));im.pack()
        mat=bpy.data.materials.new("P449 source plane "+n);mat.use_nodes=True
        nodes=mat.node_tree.nodes;bs=nodes.get("Principled BSDF")
        bs.inputs["Roughness"].default_value=.6
        t=nodes.new("ShaderNodeTexImage");t.image=im;t.extension="EXTEND"
        nodes.active=t;mat.node_tree.links.new(t.outputs["Color"],bs.inputs["Base Color"])
        return mat
    # Isolate the bow and clasp from rear source; preserve original source pixels.
    # Blue mask is registered already, gold clasp inferred in adjacent region.
    v,d,m,rgb,pol=sources["back"];raw=views["back"]["rgb"].astype(float)/255.
    blue=views["back"]["ribbon"]&views["back"]["mask"]
    rr,cc=np.where(blue);assert len(rr)>20,"ribbon missing"
    gold=(raw[:,:,0]>raw[:,:,2]+.12)&(raw[:,:,1]>raw[:,:,2]+.05)
    roi=np.zeros_like(blue);pad=max(3,round(.025*v["h"]))
    roi[max(0,rr.min()-pad):min(roi.shape[0],rr.max()+pad+1),max(0,cc.min()-pad):min(roi.shape[1],cc.max()+pad+1)]=True
    bow=ndi.binary_closing(blue|(gold&roi&views["back"]["mask"]),iterations=2)
    bow &= views["back"]["mask"]
    sources["back"]=(v,d,m&~bow,rgb,pol)
    # Row envelopes from independent horizontal source images. These
    # establish width/depth before any head clearance check.
    def bounds_at(axis,z):
        vals=[]
        for n in (("front","back") if axis==0 else ("left90","right90")):
            v,d,m,rgb,pol=sources[n]
            r=int(round(v["top"]+(1-z)*v["h"]))
            if not 0<=r<m.shape[0]:continue
            u=np.flatnonzero(m[r])
            if len(u)<3:continue
            x=(u-v["cx"])/v["h"]*v["axis"][axis]
            vals.append((float(x.min()),float(x.max())))
        if vals:return np.min([x[0] for x in vals]),np.max([x[1] for x in vals])
        return float(np.quantile(head[:,axis],.05)),float(np.quantile(head[:,axis],.95))
    zz=np.linspace(z0-.25*H,z0+1.25*H,400)
    env=np.array([[bounds_at(k,z) for z in zz] for k in (0,1)])
    env=ndi.gaussian_filter1d(env,3.,axis=1)
    def row_bounds(axis,z):
        return np.column_stack([np.interp(z,zz,env[axis,:,i]) for i in (0,1)])
    def depth_for(n,v,d,q,pol):
        # A curved independent sheet, using horizontal silhouettes to
        # infer an elliptical cross-section at each height.
        if not pol:
            axis=0 if abs(d[0])>.5 else 1;other=1-axis;sign=d[axis]
            b=row_bounds(axis,q[:,2]);a=row_bounds(other,q[:,2])
            center=a.mean(axis=1);radius=np.maximum(.025*H,np.ptp(a,axis=1)/2)
            f=np.clip((q[:,other]-center)/radius,-1,1)
            dep=b.mean(axis=1)+sign*np.maximum(.018*H,np.ptp(b,axis=1)/2)*np.sqrt(np.maximum(.02,1-f*f))
            q[:,axis]=dep
            # For free-hanging source strands, use observed depth runs
            # from the perpendicular silhouettes, not a scalp ray.
            sideviews=("left90","right90") if axis==1 else ("front","back")
            for i in np.flatnonzero(q[:,2]<z0+.65*H):
                candidates=[]
                for sn in sideviews:
                    sv,sd,sm,_,_=sources[sn]
                    r=int(round(sv["top"]+(1-q[i,2])*sv["h"]))
                    if not 0<=r<sm.shape[0]:continue
                    pixels=np.flatnonzero(sm[r])
                    if len(pixels):
                        dd=(pixels-sv["cx"])/sv["h"]*sv["axis"][axis]
                        candidates.append(float(dd[np.argmin(abs(dd-q[i,axis]))]))
                if candidates:q[i,axis]=float(np.mean(candidates))
        else:
            # Top image is its own horizontal plane. Estimate height from
            # source side/front upper contours, not from projected skin.
            levels=np.linspace(z0+.68*H,z0+1.22*H,70)
            best=np.full(len(q),z0+.72*H)
            for z in levels:
                test=q.copy();test[:,2]=z
                votes=np.zeros(len(q))
                for sn in ("front","back","left90","right90"):
                    sv,sd,sm,_,_=sources[sn];votes+=sample(sv,sm,test,False)>.35
                best[votes>=2]=z
            q[:,2]=best
        return q
    def clearance(q,d,gap=.006):
        # Only keep the card outside the head along its source-plane normal.
        # No vertex is relocated in the source plane; UV and XY remain fixed.
        adjusted=0
        for i,x in enumerate(q):
            co=Vector(tuple(x));direction=Vector(tuple(d))
            hit,no,_,_=tree.ray_cast(co+direction*3*H,-direction,6*H)
            if hit is None:continue
            shift=float((hit-co).dot(direction))+gap*H
            if shift>0:
                q[i]+=d*shift;adjusted+=1
        return adjusted
    def add_card(n,mask,rgb,owner_filter=True,bow_card=False):
        v,d,_,_,pol=sources[n]
        # A sampled 2D image plane, clipped by source foreground.
        # Grid density is based on native registered pixels, not scalp topology.
        h,w=mask.shape;step=max(2,round(min(h,w)/180))
        ys=np.arange(0,h,step);xs=np.arange(0,w,step)
        U,V=np.meshgrid(xs,ys);u=U.ravel();y=V.ravel()
        q=plane(v,u,y,pol)
        if bow_card:
            z=q[:,2];b=row_bounds(1,z);q[:,1]=b[:,1]+.018*H
        else:q=depth_for(n,v,d,q,pol)
        # Smooth depth on the image lattice; preserve planar position.
        axis=int(np.argmax(abs(d)))
        q[:,axis]=ndi.gaussian_filter(q[:,axis].reshape(U.shape),1.0).ravel()
        adjusted=clearance(q,d,.008 if bow_card else .005)
        # Partition only the independent cards, not the head surface.
        # A single dominant direction at each location avoids six duplicate
        # overlapping whole-hairstyle planes. Under-view is validation only.
        norm=q-mid
        if not pol:
            dominant=abs(norm[:,axis])>=.80*abs(norm[:,1-axis])
            # Top takes responsibility for the crown; narrow seam overlap.
            crown=q[:,2]>z0+.93*H
            dominant &= (~crown)|(abs(norm[:,axis])>.65*abs(norm[:,2]))
        else:
            dominant=(norm[:,2]>0)&(norm[:,2]>=.80*np.maximum(abs(norm[:,0]),abs(norm[:,1])))
        if not owner_filter:dominant[:]=True
        grid=mask[V,U]&dominant.reshape(U.shape)
        # Components / anatomical zones. This is provisional segmentation.
        # Avoid detached chroma specks and keep real narrow free tips.
        regions={}
        for i in range(len(ys)-1):
            for j in range(len(xs)-1):
                idx=np.array([i*len(xs)+j,i*len(xs)+j+1,(i+1)*len(xs)+j+1,(i+1)*len(xs)+j])
                votes=grid.ravel()[idx]
                if votes.sum()<3:continue
                # Mask at actual quad center also must be hair.
                cy=int((ys[i]+ys[i+1])//2);cx=int((xs[j]+xs[j+1])//2)
                if not mask[cy,cx]:continue
                c=q[idx].mean(axis=0)
                lr="L" if c[0]<mid[0] else "R"
                if bow_card:region="ribbon"
                elif pol:region="crown_"+lr
                elif c[2]<z0+.49*H:region=("free_front_" if n=="front" else "nape_bun_")+lr
                elif n=="front":region="fringe_"+lr
                elif n=="back":region="rear_"+lr
                else:region="side_braid_"+lr
                f=tuple(int(k) for k in idx)
                normal=np.cross(q[f[1]]-q[f[0]],q[f[2]]-q[f[0]])
                if normal@d<0:f=f[::-1]
                regions.setdefault(region,[]).append(f)
        mat=rgbmat(n+("_bow" if bow_card else ""),rgb,mask)
        for region,faces in regions.items():
            adj={}
            for i,f in enumerate(faces):
                for j in f:adj.setdefault(j,[]).append(i)
            remain=set(range(len(faces)));k=0
            while remain:
                stack=[remain.pop()];comp=[]
                while stack:
                    i=stack.pop();comp.append(faces[i])
                    for j in faces[i]:
                        for a in adj[j]:
                            if a in remain:remain.remove(a);stack.append(a)
                if len(comp)<5:continue
                ids=sorted({j for f in comp for j in f});lookup={j:i for i,j in enumerate(ids)}
                name="P449_hair_"+n+"_"+region+"_%02d"%k;k+=1
                me=bpy.data.meshes.new(name)
                me.from_pydata(q[ids].tolist(),[],[tuple(lookup[j] for j in f) for f in comp]);me.update()
                uv=me.uv_layers.new(name="Original source-plane UV")
                for f in me.polygons:
                    f.use_smooth=True
                    for li in f.loop_indices:
                        j=ids[me.loops[li].vertex_index]
                        uv.data[li].uv=((u[j]+.5)/w,1-(y[j]+.5)/h)
                me.materials.append(mat)
                ob=bpy.data.objects.new(name,me);scene.collection.objects.link(ob)
                sol=ob.modifiers.new("Minimal source-card thickness","SOLIDIFY")
                sol.thickness=(.0028 if bow_card else .0022)*H;sol.offset=1;sol.use_even_offset=False;sol.use_rim=True
                parts.append(ob)
                records.append({"object":name,"source":n,"region":region,"faces":len(comp),"independent_image_plane":True,"uv_preserved":True,"depth_inferred":True,"clearance_adjusted_grid_vertices":adjusted})
    for n in ("front","left90","right90","back","top"):
        v,d,m,rgb,pol=sources[n]
        add_card(n,m,rgb)
    add_card("back",bow,raw,False,True)
    assert parts,"no independent hair cards created"
    # Six-view actual Blender rendering. Workbench TEXTURE uses the
    # active image texture with studio lighting, no overexposed area lamps.
    faces=[o for o in scene.objects if o.type=="MESH" and (o==skin or o.name.startswith("Character_")) and not o.name.startswith("Character_hair_")]
    assert skin in faces
    images=[n.image.name for mat in skin.data.materials if mat and mat.use_nodes for n in mat.node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
    assert images,"skin image texture missing"
    old={o:o.hide_render for o in scene.objects if o.type=="MESH"}
    cam=scene.camera;c=Vector((0,0,.55));sh=scene.display.shading
    scene.render.engine="BLENDER_WORKBENCH";scene.render.resolution_x=scene.render.resolution_y=768;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="JPEG";scene.render.image_settings.quality=96
    scene.render.film_transparent=False;cam.data.type="ORTHO";cam.data.ortho_scale=1.35
    sh.background_type="WORLD";sh.show_shadows=False;sh.show_cavity=False;sh.show_specular_highlight=False
    scene.world.color=(.13,.13,.13)
    scene.view_settings.view_transform="Standard";scene.view_settings.exposure=-.35;scene.view_settings.gamma=1.
    black=bpy.data.materials.new("P449 mask black");black.diffuse_color=(0,0,0,1)
    white=bpy.data.materials.new("P449 mask white");white.diffuse_color=(1,1,1,1)
    def render(n,tag,objects,mode="TEXTURE"):
        d=Vector(tuple(sources[n][1]));cam.location=c+d*3
        cam.rotation_euler=((0,0,0) if d.z>0 else (math.pi,0,0)) if abs(d.z)>.99 else (-d).to_track_quat("-Z","Y").to_euler()
        for o in old:o.hide_render=o not in objects
        sh.color_type=mode;sh.light="FLAT" if mode=="MATERIAL" else "STUDIO"
        path=O/("p449_"+tag+"_"+n+".jpg");scene.render.filepath=str(path.resolve())
        bpy.ops.render.render(write_still=True)
        return Image.open(path).convert("RGB").copy()
    results=[];hair=[];overlays=[];compare=[];metrics={}
    try:
        for n in order:
            assembly=render(n,"textured",faces+parts);only=render(n,"hair",parts)
            results.append((assembly,n+" skin + independent cards"));hair.append((only,n))
            v,d,m,rgb,pol=sources[n]
            if n=="back":m=m|bow;rgb=raw
            R=768;u=(np.arange(R)+.5-R/2)*1.35/R;U,V=np.meshgrid(u,-u)
            if pol:
                xx=v["cx"]+v["sx"]*U;yy=v["cy"]-v["sy"]*V
            else:xx=v["cx"]+v["h"]*U;yy=v["top"]+v["h"]*(1-(.55+V))
            target=ndi.map_coordinates(m.astype(float),[yy,xx],order=0,mode="constant",cval=0)>.5
            color=np.stack([ndi.map_coordinates(rgb[:,:,i],[yy,xx],order=1,mode="nearest") for i in range(3)],axis=2)
            color[~target]=.30
            compare.extend([(Image.fromarray(np.uint8(np.clip(color*255,0,255))),n+" registered source"),(assembly,n+" actual model")])
            mats={o:list(o.data.materials) for o in faces+parts}
            # Preserve material indices; replace each slot, do not clear
            # existing UV/material assignments on the original skin.
            try:
                for ob,ms in mats.items():
                    for i in range(len(ms)):ob.data.materials[i]=white if ob in parts else black
                scene.view_settings.exposure=0
                actual=render(n,"mask",faces+parts,"MATERIAL")
            finally:
                for ob,ms in mats.items():
                    for i,mat in enumerate(ms):ob.data.materials[i]=mat
                scene.view_settings.exposure=-.35
            got=np.asarray(actual).mean(axis=2)>170
            inter=target&got;union=target|got
            arr=np.asarray(assembly)
            metrics[n]={"iou":float(inter.sum()/max(1,union.sum())),"source_pixels":int(target.sum()),"rendered_hair_pixels":int(got.sum()),"near_white_rgb_fraction":float((arr.min(axis=2)>=250).mean())}
            ov=np.full((R,R,3),50,np.uint8);ov[inter]=(180,180,180);ov[target&~got]=(225,65,60);ov[got&~target]=(60,170,230)
            overlays.append((Image.fromarray(ov),n+" red missing / blue extra"))
        montage(results,"p449_textured_assembly_review.jpg",cols=3,cell=768)
        montage(hair,"p449_hair_only_review.jpg",cols=3,cell=768)
        montage(compare,"p449_source_comparison_review.jpg",cols=2,cell=640)
        montage(overlays,"p449_overlap_review.jpg",cols=3,cell=640)
        A["p449"]={"method":"independent image-plane grids, original UV, cross-view depth estimation, Solidify","head_faces_copied":0,"head_used_only_for_reference_and_clearance":True,"skin_image_textures":images,"parts":records,"six_views":metrics,"all_six_pass":all(x["iou"]>=.95 for x in metrics.values()),"individual_strand_segmentation_verified":False,"underside_used_for_review_not_separate_card":True,"releaseApproved":False}
        save();print("P449_REVIEW="+json.dumps(A["p449"]),flush=True)
    finally:
        for o,h in old.items():o.hide_render=h
