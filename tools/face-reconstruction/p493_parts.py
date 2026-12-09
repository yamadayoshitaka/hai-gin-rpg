"""P493 independent parts using existing source rail/mask observations.
Ear overlays and gathered base are inferred from source and measured skin.
Not a calibrated scan. Part topology remains independently editable.
"""
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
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
        bundle("P493_side_overlay_"+tid,p,rw,"side_overlay",12)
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
        bundle("P493_rear_base_"+tid,q,np.clip(w[ids],.012*H,.046*H),"rear_base",12)
        records.append({"id":tid,"stations":len(q),"attachment":q[-1].tolist()})
    # Candidate extent manually read from exact original back cell.
    bx0,by0,bx1,by1=35,242,180,313
    width=float(np.clip((bx1-bx0)*bv["sc"]*.5,.11*H,.235*H))
    height=float(np.clip((by1-by0)*bv["sy"]*.5,.065*H,.125*H))
    cz=max(napez+height+.018*H,rear_anchor[2]-.025*H)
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
        bundle("P493_nape_base_%02d"%j,np.array(p),np.full(len(p),.022*H),"rear_base",9)
        records.append({"id":"nape_%02d"%j,"stations":len(p),"attachment":p[-1].tolist()})
    depths=[]
    for tid,n,g,xy,w,ok,xyz in tracks:
        if n not in ("left","right") or g!="bun":continue
        v=views[n];pts=xy[ok]
        if len(pts)<8:continue
        y=(v["rc"]+(pts[:,0]-v["cx"])*v["sc"])*v["r"][1]
        depths.append(float(np.quantile(y,.90)-anchor[1]))
    depth=float(np.clip(np.median(depths) if depths else .10*H,.075*H,.15*H))
    count=0
    for side in (-1,1):
        for j in range(8):
            f=(j-3.5)/3.5;t=np.linspace(0,1,82)
            a=rear_skin(C[0]+side*width*(.25+.50*j/7),cz+height*(.75-.24*j/7),.018)
            d=rear_skin(C[0]-side*width*(.15+.52*j/7),cz-height*(.58-.13*j/7),.016)
            if a is None or d is None:continue
            b=np.array([C[0]+side*width*(.70+.14*f),anchor[1]+depth,cz+height*.35])
            c=np.array([C[0]-side*width*(.25+.35*j/7),anchor[1]+depth*(.86 if side<0 else 1.10),cz-height*.75])
            p=(1-t)[:,None]**3*a+3*((1-t)**2*t)[:,None]*b+3*((1-t)*t*t)[:,None]*c+t[:,None]**3*d
            p=np.array([skin_clear(q,.006) for q in p])
            bundle("P493_bun_%s_%02d"%(side,j),p,np.full(len(p),max(.016*H,width*.20)),"bun",12);count+=1
    assert count>4,"bun paths insufficient"
    return records,{"skin_based":anchor.tolist(),"braid_convergence":rear_anchor.tolist(),"half_width":width,"half_height":height,"depth":depth,"source_bbox_px":[bx0,by0,bx1,by1],"estimated":True,"paths":count}

