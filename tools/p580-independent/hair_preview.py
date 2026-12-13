import bpy, cv2, numpy as np, json
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.ndimage import gaussian_filter1d, binary_fill_holes
from motion import hair_motion

def preview_hair(head,cells,root):
    root=Path(root); out=root/"provisional_hair"; out.mkdir(exist_ok=True)
    pts=np.array([tuple(head.matrix_world@Vector(v)) for v in head.bound_box])
    lo=pts.min(0); hi=pts.max(0); span=hi-lo; mid=(lo+hi)/2
    tree=BVHTree.FromObject(head,bpy.context.evaluated_depsgraph_get())
    # Each isolated original supplies its own silhouette and longitudinal width.
    specs={"fringe":(0,-1,.99,.61),"side_left":(-1,-.55,.78,.25),"side_right":(1,-.55,.78,.25),"rear_base":(0,1,1.01,.42),"braid":(0,1,.80,.40),"bun":(0,1,.88,.72),"ribbon":(0,1,.66,.43),"clasp":(0,1,.70,.63),"nape":(0,1,.49,.30),"roots":(0,1,.98,.70)}
    parts=[]; report={}
    for c in cells:
        if c["group"]!="hair" or c.get("geometry_reference"): continue
        key=c["id"].split("_",1)[-1]
        key=next((k for k in specs if key==k or key.startswith(k+"_")),None)
        if key is None: continue
        mask=cv2.imread(str(root/"mask_review"/c["id"]/"mask.png"),0)
        rgb=cv2.imread(c["processed_file"])
        if mask is None or rgb is None or not mask.any(): continue
        hsv=cv2.cvtColor(rgb,cv2.COLOR_BGR2HSV)
        if key not in ("ribbon","clasp"):
            skin=(hsv[:,:,0]<25)&(hsv[:,:,1]>35)&(hsv[:,:,2]>140)
            blue=(hsv[:,:,0]>85)&(hsv[:,:,0]<140)&(hsv[:,:,1]>45)
            mask[skin|blue]=0
        if key=="nape":
            mask[:int(mask.shape[0]*.55)]=0
        contours,_=cv2.findContours((mask>0).astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
        if not contours: continue
        clean=np.zeros_like(mask); cv2.drawContours(clean,[max(contours,key=cv2.contourArea)],-1,255,-1)
        yy,xx=np.nonzero(clean); x0,x1=xx.min(),xx.max(); y0,y1=yy.min(),yy.max()
        if x1<=x0 or y1<=y0: continue
        rows=np.linspace(y0,y1,48); left=[]; right=[]
        for row in rows:
            xs=np.flatnonzero(clean[int(round(row))])
            left.append(xs.min() if len(xs) else x0); right.append(xs.max() if len(xs) else x1)
        left=gaussian_filter1d(left,1.4); right=gaussian_filter1d(right,1.4)
        sx,sy,zt,zb=specs[key]
        length=max(.012,(zt-zb)*span[2]); width=min(span[0]*.95,length*(x1-x0)/(y1-y0))
        if key=="fringe": width=span[0]*.84
        if key=="rear_base": width=span[0]*.96
        if key in ("side_left","side_right","braid","nape"): width=min(width,span[0]*.32)
        radial=np.array([sx,sy,0.]); radial/=np.linalg.norm(radial)
        tangent=np.array([radial[1],-radial[0],0.])
        verts=[]; uv=[]; faces=[]; rings=48; sides=16
        for j,t in enumerate(np.linspace(0,1,rings)):
            z=lo[2]+(zt+(zb-zt)*t)*span[2]
            center=mid.copy(); center[2]=z
            origin=center+radial*max(span)*2
            hit,normal,_,_=tree.ray_cast(Vector(origin),Vector(-radial))
            if hit is not None: center=np.array(hit)+radial*.004
            else: center+=radial*(span[:2].max()*.52)
            center+=tangent*((left[j]+right[j]-x0-x1)/(2*(x1-x0))*width)
            half=max(.0007,(right[j]-left[j])/(x1-x0)*width/2)
            thick=max(.001,min(.008,half*.25))
            for k,angle in enumerate(np.linspace(0,2*np.pi,sides,endpoint=False)):
                point=center+tangent*(half*np.cos(angle))+radial*(thick*np.sin(angle)+thick)
                verts.append(tuple(point)); uv.append(((left[j]+(right[j]-left[j])*(np.cos(angle)+1)/2)/mask.shape[1],1-rows[j]/mask.shape[0]))
        for j in range(rings-1):
            for k in range(sides):
                a=j*sides+k; b=j*sides+(k+1)%sides
                faces.append((a,b,b+sides,a+sides))
        faces.extend([tuple(reversed(range(sides))),tuple(range((rings-1)*sides,rings*sides))])
        mesh=bpy.data.meshes.new("hair_"+key); mesh.from_pydata(verts,[],faces); mesh.update()
        obj=bpy.data.objects.new("hair_"+key,mesh); bpy.context.collection.objects.link(obj)
        layer=mesh.uv_layers.new()
        for loop in mesh.loops: layer.data[loop.index].uv=uv[loop.vertex_index]
        # Replace background texels with nearest valid source color.
        from scipy.ndimage import distance_transform_edt
        valid=mask>0; nearest=distance_transform_edt(~valid,return_distances=False,return_indices=True)
        rgb[~valid]=rgb[tuple(nearest[:,~valid])]
        rgb=cv2.cvtColor(rgb,cv2.COLOR_BGR2RGB); h,w=rgb.shape[:2]
        im=bpy.data.images.new(key+"_source",width=w,height=h,alpha=True)
        rgba=np.ones((h,w,4),np.float32); rgba[:,:,:3]=rgb[::-1]/255.
        im.pixels.foreach_set(rgba.ravel()); im.pack()
        mat=bpy.data.materials.new(key+"_hair"); mat.use_nodes=True
        nodes=mat.node_tree.nodes; links=mat.node_tree.links
        tex=nodes.new("ShaderNodeTexImage"); tex.image=im
        bs=nodes.get("Principled BSDF"); links.new(tex.outputs["Color"],bs.inputs["Base Color"]); links.new(tex.outputs["Color"],bs.inputs["Emission Color"]); bs.inputs["Emission Strength"].default_value=1
        mesh.materials.append(mat)
        for poly in mesh.polygons: poly.use_smooth=True
        offsets=np.zeros((len(verts),3)); offsets[:,0]=.003*(np.repeat(np.linspace(0,1,rings),sides)**2)
        hair_motion(obj,list(range(sides)),offsets)
        parts.append(obj); report[key]={"source":c["id"],"width":float(width),"length":float(length),"placement_estimated":True}
    rear=next((o for o in parts if o.name=="hair_rear_base"),None)
    if rear is not None:
        for sign in (-1,1):
            for index,angle in enumerate((.65,1.20,1.75)):
                radial=np.array([sign*np.sin(angle),np.cos(angle),0.])
                tangent=np.array([radial[1],-radial[0],0.])
                obj=rear.copy(); obj.data=rear.data.copy(); bpy.context.collection.objects.link(obj)
                obj.name="hair_temporal_%s_%d"%("left" if sign<0 else "right",index)
                def conform(co):
                    q=np.array(co); t=np.clip((hi[2]-q[2])/max(span[2]*.59,1e-6),0,1)
                    z=lo[2]+(1.0-.52*t)*span[2]
                    center=mid.copy(); center[2]=z
                    hit,_,_,_=tree.ray_cast(Vector(center+radial*max(span)*2),Vector(-radial))
                    base=np.array(hit) if hit is not None else center+radial*span[:2].max()*.48
                    return base+radial*(.005+max(0,q[1]-mid[1]-span[1]*.45)*.15)+tangent*(q[0]-mid[0])*.43
                if obj.data.shape_keys:
                    for block in obj.data.shape_keys.key_blocks:
                        for v in block.data: v.co=conform(v.co)
                else:
                    for v in obj.data.vertices: v.co=conform(v.co)
                parts.append(obj)
    if not parts: raise ValueError("No isolated hair sources available")
    bpy.ops.object.select_all(action="DESELECT")
    for obj in parts: obj.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(out/"hair_only.glb"),export_format="GLB",use_selection=True)
    head.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(out/"head_hair_review_only.glb"),export_format="GLB",use_selection=True)
    for obj in parts: obj.hide_set(True); obj.hide_render=True; obj.select_set(False)
    result={"method":"independent source silhouette lofts","parts":report,"releaseApproved":False,"assembly_registration_verified":False,"excluded_from_combined_review":True}
    (out/"audit.json").write_text(json.dumps(result,indent=2))
    return result
