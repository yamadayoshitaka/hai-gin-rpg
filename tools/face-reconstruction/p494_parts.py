"""P494 independent parts using existing source rail/mask observations.
Ear overlays and gathered base are inferred from source and measured skin.
Not a calibrated scan. Part topology remains independently editable.
"""
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from scipy.interpolate import PchipInterpolator
from mathutils import Vector
import bpy

def plan(tracks,D):
    mapping={"fringe":"front","tendril":"tendril","sweep":"side","crown":"rear_base","inner_sweep":"rear_base","braid":"braid","bun":"bun"}
    out={}
    for tid,n,g,xy,w,ok,xyz in tracks:
        part=mapping[g]
        if g=="sweep" and n=="front":part="front"
        out.setdefault(part,[]).append({"id":tid,"view":n,"valid":int(ok.sum()),"width_median_world":float(np.median(w[ok])) if ok.any() else 0.,"bbox_px":[xy.min(0).tolist(),xy.max(0).tolist()]})
    assert all(out.get(x) for x in ("front","side","rear_base","braid","bun","tendril"))
    return out

def side_overlays(tracks,views,ear,tree,H,ray,skin_clear,bundle):
    records=[]
    for tid,n,g,xy,w,ok,xyz in tracks:
        if n not in ("left","right") or g!="sweep":continue
        v=views[n];sign=int(np.sign(v["d"][0]));ids=np.flatnonzero(ok)
        if len(ids)<24:continue
        q=xy[ids];ww=w[ids];t=np.linspace(0,1,80)
        q=np.column_stack([np.interp(t,np.linspace(0,1,len(q)),q[:,k]) for k in range(2)])
        q=ndi.gaussian_filter1d(q,3.,axis=0,mode="nearest")
        rw=np.clip(ndi.gaussian_filter1d(np.interp(t,np.linspace(0,1,len(ww)),ww),3.),.011*H,.045*H)
        pos=[]
        for pt,r in zip(q,rw):
            p,d=ray(v,pt);h,_,_,_=tree.ray_cast(p,d,4*H)
            pos.append(np.full(3,np.nan) if h is None else np.asarray(h)+v["d"]*(.009*H+min(.025*H,r*.40)))
        pos=np.asarray(pos);good=np.isfinite(pos).all(1)
        if good.sum()<20:continue
        ii=np.flatnonzero(good);i0,i1=ii[0],ii[-1]+1
        p=np.column_stack([np.interp(np.arange(i0,i1),ii,pos[good,k]) for k in range(3)])
        p=ndi.gaussian_filter1d(p,2.2,axis=0,mode="nearest")
        p=np.array([skin_clear(x,.009) for x in p]);rw=rw[i0:i1]
        bundle("P494_side_overlay_"+tid,p,rw,"side_overlay",12)
        distance=cKDTree(np.asarray(ear[sign]["surface_outline"])).query(p)[0]
        records.append({"id":tid,"side":sign,"stations":len(p),"root":p[0].tolist(),"end":p[-1].tolist(),"min_ear_outline_distance":float(distance.min()),"width_range":[float(rw.min()),float(rw.max())]})
    assert {x["side"] for x in records}=={-1,1},"both source side overlays required"
    return records