def ribbon(views,bun,H,C,scene):
    acc=views["back"]["acc"];ys,xs=np.where(acc)
    assert len(xs)>100,"rear ribbon mask missing"
    ax0,ax1=int(xs.min()),int(xs.max());ay0,ay1=int(ys.min()),int(ys.max())
    acx=(ax0+ax1)/2;anchor=np.asarray(bun["skin_based"]);width=bun["half_width"];height=bun["half_height"];depth=bun["depth"]
    aztop=anchor[2]-height*.66;rscale=width*1.45/max(1,ax1-ax0);ribbon_y=anchor[1]+depth*.75
    objects=[]
    def mat(name,rgb,rough,metal=0):
        v=np.array(rgb)/255.;v=np.where(v<=.04045,v/12.92,((v+.055)/1.055)**2.4)
        m=bpy.data.materials.new(name);m.use_nodes=True
        bs=m.node_tree.nodes.get("Principled BSDF");bs.inputs["Base Color"].default_value=(*v,1);bs.inputs["Roughness"].default_value=rough;bs.inputs["Metallic"].default_value=metal;m.diffuse_color=(*v,1)
        return m
    # Native source RGB medians measured outside CI, not guessed colors.
    blue=mat("P493_ribbon_source_blue",[49,63,89],.47);gold=mat("P493_clasp_source_gold",[148,123,89],.30,.7)
    def pos(x,y):
        u=(x-acx)*rscale;t=(y-ay0)/max(1,ay1-ay0)
        return (C[0]-u,ribbon_y+(.012*np.cos(u/max(width,1e-7)*np.pi*2)-.035*t+.009*np.sin(5*np.pi*t))*H,aztop-(y-ay0)*rscale)
    def mesh(name,verts,faces,material):
        me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update();me.materials.append(material)
        ob=bpy.data.objects.new(name,me);scene.collection.objects.link(ob);ob["groom_region"]="accessory";objects.append(ob);return ob
    cloth=ndi.binary_closing(acc,iterations=1)|acc;yy,xx=np.indices(acc.shape)
    seam=int(ay0+.31*(ay1-ay0))
    for name,mask in [("bow_left",cloth&(yy<=seam)&(xx<=acx+2)),("bow_right",cloth&(yy<=seam)&(xx>=acx-2)),("tail_left",cloth&(yy>=seam-2)&(xx<=acx+1)),("tail_right",cloth&(yy>=seam-2)&(xx>=acx-1))]:
        verts=[];faces=[];idx={}
        for y in range(ay0,ay1+1,2):
            for x in range(ax0,ax1+1,2):
                if mask[y,x]:idx[(x,y)]=len(verts);verts.append(pos(x,y))
        for (x,y),i in idx.items():
            a=idx.get((x+2,y));b=idx.get((x,y+2));c=idx.get((x+2,y+2))
            if a is not None and b is not None and c is not None:faces.append((i,a,c,b))
        if not faces:raise RuntimeError("missing ribbon "+name)
        ob=mesh("P493_ribbon_"+name,verts,faces,blue)
        solid=ob.modifiers.new("Cloth thickness","SOLIDIFY");solid.thickness=.0018*H
        edges={}
        for f in faces:
            for i,j in zip(f,f[1:]+f[:1]):
                k=tuple(sorted((i,j)));edges[k]=edges.get(k,0)+1
        cu=bpy.data.curves.new("P493_trim_"+name,"CURVE");cu.dimensions="3D";cu.bevel_depth=.0012*H;cu.bevel_resolution=0;cu.materials.append(gold)
        for (i,j),count in edges.items():
            if count!=1:continue
            sp=cu.splines.new("POLY");sp.points.add(1)
            for pt,k in zip(sp.points,(i,j)):
                x,y,z=verts[k];pt.co=(x,y+.0018*H,z,1)
        tr=bpy.data.objects.new(cu.name,cu);scene.collection.objects.link(tr);tr["groom_region"]="accessory";objects.append(tr)
    cx,cy,cz=pos(acx,ay0+.15*(ay1-ay0));rw=.028*H;rh=.033*H;cy+=.008*H
    verts=[(cx,cy+.006*H,cz),(cx-rw,cy,cz),(cx,cy,cz+rh),(cx+rw,cy,cz),(cx,cy,cz-rh)]
    mesh("P493_clasp_diamond",verts,[(0,1,2),(0,2,3),(0,3,4),(0,4,1)],gold)
    return objects,{"parent":"bun","anchor":[cx,cy,cz],"back_mask_bbox":[ax0,ay0,ax1,ay1],"mesh_parts":len(objects),"shape":"source mask cloth silhouette; estimated fold depth and manually inferred diamond clasp"}
