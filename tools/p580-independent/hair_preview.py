import bpy, cv2, numpy as np, json
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.ndimage import gaussian_filter1d, binary_fill_holes
from motion import hair_motion
from hair_fit_common import fit_attachment, fit_accessories

def preview_hair(head,cells,root,refs=None):
    root=Path(root); out=root/"provisional_hair"; out.mkdir(exist_ok=True)
    from hair_hull import generate
    hull_report=generate(head,cells,root,out)
    (out/"hair_hull_audit.json").write_text(json.dumps(hull_report,indent=2))
    print("HAIR_HULL_RESULT:",json.dumps(hull_report),flush=True)
    if not (out/"hair_hull_diagnostic.glb").is_file():
        raise RuntimeError("New hair hull generation failed: "+json.dumps(hull_report))
    pts=np.array([tuple(head.matrix_world@Vector(v)) for v in head.bound_box])
    lo=pts.min(0); hi=pts.max(0); span=hi-lo; mid=(lo+hi)/2
    tree=BVHTree.FromObject(head,bpy.context.evaluated_depsgraph_get())
    # Each isolated original supplies its own silhouette and longitudinal width.
    specs={"fringe":(0,-1,.99,.61),"side_left":(-1,-.55,.78,.25),"side_right":(1,-.55,.78,.25),"rear_base":(0,1,1.01,.42),"braid":(0,1,.80,.40),"bun":(0,1,.88,.72),"ribbon":(0,1,.66,.43),"clasp":(0,1,.70,.63),"nape":(0,1,.38,.20),"roots":(0,1,.98,.70)}
    # Register directional silhouettes in a common head-relative frame.
    directions={"front":(0,-1),"back":(0,1),"left":(-1,0),"right":(1,0),"left_45":(-1,-1),"right_45":(1,-1),"left_rear_45":(-1,1),"right_rear_45":(1,1)}
    profiles={}
    for cell in cells:
        if cell["group"]!="hair" or not cell.get("geometry_reference"): continue
        name=cell["id"].split("_",1)[-1]
        if name not in directions: continue
        m=cv2.imread(str(root/"mask_review"/cell["id"]/"mask.png"),0)
        if m is None or not m.any(): continue
        yy,xx=np.nonzero(m); top,bottom=yy.min(),yy.max()
        if bottom<=top: continue
        # Isolated hair crops lack absolute calibration; use only as provisional profiles.
        scale=span[2]/max(1,bottom-top)
        center=(xx.min()+xx.max())/2
        intervals=[]
        for t in np.linspace(0,1,96):
            row=int(round(top+t*(bottom-top)))
            xs=np.flatnonzero(m[row])
            intervals.append([(xs.min()-center)*scale,(xs.max()-center)*scale] if len(xs) else [0,0])
        d=np.array(directions[name],float); d/=np.linalg.norm(d)
        profiles[name]=(np.array([d[1],-d[0]]),gaussian_filter1d(np.array(intervals),1.5,axis=0))
    def measured_section(z,radial,tangent):
        # Intersection of directional support intervals; no fixed character width.
        t=int(np.clip((hi[2]-z)/span[2]*95,0,95))
        angles=np.linspace(0,2*np.pi,180,endpoint=False)
        radius=np.full(180,max(span[:2])*1.2)
        rays=np.stack((np.cos(angles),np.sin(angles)),axis=1)
        for axis,interval in profiles.values():
            dot=rays@axis; low,high=interval[t]
            radius=np.minimum(radius,np.where(dot>1e-6,max(high,0)/np.maximum(dot,1e-6),max(-low,0)/np.maximum(-dot,1e-6)))
        boundary=rays*radius[:,None]
        along=boundary@tangent[:2]; depth=boundary@radial[:2]
        return float(np.ptp(along)),float(depth.max())
    from hair_part_paths import measure_parts
    paths=measure_parts(cells,root)
    parts=[]; report={}
    # Estimate the parting and local strand orientation from the actual front image.
    front_cell=next((c for c in cells if c["group"]=="hair" and c.get("direction")=="front" and c.get("geometry_reference")),None)
    parting=.5
    flow_bias=0.
    if front_cell:
        image=cv2.imread(front_cell["processed_file"])
        mask=cv2.imread(str(root/"mask_review"/front_cell["id"]/"mask.png"),0)
        if image is not None and mask is not None and mask.any():
            gray=cv2.cvtColor(image,cv2.COLOR_BGR2GRAY)
            yy,xx=np.nonzero(mask)
            x0,x1,y0,y1=xx.min(),xx.max(),yy.min(),yy.max()
            if x1>x0 and y1>y0:
                gx=cv2.Sobel(gray,cv2.CV_32F,1,0); gy=cv2.Sobel(gray,cv2.CV_32F,0,1)
                a=cv2.GaussianBlur(gx*gx,(0,0),5); b=cv2.GaussianBlur(gy*gy,(0,0),5); cxy=cv2.GaussianBlur(gx*gy,(0,0),5)
                angle=.5*np.arctan2(2*cxy,a-b)+np.pi/2
                coherence=np.sqrt((a-b)**2+4*cxy*cxy)/np.maximum(a+b,1e-6)
                top=y0+max(1,int((y1-y0)*.25))
                l=x0+int((x1-x0)*.3); h=x0+int((x1-x0)*.7)
                if h>l:
                    band=gray[y0:top,l:h].astype(float)
                    valid=mask[y0:top,l:h]>0
                    darkness=np.sum((255-band)*valid,axis=0)/np.maximum(valid.sum(axis=0),1)
                    parting=float((l+np.argmax(darkness)-x0)/(x1-x0))
                region=(mask>0)&(coherence>.35)
                if region.any(): flow_bias=float(np.clip(np.median(np.sin(2*angle[region])),-1,1))
                visual=cv2.cvtColor(gray,cv2.COLOR_GRAY2BGR)
                for y in range(y0,y1,32):
                    for x in range(x0,x1,32):
                        if region[y,x]:
                            dx=int(12*np.cos(angle[y,x])); dy=int(12*np.sin(angle[y,x]))
                            cv2.line(visual,(x-dx,y-dy),(x+dx,y+dy),(0,220,255),2)
                cv2.imwrite(str(out/"source_flow.jpg"),visual)
                report["source_flow"]={"parting_fraction":parting,"orientation_bias":flow_bias,"method":"structure tensor; provisional parting candidate","semantic_verified":False}

    for c in cells:
        if c["group"]!="hair" or c.get("geometry_reference"): continue
        key=c["id"].split("_",1)[-1]
        key=next((k for k in specs if key==k or key.startswith(k+"_")),None)
        if key is None or key=="roots": continue
        mask=cv2.imread(str(root/"mask_review"/c["id"]/"mask.png"),0)
        rgb=cv2.imread(c["processed_file"])
        if mask is None or rgb is None or not mask.any(): continue
        hsv=cv2.cvtColor(rgb,cv2.COLOR_BGR2HSV)
        if key not in ("ribbon","clasp"):
            skin=(hsv[:,:,0]<25)&(hsv[:,:,1]>35)&(hsv[:,:,2]>140)
            blue=(hsv[:,:,0]>85)&(hsv[:,:,0]<140)&(hsv[:,:,1]>45)
            mask[skin|blue|(hsv[:,:,2]<100)]=0
            if key=="fringe":
                mask[(hsv[:,:,2]<125)&(hsv[:,:,1]<65)]=0
        if key=="nape":
            mask[:int(mask.shape[0]*.55)]=0
            mask[int(mask.shape[0]*.83):]=0
        if not mask.any(): continue
        contours,_=cv2.findContours((mask>0).astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
        if not contours: continue
        clean=np.zeros_like(mask); cv2.drawContours(clean,[max(contours,key=cv2.contourArea)],-1,255,-1); clean[mask==0]=0
        yy,xx=np.nonzero(clean); x0,x1=xx.min(),xx.max(); y0,y1=yy.min(),yy.max()
        if x1<=x0 or y1<=y0: continue
        rows=np.linspace(y0,y1,48); left=[]; right=[]
        for row in rows:
            xs=np.flatnonzero(clean[int(round(row))])
            left.append(xs.min() if len(xs) else x0); right.append(xs.max() if len(xs) else x1)
        left=gaussian_filter1d(left,1.4); right=gaussian_filter1d(right,1.4)
        sx,sy,zt,zb=specs[key]
        if key.startswith("side_"):
            # Preserve isolated lock aspect while extending to the measured lower face.
            zb=min(zb,.12)
        length=max(.012,(zt-zb)*span[2]); width=min(span[0]*.95,length*(x1-x0)/(y1-y0))
        if key in ("fringe","rear_base") and len(profiles)>=3:
            width=float(np.clip(measured_section(lo[2]+.76*span[2],np.array([0,sy,0]),np.array([1,0,0]))[0],span[0]*.78,span[0]*1.08))
        if key in ("side_left","side_right","braid","nape"): width=min(width,span[0]*.32)
        path=paths.get(c['id'])
        if path and key in ('side_left','side_right','braid','nape'):
            curve=np.asarray(path['path_px']); widths=np.asarray(path['width_px'])
            extent=max(np.ptp(curve[:,1]),1.)
            width=min(span[0]*.32,float(np.max(widths)/extent*length))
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
            if path and key in ('side_left','side_right','braid','nape'):
                center+=tangent*((curve[j,0]-curve[:,0].mean())/extent*length)
                half=max(.0007,float(widths[j]/max(widths.max(),1)*width/2))
            thick=max(.001,min(.008,half*.25))
            if len(profiles)>=3 and key not in ("ribbon","clasp"):
                _,outer=measured_section(z,radial,tangent)
                scalp=float((center-mid)@radial)
                thick=max(.001,min(.018,(outer-scalp)/2))
            for k,angle in enumerate(np.linspace(0,2*np.pi,sides,endpoint=False)):
                point=center+tangent*(half*np.cos(angle))+radial*(thick*np.sin(angle)+thick)
                verts.append(tuple(point)); uv.append(((left[j]+(right[j]-left[j])*(np.cos(angle)+1)/2)/mask.shape[1],1-rows[j]/mask.shape[0]))
        for j in range(rings-1):
            for k in range(sides):
                a=j*sides+k; b=j*sides+(k+1)%sides
                faces.append((a,b,b+sides,a+sides))
        if key=="fringe":
            def inside(i):
                u,v=uv[i]; return clean[int(np.clip((1-v)*mask.shape[0],0,mask.shape[0]-1)),int(np.clip(u*mask.shape[1],0,mask.shape[1]-1))]>0
            faces=[f for f in faces if all(inside(i) for i in f)]
        else:
            faces.extend([tuple(reversed(range(sides))),tuple(range((rings-1)*sides,rings*sides))])
        if not faces: continue
        mesh=bpy.data.meshes.new("hair_"+key); mesh.from_pydata(verts,[],faces); mesh.update()
        obj=bpy.data.objects.new("hair_"+key,mesh); bpy.context.collection.objects.link(obj)
        layer=mesh.uv_layers.new()
        for loop in mesh.loops: layer.data[loop.index].uv=uv[loop.vertex_index]
        # Replace background texels with nearest valid source color.
        from scipy.ndimage import distance_transform_edt
        valid=clean>0; nearest=distance_transform_edt(~valid,return_distances=False,return_indices=True)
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
        # Motion is generated after neutral fitting in full_review.run.
        parts.append(obj); report[key]={"source":c["id"],"width":float(width),"length":float(length),"placement_estimated":True}
    # Build overlapping broad locks by sampling every vertex on the scalp,
    # rather than projecting all vertices of a copied lock onto one centerline.
    rear=next((o for o in parts if o.name=="hair_rear_base"),None)
    fringe=next((o for o in parts if o.name=="hair_fringe"),None)
    if rear is not None:
        # Estimate lock density from isolated source aspect ratios and scalp circumference.
        widths=[v["width"] for k,v in report.items() if k in ("side_left","side_right","fringe","rear_base") and v["width"]>0]
        typical=float(np.median(widths)) if widths else span[0]*.2
        count=int(np.clip(np.ceil(np.pi*np.mean(span[:2])/max(typical*.32,span[0]*.045)),16,80))
        for index,theta in enumerate(np.linspace(-np.pi,np.pi,count,endpoint=False)):
            front=np.cos(theta)<-.45
            source=rear # use clean longitudinal hair texture, not the entire fringe silhouette
            vertices=[]; faces=[]; uv=[]
            rings=32; across=12
            for j,t in enumerate(np.linspace(0,1,rings)):
                end_z=(.61+.045*np.sin(index*2.4)) if front else (.28+.15*abs(np.sin(theta))+.035*np.sin(index*2.4))
                # Use measured outer support to extend locks where source coverage exceeds scalp.
                if j==0: measured_end=end_z
                if len(profiles)>=3 and j==0:
                    radial0=np.array([np.sin(theta),np.cos(theta),0.])
                    tangent0=np.array([radial0[1],-radial0[0],0.])
                    candidates=[]
                    for f in np.linspace(.28,.70,22):
                        zz=lo[2]+span[2]*f
                        cc=mid.copy(); cc[2]=zz
                        hh,_,_,_=tree.ray_cast(Vector(cc+radial0*max(span)*2),Vector(-radial0))
                        _,outer=measured_section(zz,radial0,tangent0)
                        if hh is not None and outer-float((np.array(hh)-mid)@radial0)>span[0]*.035: candidates.append(f)
                    measured_end=min(candidates) if candidates else end_z
                if len(profiles)>=3: end_z=float(np.clip(measured_end,end_z-.15,end_z+.12))
                z=lo[2]+span[2]*(1.0+(end_z-1.0)*t)
                center=mid.copy(); center[2]=z
                sweep=(.22 if not front else -.20)*np.sin(np.pi*t/2)*(-np.sign(np.sin(theta))) + (flow_bias*.12+(parting-.5)*.6)*np.sin(np.pi*t)
                half=(np.pi/count*2.05)*(.9+.1*np.sin(np.pi*t))*max(.24,min(1,(1-t)*10))
                for k,u in enumerate(np.linspace(-1,1,across)):
                    angle=theta+sweep+half*u
                    radial=np.array([np.sin(angle),np.cos(angle),0.])
                    hit,_,_,_=tree.ray_cast(Vector(center+radial*max(span)*2),Vector(-radial))
                    base=np.array(hit) if hit is not None else center.copy()
                    # Project crown vertices vertically onto the actual upper scalp.
                    if t<.25:
                        top_hit,_,_,_=tree.ray_cast(Vector((base[0],base[1],hi[2]+span[2])),Vector((0,0,-1)))
                        if top_hit is not None: base[2]=max(base[2],top_hit.z+span[2]*.012)
                    relief=span[0]*(.018+.026*(1-u*u))*max(.35,1-.55*t)
                    lift=span[2]*(.018+.018*max(0,1-t*4))
                    vertices.append(tuple(base+radial*relief+np.array([0,0,lift])))
                    uv.append((.32+.36*(u+1)*.5,.22+.56*(1-t)))
            for j in range(rings-1):
                for k in range(across-1):
                    a=j*across+k; faces.append((a,a+1,a+1+across,a+across))
            mesh=bpy.data.meshes.new("scalp_lock_%02d"%index); mesh.from_pydata(vertices,[],faces); mesh.update()
            obj=bpy.data.objects.new(mesh.name,mesh); bpy.context.collection.objects.link(obj)
            layer=mesh.uv_layers.new()
            for loop in mesh.loops: layer.data[loop.index].uv=uv[loop.vertex_index]
            mesh.materials.append(source.data.materials[0])
            for poly in mesh.polygons: poly.use_smooth=True
            solid=obj.modifiers.new("Lock thickness","SOLIDIFY"); solid.thickness=float(span[0]*.009)
            bpy.context.view_layer.objects.active=obj
            bpy.ops.object.select_all(action="DESELECT"); obj.select_set(True)
            bpy.ops.object.modifier_apply(modifier=solid.name)
            parts.append(obj)
        # Build a three-strand swept braid on each side when braid and bun
        # reference parts exist. The isolated braid width sets the cross section.
        braid=next((o for o in parts if o.name=="hair_braid"),None)
        bun=next((o for o in parts if o.name=="hair_bun"),None)
        if braid is not None:
            # Scale the isolated braid relative to the measured head width.
            diameter=float(np.clip(report["braid"]["width"],span[0]*.09,span[0]*.16))
            report["braid"]["fitted_diameter"]=diameter
            report["braid"]["width_scale"]=diameter/max(report["braid"]["width"],1e-9)
            def strand(name, centers, radius, material):
                centers=np.asarray(centers); vv=[]; ff=[]; uvv=[]
                for j,p in enumerate(centers):
                    axis=centers[min(j+1,len(centers)-1)]-centers[max(0,j-1)]
                    axis/=max(np.linalg.norm(axis),1e-9)
                    n=p-mid; n-=axis*np.dot(n,axis); n/=max(np.linalg.norm(n),1e-9)
                    b=np.cross(axis,n)
                    for k,ang in enumerate(np.linspace(0,2*np.pi,12,endpoint=False)):
                        vv.append(tuple(p+radius*(n*np.cos(ang)+b*np.sin(ang))))
                        uvv.append((.32+.36*k/11,.22+.56*j/(len(centers)-1)))
                for j in range(len(centers)-1):
                    for k in range(12):
                        i=j*12+k; q=j*12+(k+1)%12; ff.append((i,q,q+12,i+12))
                ff.extend([tuple(reversed(range(12))),tuple(range(len(vv)-12,len(vv)))])
                mesh=bpy.data.meshes.new(name); mesh.from_pydata(vv,[],ff); mesh.update()
                ob=bpy.data.objects.new(name,mesh); bpy.context.collection.objects.link(ob)
                uv=mesh.uv_layers.new()
                for loop in mesh.loops: uv.data[loop.index].uv=uvv[loop.vertex_index]
                mesh.materials.append(material)
                for poly in mesh.polygons: poly.use_smooth=True
                parts.append(ob)
            for side in (-1,1):
                paths=[[],[],[]]
                for t in np.linspace(0,1,144):
                    theta=side*(2.85-2.70*t)+(parting-.5)*.6*(1-t)+flow_bias*.15*np.sin(np.pi*t)
                    z=lo[2]+span[2]*(.98-.49*t**1.35)
                    radial=np.array([np.sin(theta),np.cos(theta),0.])
                    tangent=np.array([radial[1],-radial[0],0.])
                    center=mid.copy(); center[2]=z
                    hit,_,_,_=tree.ray_cast(Vector(center+radial*max(span)*2),Vector(-radial))
                    if hit is None: continue
                    base=np.array(hit)+radial*(diameter*.30+span[0]*.018)
                    if t<.32:
                        top,_,_,_=tree.ray_cast(Vector((base[0],base[1],hi[2]+span[2])),Vector((0,0,-1)))
                        if top is not None: base[2]=max(base[2],top.z+diameter*.25*(1-t/.32))
                    for k in range(3):
                        phase=2*np.pi*(max(3,min(12,int(report["braid"]["length"]/max(diameter,1e-6))))*t+k/3)
                        paths[k].append(base+diameter*.28*(tangent*np.cos(phase)+radial*np.sin(phase)))
                for k,path in enumerate(paths):
                    if len(path)>2: strand("braid_%s_%d"%(side,k),path,diameter*.30,rear.data.materials[0])
                if len(paths[0])>2: report["braid"]["path_length_"+str(side)]=float(np.linalg.norm(np.diff(paths[0],axis=0),axis=1).sum())
            for side in (-1,1):
                for k in range(3):
                    path=[]
                    for t in np.linspace(0,1,100):
                        theta=side*(1.55-1.40*t)
                        z=lo[2]+span[2]*(.30+.19*t+.035*np.sin(np.pi*t))
                        radial=np.array([np.sin(theta),np.cos(theta),0.])
                        tangent=np.array([radial[1],-radial[0],0.])
                        c=mid.copy(); c[2]=z
                        hit,_,_,_=tree.ray_cast(Vector(c+radial*max(span)*2),Vector(-radial))
                        if hit is None: continue
                        phase=2*np.pi*(4*t+k/3)
                        path.append(np.array(hit)+radial*(diameter*.42+diameter*.18*np.sin(phase))+tangent*diameter*.23*np.cos(phase))
                    if len(path)>2: strand("braid_lower_%s_%d"%(side,k),path,diameter*.24,rear.data.materials[0])
            parts.remove(braid); braid.hide_set(True); braid.hide_render=True
            report["braid"]["method"]="three-strand bilateral swept geometry; path provisional"
            if bun is not None:
                # Replace flat photo loft with overlapping curved coils.
                z=lo[2]+span[2]*.49
                c=mid.copy(); c[2]=z
                hit,_,_,_=tree.ray_cast(Vector(c+np.array([0,max(span)*2,0])),Vector((0,-1,0)))
                if hit is not None:
                    c=np.array(hit)+np.array([0,diameter*.65,0])
                    w=float(np.clip(report["bun"]["width"]*1.65,span[0]*.48,span[0]*.78))
                    report["bun"]["fitted_width"]=w
                    report["bun"]["width_scale"]=w/max(report["bun"]["width"],1e-9)
                    coil_count=int(np.clip(round(w/max(diameter,1e-6)),3,10))
                    for k in range(coil_count):
                        path=[]
                        for t in np.linspace(0,1,96):
                            ang=2*np.pi*t+k*2*np.pi/coil_count
                            path.append(c+np.array([w*(.12+.045*k)*np.cos(ang),diameter*.35*np.sin(ang*2+k),w*(.10+.035*k)*np.sin(ang)]))
                        strand("bun_coil_%d"%k,path,diameter*.30,rear.data.materials[0])
                    parts.remove(bun); bun.hide_set(True); bun.hide_render=True
                    report["bun"]["method"]="overlapping volumetric coils; placement provisional"

        for old in (rear,fringe):
            if old is not None and old in parts:
                parts.remove(old); old.hide_set(True); old.hide_render=True
        report["scalp_locks"]={"count":count,"placement_estimated":True,"method":"per-vertex scalp sampling"}
    # Fixed-camera visual hull: use registered assembly masks, never resize to scalp height.
    # Keep the hull as a guide and constrain existing locks to its measured envelope.
    from regression import project, evaluate
    registered=refs or {}
    if len(registered)>=2:
        from scipy.ndimage import distance_transform_edt
        fields=[]
        for name,view in registered.items():
            mask=view["mask"]>0
            if not mask.any(): continue
            field=distance_transform_edt(~mask).astype(np.float32)
            fields.append((np.asarray(view["projection"]),field))
        before=evaluate([head]+parts,registered,out/"before_hull")
        snapshots=[(o,np.array([tuple(v.co) for v in o.data.vertices])) for o in parts]
        for ob,base in snapshots:
            if ob.name.startswith(("hair_ribbon","hair_clasp")): continue
            if ob.data.shape_keys: continue
            xyz=base.copy()
            matrix=np.asarray(ob.matrix_world)
            for iteration in range(12):
                world=xyz@matrix[:3,:3].T+matrix[:3,3]
                delta=np.zeros_like(xyz); count=np.zeros(len(xyz))
                for p,field in fields:
                    uv=np.rint(world@p[:,:3].T+p[:,3]).astype(int)
                    h,w=field.shape
                    valid=(uv[:,0]>=0)&(uv[:,0]<w)&(uv[:,1]>=0)&(uv[:,1]<h)
                    idx=np.flatnonzero(valid)
                    x,y=uv[idx].T
                    bad=field[y,x]>2
                    idx,x,y=idx[bad],x[bad],y[bad]
                    if not len(idx): continue
                    gx=(field[y,np.minimum(x+1,w-1)]-field[y,np.maximum(x-1,0)])*.5
                    gy=(field[np.minimum(y+1,h-1),x]-field[np.maximum(y-1,0),x])*.5
                    shift=-np.column_stack((gx,gy))*np.minimum(field[y,x],12)[:,None]
                    delta[idx]+=shift@np.linalg.pinv(p[:,:3]@matrix[:3,:3]).T
                    count[idx]+=1
                step=delta/np.maximum(count[:,None],1)
                if not np.any(count): break
                trial=xyz+step*.65
                for i in np.flatnonzero(count):
                    wp=matrix[:3,:3]@trial[i]+matrix[:3,3]
                    hit,normal,_,_=tree.find_nearest(Vector(wp))
                    if hit is not None and (Vector(wp)-hit).dot(normal)<.0005: trial[i]=xyz[i]
                xyz=trial
            ob.data.vertices.foreach_set("co",xyz.astype(np.float32).ravel()); ob.data.update()
        bpy.context.view_layer.update()
        after=evaluate([head]+parts,registered,out/"after_hull")
        accepted=all(after[k]["iou"]>=before[k]["iou"] for k in before)
        if not accepted:
            for ob,base in snapshots:
                ob.data.vertices.foreach_set("co",base.astype(np.float32).ravel()); ob.data.update()
            bpy.context.view_layer.update()
        report["fixed_camera_hull_constraint"]={"before":before,"after":after,"accepted":accepted,"views":list(registered),"complete_ten_views":len(registered)==10}
    # Carve a bounded stock using fixed assembly cameras. Retain only missing
    # exterior volume, never replace the scalp with an opaque full-head shell.
    if len(registered)==10 and all(v.get('hair_only_verified',False) for v in registered.values()):
        from skimage.measure import marching_cubes
        from scipy.ndimage import binary_dilation, label
        resolution=160
        lower=lo-span*.25; upper=hi+span*.35
        spacing=(upper-lower)/(resolution-1)
        axes=[np.linspace(lower[i],upper[i],resolution) for i in range(3)]
        grid=np.stack(np.meshgrid(*axes,indexing="ij"),axis=-1)
        flat=grid.reshape(-1,3)
        keep=np.ones(len(flat),dtype=bool)
        for view in registered.values():
            p=np.asarray(view["projection"]); mask=view["mask"]>0
            for start in range(0,len(flat),200000):
                end=min(start+200000,len(flat))
                uv=np.rint(flat[start:end]@p[:,:3].T+p[:,3]).astype(int)
                x,y=uv.T; h,w=mask.shape
                valid=(x>=0)&(x<w)&(y>=0)&(y<h)
                inside=np.zeros(len(x),bool); inside[valid]=mask[y[valid],x[valid]]
                keep[start:end]&=inside
        # Limit additions to rays where the existing assembly misses the source.
        missing_support=np.zeros(len(flat),np.uint8)
        for view in registered.values():
            p=np.asarray(view["projection"]); mask=view["mask"]>0
            actual=project([head]+parts,p,mask.shape)>0
            missing=mask&~actual
            for start in range(0,len(flat),200000):
                end=min(start+200000,len(flat))
                uv=np.rint(flat[start:end]@p[:,:3].T+p[:,3]).astype(int)
                x,y=uv.T; h,w=mask.shape
                valid=(x>=0)&(x<w)&(y>=0)&(y<h)
                votes=np.zeros(len(x),np.uint8); votes[valid]=missing[y[valid],x[valid]]
                missing_support[start:end]+=votes
        candidate=np.flatnonzero(keep&(missing_support>=2)&(flat[:,2]>lo[2]+span[2]*.25))
        volume=np.zeros(len(flat),bool)
        for i in candidate:
            hit,normal,_,_=tree.find_nearest(Vector(flat[i]))
            if hit is not None and (Vector(flat[i])-hit).dot(normal)>.001:
                volume[i]=True
        volume=volume.reshape((resolution,)*3)
        volume=binary_dilation(volume,iterations=1)&keep.reshape(volume.shape)
        labels,n=label(volume)
        counts=np.bincount(labels.ravel()); additions=[]
        baseline=evaluate([head]+parts,registered,out/"before_stock")
        for k in np.argsort(counts[1:])[::-1][:12]+1:
            if counts[k]<32: continue
            v,f,_,_=marching_cubes(np.pad(labels==k,1).astype(np.float32),.5,spacing=tuple(spacing))
            v+=lower-spacing
            mesh=bpy.data.meshes.new("hair_stock_%d"%k); mesh.from_pydata(v.tolist(),[],f.tolist()); mesh.update()
            ob=bpy.data.objects.new(mesh.name,mesh); bpy.context.collection.objects.link(ob)
            if rear is not None and rear.data.materials: mesh.materials.append(rear.data.materials[0])
            for poly in mesh.polygons: poly.use_smooth=True
            bpy.context.view_layer.update()
            trial=evaluate([head]+parts+[ob],registered)
            if all(trial[d]["iou"]>=baseline[d]["iou"] for d in baseline) and any(trial[d]["iou"]>baseline[d]["iou"] for d in baseline):
                parts.append(ob); additions.append(ob.name); baseline=trial
            else: bpy.data.objects.remove(ob,do_unlink=True)
        report["stock_recovery"]={"resolution":resolution,"added":additions,"views":list(registered),"scores":evaluate([head]+parts,registered,out/"after_stock"),"semantic_verified":False}
    else:
        report["stock_recovery"]={"skipped":True,"reason":"Requires ten independently calibrated hair-only masks; assembly masks cannot identify hair."}
    # Preserve the accepted silhouette across downstream attachment and accessory fitting.
    baseline_final=evaluate([head]+parts,registered,out/"pre_assy_4k") if registered else {}
    neutral_snapshot=[(o,np.array([tuple(v.co) for v in o.data.vertices]),o.matrix_world.copy()) for o in parts]
    report["attachment_fit"]=fit_attachment(parts,head,tree,lo,hi)
    from hair_registered_fit import fit
    report["registered_regression"]=fit(head,parts,refs or {},root)
    report["accessory_fit"]=fit_accessories(parts,span)
    from regression import evaluate
    if refs:
        final=evaluate([head]+parts,refs,out/"final_overlay")
        if any(final[k]["iou"]<baseline_final[k]["iou"] for k in baseline_final):
            for ob,coords,matrix in neutral_snapshot:
                if len(ob.data.vertices)==len(coords):
                    ob.data.vertices.foreach_set("co",coords.astype(np.float32).ravel())
                    ob.data.update()
                ob.matrix_world=matrix
            bpy.context.view_layer.update()
            final=evaluate([head]+parts,refs,out/"final_overlay")
            report["assy_rollback"]=True
        report["final_overlay"]=final
        report["silhouette_gate"]=len(refs)==10 and all(v["iou"]>=.95 for v in final.values())
    # Reject runaway geometry before export; evaluate world-space bounds.
    rejected=[]
    for ob in list(parts):
        coords=np.asarray([tuple(ob.matrix_world@v.co) for v in ob.data.vertices])
        if not len(coords) or not np.isfinite(coords).all() or np.any(coords<lo-span*.45) or np.any(coords>hi+span*.45):
            rejected.append(ob.name)
            parts.remove(ob)
            bpy.data.objects.remove(ob,do_unlink=True)
    report["runaway_geometry_rejected"]=rejected
    if not parts: raise ValueError("No isolated hair sources available")
    bpy.ops.object.select_all(action="DESELECT")
    for obj in parts: obj.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(out/"hair_only.glb"),export_format="GLB",use_selection=True)
    head.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(out/"head_hair_review_only.glb"),export_format="GLB",use_selection=True)
    for obj in parts: obj.hide_set(False); obj.hide_render=False; obj.select_set(False)
    result={"method":"independent source silhouette lofts","parts":report,"releaseApproved":False,"directional_profiles":sorted(profiles),"registration_method":"normalized silhouette bounds; provisional","assembly_registration_verified":False,"excluded_from_combined_review":False}
    (out/"audit.json").write_text(json.dumps(result,indent=2))
    return result