def rear_assembly(tracks,views,tree,H,C,hi,napez,M,rear_anchor,skin_clear,bundle,scene):
    bv=views["back"];records=[]
    def rear_skin(x,z,lift):
        p,_,_,_=tree.ray_cast(Vector([x,hi[1]+H,z]),Vector([0,-1,0]),4*H)
        if p is None:return None
        p=np.asarray(p);p[1]+=lift*H;return p
    for tid,n,g,xy,w,ok,xyz in tracks:
        if n!="back" or g!="crown":continue
        ids=np.flatnonzero(np.isfinite(xyz).all(1)&ok)
        if len(ids)<20:continue
        q=ndi.gaussian_filter1d(xyz[ids],3.,axis=0,mode="nearest");t=np.linspace(0,1,len(q))
        end=rear_anchor.copy();end[0]+=(q[-1,0]-C[0])*.55
        q+=(t**6)[:,None]*(end-q[-1])
        q=np.array([skin_clear(p,.009) for p in q])
        bundle("P494_rear_base_"+tid,q,np.clip(w[ids],.012*H,.046*H),"rear_base",12)
        records.append({"id":tid,"stations":len(q),"attachment":q[-1].tolist()})
    # Bounds come from supported source bun rails, not a preset box.
    rows=[]
    for tid,n,g,xy,w,ok,xyz in tracks:
        if n=="back" and g=="bun" and ok.sum()>10:
            r=w[ok]/bv["sc"];q=xy[ok]
            rows.extend([q-np.column_stack((r,r)),q+np.column_stack((r,r))])
    assert rows,"rear bun rails missing"
    points=np.concatenate(rows)
    bx0,by0=np.quantile(points,.02,axis=0);bx1,by1=np.quantile(points,.98,axis=0)
    bx0,by0,bx1,by1=map(float,(bx0,by0,bx1,by1))
    width=float(np.clip((bx1-bx0)*bv["sc"]*.5,.10*H,.27*H))
    height=float(np.clip((by1-by0)*bv["sy"]*.5,.075*H,.18*H))
    cz=float(bv["uc"]-((by0+by1)*.5-bv["cy"])*bv["sy"])
    # Lower knot must have a skin attachment, but the visible extent
    # stays derived from the hair-only source.
    cz=max(napez+.035*H,min(cz,rear_anchor[2]+.08*H))
    anchor=rear_skin(C[0],cz,.012)
    assert anchor is not None,"bun attachment missing"
    nape=np.asarray(M["nape_skin_line"])
    for j,x in enumerate(np.linspace(C[0]-width*.95,C[0]+width*.95,15)):
        q=nape[np.argmin(abs(nape[:,0]-x))]
        p0=rear_skin(q[0],q[2]+.019*H,.008)
        if p0 is None:continue
        p=[]
        for t in np.linspace(0,1,64):
            xx=p0[0]*(1-t)+(anchor[0]+(x-C[0])*.35)*t
            zz=p0[2]*(1-t)+(cz+.025*H)*t
            v=rear_skin(xx,zz,.011+.011*np.sin(np.pi*t))
            if v is not None:p.append(v)
        if len(p)<35:continue
        bundle("P494_nape_base_%02d"%j,np.array(p),np.full(len(p),.022*H),"rear_base",9)
        records.append({"id":"nape_%02d"%j,"stations":len(p),"attachment":p[-1].tolist()})
    depths=[]
    for tid,n,g,xy,w,ok,xyz in tracks:
        if n not in ("left","right") or g!="bun":continue
        v=views[n];pts=xy[ok]
        if len(pts)<8:continue
        y=(v["rc"]+(pts[:,0]-v["cx"])*v["sc"])*v["r"][1]
        depths.append(float(np.quantile(y,.97)-anchor[1]))
    depth=float(np.clip(np.median(depths) if depths else .12*H,.085*H,.22*H))
    # Back source two distinct crossing locks: preserve their observed
    # centre and width. Build rounded volume with continuous radial
    # envelope and layer over/under at their crossing.
    count=0
    for tid,n,g,xy,w,ok,xyz in tracks:
        if n!="back" or g!="bun":continue
        ids=np.flatnonzero(ok)
        if len(ids)<20:continue
        src=xy[ids];ww=w[ids];t=np.linspace(0,1,256)
        q=np.column_stack([np.interp(t,np.linspace(0,1,len(src)),src[:,k]) for k in range(2)])
        q=ndi.gaussian_filter1d(q,7.,axis=0,mode="nearest")
        x=(bv["rc"]+(q[:,0]-bv["cx"])*bv["sc"])*bv["r"][0]
        z=bv["uc"]-(q[:,1]-bv["cy"])*bv["sy"]
        r=np.clip(ndi.gaussian_filter1d(np.interp(t,np.linspace(0,1,len(ww)),ww),6.),.012*H,.065*H)
        # Anchor measured path at the rear skin and let its visible
        # section bulge out of the scalp. Layer heights alternate.
        yy=[];good=[]
        for xx,zz in zip(x,z):
            pt=rear_skin(xx,zz,.007);good.append(pt is not None);yy.append(float(pt[1]) if pt is not None else np.nan)
        good=np.asarray(good);yy=np.asarray(yy)
        if good.sum()<12:continue
        yy=np.interp(np.arange(len(yy)),np.flatnonzero(good),yy[good])
        bulge=np.sin(np.pi*t)**.65
        y=ndi.gaussian_filter1d(yy,6.)+depth*bulge*(.75 if count==0 else .96)
        p=np.column_stack((x,y,z))
        # A broad core and individual small surface fibres share one
        # centreline. Distinct source locks remain independent.
        bundle("P494_bun_source_"+tid,p,r,"bun",22)
        count+=1
    assert count>=2,"both rear bun source locks required"
    # Additional under-wraps attach the two measured locks to the
    # gather point. Their widths and dimensions derive from the same
    # source extent, not a neck-height cut.
    for side in (-1,1):
        for j in range(6):
            t=np.linspace(0,1,160);f=(j-2.5)/2.5
            a=rear_skin(C[0]+side*width*(.48+.16*f),cz+height*.62,.009)
            d=rear_skin(C[0]-side*width*(.22+.14*f),cz-height*.58,.009)
            if a is None or d is None:continue
            b=np.array([C[0]+side*width*.90,anchor[1]+depth*.85,cz+height*.27])
            c=np.array([C[0]-side*width*.55,anchor[1]+depth*.65,cz-height*.9])
            p=(1-t)[:,None]**3*a+3*((1-t)**2*t)[:,None]*b+3*((1-t)*t*t)[:,None]*c+t[:,None]**3*d
            bundle("P494_bun_wrap_%s_%02d"%(side,j),p,np.full(len(t),width*.13),"bun",16)
            count+=1
    return records,{"skin_based":anchor.tolist(),"braid_convergence":rear_anchor.tolist(),"half_width":width,"half_height":height,"depth":depth,"source_bbox_px":[bx0,by0,bx1,by1],"estimated":True,"paths":count}


