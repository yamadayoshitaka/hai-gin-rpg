from pathlib import Path
import ast
R=Path(__file__).resolve().parent
def patch(n,a,b):
    p=R/n;s=p.read_text();assert s.count(a)==1,(n,a);s=s.replace(a,b,1);ast.parse(s);p.write_text(s)
patch("p499_alpha_superres.py",'return alpha,"green_key_candidate"','''from scipy import ndimage as ndi
        candidate=alpha<128
        seed=np.zeros_like(candidate);seed[0]=candidate[0];seed[-1]=candidate[-1];seed[:,0]=candidate[:,0];seed[:,-1]=candidate[:,-1]
        connected=ndi.binary_propagation(seed,mask=candidate)
        # Preserve enclosed non-green foreground; retain genuine green openings.
        alpha[(~connected)&(ex<65)]=255
        return alpha,"green_key_candidate"''')
patch("p562_head.py",'angs=np.linspace(-np.pi,np.pi,TW)','angs=np.linspace(-np.pi,np.pi,TW,endpoint=False)')
patch("p562_head.py",'    rgb=base*(1-face[:,:,None])+rgb*face[:,:,None]','''    # Blend registered side views onto the neck, avoiding ear projection.
    neck=np.clip((-zz-.73)/.13,0,1)
    for name,angle in (("left_profile",np.pi/2),("right_profile",-np.pi/2)):
        sv=views[name]
        sx=(x*np.cos(angle)+y*np.sin(angle)-sv["offset"])*1536+(sv["mask"].shape[1]-1)/2
        sy=-zz*1536
        valid=ndi.map_coordinates(sv["mask"].astype(np.float32),[sy,sx],order=1,mode="constant",cval=0)
        srgb=np.stack([ndi.map_coordinates(sv["rgb"][:,:,c],[sy,sx],order=1,mode="nearest",prefilter=False) for c in range(3)],axis=2)
        weight=neck*np.clip(np.cos(angs-angle),0,1)[None,:]**2*valid
        base=base*(1-weight[:,:,None])+srgb*weight[:,:,None]
    rgb=base*(1-face[:,:,None])+rgb*face[:,:,None]''')
print("P579_PARTIAL_SOURCE_NECK_READY",flush=True)

# Smooth ear perimeter while retaining the independently registered outline.
patch("p562_head.py",'poly=trace(outline)[::22]','''poly=trace(outline)[::22]
        poly=ndi.gaussian_filter1d(poly,1.2,axis=0,mode="wrap")''')

# Independent cylindrical UV coordinates for each animated hair part.
patch("p527_motion.py",'    mod=q.modifiers.new("HairSkin","ARMATURE")','''    coords=np.array([tuple(v.co) for v in m.vertices])
    center=coords.mean(axis=0)
    u=(np.arctan2(coords[:,0]-center[0],coords[:,1]-center[1])/(2*np.pi)+.5)
    v=(coords[:,2]-coords[:,2].min())/max(float(np.ptp(coords[:,2])),1e-8)
    layer=m.uv_layers.new(name="HairPartUV")
    for poly in m.polygons:
        ids=np.array(poly.vertices);uu=u[ids].copy()
        if np.ptp(uu)>.5:uu[uu<.5]+=1
        for li,a,b in zip(poly.loop_indices,uu,v[ids]):layer.data[li].uv=(float(a),float(b))
    mod=q.modifiers.new("HairSkin","ARMATURE")''')

# Recover enclosed non-background holes in supplied alpha before enlargement.
patch("p499_alpha_superres.py",'        fg=alpha>=128','''        if key.startswith("hair/") and kind!="detail":
            from scipy import ndimage as ndi
            a0=rgb.astype(np.int16)
            ex0=a0[:,:,1]-np.maximum(a0[:,:,0],a0[:,:,2])
            fg0=alpha>=128
            enclosed=ndi.binary_fill_holes(fg0)&~fg0
            valid=(ex0<35)&(a0.max(axis=2)>20)
            recover=enclosed&valid
            alpha[recover]=255
            print("P579_HAIR_ALPHA_RECOVER",key,int(recover.sum()),flush=True)
        fg=alpha>=128''')

# Validate actual mesh continuity on the stock before independent parts are exported.
patch("p562_head.py",'bpy.ops.export_scene.gltf(filepath=str(O/"P516_head_assy.glb")','''import bmesh
neck_report={}
for obj in bpy.context.selected_objects:
    if obj.type!="MESH" or "skin" not in obj.name.lower():continue
    bm=bmesh.new();bm.from_mesh(obj.data)
    before=len(bm.verts)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-6)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    neck_report[obj.name]={"merged":before-len(bm.verts),"boundary_edges":sum(e.is_boundary for e in bm.edges)}
    bm.to_mesh(obj.data);bm.free();obj.data.update()
(O/"P579_stock_topology.json").write_text(json.dumps(neck_report))
bpy.ops.export_scene.gltf(filepath=str(O/"P516_head_assy.glb")''')
