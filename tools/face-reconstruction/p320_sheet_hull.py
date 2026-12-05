"""P314 four-view reconstruction executed within Blender.
A visual hull is an initial continuous surface, not concavity recovery or a rig.
No mirrored views, fabricated pose results, rejected-image recovery or donor meshes.
"""
import sys,json,hashlib,math
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Vector
from PIL import Image,ImageDraw
from scipy import ndimage as ndi
sys.path.insert(0,str(Path(__file__).resolve().parent))
from p314_hull_math import build_surface,mask as segment,STEP,SCALE,sdf
NAMES={k:[prefix+"_"+v for v in ("front","oblique_left","side_left","back","side_right","oblique_right")] for k,prefix in (("head","bald"),("hair","hair"))}
ANGLES=[0,45,90,180,270,315]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    manifest,out,src=map(Path,sys.argv[sys.argv.index("--")+1:]);out.mkdir(parents=True,exist_ok=True)
    audit={"schema":"P320","releaseApproved":False,"quality_pass":False,"status":"STARTED","blender_executed":True,"source_sha256":sha(src),"required_views":NAMES,"limitations":["visual hull only; concave eye and mouth anatomy unresolved","camera registration approximate unless manually calibrated","hair envelope is not a strand groom","no facial actions or final UV rig yet"]}
    def save():
        (out/"hull_audit.json").write_text(json.dumps(audit,indent=2));print("P314",json.dumps(audit),flush=True)
    save()
    m=json.loads(manifest.read_text());assert m["source_sha256"]==sha(src) and m["schema"]=="P320" and m["candidate_only"] is True
    audit["native_resolution_gate"]=m["native_resolution_gate"];audit["input_sheet_experiment"]=True
    missing=[];seen=set()
    for group in NAMES.values():
        for name in group:
            e=m["cells"].get(name,{})
            if not (e.get("path") and e.get("native_size") and e.get("angle_deg") in ANGLES):
                missing.append(name);continue
            p=manifest.parent/e["path"];assert p.parent==manifest.parent and sha(p)==e["sha256"]
            if e["sha256"] in seen:raise ValueError("duplicate view")
            seen.add(e["sha256"])
    audit["missing_views"]=missing
    if missing:
        audit["status"]="INPUT_HOLD";save();return 2
    # Strict, reversible review calibration. A person-specific neck cut and
    # orthographic center are explicit inputs; do not silently invent them.
    inputs={}
    audit["calibration_mode"]="reviewed masks where supplied; otherwise estimated crown alignment, not certified"
    for kind,group in NAMES.items():
        imgs=[];masks=[];cals=[]
        for name in group:
            e=m["cells"][name];p=manifest.parent/e["path"]
            im=np.asarray(Image.open(p).convert("RGB"));assert im.shape[:2]==(512,512)
            if e.get("mask_path") and e.get("calibration"):
                mp=manifest.parent/e["mask_path"];assert mp.parent==manifest.parent and sha(mp)==e["mask_sha256"]
                mask=np.asarray(Image.open(mp).convert("L"))>127;c=e["calibration"]
            else:
                # Approximate alignment for initial review only. The approved
                # cut is still required for production, not silently inferred.
                mask=segment(im)
                yy,xx=np.nonzero(mask);top=int(yy.min());bottom=int(yy.max())
                if top<8 or bottom>507:raise ValueError("clipped silhouette: "+name)
                band=mask[top+18:min(bottom,top+100)]
                bx=np.where(band)[1];cx=float(np.median(bx)) if len(bx) else float(np.median(xx))
                c={"cx":cx,"top":float(top),"pixels_per_unit":1.0,"neck_cut":-float(bottom-top)*.78,"estimated":True}
            assert mask.shape==(512,512) and 1000<mask.sum()<220000
            assert all(k in c for k in ("cx","top","pixels_per_unit","neck_cut"))
            Image.fromarray(mask.astype(np.uint8)*255).save(out/(name+"_mask.png"))
            assert 0<c["cx"]<512 and 0<=c["top"]<512 and .5<c["pixels_per_unit"]<2 and -490<c["neck_cut"]<-50
            imgs.append(im);masks.append(mask);cals.append(c)
        inputs[kind]=(imgs,masks,cals)
    # Common orthographic coordinate system: four view masks constrain every
    # grid sample. No rear skull guessed from a frontal facial mesh.
    x=np.arange(-260,261,STEP,dtype=np.float32);y=x.copy();z=np.arange(-490,45,STEP,dtype=np.float32)
    dims=(len(z),len(y),len(x))
    def field(masks,cals):
        result=np.full(dims,1e4,np.float32)
        for ang,mask,c in zip(ANGLES,masks,cals):
            t=math.radians(ang);f=c["pixels_per_unit"]
            u=c["cx"]+f*(math.cos(t)*x[None,:]+math.sin(t)*y[:,None])
            v=c["top"]-f*z[:,None,None]
            d=ndi.map_coordinates(sdf(mask),[np.broadcast_to(v,dims),np.broadcast_to(u,dims)],order=1,mode="constant",cval=-50,prefilter=False)/f
            np.minimum(result,d,out=result)
        return result
    hi,hm,hc=inputs["head"];gi,gm,gc=inputs["hair"]
    audit["calibration"]={"head":hc,"hair":gc};save()
    h=field(hm,hc);g=field(gm,gc)
    cut=float(np.median([c["neck_cut"] for c in hc]))
    h=np.minimum(h,z[:,None,None]-cut);g=np.minimum(g,z[:,None,None]-cut)
    g=np.minimum(g,-h-1.5)
    # Protect the frontal face aperture; constrain the hair volume using
    # reviewed skin-free hair masks if supplied, else keep envelope review only.
    hv,hf,hn=build_surface(h,x,y,z);gv,gf,gn=build_surface(g,x,y,z)
    def colors(v,n,ims,masks,cals):
        acc=np.zeros((len(v),3));ws=np.zeros(len(v))
        for ang,im,mask,c in zip(ANGLES,ims,masks,cals):
            t=math.radians(ang);f=c["pixels_per_unit"];right=np.array([math.cos(t),math.sin(t),0]);cam=np.array([math.sin(t),-math.cos(t),0])
            u=c["cx"]+f*(v@right);w=c["top"]-f*v[:,2];px=np.clip(np.rint(u).astype(int),0,511);py=np.clip(np.rint(w).astype(int),0,511)
            valid=(u>=0)&(u<512)&(w>=0)&(w<512)&mask[py,px]
            depth=v@cam;zb=np.full(512*512,-1e6);idx=py*512+px;np.maximum.at(zb,idx[valid],depth[valid]);zb=ndi.maximum_filter(zb.reshape(512,512),size=5)
            weight=np.maximum(n@cam,0)**5*valid*(depth>=zb[py,px]-6)
            color=np.stack([ndi.map_coordinates(im[:,:,j].astype(float),[w,u],order=1,mode="nearest") for j in range(3)],axis=1)
            acc+=weight[:,None]*color;ws+=weight
        good=ws>1e-8
        if not good.any():raise ValueError("no visible color samples")
        col=np.zeros_like(acc);col[good]=acc[good]/ws[good,None]
        from scipy.spatial import cKDTree
        col[~good]=col[good][cKDTree(v[good]).query(v[~good])[1]]
        return np.clip(col/255,0,1),float(good.mean())
    def projection_iou(v,f,masks,cals):
        result=[]
        for ang,mask,c in zip(ANGLES,masks,cals):
            t=math.radians(ang);q=c["pixels_per_unit"];u=c["cx"]+q*(v[:,0]*math.cos(t)+v[:,1]*math.sin(t));w=c["top"]-q*v[:,2]
            xy=np.rint(np.stack([u,w],axis=1)).astype(int);im=Image.new("1",(512,512));d=ImageDraw.Draw(im)
            for face in f:d.polygon([tuple(xy[i]) for i in face],fill=1)
            p=np.asarray(im,dtype=bool);reference=mask.copy();rows=np.arange(512);reference[rows>c["top"]-q*cut]=False
            union=np.count_nonzero(p|reference);inter=np.count_nonzero(p&reference)
            result.append({"angle":ang,"iou":float(inter/max(1,union)),"f1":float(2*inter/max(1,p.sum()+reference.sum()))})
        return result
    hc_rgb,hcover=colors(hv,hn,hi,hm,hc);gc_rgb,gcover=colors(gv,gn,gi,gm,gc)
    audit["head_projection"]=projection_iou(hv,hf,hm,hc)
    audit["full_projection"]=projection_iou(np.vstack([hv,gv]),np.vstack([hf,gf+len(hv)]),gm,gc)
    audit["direct_color_fraction"]={"head":hcover,"hair":gcover}
    audit["silhouette_90_gate_review_only"]=all(x["iou"]>=.90 and x["f1"]>=.90 for x in audit["head_projection"]+audit["full_projection"])
    save()
    bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
    def mesh(name,v,f,col):
        me=bpy.data.meshes.new(name);me.from_pydata(((v+np.array([0,0,-cut]))*SCALE).tolist(),[],f.tolist());me.update()
        bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bad=sum(not e.is_manifold for e in bm.edges);bm.to_mesh(me);bm.free()
        linear=np.where(col<=.04045,col/12.92,((col+.055)/1.055)**2.4)
        attr=me.color_attributes.new(name="SourceRGB",type="FLOAT_COLOR",domain="POINT");attr.data.foreach_set("color",np.c_[linear,np.ones(len(col))].astype(np.float32).ravel());me.color_attributes.active_color=attr
        mat=bpy.data.materials.new(name);mat.use_nodes=True;nodes=mat.node_tree.nodes;vc=nodes.new("ShaderNodeVertexColor");vc.layer_name=attr.name;mat.node_tree.links.new(vc.outputs["Color"],nodes["Principled BSDF"].inputs["Base Color"]);me.materials.append(mat)
        ob=bpy.data.objects.new(name,me);sc.collection.objects.link(ob)
        for f in me.polygons:f.use_smooth=True
        audit[name]={"vertices":len(me.vertices),"faces":len(me.polygons),"nonmanifold_edges":bad};return ob
    head=mesh("FourViewHead",hv,hf,hc_rgb);hair=mesh("FourViewHairEnvelope",gv,gf,gc_rgb)
    sc.render.engine="BLENDER_WORKBENCH";sc.render.resolution_x=512;sc.render.resolution_y=512;sc.render.resolution_percentage=100;sc.render.image_settings.file_format="JPEG"
    sc.world=bpy.data.worlds.new("Review");sc.world.color=(.12,.12,.12);sc.view_settings.view_transform="Standard"
    sh=sc.display.shading;sh.background_type="WORLD";sh.show_shadows=False
    bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.type="ORTHO";sc.camera=cam
    pts=np.vstack([hv,gv])*SCALE+np.array([0,0,-cut*SCALE]);lo=pts.min(0);hi=pts.max(0);center=Vector((lo+hi)*.5);cam.data.ortho_scale=float(max(hi-lo)*1.15)
    sheet=Image.new("RGB",(3072,1024),(32,32,32));draw=ImageDraw.Draw(sheet)
    for row in range(2):
        hair.hide_render=row==0;sh.light="STUDIO" if row==0 else "FLAT";sh.color_type="SINGLE" if row==0 else "VERTEX";sh.single_color=(.68,.65,.61)
        for i,ang in enumerate(ANGLES):
            t=math.radians(ang);cam.location=center+Vector((math.sin(t),-math.cos(t),0))*1.5;cam.rotation_euler=(center-cam.location).to_track_quat("-Z","Y").to_euler()
            p=out/("fourview_%d_%d.jpg"%(row,ang));sc.render.filepath=str(p);bpy.ops.render.render(write_still=True)
            sheet.paste(Image.open(p),(i*512,row*512));draw.text((i*512+10,row*512+10),str(ang)+" deg "+("clay" if row==0 else "color envelope"),fill="white");sheet.save(out/"four_view_review.jpg",quality=94)
    hair.hide_render=False
    from p320_pose_trial import apply as apply_pose_trial
    apply_pose_trial(head,hv,hn,hc[0],cut,m,manifest.parent,out,sc,cam,center,audit,save)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/"four_view_INCOMPLETE.blend"));bpy.ops.object.select_all(action="DESELECT");head.select_set(True);hair.select_set(True);bpy.context.view_layer.objects.active=head
    glb=out/"four_view_INCOMPLETE.glb";bpy.ops.export_scene.gltf(filepath=str(glb),export_format="GLB",use_selection=True)
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(glb));assert sum(o.type=="MESH" for o in bpy.context.scene.objects)>=2
    audit.update(status="P320_INITIAL_HULL_REVIEW_ONLY",glb_reimported=True,glb_sha256=sha(glb),rendered_jpg_count=12);save();return 0
if __name__=="__main__":sys.exit(main())