def ribbon(views,bun,H,C,scene):
    acc=views["back"]["acc"];ys,xs=np.where(acc)
    assert len(xs)>100,"rear ribbon mask missing"
    ax0,ax1=int(xs.min()),int(xs.max());ay0,ay1=int(ys.min()),int(ys.max())
    acx=(ax0+ax1)/2;anchor=np.asarray(bun["skin_based"]);width=bun["half_width"];height=bun["half_height"];depth=bun["depth"]
    aztop=float(views["back"]["uc"]-(ay0-views["back"]["cy"])*views["back"]["sy"]);rscale=views["back"]["sc"];ribbon_y=anchor[1]+depth*.85
    objects=[]
    def mat(name,rgb,rough,metal=0):
        v=np.array(rgb)/255.;v=np.where(v<=.04045,v/12.92,((v+.055)/1.055)**2.4)
        m=bpy.data.materials.new(name);m.use_nodes=True
        bs=m.node_tree.nodes.get("Principled BSDF");bs.inputs["Base Color"].default_value=(*v,1);bs.inputs["Roughness"].default_value=rough;bs.inputs["Metallic"].default_value=metal;m.diffuse_color=(*v,1)
        return m
    # Native source RGB medians measured outside CI, not guessed colors.
    blue=mat("P494_ribbon_source_blue",[49,63,89],.47);gold=mat("P494_clasp_source_gold",[148,123,89],.30,.7)
    def pos(x,y):
        u=(x-acx)*rscale;t=(y-ay0)/max(1,ay1-ay0)
        return (C[0]-u,ribbon_y+(.012*np.cos(u/max(width,1e-7)*np.pi*2)-.035*t+.009*np.sin(5*np.pi*t))*H,aztop-(y-ay0)*rscale)
    def mesh(name,verts,faces,material):
        me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update();me.materials.append(material)
        ob=bpy.data.objects.new(name,me);scene.collection.objects.link(ob);ob["groom_region"]="accessory";objects.append(ob);return ob
    # Extract row boundaries of each source component. A continuous
    # interpolated cloth surface replaces the previous pixel-square
    # mesh. 128 longitudinal x 48 transverse vertices per component;
    # samples refine the surface, not the source's native resolution.
    cloth=ndi.binary_closing(acc,iterations=1)|acc;yy,xx=np.indices(acc.shape)
    seam=int(ay0+.31*(ay1-ay0))
    def trim_curve(name,points,radius,mat,cyclic=False):
        cu=bpy.data.curves.new(name,"CURVE");cu.dimensions="3D";cu.bevel_depth=radius;cu.bevel_resolution=2;cu.materials.append(mat)
        sp=cu.splines.new("POLY");sp.points.add(len(points)-1);sp.use_cyclic_u=cyclic
        for pt,p in zip(sp.points,points):pt.co=(*p,1)
        ob=bpy.data.objects.new(name,cu);scene.collection.objects.link(ob);ob["groom_region"]="accessory";objects.append(ob);return ob
    for name,mask in [("bow_left",cloth&(yy<=seam)&(xx<=acx+2)),("bow_right",cloth&(yy<=seam)&(xx>=acx-2)),("tail_left",cloth&(yy>=seam-2)&(xx<=acx+1)),("tail_right",cloth&(yy>=seam-2)&(xx>=acx-1))]:
        labels,n=ndi.label(mask)
        if n:
            sizes=np.bincount(labels.ravel());sizes[0]=0;mask=labels==sizes.argmax()
        rows=[];left=[];right=[]
        for y in range(ay0,ay1+1):
            col=np.flatnonzero(mask[y])
            if len(col)>=2:rows.append(y);left.append(float(col[0]));right.append(float(col[-1]))
        assert len(rows)>5,"missing ribbon "+name
        N,K=128,48;ys=np.linspace(rows[0],rows[-1],N)
        l=PchipInterpolator(rows,ndi.gaussian_filter1d(left,1.5))(ys)
        r=PchipInterpolator(rows,ndi.gaussian_filter1d(right,1.5))(ys)
        r=np.maximum(l+.2,r)
        verts=[]
        bow=name.startswith("bow")
        for i,y in enumerate(ys):
            t=i/(N-1)
            for j,u in enumerate(np.linspace(0,1,K)):
                x=l[i]+u*(r[i]-l[i]);px,py,pz=pos(x,y)
                # Looped bow bulges and folded tails. Smooth, sewn
                # edge follows the measured width profile.
                bulge=np.sin(np.pi*u)
                py+=H*((.022 if bow else .009)*bulge*np.sin(np.pi*t)+.006*np.sin(4*np.pi*u+2*np.pi*t)*bulge)
                verts.append((px,py,pz))
        faces=[(i*K+j,i*K+j+1,(i+1)*K+j+1,(i+1)*K+j) for i in range(N-1) for j in range(K-1)]
        ob=mesh("P494_ribbon_"+name,verts,faces,blue)
        for poly in ob.data.polygons:poly.use_smooth=True
        solid=ob.modifiers.new("Cloth thickness","SOLIDIFY");solid.thickness=.0024*H
        ids=list(range(K))+[i*K+K-1 for i in range(1,N)]+list(range(N*K-2,(N-1)*K-1,-1))+[i*K for i in range(N-2,0,-1)]
        trim_curve("P494_trim_"+name,[(verts[i][0],verts[i][1]+.002*H,verts[i][2]) for i in ids],.0014*H,gold,True)
    cx,cy,cz=pos(acx,ay0+.15*(ay1-ay0));rw=.028*H;rh=.033*H;cy+=.008*H
    verts=[(cx,cy+.006*H,cz),(cx-rw,cy,cz),(cx,cy,cz+rh),(cx+rw,cy,cz),(cx,cy,cz-rh)]
    ob=mesh("P494_clasp_diamond",verts,[(0,1,2),(0,2,3),(0,3,4),(0,4,1)],gold)
    mod=ob.modifiers.new("Clasp thickness","SOLIDIFY");mod.thickness=.005*H
    for i,k in enumerate((.92,.60,.30)):
        diamond=[(cx-rw*k,cy+.009*H,cz),(cx,cy+.009*H,cz+rh*k),(cx+rw*k,cy+.009*H,cz),(cx,cy+.009*H,cz-rh*k)]
        trim_curve("P494_clasp_frame_%d"%i,diamond,.0019*H,gold,True)
    return objects,{"parent":"bun","anchor":[cx,cy,cz],"back_mask_bbox":[ax0,ay0,ax1,ay1],"mesh_parts":len(objects),"shape":"source mask cloth silhouette; estimated fold depth and manually inferred diamond clasp"}
