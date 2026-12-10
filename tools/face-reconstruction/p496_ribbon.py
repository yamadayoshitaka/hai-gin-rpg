"""Multiview ribbon reconstruction, in source-only coordinates."""
import numpy as np
from scipy import ndimage as ndi
from scipy.interpolate import PchipInterpolator
from p495_source_geometry import project,sample,create_mesh
import bpy

def ribbon(views,scene,A):
    bv=views["back"];acc=bv["acc"];ys,xs=np.where(acc)
    assert len(xs)>100,"rear ribbon source missing"
    x0,x1,y0,y1=int(xs.min()),int(xs.max()),int(ys.min()),int(ys.max());cx=(x0+x1)/2
    def material(name,rgb,rough,metal):
        m=bpy.data.materials.new(name);m.use_nodes=True
        rgb=np.array(rgb)/255.;rgb=np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
        bs=m.node_tree.nodes.get("Principled BSDF");bs.inputs["Base Color"].default_value=(*rgb,1);bs.inputs["Roughness"].default_value=rough;bs.inputs["Metallic"].default_value=metal;m.diffuse_color=(*rgb,1);return m
    blue=material("P496_satin_blue",[49,63,89],.40,0);gold=material("P496_gold",[148,123,89],.30,.75)
    objects=[];measure=[]
    # Each source rear x,z is evaluated against both side and both
    # rear-oblique accessory masks at many depth candidates.
    depths=np.linspace(.015,.64,150)
    def depth_fit(x,z):
        p=np.column_stack((np.full(len(depths),x),depths,np.full(len(depths),z)))
        evidence=[]
        for n in ("right","left","right_rear_45","left_rear_45"):
            v=views[n];evidence.append(np.clip(sample(v["acc_sdf"],project(v,p)),-24,12))
        e=np.asarray(evidence)
        val=np.mean(e,axis=0)+.35*np.sort(e,axis=0)[-2]
        best=val.max();weights=np.exp(np.clip((val-best)/1.8,-50,0))
        avg=float(np.average(depths,weights=weights))
        ids=np.flatnonzero(val>best-2.)
        thick=float(depths[ids[-1]]-depths[ids[0]]) if len(ids) else 0.
        return avg,thick
    def trim(name,pts,r=.0022):
        cu=bpy.data.curves.new(name,"CURVE");cu.dimensions="3D";cu.bevel_depth=r;cu.bevel_resolution=2;cu.materials.append(gold)
        sp=cu.splines.new("POLY");sp.points.add(len(pts)-1);sp.use_cyclic_u=True
        for pt,p in zip(sp.points,pts):pt.co=(*p,1)
        ob=bpy.data.objects.new(name,cu);scene.collection.objects.link(ob);ob["groom_region"]="accessory";objects.append(ob)
    cloth=ndi.binary_closing(acc,iterations=1)|acc;yy,xx=np.indices(acc.shape);seam=int(y0+.31*(y1-y0))
    for name,mask in [("bow_left",cloth&(yy<=seam)&(xx<=cx+2)),("bow_right",cloth&(yy<=seam)&(xx>=cx-2)),("tail_left",cloth&(yy>=seam-2)&(xx<=cx+1)),("tail_right",cloth&(yy>=seam-2)&(xx>=cx-1))]:
        labels,n=ndi.label(mask);sizes=np.bincount(labels.ravel());sizes[0]=0
        if n:mask=labels==sizes.argmax()
        rows=[];left=[];right=[]
        for j in range(y0,y1+1):
            cols=np.flatnonzero(mask[j])
            if len(cols)>=2:rows.append(j);left.append(float(cols[0]));right.append(float(cols[-1]))
        assert len(rows)>5,"missing ribbon "+name
        N,K=128,48;row=np.linspace(rows[0],rows[-1],N)
        l=PchipInterpolator(rows,ndi.gaussian_filter1d(left,1.2))(row)
        r=PchipInterpolator(rows,ndi.gaussian_filter1d(right,1.2))(row);r=np.maximum(r,l+.25)
        # Fit a depth grid from four additional images, then smooth
        # and interpolate for a continuous cloth surface.
        control=np.zeros((32,7));thick=np.zeros_like(control)
        for i,t in enumerate(np.linspace(0,1,32)):
            j=int(round(t*(N-1)));z=bv["uc"]-(row[j]-bv["cy"])*bv["sy"]
            for k,u in enumerate(np.linspace(0,1,7)):
                x=(bv["rc"]+(l[j]+u*(r[j]-l[j])-bv["cx"])*bv["sc"])*bv["r"][0]
                control[i,k],thick[i,k]=depth_fit(x,z)
        control=ndi.gaussian_filter(control,(1.6,.9))
        thick=ndi.gaussian_filter(thick,(1.8,1.1))
        # Observed depth span is uncertain; use a bounded fraction for folded fabric.
        depthspan=ndi.map_coordinates(thick,np.meshgrid(np.linspace(0,31,N),np.linspace(0,6,K),indexing="ij"),order=1,mode="nearest")
        dense=ndi.map_coordinates(control,np.meshgrid(np.linspace(0,31,N),np.linspace(0,6,K),indexing="ij"),order=3,mode="nearest")
        verts=[];bow=name.startswith("bow")
        for i,j in np.ndindex(N,K):
            u=j/(K-1);t=i/(N-1)
            x=(bv["rc"]+(l[i]+u*(r[i]-l[i])-bv["cx"])*bv["sc"])*bv["r"][0]
            z=bv["uc"]-(row[i]-bv["cy"])*bv["sy"]
            y=dense[i,j]+(.012 if bow else .005)*np.sin(np.pi*u)*np.sin(np.pi*t)+.004*np.sin(4*np.pi*u+2*np.pi*t)*np.sin(np.pi*u)
            verts.append((x,y,z))
        faces=[(i*K+j,i*K+j+1,(i+1)*K+j+1,(i+1)*K+j) for i in range(N-1) for j in range(K-1)]
        ob=create_mesh("P496_ribbon_"+name,verts,faces,blue,scene,"accessory");objects.append(ob)
        mod=ob.modifiers.new("Cloth thickness","SOLIDIFY");mod.thickness=.0035
        # Bow is a folded loop with rear layer, not just a flat sheet.
        if bow:
            vv=[(x,y-(.008+float(np.clip(depthspan[i//K,i%K]*.35,.008,.060)))*np.sin(np.pi*(i//K)/(N-1))-.003,z) for i,(x,y,z) in enumerate(verts)]
            ob2=create_mesh("P496_ribbon_"+name+"_return",vv,faces,blue,scene,"accessory");objects.append(ob2)
            mod=ob2.modifiers.new("Cloth thickness","SOLIDIFY");mod.thickness=.002
        ids=list(range(K))+[i*K+K-1 for i in range(1,N)]+list(range(N*K-2,(N-1)*K-1,-1))+[i*K for i in range(N-2,0,-1)]
        trim("P496_gold_edge_"+name,[(verts[i][0],verts[i][1]+.003,verts[i][2]) for i in ids])
        measure.append({"part":name,"depth_min":float(dense.min()),"depth_max":float(dense.max()),"source_depth_observed_interval_median":float(np.median(thick)),"control_points":224,"vertices":N*K})
    z=bv["uc"]-(y0+.16*(y1-y0)-bv["cy"])*bv["sy"];x=(cx-bv["cx"])*bv["sc"]*bv["r"][0];y,_=depth_fit(x,z);y+=.015
    rw=.036;rh=.046
    verts=[(x,y+.009,z),(x-rw,y,z),(x,y,z+rh),(x+rw,y,z),(x,y,z-rh)]
    ob=create_mesh("P496_clasp",verts,[(0,1,2),(0,2,3),(0,3,4),(0,4,1)],gold,scene,"accessory");objects.append(ob)
    mod=ob.modifiers.new("Metal thickness","SOLIDIFY");mod.thickness=.005
    for i,k in enumerate((1.,.65,.30)):
        trim("P496_clasp_frame_%d"%i,[(x-rw*k,y+.007,z),(x,y+.007,z+rh*k),(x+rw*k,y+.007,z),(x,y+.007,z-rh*k)],.0018)
    A["ribbon_measurements"]={"depth_views":["right","left","right_rear_45","left_rear_45"],"rear_outline":True,"components":measure,"clasp_anchor":[x,y,z],"head_used":False,"depth_estimated":True}
    return objects
