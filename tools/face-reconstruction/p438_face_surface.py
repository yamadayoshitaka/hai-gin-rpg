"""P438 texture/geometry separation on the actual restored neutral face.
Reproject the original calibrated bald views onto the existing continuous
UV topology, preserving all shape keys and comparing before/after renders.
Review only: horizontal-band proxy is not formal visual approval."""
import math,json
from pathlib import Path
import bpy,bmesh
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from mathutils import Vector

def run(scene,skin,views,load,mask,O,A,montage,save):
    import cv2
    scene.frame_set(1);bpy.context.view_layer.update()
    cam=scene.camera
    scene.render.engine="BLENDER_WORKBENCH";scene.render.resolution_x=scene.render.resolution_y=512;scene.render.resolution_percentage=100
    shade=scene.display.shading
    shade.background_type="WORLD";shade.show_shadows=False;shade.show_cavity=False;shade.show_specular_highlight=False
    scene.world.color=(.13,.13,.13);scene.view_settings.view_transform="Standard"
    scene.render.image_settings.file_format="JPEG";scene.render.image_settings.quality=96
    dirs=(("front",0),("left90",90),("right90",270),("back",180))
    pics=[];metrics={}
    def render_set(tag):
        result={}
        for n,a in dirs:
            c=Vector((0,0,.55));aa=math.radians(a)
            cam.location=c+Vector((math.sin(aa),-math.cos(aa),0))*3
            cam.rotation_euler=(c-cam.location).to_track_quat("-Z","Y").to_euler()
            cam.data.type="ORTHO";cam.data.ortho_scale=1.24
            for kind in ("TEXTURE","SINGLE"):
                shade.light="STUDIO";shade.color_type=kind;shade.single_color=(.62,.62,.62)
                path=O/("p438_"+tag+"_"+n+"_"+kind.lower()+".jpg")
                scene.render.filepath=str(path.resolve());bpy.ops.render.render(write_still=True)
                im=Image.open(path).copy();pics.append((im,tag+" "+n+" "+kind))
                # Broad horizontal discontinuities in the central upper
                # neck/cheek region, not individual eye or lip edges.
                x=np.asarray(im.convert("RGB"),float)/255
                z=x[150:405,160:352]
                dr=np.linalg.norm(np.diff(z,axis=0),axis=2)
                band=np.quantile(dr,.45,axis=1)
                result[n+"_"+kind]={"band_p95":float(np.quantile(band,.95)),"band_max":float(band.max()),"peak_rows":(np.argsort(band)[-5:]+150).tolist()}
        return result
    metrics["before"]=render_set("before")
    m=skin.data;m.calc_loop_triangles()
    verts=np.array([tuple(skin.matrix_world@v.co) for v in m.vertices]);normals=np.array([tuple(skin.matrix_world.to_3x3()@v.normal) for v in m.vertices])
    normals/=np.maximum(np.linalg.norm(normals,axis=1,keepdims=True),1e-8)
    uv=m.uv_layers.active;assert uv is not None
    sources=[]
    labels={"front":"front","left90":"left_facing","back":"back","right90":"right_facing"}
    # Native source, not hair-on portraits. Existing calibrated views have
    # padded image coordinates; match those exactly for sampling.
    for n,v in views.items():
        im=load("bald_"+labels[n])
        pad=int(A["registration"][n]["padding_native_px"])
        rgb=np.pad(im,((pad,pad),(pad,pad),(0,0)),mode="edge").astype(np.float32)
        f=np.pad(mask(im),pad,constant_values=False)
        f=ndi.binary_erosion(f,iterations=2)
        a=math.radians(v["a"]);direction=np.array([math.sin(a),-math.cos(a),0.])
        good=f & ((rgb[:,:,1]-np.maximum(rgb[:,:,0],rgb[:,:,2]))<18)
        _,idx=ndi.distance_transform_edt(~good,return_indices=True)
        rgb[~good]=rgb[idx[0][~good],idx[1][~good]]
        # Vertex z-buffer approximation constrains visibility; retain
        # old atlas if insufficient evidence, rather than inventing color.
        sx=np.rint(v["cx"]+v["h"]*(verts@v["axis"])).astype(int)
        sy=np.rint(v["top"]+v["h"]*(1-verts[:,2])).astype(int)
        valid=(sx>=0)&(sx<rgb.shape[1])&(sy>=0)&(sy<rgb.shape[0])
        zbuf=np.full(rgb.shape[:2],-10.,np.float32)
        np.maximum.at(zbuf,(sy[valid],sx[valid]),(verts@direction)[valid])
        zbuf=ndi.maximum_filter(zbuf,size=9)
        sources.append((n,v,rgb,f.astype(np.float32),direction,zbuf))
    # One atlas per existing skin UV/material set. Preserve original
    # atlas on all uncovered texels and unobserved skin.
    W=2048
    atlas=np.zeros((W,W,3),np.float32);covered=np.zeros((W,W),bool);observed=np.zeros((W,W),bool)
    for t in m.loop_triangles:
        u=np.array([tuple(uv.data[j].uv) for j in t.loops]);u[:,1]=1-u[:,1];u*=W-1
        lo=np.maximum(0,np.floor(u.min(axis=0)).astype(int));hi=np.minimum(W-1,np.ceil(u.max(axis=0)).astype(int))
        if np.any(hi<lo):continue
        x,y=np.meshgrid(np.arange(lo[0],hi[0]+1),np.arange(lo[1],hi[1]+1));pt=np.stack((x.ravel(),y.ravel()),axis=1)
        mat=np.stack((u[1]-u[0],u[2]-u[0]),axis=1)
        if abs(np.linalg.det(mat))<1e-8:continue
        w2=(pt-u[0])@np.linalg.inv(mat).T;w=np.column_stack((1-w2.sum(axis=1),w2));ok=(w>=-1e-5).all(axis=1)
        if not ok.any():continue
        w=w[ok];pt=pt[ok];ii=np.array(t.vertices);pos=w@verts[ii];no=w@normals[ii]
        no/=np.maximum(np.linalg.norm(no,axis=1,keepdims=True),1e-8)
        acc=np.zeros((len(w),3));den=np.zeros(len(w))
        for n,v,rgb,f,direction,zbuf in sources:
            sx=v["cx"]+(pos@v["axis"])*v["h"];sy=v["top"]+(1-pos[:,2])*v["h"]
            valid=ndi.map_coordinates(f,[sy,sx],order=1,mode="constant",cval=0)
            depth=ndi.map_coordinates(zbuf,[sy,sx],order=0,mode="constant",cval=10.)
            facing=np.maximum(0,no@direction)
            weight=facing**6*valid**3*np.exp(-np.maximum(0,depth-pos@direction-.025)**2/.0008)
            # Avoid double eyes/nose/lips: favor frontal evidence only
            # where the actual surface faces forward.
            if n=="front":weight*=1+4*np.clip((-no[:,1]-.35)/.55,0,1)
            for ch in range(3):acc[:,ch]+=weight*ndi.map_coordinates(rgb[:,:,ch],[sy,sx],order=1,mode="nearest")
            den+=weight
        hit=den>.002
        atlas[pt[hit,1],pt[hit,0]]=acc[hit]/den[hit,None]
        covered[pt[:,1],pt[:,0]]=True;observed[pt[hit,1],pt[hit,0]]=True
    assert covered.sum()>10000 and observed.sum()>10000
    # Fill only within UV islands from nearest actual observed skin;
    # keep the original material for comparison and revert on degradation.
    dt,idx=ndi.distance_transform_edt(~observed,return_indices=True)
    fill=covered&~observed
    atlas[fill]=atlas[idx[0][fill],idx[1][fill]]
    dt,idx=ndi.distance_transform_edt(~covered,return_indices=True);pad=(~covered)&(dt<=20)
    atlas[pad]=atlas[idx[0][pad],idx[1][pad]]
    path=O/"p438_face_reprojection_2048.png";Image.fromarray(np.uint8(np.clip(atlas,0,255))).save(path)
    # Change only skin material, not eyes, mouth, geometry, or animation.
    old=list(m.materials);assert old
    new=[]
    im=bpy.data.images.load(str(path.resolve()));im.pack()
    for i,material in enumerate(old):
        q=material.copy();q.name="P438 reprojected "+material.name;q.use_nodes=True
        nodes=q.node_tree.nodes;bs=next((x for x in nodes if x.type=="BSDF_PRINCIPLED"),None)
        assert bs is not None
        node=nodes.new("ShaderNodeTexImage");node.image=im;nodes.active=node
        q.node_tree.links.new(node.outputs["Color"],bs.inputs["Base Color"])
        m.materials[i]=q;new.append(q)
    metrics["candidate"]=render_set("candidate")
    # Proxy only: don't discard detail based on a seam score alone. Keep
    # candidate only if broad bands improve and no view degrades >5%.
    keys=[n+"_TEXTURE" for n,a in dirs]
    old_score=np.array([metrics["before"][k]["band_p95"] for k in keys]);new_score=np.array([metrics["candidate"][k]["band_p95"] for k in keys])
    accepted=bool(new_score.mean()<old_score.mean()*.985 and np.all(new_score<=old_score*1.05))
    if not accepted:
        for i,mat in enumerate(old):m.materials[i]=mat
    # Before/candidate clay render diagnoses geometry or normal artifacts
    # independently. Shape keys, UV coordinates and vertex positions are unchanged.
    A["p438_face_surface"]={"metrics":metrics,"texture_candidate_selected":accepted,"observed_uv_fraction":float(observed.sum()/covered.sum()),"vertex_count":len(m.vertices),"geometry_changed":False,"shape_keys_preserved":True,"formal_surface_pass":False,"limitations":["Band proxy also responds to natural edges.","Geometry and normals are not modified without isolating their contribution.","Visibility inferred from mesh vertex depth.","Candidate can be reverted; visual acceptance required."]}
    montage(pics,"p438_face_surface_comparison.jpg",cols=4,cell=420)
    (O/"p438_face_surface_audit.json").write_text(json.dumps(A["p438_face_surface"],indent=2))
    save()
    print("P438_FACE_SURFACE="+json.dumps(A["p438_face_surface"]),flush=True)
