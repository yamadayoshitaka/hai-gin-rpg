"""P437: continuous parametric groom trial on final evaluated scalp.
No visual-hull intersection or spatial partition. Source-constrained guides
with explicitly inferred hidden depth, separate UVs and a source bow.
Not a production-certified reconstruction."""
import math
from pathlib import Path
import bpy,bmesh
import numpy as np
from mathutils import Vector
from scipy import ndimage as ndi
from scipy.interpolate import CubicSpline
from PIL import Image

def build(scene,head,neutral,views,polar,load,mask,blue,O,A,save,projector):
    import cv2
    names={1:"crown",2:"fringe_L",3:"fringe_R",4:"sideburn_L",5:"sideburn_R",6:"rear_base",7:"braid_L",8:"braid_R",9:"bun",10:"nape_L",11:"ribbon",12:"nape_R"}
    parts=[];movable={}
    ztop=float(head[:,2].max());zbottom=float(head[:,2].min());H=ztop-zbottom
    assert .7<H<1.4
    sample=head[(head[:,2]>zbottom+.65*H)&(head[:,2]<zbottom+.85*H)]
    assert len(sample)>100
    center=np.array([np.median(sample[:,0]),(np.quantile(sample[:,1],.08)+np.quantile(sample[:,1],.92))/2,zbottom+.71*H])
    def unit(v):
        v=np.asarray(v,float);return v/max(1e-10,np.linalg.norm(v))
    def scalp(phi,theta):
        d=np.array([math.sin(phi)*math.sin(theta),-math.cos(phi)*math.sin(theta),math.cos(theta)])
        hit,no,_,_=neutral.ray_cast(Vector(center+2*d),Vector(-d),4.)
        if hit is None:raise RuntimeError("final scalp ray missing")
        return np.asarray(hit,float),unit(np.asarray(no,float))
    def shell(phi,theta,offset):
        p,n=scalp(phi,theta);return p+n*offset
    def project(v,p):
        return np.array([v["cx"]+v["h"]*(p@v["axis"]),v["top"]+v["h"]*(1-p[2])])
    def source_value(v,p,field="mask"):
        x,y=project(v,p);m=v[field];i=int(round(y));j=int(round(x))
        return bool(0<=i<m.shape[0] and 0<=j<m.shape[1] and m[i,j])
    # Choose the lower scalp edge by observing the corresponding source
    # coverage along an actual ray-sampled surface. The search is bounded
    # by a broad anatomical prior; unknown occluded roots are inferred.
    # Measure a continuous scalp boundary and radial thickness against
    # calibrated native hair observations, not the old shallow fixed cap.
    angles=np.arange(120)*2*math.pi/120
    edges=[];edge_observed=[];profiles=[]
    for phi in angles:
        v=views[min(views,key=lambda n:abs(math.atan2(math.sin(phi-math.radians(views[n]["a"])),math.cos(phi-math.radians(views[n]["a"])))))]
        direction=math.cos(phi)
        limit=1.62+.56*(1-direction)/2
        cand=np.linspace(.18,limit,72)
        flags=[];thick=[]
        for t in cand:
            p,no=scalp(phi,t)
            offsets=np.linspace(.006*H,.16*H,21)
            samples=p[None,:]+offsets[:,None]*no[None,:]
            conf,_=projector.sample(samples,np.repeat(no[None,:],len(samples),axis=0))
            votes=(conf>.36).tolist()
            idx=np.flatnonzero(votes)
            flags.append(bool(len(idx)))
            # Use first foreground run beginning near scalp; do not jump
            # across an unobserved gap to a bow or another free lock.
            if len(idx) and idx[0]<=4:
                end=idx[0]
                while end+1<len(votes) and votes[end+1]:end+=1
                thick.append(float(offsets[end]))
            else:thick.append(.018*H)
        f=ndi.binary_closing(np.array(flags),structure=np.ones(5,bool))
        good=np.flatnonzero(f)
        # Source evidence must continue from the crown. Infer only
        # short occluded intervals and avoid cutting a visible back panel.
        stop=0
        for j in range(len(cand)):
            if f[j]:stop=j
            elif j-stop>7 and j>12:break
        selected=float(cand[stop]) if stop>8 else float(cand[max(9,len(cand)//2)])
        # Near the front opening don't cover the central forehead.
        if direction>.65:selected=min(selected,1.13+.33*(1-direction))
        edges.append(selected);edge_observed.append(stop>8)
        profiles.append(np.interp(np.linspace(0,selected,40),cand,np.array(thick)))
    edges=ndi.gaussian_filter1d(edges,2.0,mode="wrap")
    profiles=ndi.gaussian_filter(np.asarray(profiles),(2.,1.6),mode=("wrap","nearest"))
    def edge(phi):
        return float(np.interp(phi%(2*math.pi),np.r_[angles,2*math.pi],np.r_[edges,edges[0]]))
    def thick_at(i,t):
        return float(np.interp(t,np.linspace(0,1,40),profiles[i]))
    # Source-derived strand color strip, continuous UV along every sweep.
    # No directional projection onto individual polygons.
    v=views["back"];rgb=v["rgb"];r,g,b=rgb.astype(np.int16).transpose(2,0,1)
    good=ndi.binary_erosion(v["mask"],iterations=4)&~v["ribbon"]&((g-np.maximum(r,b))<12)&(r>55)
    yy,xx=np.where(good);assert len(xx)>100
    target=np.array([np.median(xx),np.quantile(yy,.30)])
    distance=ndi.distance_transform_edt(good);valid=np.argwhere(distance>=12)
    if len(valid):
        sy,sx=valid[np.argmin((valid[:,0]-target[1])**2+(valid[:,1]-target[0])**2)]
    else:sy,sx=np.unravel_index(np.argmax(distance),distance.shape)
    _,idx=ndi.distance_transform_edt(~good,return_indices=True)
    clean=rgb.copy();clean[~good]=rgb[idx[0][~good],idx[1][~good]]
    strip=clean[max(0,sy-24):sy+25,max(0,sx-12):sx+13]
    assert strip.size>0
    # Mirror repeat source fibers rather than introduce atlas seams.
    tile=np.asarray(Image.fromarray(strip).resize((128,256),Image.Resampling.LANCZOS))
    tex=np.concatenate((tile,tile[:,::-1]),axis=1);tex=np.concatenate((tex,tex[::-1]),axis=0)
    texpath=O/"p437_source_fiber_tile.png";Image.fromarray(tex).save(texpath)
    def material(name,color,rough=.48,image=None):
        m=bpy.data.materials.new(name);m.use_nodes=True;m.diffuse_color=(*color,1)
        bs=m.node_tree.nodes.get("Principled BSDF");bs.inputs["Base Color"].default_value=(*color,1);bs.inputs["Roughness"].default_value=rough
        if image:
            im=bpy.data.images.load(str(image.resolve()));im.pack()
            node=m.node_tree.nodes.new("ShaderNodeTexImage");node.image=im
            m.node_tree.links.new(node.outputs["Color"],bs.inputs["Base Color"])
        return m
    tone=np.median(rgb[good],axis=0)/255
    hair=material("P437 continuous fiber UV",tuple(tone),.45,texpath)
    dark=material("P437 ribbon navy",(.035,.052,.10),.62)
    def newdata():return {"v":[],"f":[],"uv":[],"guides":[]}
    def mesh(name,data,mat,moves=False):
        assert len(data["v"])>=8 and len(data["f"])>=6,name
        me=bpy.data.meshes.new("P437_"+name);me.from_pydata([tuple(v) for v in data["v"]],[],data["f"]);me.update()
        uv=me.uv_layers.new(name="Continuous flow")
        for poly in me.polygons:
            poly.use_smooth=True
            us=[data["uv"][me.loops[i].vertex_index][0] for i in poly.loop_indices]
            wrap=(max(us)-min(us)>.75 and mat==hair)
            for i in poly.loop_indices:
                u,v=data["uv"][me.loops[i].vertex_index]
                uv.data[i].uv=(u+1 if wrap and u<.25 else u,v)
        me.materials.append(mat)
        bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));boundary=sum(e.is_boundary for e in bm.edges);bm.to_mesh(me);bm.free();me.update()
        ob=bpy.data.objects.new("Character_hair_"+name,me);scene.collection.objects.link(ob)
        parts.append(ob);movable[ob.name]=moves
        A["parts"][name]={"generated":True,"vertices":len(me.vertices),"faces":len(me.polygons),"boundary_edges":int(boundary),"continuous_guides":len(data["guides"]),"movable":moves,"method":"parametric surface or continuous tapered sweep","hidden_depth_inferred":True}
        A.setdefault("p437_guides",{})[name]=data["guides"]
        return ob
    def sweep(data,points,width,depth,axis=(1,0,0),sides=14,radial=False):
        # Native Blender Bezier curve, elliptical bevel profile, per-knot
        # radius and twist. Convert to actual closed mesh before assembly.
        p=np.asarray(points,float)
        keep=np.r_[True,np.linalg.norm(np.diff(p,axis=0),axis=1)>1e-6]
        p=p[keep];assert len(p)>=3
        n=len(p);arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
        assert arc[-1]>.001
        t=arc/arc[-1]
        def vals(v):
            a=np.asarray(v,float)
            return np.full(n,float(a)) if a.ndim==0 else np.interp(t,np.linspace(0,1,len(a)),a)
        rw=np.maximum(vals(width),.0008*H);rd=np.maximum(vals(depth),.0006*H)
        ratio=float(np.clip(np.median(rd/rw),.20,1.8))
        profile=bpy.data.curves.new("P440 bevel ellipse","CURVE")
        profile.dimensions="2D";profile.resolution_u=1
        sp=profile.splines.new("POLY");sp.points.add(sides-1)
        for j,k in enumerate(sp.points):
            a=j*2*math.pi/sides;k.co=(math.cos(a),ratio*math.sin(a),0,1)
        sp.use_cyclic_u=True
        bevel=bpy.data.objects.new("P440 bevel template",profile)
        scene.collection.objects.link(bevel);bevel.hide_render=True
        cu=bpy.data.curves.new("P440 native Bezier strand","CURVE")
        cu.dimensions="3D";cu.resolution_u=10;cu.render_resolution_u=10
        cu.twist_mode="MINIMUM";cu.bevel_mode="OBJECT";cu.bevel_object=bevel;cu.use_fill_caps=True
        sp=cu.splines.new("BEZIER");sp.bezier_points.add(n-1)
        for j,k in enumerate(sp.bezier_points):
            k.co=tuple(p[j]);k.handle_left_type="AUTO";k.handle_right_type="AUTO"
            k.radius=float(rw[j]);k.tilt=0.
        ob=bpy.data.objects.new("P440 guide",cu);scene.collection.objects.link(ob)
        bpy.context.view_layer.update()
        dg=bpy.context.evaluated_depsgraph_get();ev=ob.evaluated_get(dg)
        me=bpy.data.meshes.new_from_object(ev,preserve_all_data_layers=True,depsgraph=dg)
        # Assign continuous longitudinal UV from the nearest guide station.
        from scipy.spatial import cKDTree
        dense_t=np.linspace(0,1,max(96,n*10))
        path=CubicSpline(t,p,axis=0,bc_type="natural")(dense_t)
        xyz=np.array([tuple(v.co) for v in me.vertices]);_,ii=cKDTree(path).query(xyz)
        off=len(data["v"])
        for j,v in enumerate(xyz):
            k=int(ii[j]);c=path[k];tangent=unit(path[min(k+1,len(path)-1)]-path[max(0,k-1)])
            pref=unit(c-center) if radial else np.asarray(axis,float)
            ex=pref-tangent*np.dot(pref,tangent)
            if np.linalg.norm(ex)<1e-5:ex=np.cross(tangent,[0,0,1] if abs(tangent[2])<.95 else [1,0,0])
            ex=unit(ex);ey=unit(np.cross(tangent,ex))
            a=math.atan2((v-c)@ey,(v-c)@ex)/(2*math.pi)%1.
            hit,no,_,_=neutral.find_nearest(Vector(v))
            if hit is not None and float((Vector(v)-hit).dot(no))<.004*H:
                v=np.asarray(hit+no*(.004*H))
            data["v"].append(v);data["uv"].append((a,float(dense_t[k])))
        data["f"].extend(tuple(off+i for i in f.vertices) for f in me.polygons)
        data["guides"].append({"method":"Blender BEZIER curve to bevel mesh","root":p[0].tolist(),"tip":p[-1].tolist(),"knots":n,"vertices":len(me.vertices),"bevel_ellipse_ratio":ratio,"depth_inferred":True})
        bpy.data.meshes.remove(me);bpy.data.objects.remove(ob,do_unlink=True);bpy.data.objects.remove(bevel,do_unlink=True)
        bpy.data.curves.remove(cu);bpy.data.curves.remove(profile)
    def card(data,points,width,depth,axis=(1,0,0),radial=False):
        # Actual Blender Bezier guide; quad strip follows the curve.
        # Build a curved cross-section and a closed thin solid, rather
        # than sweeping a circular rope or extruding a whole silhouette.
        from mathutils.geometry import interpolate_bezier
        p=np.asarray(points,float)
        keep=np.r_[True,np.linalg.norm(np.diff(p,axis=0),axis=1)>1e-6];p=p[keep]
        assert len(p)>=3
        cu=bpy.data.curves.new("P441 card guide","CURVE");cu.dimensions="3D"
        sp=cu.splines.new("BEZIER");sp.bezier_points.add(len(p)-1)
        for k,co in zip(sp.bezier_points,p):
            k.co=tuple(co);k.handle_left_type="AUTO";k.handle_right_type="AUTO"
        ob=bpy.data.objects.new("P441 guide",cu);scene.collection.objects.link(ob);bpy.context.view_layer.update()
        # Read native Bezier handles, not a separate unrelated spline.
        q=[]
        for j in range(len(p)-1):
            a,b=sp.bezier_points[j:j+2]
            q.extend(interpolate_bezier(a.co,a.handle_right,b.handle_left,b.co,5)[:-1])
        q.append(sp.bezier_points[-1].co.copy())
        path=np.array([tuple(x) for x in q]);arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))];arc/=max(arc[-1],1e-8)
        def rr(v):
            z=np.asarray(v,float)
            return np.full(len(path),float(z)) if z.ndim==0 else np.interp(arc,np.linspace(0,1,len(z)),z)
        rw=np.maximum(rr(width),.0008*H);rd=np.maximum(rr(depth),.0006*H)
        N=len(path);C=9;off=len(data["v"]);previous=None;sections=[];thickness=[]
        for i,c in enumerate(path):
            t=unit(path[min(i+1,N-1)]-path[max(0,i-1)])
            # Broad card face follows local scalp normal or frontal
            # direction, with parallel transport to prevent abrupt flips.
            outward=unit(c-center) if radial else unit(np.array([.35*np.sign(c[0]),-1.,.12]))
            ex=np.cross(t,outward)
            if np.linalg.norm(ex)<1e-6:ex=np.cross(t,[1,0,0])
            ex=unit(ex)
            if previous is not None and previous@ex<0:ex=-ex
            previous=ex;ey=unit(np.cross(ex,t))
            if ey@outward<0:ey=-ey
            # Measure contiguous thickness in a registered horizontal
            # source whose image plane best observes this cross section.
            # Do not fill a remote mask island across the face aperture.
            vv=max(views.values(),key=lambda v:abs(float(np.dot(ey,v["axis"]))))
            m=vv["mask"]&~vv["ribbon"]
            offsets=np.linspace(-.065*H,.095*H,65)
            xyz=c+offsets[:,None]*ey
            xx=vv["cx"]+vv["h"]*(xyz@vv["axis"])
            yy=vv["top"]+vv["h"]*(1-xyz[:,2])
            support=ndi.map_coordinates(m.astype(np.float32),[yy,xx],order=1,mode="constant",cval=0)>.5
            valid=np.flatnonzero(support)
            observed=0.
            if len(valid):
                k=int(valid[np.argmin(abs(offsets[valid]))])
                if abs(offsets[k])<.022*H:
                    l=r=k
                    while l>0 and support[l-1]:l-=1
                    while r+1<len(support) and support[r+1]:r+=1
                    observed=float(offsets[r]-offsets[l])
            thick=float(np.clip(.32*observed if observed else rd[i],.0016*H,min(.044*H,max(.003*H,rw[i]*.9))))
            thickness.append(thick)
            section=[]
            for j in range(C):
                u=2*j/(C-1)-1
                pos=c+ex*rw[i]*u+ey*max(rd[i],thick*.7)*(1-u*u)
                # Apply the same correction to both thickness layers.
                hit,no,_,_=neutral.find_nearest(Vector(pos))
                if hit is not None and float((Vector(pos)-hit).dot(no))<.006*H:pos=np.asarray(hit+no*.006*H)
                section.append((pos,ey))
            sections.append(section)
        for layer in (0,1):
            for i,section in enumerate(sections):
                for j,(pos,ey) in enumerate(section):
                    # Rounded variable-thickness closed mesh, not
                    # a uniform razor-thin plate. Both surfaces checked.
                    u=2*j/(C-1)-1
                    q=pos-ey*thickness[i]*(.22+.78*math.sqrt(max(0,1-u*u)))*layer
                    hit,no,_,_=neutral.find_nearest(Vector(q))
                    if hit is not None and float((Vector(q)-hit).dot(no))<.004*H:
                        q=np.asarray(hit+no*.004*H)
                    data["v"].append(q)
                    data["uv"].append((j/(C-1),float(arc[i])))
        count=N*C
        for layer in (0,1):
            b=off+layer*count
            for i in range(N-1):
                for j in range(C-1):
                    a=b+i*C+j;f=(a,a+1,a+1+C,a+C);data["f"].append(f if layer==0 else f[::-1])
        for i in range(N-1):
            for j in (0,C-1):
                a=off+i*C+j;b=a+C;data["f"].append((a,b,b+count,a+count))
        for i in (0,N-1):
            for j in range(C-1):
                a=off+i*C+j;data["f"].append((a,a+1,a+1+count,a+count))
        data["guides"].append({"method":"native Bezier guide + curved quad card + closed thickness","root":path[0].tolist(),"tip":path[-1].tolist(),"knots":len(p),"sections":N,"thickness_min":float(min(thickness)),"thickness_max":float(max(thickness)),"source_depth_estimate":True})
        # Retain the editable guide in the scene, hidden from renders.
        ob.hide_render=True;ob.hide_set(True)
    # A thin continuous scalp-fitted underlayer prevents holes; the visible
    # mass is shaped by independent flowing locks and braid geometry.
    data=newdata();rings=36;N=len(angles)
    for layer,offset in ((0,.008*H),(1,.034*H)):
        for i,phi in enumerate(angles):
            for j in range(rings):
                t=j/(rings-1);theta=.018+(edge(phi)-.018)*t
                data["v"].append(shell(phi,theta,offset if layer==0 else np.clip(thick_at(i,t)*.84,.018*H,.115*H)));data["uv"].append((i/N,t))
    count=N*rings
    for layer in (0,1):
        off=layer*count
        for i in range(N):
            for j in range(rings-1):
                a=off+i*rings+j;b=off+((i+1)%N)*rings+j
                face=(a,b,b+1,a+1);data["f"].append(face if layer else face[::-1])
        data["f"].append(tuple(off+i*rings for i in (range(N) if layer else range(N-1,-1,-1))))
    for i in range(N):
        a=i*rings+rings-1;b=((i+1)%N)*rings+rings-1
        data["f"].append((a,b,b+count,a+count))
    data["guides"].append({"type":"scalp surface","angular_samples":N,"longitudinal_samples":rings,"edge_angles":edges.tolist()})
    mesh("crown",data,hair)
    # Direct row-by-row measurements of the isolated source. No scalp
    # coverage test is allowed to erase the free-hanging portion.
    def runs(row):
        q=np.flatnonzero(np.diff(np.r_[False,row,False].astype(np.int8)))
        return [(int(a),int(b)) for a,b in zip(q[::2],q[1::2]) if b-a>=1]
    def intervals(v,z,sign=None):
        y=int(round(v["top"]+(1-z)*v["h"]))
        m=v["mask"]&~v["ribbon"]
        if y<0 or y>=len(m):return []
        out=[]
        for a,b in runs(m[y]):
            lo,hi=(a-v["cx"])/v["h"],(b-v["cx"])/v["h"]
            if sign is not None:
                if sign>0:lo=max(lo,.003*H)
                else:hi=min(hi,-.003*H)
            if hi>lo:out.append((lo,hi))
        return out
    def depth_intervals(v,z):
        return sorted([tuple(sorted((a*v["axis"][1],b*v["axis"][1]))) for a,b in intervals(v,z)])
    def source_extent(v,sign):
        y,x=np.where(v["mask"]&~v["ribbon"])
        u=(x-v["cx"])/v["h"];z=1-(y-v["top"])/v["h"]
        q=u*sign>.008*H
        assert q.any()
        return float(z[q].min()),float(z[q].max())
    def exterior_y(x,z,y,front=True):
        # Along the camera ray, keep x/z intact so clearance cannot
        # silently shrink the source outline or drag a lock onto an ear.
        side=-1 if front else 1
        hit,_,_,_=neutral.ray_cast(Vector((x,side*2,z)),Vector((0,-side,0)),4.)
        if hit is None:return y
        return min(y,hit.y-.013*H) if front else max(y,hit.y+.013*H)
    def observed_guide(sign,kind,front=True):
        f=views["front" if front else "back"]
        side=views["left90" if sign>0 else "right90"]
        projected_sign=sign if front else -sign
        tip,high=source_extent(f,projected_sign)
        # Root is on the actual forehead/temple/nape, not the image edge.
        if front:
            root=shell(sign*(.38 if kind=="fringe" else 1.18),.57 if kind=="fringe" else 1.15,.035*H)
        else:root=shell(sign*2.40,1.58,.028*H)
        high=min(high,float(root[2]))
        rows=np.arange(round(f["top"]+(1-high)*f["h"]),round(f["top"]+(1-tip)*f["h"])+1)
        zz=1-(rows-f["top"])/f["h"]
        obs=[];prev=None
        for z in zz:
            ints=intervals(f,z,projected_sign)
            if not ints:continue
            # Front inner boundary follows the face aperture; outer
            # intervals contain temple and fine loose locks.
            ints=sorted(ints,key=lambda ab:abs(np.mean(ab)))
            lo,hi=ints[0] if kind=="fringe" else ints[-1]
            if len(ints)==1:
                if front and kind=="fringe":
                    mid=(lo+hi)/2
                    if projected_sign>0:hi=lo+.68*(hi-lo)
                    else:lo=hi-.68*(hi-lo)
                elif kind=="sideburn":
                    if projected_sign>0:lo=lo+.52*(hi-lo)
                    else:hi=hi-.52*(hi-lo)
            cx=(lo+hi)/2*(1 if front else -1)
            width=max(.0012*H,(hi-lo)/2)
            ds=depth_intervals(side,z)
            if ds:
                # Use the actual side view's anterior/posterior envelope.
                aa,bb=ds[0] if front else ds[-1]
                cy=aa+.33*(bb-aa) if front else bb-.30*(bb-aa)
            elif prev is not None:cy=prev
            else:cy=root[1]
            cy=exterior_y(cx,z,cy,front)
            prev=cy;obs.append((cx,cy,z,width))
        assert len(obs)>=5,(kind,sign,"isolated source rows missing")
        obs=np.array(obs);order=np.argsort(-obs[:,2]);obs=obs[order]
        # Fill gaps caused by the ribbon, preserving observed endpoints.
        z=np.linspace(obs[0,2],obs[-1,2],max(36,min(180,len(obs)*2)))
        path=np.column_stack([np.interp(z,obs[::-1,2],obs[::-1,i]) for i in (0,1)]+[z])
        width=np.interp(z,obs[::-1,2],obs[::-1,3])
        path[:,:2]=ndi.gaussian_filter1d(path[:,:2],1.2,axis=0,mode="nearest")
        width=ndi.gaussian_filter1d(width,1.1,mode="nearest")
        # Root bridge: attachment is fixed on scalp, free geometry follows
        # original projected coordinates without length or width clamps.
        if np.linalg.norm(root-path[0])>.006:
            bridge=np.array([root,root*.67+path[0]*.33,root*.33+path[0]*.67])
            path=np.vstack((bridge,path));width=np.r_[width[0]*.55,width[0]*.8,width[0],width]
        for i in range(3,len(path)):path[i,1]=exterior_y(path[i,0],path[i,2],path[i,1],front)
        width[-1]=max(.0009*H,width[-1]*.45)
        A.setdefault("p442_isolated_guides",{})[kind+str(sign)]={"root":root.tolist(),"tip":path[-1].tolist(),"source_rows":len(obs),"source_bottom_z":tip,"min_width":float(width.min()),"max_width":float(width.max()),"depth_inferred_between_views":True}
        return path,width
    for sign,suffix in ((-1,"L"),(1,"R")):
        for kind in ("fringe","sideburn"):
            path,width=observed_guide(sign,kind);data=newdata()
            # Broad locks first, then tapered overlapping fibers. Keep the
            # original inner aperture and full observed vertical extent.
            for j in ((-.48,0,.48) if kind=="fringe" else (-.27,.27)):
                q=path.copy();q[:,0]+=j*width
                for i in range(3,len(q)):q[i,1]=exterior_y(q[i,0],q[i,2],q[i,1],True)
                card(data,q,width*(.60 if kind=="fringe" else .74),np.maximum(width*.24,.0011*H))
            mesh(kind+"_"+suffix,data,hair,True)
    # Rear flows run from the parting toward a shared nape anchor.
    data=newdata()
    for phi in np.linspace(.88,2*math.pi-.88,13):
        t=np.linspace(0,1,18)
        ph=phi+(math.pi-phi)*t**1.6
        theta=.22+(np.array([edge(x) for x in ph])-.27)*t
        pts=[shell(a,b,.040*H) for a,b in zip(ph,theta)]
        card(data,pts,np.linspace(.035,.018,18)*H,(.018+.012*np.sin(math.pi*t))*H,radial=True)
    mesh("rear_base",data,hair)
    # Three interwoven strands per braid, following the actual scalp.
    for sign,suffix in ((-1,"L"),(1,"R")):
        t=np.linspace(0,1,65);ph=sign*(.75+2.23*t);theta=np.array([edge(a) for a in ph])-.16+.06*np.sin(math.pi*t)
        path=np.array([shell(a,b,.052*H) for a,b in zip(ph,theta)])
        # Braid axis terminates at the rear knot, and each strand winds
        # continuously through the same guide instead of being sliced.
        data=newdata()
        for strand in range(3):
            pts=[]
            for i,p in enumerate(path):
                tangent=unit(path[min(i+1,len(path)-1)]-path[max(i-1,0)])
                normal=unit(p-center);a=unit(normal-tangent*(normal@tangent));b=unit(np.cross(tangent,a))
                phase=2*math.pi*(5.2*t[i]+strand/3)
                pts.append(p+(.028*H)*(a*math.cos(phase)+b*math.sin(phase)))
            taper=(.75+.25*np.sin(math.pi*t))*H
            sweep(data,pts,.038*taper,.028*taper,radial=True)
        mesh("braid_"+suffix,data,hair)
    # Rear loose locks use isolated rear and side source rows, with
    # ribbon pixels excluded. A separate object per side permits sway.
    for sign,suffix in ((-1,"L"),(1,"R")):
        data=newdata();path,width=observed_guide(sign,"nape",False)
        for j in (-.34,.34):
            q=path.copy();q[:,0]+=j*width
            for i in range(3,len(q)):q[i,1]=exterior_y(q[i,0],q[i,2],q[i,1],False)
            card(data,q,width*.72,np.maximum(width*.22,.001*H),radial=True)
        mesh("nape_"+suffix,data,hair,True)
    # Use calibrated rear blue bow location as bun/ribbon anchor.
    back=views["back"];yy,xx=np.where(back["ribbon"])
    assert len(xx)>100,"no observed rear ribbon"
    bow_x=float(np.median((back["cx"]-xx)/back["h"]));bow_z=float(np.median(1-(yy-back["top"])/back["h"]))
    nearby=head[abs(head[:,2]-bow_z)<.10*H]
    assert len(nearby)>20
    rear_y=float(np.quantile(nearby[:,1],.98));bun_center=np.array([bow_x,rear_y+.025*H,bow_z-.045*H])
    data=newdata()
    for j in range(8):
        a=2*math.pi*j/8;t=np.linspace(0,1,24);phase=a+1.25*math.pi*t
        pts=[bun_center+H*np.array([.075*math.sin(p)*math.sin(math.pi*u),.055*math.cos(p)*math.sin(math.pi*u),.105*(.5-u)]) for u,p in zip(t,phase)]
        sweep(data,pts,(.017+.015*np.sin(math.pi*t))*H,(.018+.010*np.sin(math.pi*t))*H,radial=True)
    mesh("bun",data,hair,True)
    # Bow relief reconstructed from its own 2-D detail silhouette.
    # The visible projection is triangulated directly, not extruded from
    # the intersection of unrelated hair projections.
    detail=load("detail_ribbon");dm=mask(detail);labs,num=ndi.label(dm);sizes=np.bincount(labs.ravel());sizes[0]=0;dm=labs==sizes.argmax()
    dy,dx=np.where(dm);assert len(dx)>100
    dx0,dx1=int(dx.min()),int(dx.max());dy0,dy1=int(dy.min()),int(dy.max())
    bx0,bx1=float(np.quantile(xx,.01)),float(np.quantile(xx,.99));by0,by1=float(np.quantile(yy,.01)),float(np.quantile(yy,.99))
    # Bow detail includes its gold clasp; map to blue bow extent in rear.
    sh=detail.shape[:2];good=ndi.binary_erosion(dm,iterations=2)
    if not good.any():good=dm
    _,idx=ndi.distance_transform_edt(~good,return_indices=True);clean=detail.copy();clean[~good]=detail[idx[0][~good],idx[1][~good]]
    tex=O/"p437_ribbon_source.png";Image.fromarray(clean).save(tex)
    ribbonmat=material("P437 source ribbon relief",(.04,.06,.12),.58,tex)
    # Generate a closed relief surface with 2-D sampling and a side wall.
    # One object, continuous material coordinates; depth is inferred.
    m=np.asarray(Image.fromarray(dm.astype(np.uint8)*255).resize((96,96),Image.Resampling.NEAREST))>127
    data=newdata();used={};boundary={}
    for i,j in np.argwhere(m):
        for a,b in ((i,j),(i,j+1),(i+1,j+1),(i+1,j)):
            if (a,b) in used:continue
            u=b/96;v=a/96;px=u*sh[1];py=v*sh[0]
            rx=bx0+(px-dx0)/max(1,dx1-dx0)*(bx1-bx0)
            ry=by0+(py-dy0)/max(1,dy1-dy0)*(by1-by0)
            x=(back["cx"]-rx)/back["h"];z=1-(ry-back["top"])/back["h"]
            # Subtle curved fabric relief; stand off behind the bun.
            y=rear_y+.083*H-.045*abs(x-bow_x)+.008*H*math.cos((u-.5)*4*math.pi)
            used[(a,b)]=len(data["v"]);data["v"].append((x,y,z));data["uv"].append((u,1-v))
    n=len(data["v"]);data["v"]+=[(x,y-.010*H,z) for x,y,z in data["v"][:n]];data["uv"]+=data["uv"][:n]
    for i,j in np.argwhere(m):
        face=tuple(used[k] for k in ((i,j),(i,j+1),(i+1,j+1),(i+1,j)))
        data["f"]+=[face,tuple(k+n for k in face[::-1])]
        for a,b in zip(face,face[1:]+face[:1]):
            e=tuple(sorted((a,b)))
            if e in boundary:del boundary[e]
            else:boundary[e]=(a,b)
    for a,b in boundary.values():data["f"].append((a,b,b+n,a+n))
    data["guides"].append({"source":"detail_ribbon","rear_blue_bbox":[bx0,by0,bx1,by1],"depth_inferred":True,"surface_cells":int(m.sum())})
    mesh("ribbon",data,ribbonmat,True)
    # Retain old audit fields required by downstream quality evaluation,
    # explicitly distinguish this method from the retired hull scores.
    A["opposite_source_consistency"]={"method":"not an opaque intersection; actual assembled render is authoritative","unverified":True}
    A["rounded_cross_sections"]={"method":"continuous swept elliptical rings and scalp surface","source_projection_proxy_only":False}
    A["p441_curve_card_contract"]={"visual_hull_used":False,"spatial_partition_used":False,"source_pixels_changed":False,"new_image_generation":False,"source_calibrated_final_head":True,"source_fiber_tile":str(texpath),"scalp_center":center.tolist(),"head_height":H,"observed_scalp_edge_samples":int(sum(edge_observed)),"measured_radial_profiles":profiles.tolist(),"revision":"P444","independent_braid_strands_per_side":3,"limitations":["Depth and hidden scalp boundary are inferred.","A thin scalp underlayer is a coverage support, not finished hair fibers.","Bow relief is not independently calibrated from every view.","Visual preview only; motion and release tests deferred."]}
    assert len(parts)==12
    save()
    return parts,movable,names
