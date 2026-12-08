"""P448 isolated extraction trial. Keep P443 evaluated scalp projection;
no P444/P447 parametric groom, no face edits after reference, no export/publish."""
import math,json
import bpy
import numpy as np
from scipy import ndimage as ndi
from mathutils import Vector
from PIL import Image

def run(scene,skin,ref,tree,p,no,maps,combined,sources,O,A,montage,save):
    import cv2
    H=float(np.ptp(p[:,2]));z0=float(p[:,2].min())
    xc=float(np.median(p[:,0]));yc=float((np.quantile(p[:,1],.08)+np.quantile(p[:,1],.92))/2)
    order=("front","left90","right90","back","top","underside")
    best=np.full(len(p),-1.);owner=np.full(len(p),-1,int)
    for j,n in enumerate(order):
        q=maps[n];take=q["projected"]&(q["facing"]>best)
        owner[take]=j;best[take]=q["facing"][take]
    parts=[];records=[]
    def mesh_obj(name,verts,faces,colors,thick):
        me=bpy.data.meshes.new("P448_"+name)
        me.from_pydata(np.asarray(verts).tolist(),[],faces);me.update()
        attr=me.color_attributes.new(name="P443 isolated projection",type="FLOAT_COLOR",domain="POINT")
        col=np.clip(np.asarray(colors),0,1)
        lin=np.where(col<=.04045,col/12.92,((col+.055)/1.055)**2.4)
        attr.data.foreach_set("color",np.column_stack((lin,np.ones(len(col)))).astype(np.float32).ravel())
        me.color_attributes.active_color=attr
        mat=bpy.data.materials.new("P448 projected "+name);mat.use_nodes=True
        nodes=mat.node_tree.nodes;node=nodes.new("ShaderNodeVertexColor");node.layer_name=attr.name
        bs=nodes.get("Principled BSDF");mat.node_tree.links.new(node.outputs["Color"],bs.inputs["Base Color"])
        me.materials.append(mat)
        for f in me.polygons:f.use_smooth=True
        ob=bpy.data.objects.new("P448_hair_"+name,me);scene.collection.objects.link(ob)
        mod=ob.modifiers.new("Minimal thickness only","SOLIDIFY");mod.thickness=thick;mod.offset=1
        mod.use_even_offset=False;mod.use_rim=True
        parts.append(ob)
        return ob
    # Copy actual evaluated scalp faces. Choose one owner per face by
    # majority of already accepted vertices; never create a new scalp cap.
    # Split into provisional root/fringe/side/rear regions, then connected
    # patches; these are NOT a certified individual strand segmentation.
    groups={};selected=0
    for f in ref.data.polygons:
        ids=np.array(f.vertices,int);votes=owner[ids];good=votes>=0
        if good.sum()*2<len(ids) or not good.any():continue
        c=p[ids].mean(axis=0);z=(c[2]-z0)/H;x=(c[0]-xc)/H;y=(c[1]-yc)/H
        j=int(np.argmax(np.bincount(votes[good],minlength=6)))
        if z<.38:continue
        if y<-.025 and z<.74 and abs(x)<.085:continue
        side="L" if x<0 else "R"
        if z>=.83:region="crown_"+side
        elif y<-.045:region="fringe_"+side
        elif y>.045 and z<.68:region="rear_nape_"+side
        elif abs(x)>.12:region="side_braid_"+side
        else:region="rear_"+side
        groups.setdefault((region,j),[]).append(tuple(ids));selected+=1
    assert selected>100,"no projected faces selected"
    for (region,j),faces in sorted(groups.items()):
        # Topology-preserving split by connected face components.
        # Shared vertices retain the exact same original normal offset,
        # so boundaries do not expand or change silhouette independently.
        adj={}
        for i,f in enumerate(faces):
            for v in f:adj.setdefault(v,[]).append(i)
        remain=set(range(len(faces)));k=0
        while remain:
            stack=[remain.pop()];comp=[]
            while stack:
                i=stack.pop();comp.append(faces[i])
                for v in faces[i]:
                    for a in adj[v]:
                        if a in remain:remain.remove(a);stack.append(a)
            if len(comp)<4:continue
            ids=sorted(set(v for f in comp for v in f));index={v:i for i,v in enumerate(ids)}
            v=p[ids]+no[ids]*(.0015*H)
            # Same vertex colors as the combined P443 reference;
            # edge vertices outside the accepted mask use this face's
            # original calibrated projection, not skin or green.
            col=combined[ids].copy();bad=owner[ids]<0
            col[bad]=maps[order[j]]["color"][np.array(ids)[bad]]
            name=region+"_"+order[j]+"_%02d"%k
            mesh_obj(name,v,[tuple(index[i] for i in f) for f in comp],col,.0025*H)
            records.append({"name":name,"source_faces":len(comp),"source_vertices":len(ids),"surface_offset":.0015*H,"solidify":.0025*H})
            k+=1
    assert parts,"no extracted hair objects"
    # Only source foreground outside the scalp silhouette can become
    # additional hanging cards. No procedural braid / crown recreation.
    # Connect each eligible mask component to the nearest selected root;
    # reject broad or isolated fragments, do not manufacture missing depth.
    extra=[];rejected=[]
    for n in ("front","back"):
        _,v,d,m,rgb,pol=sources[n]
        xx=v["cx"]+v["h"]*(p@v["axis"]);yy=v["top"]+v["h"]*(1-p[:,2])
        xy=np.rint(np.column_stack((xx,yy))).astype(np.int32)
        scalp=np.zeros(m.shape,np.uint8)
        ref.data.calc_loop_triangles()
        for tri in ref.data.loop_triangles:cv2.fillConvexPoly(scalp,xy[list(tri.vertices)],1)
        outside=(m>.5)&~scalp.astype(bool)
        rowz=1-(np.arange(m.shape[0])-v["top"])/v["h"]
        outside &= ((rowz<z0+.72*H)&(rowz>z0-.12*H))[:,None]
        outside=ndi.binary_opening(outside,structure=np.ones((2,2),bool))
        lab,num=ndi.label(outside)
        sizes=np.bincount(lab.ravel());indices=np.argsort(sizes[1:])[::-1][:12]+1
        for label in indices:
            rows,cols=np.where(lab==label)
            if len(rows)<max(30,int(v["h"]**2*.00010)):continue
            a,b=int(rows.min()),int(rows.max())
            if b-a<.055*H*v["h"]:continue
            rr=np.arange(a,b+1,max(1,int(v["h"]*.004)))
            if rr[-1]!=b:rr=np.r_[rr,b]
            stations=[]
            for r in rr:
                c=np.where(lab[r]==label)[0]
                if len(c)<2:continue
                lo,hi=np.quantile(c,[.03,.97]);width=(hi-lo+1)/v["h"]
                if width>.085*H:continue
                stations.append((r,float(lo),float(hi)))
            if len(stations)<6:continue
            # Require continuous observed rows; don't connect across
            # gaps that would draw a diagonal strip over the face.
            st=np.array(stations)
            if np.max(np.diff(st[:,0]))>.035*H*v["h"]:
                rejected.append([n,int(label),"discontinuous source rows"]);continue
            u=(st[:,1]+st[:,2])/2;z=1-(st[:,0]-v["top"])/v["h"]
            axis=np.asarray(v["axis"]);x=(u-v["cx"])/v["h"]*axis[0]
            roots=np.flatnonzero(owner>=0)
            root_i=roots[np.argmin((p[roots,0]-x[0])**2+(p[roots,2]-z[0])**2)]
            root=p[root_i]+no[root_i]*.004*H
            if np.hypot(root[0]-x[0],root[2]-z[0])>.075*H:
                rejected.append([n,int(label),"no adjacent root"]);continue
            # Other side-view foreground constrains estimated depth.
            dep=[];valid=True
            side="left90" if x[0]>=xc else "right90"
            _,sv,sd,sm,srgb,spol=sources[side]
            for zz in z:
                row=int(round(sv["top"]+(1-zz)*sv["h"]))
                if not 0<=row<sm.shape[0]:valid=False;break
                pixels=np.flatnonzero(sm[row]>.5)
                if not len(pixels):valid=False;break
                sy=(pixels-sv["cx"])/sv["h"]*sv["axis"][1]
                # Closest plausible depth, not min/max of entire silhouette.
                target=dep[-1] if dep else root[1]
                y=float(sy[np.argmin(abs(sy-target))])
                dep.append(y)
            if not valid or abs(dep[0]-root[1])>.11*H:
                rejected.append([n,int(label),"side depth unsupported"]);continue
            dep=ndi.gaussian_filter1d(dep,1.2)
            # Blender native Bezier guide, control points follow measured
            # mask rows. Build narrow cross sections, retaining source colors.
            cu=bpy.data.curves.new("P448 free tip guide","CURVE");cu.dimensions="3D"
            sp=cu.splines.new("BEZIER");sp.bezier_points.add(len(st))
            for bp,co in zip(sp.bezier_points,np.vstack((root,np.column_stack((x,dep,z))))):
                bp.co=tuple(co);bp.handle_left_type="AUTO";bp.handle_right_type="AUTO"
            guide=bpy.data.objects.new("P448 guide "+n+" "+str(label),cu);scene.collection.objects.link(guide)
            guide.hide_render=True;guide.hide_set(True)
            vertices=[];colors=[];faces=[];C=9
            # Root edge follows the original surface instead of a floating card.
            for i,(r,l,h) in enumerate(st):
                for uu in np.linspace(l,h,C):
                    X=(uu-v["cx"])/v["h"]*axis[0]
                    pos=np.array([X,dep[i],z[i]])
                    hit,normal,_,_=tree.find_nearest(Vector(pos))
                    if hit is not None and (Vector(pos)-hit).dot(normal)<.003*H:
                        pos=np.array(hit+normal*.003*H)
                    vertices.append(pos)
                    colors.append(rgb[int(r),int(np.clip(round(uu),0,rgb.shape[1]-1))])
            # Attach a short root strip to the actual first observed row.
            rootrow=np.asarray(vertices[:C]);delta=root-rootrow.mean(axis=0)
            if np.linalg.norm(delta)<.09*H:
                vertices=list(rootrow+delta)+vertices;colors=colors[:C]+colors
            N=len(vertices)//C
            for i in range(N-1):
                for j in range(C-1):
                    k=i*C+j;f=(k,k+1,k+C+1,k+C);faces.append(f if n=="front" else f[::-1])
            name="free_"+n+"_"+str(label)
            mesh_obj(name,vertices,faces,colors,.0018*H)
            extra.append({"name":name,"source_rows":len(st),"side_depth_inferred":True,"root_distance":float(np.linalg.norm(delta))})
    # Actual Blender comparisons: same camera, same clay head as P443.
    # Preserve the existing skin object/materials; separate review copy.
    clay=ref.copy();clay.data=ref.data.copy();scene.collection.objects.link(clay)
    clay.name="P448 neutral review scalp"
    attr=clay.data.color_attributes.active_color
    neutral=np.tile([.66,.55,.48],(len(clay.data.vertices),1))
    lin=np.where(neutral<=.04045,neutral/12.92,((neutral+.055)/1.055)**2.4)
    attr.data.foreach_set("color",np.column_stack((lin,np.ones(len(lin)))).astype(np.float32).ravel())
    # Workbench material mode for real hair mask rendering with scalp occlusion.
    black=bpy.data.materials.new("P448 mask black");black.diffuse_color=(0,0,0,1)
    white=bpy.data.materials.new("P448 mask white");white.diffuse_color=(1,1,1,1)
    old={o:o.hide_render for o in scene.objects if o.type=="MESH"}
    cam=scene.camera;sh=scene.display.shading
    scene.render.engine="BLENDER_WORKBENCH";scene.render.resolution_x=scene.render.resolution_y=768;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="JPEG";scene.render.image_settings.quality=96
    sh.show_specular_highlight=False;sh.show_shadows=False;sh.show_cavity=False;sh.background_type="WORLD"
    scene.world.color=(.13,.13,.13);scene.view_settings.view_transform="Standard";cam.data.type="ORTHO";cam.data.ortho_scale=1.35
    c=Vector((0,0,.55));pics=[];hairpics=[];overlays=[];metrics={}
    def render(tag,n,objects,mask=False):
        d=Vector(tuple(sources[n][2]));cam.location=c+d*3
        cam.rotation_euler=((0,0,0) if d.z>0 else (math.pi,0,0)) if abs(d.z)>.99 else (-d).to_track_quat("-Z","Y").to_euler()
        for o in old:o.hide_render=o not in objects
        sh.color_type="MATERIAL" if mask else "VERTEX";sh.light="FLAT" if mask else "STUDIO"
        path=O/("p448_"+tag+"_"+n+".jpg")
        scene.render.filepath=str(path.resolve());bpy.ops.render.render(write_still=True)
        return Image.open(path).convert("RGB").copy()
    try:
        for n in order:
            before=Image.open(O/("p443_combined_"+n+".jpg")).convert("RGB").copy()
            after=render("assembly",n,[clay]+parts)
            only=render("hair_only",n,parts);hairpics.append((only,n))
            _,v,d,m,rgb,pol=sources[n];R=768;W=1.35
            # Registered source in EXACT review camera coordinates.
            u=(np.arange(R)+.5-R/2)*W/R
            U,V=np.meshgrid(u,-u)
            if pol:
                xx=v["cx"]+v["sx"]*U;yy=v["cy"]-v["sign"]*v["sy"]*(V*v["sign"])
            else:
                xx=v["cx"]+v["h"]*U;yy=v["top"]+v["h"]*(1-(.55+V))
            target=ndi.map_coordinates(m,[yy,xx],order=0,mode="constant",cval=0)>.5
            color=np.stack([ndi.map_coordinates(rgb[:,:,i],[yy,xx],order=1,mode="nearest") for i in range(3)],axis=2)
            color[~target]=.30
            source=Image.fromarray(np.uint8(np.clip(color*255,0,255)))
            pics.extend([(source,n+" registered source"),(before,n+" P443 baseline"),(after,n+" extracted + thickness")])
            materials={o:list(o.data.materials) for o in parts+[clay]}
            try:
                for o in materials:
                    o.data.materials.clear();o.data.materials.append(black if o==clay else white)
                image=render("visible_mask",n,[clay]+parts,True)
            finally:
                for o,ms in materials.items():
                    o.data.materials.clear()
                    for mat in ms:o.data.materials.append(mat)
            got=np.asarray(image).mean(axis=2)>170
            inter=(target&got);union=target|got
            metrics[n]={"visible_hair_mask_iou":float(inter.sum()/max(1,union.sum())),"source_pixels":int(target.sum()),"actual_pixels":int(got.sum())}
            ov=np.full((R,R,3),50,np.uint8);ov[inter]=(180,180,180);ov[target&~got]=(225,65,60);ov[got&~target]=(60,170,230)
            overlays.append((Image.fromarray(ov),n+" overlap / red missing / blue extra"))
        montage(pics,"p448_projection_comparison.jpg",cols=3,cell=640)
        montage(hairpics,"p448_hair_only_review.jpg",cols=3,cell=640)
        montage(overlays,"p448_overlap_review.jpg",cols=3,cell=640)
        # P448 textured review: use actual skin/eye/lip/ear materials with
        # original UVs and the unchanged extracted hair vertex-color shaders.
        # Workbench cannot display both modes at once. Render actual
        # materials in Eevee; no geometry, UV, skin or hair edit.
        face_objects=[o for o in old if o.type=="MESH" and
                      (o==skin or o.name.startswith("Character_")) and
                      not o.name.startswith("Character_hair_")]
        assert skin in face_objects and skin.data.uv_layers.active is not None
        texture_nodes=[n.image.name for mat in skin.data.materials if mat and mat.use_nodes
                       for n in mat.node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        assert texture_nodes,"skin has no image texture"
        saved_lights=[(o,o.hide_render) for o in scene.objects if o.type=="LIGHT"]
        for o,_ in saved_lights:o.hide_render=True
        lights=[]
        for name,power,size in (("key",160.,2.0),("fill",85.,2.5),("rim",65.,2.0)):
            ld=bpy.data.lights.new("P448 review "+name,"AREA")
            ld.energy=power;ld.shape="DISK";ld.size=size
            lo=bpy.data.objects.new(ld.name,ld);scene.collection.objects.link(lo);lights.append(lo)
        world=scene.world
        original_world=world
        review_world=bpy.data.worlds.new("P448 material review world")
        review_world.use_nodes=True
        review_world.node_tree.nodes.get("Background").inputs["Color"].default_value=(.18,.18,.18,1)
        review_world.node_tree.nodes.get("Background").inputs["Strength"].default_value=.5
        scene.world=review_world
        try:
            try:scene.render.engine="BLENDER_EEVEE_NEXT"
            except (TypeError,ValueError):scene.render.engine="BLENDER_EEVEE"
            if hasattr(scene,"eevee") and hasattr(scene.eevee,"taa_render_samples"):
                scene.eevee.taa_render_samples=16
            scene.render.film_transparent=False
            scene.view_settings.view_transform="Standard"
            for o in old:o.hide_render=o not in face_objects+parts
            textured=[]
            for n in order:
                d=Vector(tuple(sources[n][2]));cam.location=c+d*3
                cam.rotation_euler=((0,0,0) if d.z>0 else (math.pi,0,0)) if abs(d.z)>.99 else (-d).to_track_quat("-Z","Y").to_euler()
                rot=cam.rotation_euler.to_matrix()
                for light,offset in zip(lights,((-1.0,1.25,1.8),(1.3,.35,1.6),(.2,1.3,-1.5))):
                    light.location=c+rot@Vector(offset)
                    light.rotation_euler=(c-light.location).to_track_quat("-Z","Y").to_euler()
                path=O/("p448_textured_"+n+".jpg")
                scene.render.filepath=str(path.resolve());bpy.ops.render.render(write_still=True)
                textured.append((Image.open(path).convert("RGB").copy(),n+" actual skin + extracted hair"))
            montage(textured,"p448_textured_assembly_review.jpg",cols=3,cell=768)
            A["p448_textured_review"]={"engine":scene.render.engine,"skin_image_textures":texture_nodes,
                "face_objects":[o.name for o in face_objects],"hair_objects":len(parts),
                "hair_geometry_unchanged":True,"face_geometry_unchanged":True,"views":list(order)}
            save()
        finally:
            scene.world=original_world
            for o,h in saved_lights:o.hide_render=h
            for o in lights:bpy.data.objects.remove(o,do_unlink=True)

        A["p448"]={"method":"copy actual P443 selected scalp faces, connected anatomical patches, native Solidify, source-supported free tip cards","selected_source_faces":selected,"extracted_parts":records,"free_tips":extra,"rejected_tip_candidates":rejected,"six_view_metrics":metrics,"target_iou":.95,"all_six_pass":all(q["visible_hair_mask_iou"]>=.95 for q in metrics.values()),"individual_strand_segmentation_verified":False,"hidden_depth_inferred":True,"releaseApproved":False,"no_new_parametric_groom":True}
        save()
        print("P448_REVIEW="+json.dumps(A["p448"]),flush=True)
    finally:
        for o,hide in old.items():o.hide_render=hide
        clay.hide_render=True;clay.hide_set(True)
    # No game GLB, rig, face modification, or deployment in this isolated experiment.
