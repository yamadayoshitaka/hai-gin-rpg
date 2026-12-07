"""P402 diagnostic: reconstruct global 3D hair visual hull from registered
original views and the retained bald head, then partition in world space.
No prior hair vertex coordinates are used. Not a release candidate."""
import bpy,math,os,json,runpy,hashlib,tempfile,subprocess,traceback
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
from skimage.measure import marching_cubes
from PIL import Image,ImageDraw,ImageOps
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path("work/p402");O.mkdir(parents=True,exist_ok=True)
S=Path("work/p386");N=Path("work/p360/native")
A={"status":"in_progress","releaseApproved":False,"purpose":"global hair volume then part partition; diagnostic only"}
def save(): (O/"audit.json").write_text(json.dumps(A,indent=2,allow_nan=False))
def montage(items,name,cols=4,cell=300):
    im=Image.new("RGB",(cols*cell,math.ceil(len(items)/cols)*(cell+24)),(29,29,32));d=ImageDraw.Draw(im)
    for i,(p,label) in enumerate(items):
        p=ImageOps.contain(p.convert("RGB"),(cell-4,cell-4));x=i%cols*cell;y=i//cols*(cell+24)
        im.paste(p,(x+(cell-p.width)//2,y+(cell-p.height)//2));d.text((x+4,y+cell+3),label,fill="white")
    im.save(O/name,quality=94)
def material(name,rgb):
    m=bpy.data.materials.new(name);m.diffuse_color=(*rgb,1);m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF");p.inputs["Base Color"].default_value=(*rgb,1);p.inputs["Roughness"].default_value=.65
    return m
def mesh_volume(name,vol,origin,step,mat):
    # Smooth the binary partition as a 3D field, not the original hair.
    field=ndi.gaussian_filter(np.pad(vol.astype(np.float32),1),.65)
    if field.max()<.45:return None
    v,f,_,_=marching_cubes(field,.45,spacing=(step,step,step),allow_degenerate=False)
    v+=origin-step
    me=bpy.data.meshes.new(name);me.from_pydata(v.tolist(),[],f.tolist());me.update()
    import bmesh
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
    ob=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(ob);me.materials.append(mat)
    for p in me.polygons:p.use_smooth=True
    return ob
def main():
    pre=json.loads(Path("work/p397_input/input_audit.json").read_text())
    srcpath=Path(os.environ["FACE_SHEET"]);assert hashlib.sha256(srcpath.read_bytes()).hexdigest()==pre["sha256"]
    src=runpy.run_path("tools/face-reconstruction/p372_common_input.py")
    bpy.ops.wm.open_mainfile(filepath=str((S/"complete_candidate_INCOMPLETE.blend").resolve()))
    scene=bpy.context.scene;cam=scene.camera
    skin=bpy.data.objects["Character_skin_continuous"]
    old=[o for o in scene.objects if o.type=="MESH" and o.name.startswith("Character_hair_")]
    assert old and skin
    # No old hair mesh is sampled or copied. Keep the original checkpoint
    # untouched on disk, remove only its hair from the diagnostic scene.
    for o in old:bpy.data.objects.remove(o,do_unlink=True)
    for o in scene.objects:
        if o.type=="MESH":
            o.hide_render=False
            if o.animation_data:o.animation_data.action=None
            if o.data.shape_keys:
                if o.data.shape_keys.animation_data:o.data.shape_keys.animation_data.action=None
                for k in list(o.data.shape_keys.key_blocks)[1:]:k.value=0.
    scene.frame_set(1);bpy.context.view_layer.update()
    views={}
    for n,a in src["ANGLES"].items():
        q=src["prepare"](Image.open(N/("bald_"+n+".png")),"bald")
        views[n]={"q":q,"a":a,"h":q["bottom"]-q["top"],"cx":float(np.median(q["center"][145:365]))}
    registration=json.loads((S/"p397_registration.json").read_text())
    measures=json.loads((S/"p399_feature_measurements.json").read_text())
    helper=runpy.run_path("tools/face-reconstruction/p400_hair_regrow.py")
    refs={};bald={};regions={};ear={};whole={}
    for n,v in views.items():
        hd=registration[n];k=1.24*v["h"]/512;sc=hd["scale"];ox,oy=hd["offset"]
        af=(k/sc,0,(v["cx"]-k*256-ox)/sc,0,k/sc,(v["q"]["top"]+v["h"]/2-k*256-oy)/sc)
        refs[n]=np.asarray(Image.open(S/("p399_clean_"+n+".png")).convert("L").transform((512,512),Image.Transform.AFFINE,af,Image.Resampling.NEAREST))>127
        bf=(k,0,v["cx"]-k*256,0,k,v["q"]["top"]+v["h"]/2-k*256)
        bald[n]=np.asarray(Image.fromarray(v["q"]["mask"].astype(np.uint8)*255).transform((512,512),Image.Transform.AFFINE,bf,Image.Resampling.NEAREST))>127
        regions[n]={label:helper["source_mask"](rec,v,hd) for label,rec in measures.get(n,{}).items()}
        if n in ("left90","right90"):
            ear[n]=np.asarray(Image.open(S/("p398_ear_"+n+"_exposed.png")).convert("L").transform((512,512),Image.Transform.AFFINE,bf,Image.Resampling.NEAREST))>0
        ribbon=regions[n].get("ribbon",np.zeros((512,512),bool))
        whole[n]=ndi.binary_dilation(ndi.binary_fill_holes(bald[n]|refs[n]|ribbon),iterations=3)
    A["source_sha256"]=pre["sha256"];A["observed_views"]=list(views);A["inferred_views"]="all intervening azimuths and vertical elevations including top and bottom"
    A["regional_source_pixels"]={n:{k:int(m.sum()) for k,m in d.items()} for n,d in regions.items()}
    A["old_hair_geometry_used"]=False;save()
    # Cartesian voxel grid: one common volume for every later part.
    W=np.array([tuple(skin.matrix_world@v.co) for v in skin.data.vertices])
    tree=BVHTree.FromPolygons([Vector(v) for v in W],[tuple(p.vertices) for p in skin.data.polygons],all_triangles=False)
    htop=float(W[:,2].max());origin=np.array([-.46,-.46,-.12]);step=.006
    shape=(155,155,208)
    X=origin[0]+np.arange(shape[0],dtype=np.float32)*step
    Y=origin[1]+np.arange(shape[1],dtype=np.float32)*step
    Z=origin[2]+np.arange(shape[2],dtype=np.float32)*step
    x,y,z=np.meshgrid(X,Y,Z,indexing="ij",sparse=True)
    hull=np.ones(shape,bool)
    for n,v in views.items():
        a=math.radians(v["a"]);u=np.rint(256+(x*math.cos(a)+y*math.sin(a))*512/1.24).astype(int);vv=np.rint(256+(.5-z)*512/1.24).astype(int)
        u=np.clip(u,0,511);vv=np.clip(vv,0,511)
        hull&=whole[n][u*0+vv,u+vv*0]
    # Fill the actual head cross-section using opposite ray hits, rather
    # than subtracting an unrelated ellipsoid or the old hair.
    solid=np.zeros(shape,bool)
    for j,yy in enumerate(Y):
        for k,zz in enumerate(Z):
            if not hull[:,j,k].any():continue
            left,_,_,_=tree.ray_cast(Vector((-2,float(yy),float(zz))),Vector((1,0,0)),4)
            right,_,_,_=tree.ray_cast(Vector((2,float(yy),float(zz))),Vector((-1,0,0)),4)
            if left is not None and right is not None and left.x<=right.x:
                solid[:,j,k]=(X>=left.x-.001)&(X<=right.x+.001)
    # Derive hair-support evidence only near the outward-facing hull.
    ids=np.argwhere(hull);P=origin+ids*step
    vis={};proj={};hair_vote=np.zeros(len(ids),np.float32);ribbon_vote=np.zeros(len(ids),np.float32)
    for n,v in views.items():
        a=math.radians(v["a"]);ax=np.array([math.cos(a),math.sin(a),0.]);dr=np.array([math.sin(a),-math.cos(a),0.])
        u=np.clip(np.rint(256+(P@ax)*512/1.24).astype(int),0,511);vv=np.clip(np.rint(256+(.5-P[:,2])*512/1.24).astype(int),0,511)
        dep=P@dr;depth=np.full(512*512,-10.,np.float32);flat=vv*512+u
        np.maximum.at(depth,flat,dep)
        depth=ndi.maximum_filter(depth.reshape(512,512),size=5)
        # Visible surface evidence, soft for occluded interior. Vertical
        # depth is the common grid, not five independently placed sheets.
        gap=np.maximum(0,depth[vv,u]-dep);w=np.exp(-gap/.095).astype(np.float32)
        vis[n]=w;proj[n]=(vv,u)
        hair_vote=np.maximum(hair_vote,w*refs[n][vv,u])
        ribbon_vote=np.maximum(ribbon_vote,w*regions[n].get("ribbon",np.zeros((512,512),bool))[vv,u])
    ext=~solid[tuple(ids.T)]
    supported=(hair_vote>.20)|(ribbon_vote>.24)
    # Remove volume with no observed hair support; retain measured exterior
    # plus a thin interface for coherent scalp contact.
    use=ext&supported
    vol=np.zeros(shape,bool);vol[tuple(ids[use].T)]=True
    vol=ndi.binary_closing(vol,iterations=2)&hull
    vol&=~solid
    labs,num=ndi.label(vol);cnt=np.bincount(labs.ravel());cnt[0]=0
    keep=np.flatnonzero(cnt>=24);vol=np.isin(labs,keep)
    assert vol.sum()>2000,("insufficient global hair volume",int(vol.sum()))
    A["global_volume"]={"grid_shape":list(shape),"voxel_step_head_units":step,"hair_voxels":int(vol.sum()),"skin_voxels":int(solid.sum()),"method":"intersect registered full-head silhouettes, actual skin cross-section subtraction, depth-weighted hair evidence","hidden_depth_inferred":True}
    global_ob=mesh_volume("P402_global_hair_envelope",vol,origin,step,material("P402 global estimate",(.30,.32,.36)))
    assert global_ob is not None
    save()
    # Part labels use the SAME volume and source registration. Votes come
    # from positively observed regional masks, not fixed screen cut lines.
    part_ids=np.argwhere(vol);Q=origin+part_ids*step
    names=["fringe_center","fringe_left","fringe_right","sideburn_left","sideburn_right","side_left","side_right","rear_hair","nape","braid_left","braid_right","bun","ribbon"]
    colors=[(.96,.56,.20),(.98,.70,.25),(.92,.40,.16),(.25,.72,.95),(.12,.50,.85),(.35,.82,.62),(.18,.65,.38),(.58,.47,.89),(.74,.52,.93),(.97,.75,.35),(.91,.61,.32),(.72,.34,.78),(.14,.25,.78)]
    scores=np.zeros((len(names),len(Q)),np.float32)
    # fallback only for uncovered crown/back; part-specific regions still
    # need actual mask evidence to create a labeled part.
    left=Q[:,0]<0;posterior=Q[:,1]>0
    scores[names.index("rear_hair")]=.10+.10*posterior
    scores[names.index("side_left")]=.08+.08*left
    scores[names.index("side_right")]=.08+.08*(~left)
    for n,v in views.items():
        a=math.radians(v["a"]);ax=np.array([math.cos(a),math.sin(a),0.]);dr=np.array([math.sin(a),-math.cos(a),0.])
        u=np.clip(np.rint(256+(Q@ax)*512/1.24).astype(int),0,511);vv=np.clip(np.rint(256+(.5-Q[:,2])*512/1.24).astype(int),0,511)
        dep=Q@dr;depth=np.full(512*512,-10.,np.float32);flat=vv*512+u;np.maximum.at(depth,flat,dep)
        depth=ndi.maximum_filter(depth.reshape(512,512),size=5);gap=np.maximum(0,depth[vv,u]-dep)
        w=np.exp(-gap/.075).astype(np.float32)
        for lab,m in regions[n].items():
            if not m.any():continue
            # Measured mask support with a small boundary tolerance.
            d=ndi.distance_transform_edt(~m);support=np.exp(-.5*(d[vv,u]/2.3)**2)*w
            if lab.startswith("fringe_") and n=="front":
                # Center is a subpartition of the observed bilateral fringe.
                for part,gate in (("fringe_center",abs(Q[:,0])<.075),("fringe_left",Q[:,0]<=-.04),("fringe_right",Q[:,0]>=.04)):
                    i=names.index(part);scores[i]+=1.7*support*gate*(Q[:,1]<.035)
            elif lab.startswith("sideburn_"):
                if n=="front":
                    for part,gate in (("sideburn_left",left),("sideburn_right",~left)):
                        scores[names.index(part)]+=1.8*support*gate*(Q[:,1]<.10)
                elif n=="back":
                    for part,gate in (("side_left",left),("side_right",~left)):
                        scores[names.index(part)]+=1.35*support*gate
            elif lab=="ear_cover":
                part="side_left" if n=="right90" else "side_right" if n=="left90" else None
                if part:scores[names.index(part)]+=1.5*support
            elif lab=="crown":
                scores[names.index("rear_hair")]+=.40*support
            elif lab=="nape":
                scores[names.index("nape")]+=1.9*support*posterior
            elif lab=="braid":
                part="braid_left" if n=="right90" else "braid_right" if n=="left90" else None
                if part:scores[names.index(part)]+=2.5*support
            elif lab=="bun":
                scores[names.index("bun")]+=3.1*support*posterior
            elif lab=="ribbon":
                scores[names.index("ribbon")]+=5.0*support*posterior
    label_grid=np.zeros(shape,np.int16);label_grid[tuple(part_ids.T)]=np.argmax(scores,axis=0)+1
    # Coherent label neighborhoods; small fragments merge into nearby
    # supported parts, without inventing missing ribbon/braid evidence.
    for i,name in enumerate(names,1):
        mask=label_grid==i;lab,num=ndi.label(mask);count=np.bincount(lab.ravel());count[0]=0
        small=mask&~np.isin(lab,np.flatnonzero(count>=16))
        label_grid[small]=0
    missing=vol&(label_grid==0)
    if missing.any():
        nearest=ndi.distance_transform_edt(label_grid==0,return_distances=False,return_indices=True)
        label_grid[missing]=label_grid[tuple(nearest[:,missing])]
    # P402: smooth the assembled union before splitting. Independent
    # voxel shells had incompatible normals and stair-stepped boundaries.
    # Keep their labels as semantic constraints, not separate surfaces.
    raw_labels=label_grid.copy()
    raw_vol=vol.copy()
    before=global_ob
    before.name="P402_before_assembly"
    before.data.materials.clear()
    neutral_mat=material("P402 before neutral hair",(.30,.32,.36))
    before.data.materials.append(neutral_mat)
    # Round polyhedral intersections in both horizontal and vertical
    # directions using a continuous signed-distance field. Thin hanging
    # parts use a lower radius to avoid erasing their measured tips.
    dist=ndi.distance_transform_edt(raw_vol)-ndi.distance_transform_edt(~raw_vol)
    coarse=ndi.gaussian_filter(dist.astype(np.float32),3.2)
    detail=ndi.gaussian_filter(dist.astype(np.float32),1.2)
    thin_ids=[names.index(n)+1 for n in ("fringe_center","fringe_left","fringe_right","sideburn_left","sideburn_right","braid_left","braid_right","ribbon")]
    nearest=ndi.distance_transform_edt(raw_labels==0,return_distances=False,return_indices=True)
    nearest_label=raw_labels[tuple(nearest)]
    thin=ndi.gaussian_filter(np.isin(nearest_label,thin_ids).astype(np.float32),2.0)
    field=coarse*(1-thin)+detail*thin
    # Keep source-scalp clearance, but smooth the scalp SDF too to avoid
    # imprinting voxel steps on visible surfaces.
    skin_sd=ndi.distance_transform_edt(~solid)-ndi.distance_transform_edt(solid)
    skin_sd=ndi.gaussian_filter(skin_sd.astype(np.float32),1.0)
    field=np.minimum(field+.25,skin_sd+.20)
    # Preserve the original silhouette within a bounded 3-voxel envelope.
    field=np.minimum(field,dist+3.0)
    smooth_vol=field>0
    assert smooth_vol.sum()>.60*raw_vol.sum(),("excessive shrinkage",int(smooth_vol.sum()),int(raw_vol.sum()))
    v,f,_,_=marching_cubes(np.pad(field,1,constant_values=-8.),0.,spacing=(step,step,step),allow_degenerate=False)
    v=v+origin-step
    # One single shared mesh; Taubin smoothing suppresses horizontal
    # stair-step facets without the shrinkage of Laplacian smoothing.
    edges=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]],axis=0)
    edges=np.unique(np.sort(edges,axis=1),axis=0)
    a,b=np.concatenate([edges,edges[:,::-1]],axis=0).T
    deg=np.maximum(1,np.bincount(a,minlength=len(v)))[:,None]
    base=v.copy()
    for _ in range(12):
        for k in (.48,-.50):
            avg=np.zeros_like(v);np.add.at(avg,a,v[b])
            v+=k*(avg/deg-v)
        d=v-base;v=base+d*np.minimum(1.,.014/np.maximum(1e-9,np.linalg.norm(d,axis=1)))[:,None]
    # Final assembled surface labels: smooth neighborhood probabilities
    # across part boundaries, but assign each face only once. No independent
    # remeshing or displacement after separation.
    fc=v[f].mean(axis=1);idx=np.clip(np.rint((fc-origin)/step).astype(int),0,np.array(shape)-1)
    face_score=[]
    for i,name in enumerate(names,1):
        p=ndi.gaussian_filter((raw_labels==i).astype(np.float32),1.45)
        face_score.append(ndi.map_coordinates(p,((fc-origin)/step).T,order=1,mode="nearest"))
    face_score=np.asarray(face_score)
    fl=face_score.argmax(axis=0)+1
    weak=face_score.max(axis=0)<1e-5
    fl[weak]=nearest_label[tuple(idx[weak].T)]
    # Fine sculpted longitudinal flow on the shared shell. Keep roots,
    # ribbon and low-clearance areas protected; no disconnected strands.
    angle=np.arctan2(v[:,1],v[:,0]);zv=v[:,2]
    flow=angle+.24*np.sin(np.pi*np.clip((zv-.35)/.70,0,1))
    radial=v-np.array([0.,0.,.72]);radial[:,2]*=.42
    radial/=np.maximum(1e-8,np.linalg.norm(radial,axis=1))[:,None]
    vt=np.zeros(len(v),bool);vt[f[fl==names.index("ribbon")+1].ravel()]=True
    skin_clear=ndi.map_coordinates(skin_sd,((v-origin)/step).T,order=1,mode="nearest")
    ridge=.0018*(.5+.5*np.cos(56*flow))**3
    ridge*=np.clip((skin_clear-1.5)/3.,0.,1.)*(~vt)
    v+=radial*ridge[:,None]
    # Final surface normals are computed globally and transferred to
    # separate part meshes so their assembled seam is visually continuous.
    me=bpy.data.meshes.new("P402_shared_surface");me.from_pydata(v.tolist(),[],f.tolist());me.update()
    import bmesh
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
    # BMesh may reorient face winding; recover label by sorted vertex ids.
    keyed={tuple(sorted(map(int,q))):int(n) for q,n in zip(f,fl)}
    f=np.array([tuple(p.vertices) for p in me.polygons],int)
    fl=np.array([keyed[tuple(sorted(map(int,q)))] for q in f],int)
    for p in me.polygons:p.use_smooth=True
    me.update()
    v=np.array([tuple(q.co) for q in me.vertices],float)
    normals=np.array([tuple(q.normal) for q in me.vertices],float)
    global_ob=bpy.data.objects.new("P402_global_hair_envelope",me);bpy.context.collection.objects.link(global_ob)
    global_ob.data.materials.append(material("P402 assembled neutral hair",(.30,.32,.36)))
    A["assembly_correction"]={"method":"shared signed-distance corner rounding, Taubin smoothing, longitudinal relief, then face partition","raw_voxels":int(raw_vol.sum()),"smooth_voxels":int(smooth_vol.sum()),"gaussian_radius_voxels":3.2,"thin_region_radius_voxels":1.2,"taubin_iterations":12,"shared_vertices":len(v),"shared_faces":len(f),"part_boundary_geometry":"identical shared vertex coordinates and transferred normals; open surface patches, not independent closed solids","ridge_max_head_units":float(ridge.max())}
    # Retain the corrected cross sections for inspection.
    vol=smooth_vol
    label_grid=np.where(vol,nearest_label,0)
    parts={};A["parts"]={}
    for i,(name,color) in enumerate(zip(names,colors),1):
        face=f[fl==i]
        if len(face)<8:
            A["parts"][name]={"status":"not_resolved","faces":len(face)};continue
        ids,local=np.unique(face.ravel(),return_inverse=True)
        pm=bpy.data.meshes.new("P402_"+name)
        pm.from_pydata(v[ids].tolist(),[],local.reshape(-1,3).tolist());pm.update()
        ob=bpy.data.objects.new("Character_hair_"+name,pm);bpy.context.collection.objects.link(ob)
        pm.materials.append(material("P402 "+name,color))
        for p in pm.polygons:p.use_smooth=True
        pm.normals_split_custom_set_from_vertices(normals[ids].tolist())
        # Longitudinal UV based on common azimuth/height coordinates.
        uv=pm.uv_layers.new(name="Shared longitudinal flow")
        for loop in pm.loops:
            p=v[ids[loop.vertex_index]];uv.data[loop.index].uv=((math.atan2(p[1],p[0])/(2*math.pi)+.5)%1,p[2])
        parts[name]=ob;A["parts"][name]={"status":"inferred_surface_patch","vertices":len(pm.vertices),"faces":len(pm.polygons)}
    assert sum(len(o.data.polygons) for o in parts.values())==len(f),"unassigned assembled faces"
    assert len(parts)>=5
    # Save explicit horizontal and vertical slices of the common volume.
    palette=np.uint8([[27,27,30]]+[[round(c*255) for c in color] for color in colors])
    slices=[]
    for frac in (.20,.35,.50,.65,.80,.90):
        ids_z=np.flatnonzero(vol.any(axis=(0,1)));k=int(ids_z[0]+frac*(ids_z[-1]-ids_z[0]))
        img=palette[label_grid[:,:,k].T[::-1,:]]
        slices.append((Image.fromarray(img),"Horizontal Z %.3f"%Z[k]))
    for frac in (.22,.40,.50,.60,.78):
        ids_x=np.flatnonzero(vol.any(axis=(1,2)));i=int(ids_x[0]+frac*(ids_x[-1]-ids_x[0]))
        img=palette[label_grid[i,:,:].T[::-1,:]]
        slices.append((Image.fromarray(img),"Vertical X %.3f"%X[i]))
    montage(slices,"cross_sections.jpg",cols=4,cell=300)
    np.savez_compressed(O/"volume_labels.npz",labels=label_grid,origin=origin,step=step,part_names=np.array(names))
    # 3D render real geometry with head visible. The old hair is absent.
    scene.render.engine="BLENDER_WORKBENCH";scene.render.resolution_x=scene.render.resolution_y=512;scene.render.resolution_percentage=100
    scene.view_settings.view_transform="Standard";scene.display.shading.background_type="WORLD";scene.world.color=(.12,.12,.12)
    scene.display.shading.light="STUDIO";scene.display.shading.color_type="MATERIAL";scene.display.shading.show_shadows=False;scene.display.shading.show_cavity=True
    scene.render.image_settings.file_format="JPEG";scene.render.image_settings.quality=94
    bpy.context.preferences.filepaths.save_version=0
    def visibility(group):
        before.hide_render=(group!="before")
        global_ob.hide_render=(group!="global")
        for n,ob in parts.items():ob.hide_render=(group!="all" and n not in (group if isinstance(group,tuple) else (group,)))
    def render(name,a=0,e=0):
        c=Vector((0,0,.51));aa,ee=math.radians(a),math.radians(e)
        cam.location=c+Vector((math.sin(aa)*math.cos(ee),-math.cos(aa)*math.cos(ee),math.sin(ee)))*3
        cam.rotation_euler=(c-cam.location).to_track_quat("-Z","Y").to_euler()
        cam.data.type="ORTHO";cam.data.ortho_scale=1.30
        out=(O/name).resolve()
        with tempfile.TemporaryDirectory() as td:
            cp=Path(td)/"view.blend";bpy.ops.wm.save_as_mainfile(filepath=str(cp),copy=True,compress=False)
            env=os.environ.copy();env.update(LIBGL_ALWAYS_SOFTWARE="1",LP_NUM_THREADS="2",OMP_NUM_THREADS="2",MESA_SHADER_CACHE_DISABLE="true")
            expr="import bpy;bpy.context.scene.render.filepath="+repr(str(out))+";bpy.ops.render.render(write_still=True)"
            for i in range(2):
                r=subprocess.run([bpy.app.binary_path,"-b",str(cp),"-t","2","--python-exit-code","1","--python-expr",expr],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=90)
                if r.returncode==0 and out.is_file():return Image.open(out).copy()
        raise RuntimeError("render failed "+name)
    # Render complete inferred volume first, then partition. Top/bottom
    # remain explicitly inferred in labels.
    # Matched before/after with identical camera and material.
    pics=[]
    for group in ("before","global"):
        visibility(group)
        for a,e in ((0,0),(90,0),(180,0),(0,89)):
            pics.append((render("assembly_%s_%03d_%+03d.jpg"%(group,a,e),a,e),group+" az "+str(a)+" el "+str(e)))
    montage(pics,"assembly_before_after.jpg",cols=4,cell=360)
    visibility("global");pics=[]
    for a in range(0,360,45):pics.append((render("global_h%03d.jpg"%a,a,0),"Global azimuth %d"%a))
    for e in (-89,-45,45,89):pics.append((render("global_v%+03d.jpg"%e,0,e),"Inferred elevation %+d"%e))
    montage(pics,"global_360_review.jpg",cols=4,cell=340)
    visibility("all");pics=[]
    for a in range(0,360,45):pics.append((render("parts_h%03d.jpg"%a,a,0),"Parts azimuth %d"%a))
    for e in (-89,-45,45,89):pics.append((render("parts_v%+03d.jpg"%e,0,e),"Inferred elevation %+d"%e))
    montage(pics,"parts_360_review.jpg",cols=4,cell=340)
    # One row per meaningful grouping, mounted on the SAME bald head.
    pics=[]
    groups=[("fringe",("fringe_center","fringe_left","fringe_right"),(0,45)),("sideburn",("sideburn_left","sideburn_right"),(0,90)),("side",("side_left","side_right"),(90,270)),("rear",("rear_hair","nape"),(180,225)),("tied_hair",("braid_left","braid_right","bun"),(180,90)),("ribbon",("ribbon",),(180,225))]
    for label,g,angles in groups:
        visibility(g)
        for a in angles:pics.append((render(label+"_%03d.jpg"%a,a,0),label+" "+str(a)))
    montage(pics,"individual_parts_on_head.jpg",cols=2,cell=400)
    # Original source cells next to observed and inferred part models.
    montage([(Image.open(N/("hair_"+n+".png")),n+" source") for n in views],"original_views.jpg",cols=5,cell=300)
    visibility("all");global_ob.hide_set(True);before.hide_set(True)
    bpy.ops.object.select_all(action="DESELECT")
    for ob in scene.objects:
        if ob.type=="MESH" and ob!=global_ob and (ob.name.startswith("Character_")):ob.select_set(True)
    bpy.ops.wm.save_as_mainfile(filepath=str((O/"P402_hair_parts_REVIEW.blend").resolve()),copy=True,compress=True)
    bpy.ops.export_scene.gltf(filepath=str((O/"P402_hair_parts_REVIEW.glb").resolve()),export_format="GLB",use_selection=True,export_morph=True,export_animations=False)
    A["status"]="diagnostic_complete";A["not_validated"]=["fine strands","final hair UV texture","dynamic sway","continuous collision","closed independently removable parts","identity acceptance"];A["review_colors"]="part classification only, not final hair color"
    save()
try:main()
except Exception as e:
    A["status"]="failure";A["error"]=str(e);save();traceback.print_exc();raise
