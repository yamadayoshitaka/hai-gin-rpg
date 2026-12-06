"""Source-guided hair grooming: no silhouette shell. Blender mesh guides, strand UVs,
swept tapered volumes, overlapping curved cards, three-strand braids and cloth ribbon.
The style landmarks are manually estimated normalized image coordinates from the
existing Lucia reference; hidden depth is inferred and is not measured ground truth.
"""
import bpy,math,json,numpy as np
from PIL import Image,ImageDraw
from scipy.interpolate import PchipInterpolator
from scipy import ndimage as ndi
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def build(headV,headF,hairdata,views,mesh,material,O,montage,style):
    rng=np.random.default_rng(385)
    data={d["name"]:d for d in hairdata}
    assert "front" in data,"front hair reference is required"
    # Estimate image coordinates of the actual crown using color and silhouette.
    # Registration retains the source's own camera calibration.
    def world(n,x,y):
        hd=data[n];v=views[n];xx=x*hd["rgb"].shape[1];yy=y*hd["rgb"].shape[0]
        return np.array([(xx*hd["scale"]+hd["offset"][0]-v["cx"])/v["h"],1-(yy*hd["scale"]+hd["offset"][1]-v["q"]["top"])/v["h"]])
    # Anatomical bounds of fitted bald head; do not inflate a radial hull.
    ztop=float(headV[:,2].max());sl=headV[(headV[:,2]>.50)&(headV[:,2]<.92)]
    xmid=float((sl[:,0].min()+sl[:,0].max())/2);ymid=float((sl[:,1].min()+sl[:,1].max())/2)
    rx=float(np.ptp(sl[:,0])/2);ry=float(np.ptp(sl[:,1])/2)
    tree=BVHTree.FromPolygons([Vector(v) for v in headV],headF,all_triangles=False)
    # Attach each root to the actual scalp via radial ray, and follow the
    # actual fitted surface. Small guide offsets give strand volume only.
    center=np.array([xmid,ymid,ztop-.27])
    def scalp(theta,phi,offset=.006):
        d=np.array([math.sin(phi)*math.cos(theta),math.sin(phi)*math.sin(theta),math.cos(phi)])
        hit,n,_,_=tree.ray_cast(Vector(center+d*2),Vector(-d),3)
        if hit is None:raise RuntimeError("scalp guide ray missed fitted head")
        p=np.array(hit);return p+d*offset
    # Color is sampled from top source hair, not the skin or shadowed cap.
    colors=[];maskpics=[]
    for hd in hairdata:
        rgb=hd["rgb"].astype(float);hh,ww=rgb.shape[:2];yy,xx=np.indices((hh,ww))
        v=views[hd["name"]];z=1-(yy*hd["scale"]+hd["offset"][1]-v["q"]["top"])/v["h"]
        chrom=rgb[:,:,0]-rgb[:,:,2];sat=rgb.max(axis=2)-rgb.min(axis=2)
        # Pale brown strands, excluding blue ribbon, skin and armor. Proxy.
        m=hd["mask"]&(z>.36)&(chrom>4)&(sat<85)&(rgb.mean(axis=2)>55)
        top=m&(z>.87)
        if top.sum()>10:colors.extend(rgb[top].tolist())
        hd["color_mask"]=m
        pic=rgb.copy();pic[~m]*=.2;maskpics.append((Image.fromarray(np.uint8(pic)),hd["name"]+" estimated hair"))
    montage(maskpics,"hair_source_mask_review.jpg",cols=5,cell=240)
    base=np.median(np.array(colors),axis=0) if colors else np.array([145.,119.,100.])
    # Native, registered image measurements. Color mask is a segmentation
    # proxy: do not call its hidden depth or separate lock contours observed.
    def section(n,zlo,zhi):
        hd=data[n];v=views[n];yy,xx=np.nonzero(hd["color_mask"])
        x=(xx*hd["scale"]+hd["offset"][0]-v["cx"])/v["h"]
        z=1-(yy*hd["scale"]+hd["offset"][1]-v["q"]["top"])/v["h"]
        ok=(z>=zlo)&(z<=zhi)
        if ok.sum()<8:return None
        return {"x_min":float(np.quantile(x[ok],.05)),"x_max":float(np.quantile(x[ok],.95)),"z_min":float(z[ok].min()),"z_max":float(z[ok].max()),"count":int(ok.sum())}
    measure={n:{k:section(n,*v) for k,v in {"hairline":(.70,.96),"temple":(.55,.78),"ear":(.40,.68),"nape":(.32,.57),"crown":(.85,1.30),"rear_tie":(.43,.69)}.items()} for n in data}
    front=measure["front"]; temple=front["temple"]; crown=front["crown"]
    assert temple and crown,"native hair measurement insufficient"
    measured_half=max(.06,min(rx*1.10,(temple["x_max"]-temple["x_min"])/2))
    root_width=float(np.clip(measured_half/29,.003,.008))
    rear=measure.get("back",{}).get("rear_tie")
    rear_width=float(np.clip((rear["x_max"]-rear["x_min"])*.20,.035,.085)) if rear else .052
    rear_z=float(np.clip((rear["z_min"]+rear["z_max"])/2,.45,.70)) if rear else .57
    side=measure.get("left90",{}).get("rear_tie")
    rear_depth=float(np.clip((side["x_max"]-side["x_min"])*.12,.018,.055)) if side else .028
    # Source-derived color, directional strand texture. Not photograph wrapped
    # around a sphere. UV runs along the actual guide tangent.
    H,W=512,256;u=np.arange(W)[None,:]/W;v=np.arange(H)[:,None]/H
    wave=np.sin(u*2*np.pi*47+np.sin(v*8)*.35)+.55*np.sin(u*2*np.pi*91+v*2)
    fine=rng.normal(0,.16,(1,W));shade=.96+.13*wave+.06*fine
    atlas=np.uint8(np.clip(base[None,None,:]*shade[:,:,None],0,255))
    texpath=O/"hair_projected_uv.png";Image.fromarray(atlas).save(texpath)
    im=bpy.data.images.load(str(texpath.resolve()));im.pack()
    hairmat=material("Hair strand atlas",tuple((base/255)**2.2));nodes=hairmat.node_tree.nodes
    tex=nodes.new("ShaderNodeTexImage");tex.image=im;nodes.active=tex;bs=nodes.get("Principled BSDF");hairmat.node_tree.links.new(tex.outputs["Color"],bs.inputs["Base Color"]);bs.inputs["Roughness"].default_value=.65
    ribbonmat=material("Ribbon navy",(.026,.040,.095))
    # A single temporary assembly with per-face materials and explicit
    # semantic component ranges, later separated and skinned to bones.
    vv=[];ff=[];uvs=[];mi=[];spec=[];paths=[]
    def smooth(p,N=64):
        p=np.array(p,float);t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
        t=t/max(t[-1],1e-6);keep=np.r_[True,np.diff(t)>1e-7]
        return PchipInterpolator(t[keep],p[keep],axis=0)(np.linspace(0,1,N))
    def tube(name,points,width,depth,movable=False,mat=0,N=54,card=False):
        p=smooth(points,N);start=len(vv);sides=5 if card else 12
        for i,q in enumerate(p):
            t=p[min(N-1,i+1)]-p[max(0,i-1)];t/=max(1e-9,np.linalg.norm(t))
            outward=q-center;outward-=t*np.dot(t,outward)
            if np.linalg.norm(outward)<1e-6:outward=np.cross(t,[1,0,0])
            outward/=max(1e-9,np.linalg.norm(outward));side=np.cross(t,outward)
            f=i/(N-1);taper=max(.045,(.55+.45*math.sin(math.pi*min(f*1.8,1)))*(1-f)**.35)
            if mat==1:taper=.92+.08*math.sin(f*math.pi)
            for j in range(sides):
                a=2*math.pi*j/sides if not card else -math.pi/2+math.pi*j/(sides-1)
                vv.append(q+taper*(side*width*math.cos(a)+outward*depth*math.sin(a)))
        nf=len(ff)
        for i in range(N-1):
            for j in range(sides-1 if card else sides):
                k=(j+1)%sides;ff.append((start+i*sides+j,start+i*sides+k,start+(i+1)*sides+k,start+(i+1)*sides+j));mi.append(mat)
                uvs.append([(j/sides,i/(N-1)),((j+1)/sides,i/(N-1)),((j+1)/sides,(i+1)/(N-1)),(j/sides,(i+1)/(N-1))])
        if not card:
            ff.extend([tuple(start+i for i in range(sides-1,-1,-1)),tuple(start+(N-1)*sides+i for i in range(sides))]);mi.extend([mat,mat]);uvs.extend([[(.5,0)]*sides,[(.5,1)]*sides])
        spec.append({"name":name,"vstart":start,"vend":len(vv),"fstart":nf,"fend":len(ff),"movable":movable,"guide_length":float(np.linalg.norm(np.diff(p,axis=0),axis=1).sum()),"width":2*width,"depth":2*depth,"root":p[0].tolist(),"tip":p[-1].tolist(),"root_width":2*width*.55,"guide_points":p.tolist(),"ring_sides":sides,"inferred_depth":True})
        paths.append((name,p,mat))
    # Each independent lock starts on the fitted hairline and follows
    # the scalp towards the rear gathering point, rather than a crown cap.
    for sign in (-1,1):
        for j in range(24):
            f=j/23;theta=-math.pi/2+sign*(.13+2.85*f)
            phi=1.04+.49*f
            family="temple" if f<.28 else ("side" if f<.70 else "occipital")
            pts=[]
            for t in np.linspace(0,1,18):
                th=theta+((math.pi/2 if sign==1 else -3*math.pi/2)-theta)*t
                ph=phi*(1-t)+1.48*t-.72*math.sin(math.pi*t)
                pts.append(scalp(th,ph,.003+.005*math.sin(math.pi*t)))
            tube(family+"_"+str(sign)+"_"+str(j),pts,root_width*(.85+.20*math.sin(f*math.pi)),.0024,N=72)
        for j in range(9):
            f=j/8;root=scalp(-math.pi/2+sign*(.04+.22*f),.29+.15*f,.003)
            end=scalp(-math.pi/2+sign*(.52+.50*f),1.16+.29*f,.006)
            p1=scalp(-math.pi/2+sign*(.17+.24*f),.65+.12*f,.010)
            p2=scalp(-math.pi/2+sign*(.40+.24*f),.98+.15*f,.009)
            family="fringe_center" if j<3 else "fringe_side"
            tube(family+"_"+str(sign)+"_"+str(j),[root,p1,p2,end],root_width,.0026,N=64)
    # Reference-specific loose locks: trace approximate front-image control
    # points from the supplied hairstyle. Their x/z positions are measured
    # in registered image space, hidden depth uses the actual head BVH.
    for sign in (-1,1):
        pts2=[(.50+sign*x,y) for x,y in ((.035,.15),(.11,.29),(.19,.43),(.18,.55),(.18,.69),(.16,.85),(.18,.94))]
        anchor=[world("front",x,y) for x,y in pts2]
        root=scalp(-math.pi/2+sign*.70,1.12,.003)
        pp=[root]
        for k,(x,z) in enumerate(anchor[1:],1):
            hit,_,_,_=tree.ray_cast(Vector((float(x),-2,float(z))),Vector((0,1,0)),4)
            dep=float(hit.y)-.014 if hit is not None else root[1]+.035*k/6
            # Keep the face-framing lock outside the cheek and ear.
            if k>=3:x=xmid+sign*max(abs(x-xmid),rx*.80)
            pp.append([x,dep,z])
        for j in range(8):
            offset=(j-3.5)*.0025;p=np.array(pp);p[:,0]+=offset*np.linspace(.15,1,len(p));p[:,1]+=.002*math.sin(j)
            tube(("sideburn" if j<5 else "loose")+"_"+str(sign)+"_"+str(j),p,.0028 if j<5 else .0012,.0015,movable=True,N=80)
    # Three interleaving strands along bilateral scalp-conforming braids.
    if style=="braided":
        for sign in (-1,1):
            pts=[]
            for t in np.linspace(0,1,26):
                a=-math.pi/2+sign*(.78+2.20*t);phi=.69+.61*t
                pts.append(scalp(a,phi,.021))
            p=smooth(pts,120)
            for strand in range(3):
                q=[]
                for i,x in enumerate(p):
                    tan=p[min(i+1,len(p)-1)]-p[max(0,i-1)];tan/=max(1e-9,np.linalg.norm(tan));n=x-center;n-=tan*np.dot(tan,n);n/=max(1e-9,np.linalg.norm(n));b=np.cross(tan,n)
                    a=2*math.pi*(5*i/(len(p)-1)+strand/3)
                    q.append(x+.014*math.cos(a)*b+.010*math.sin(2*a)*n)
                tube("braid_"+str(sign)+"_"+str(strand),q,.006,.0045,N=240)
        # Rear bun is several wrapped strands, not a texture painted onto cap.
        back=scalp(math.pi/2,1.38,.003)
        back[2]=rear_z
        hit,_,_,_=tree.ray_cast(Vector((xmid,2,rear_z)),Vector((0,-1,0)),4)
        if hit is not None:back=np.array(hit)+np.array([0,.004,0])
        tie=back+np.array([0,rear_depth,.0])
        for j in range(16):
            a=2*math.pi*j/16
            root=scalp(math.pi/2+.65*math.cos(a),1.35+.30*math.sin(a),.003)
            shoulder=back+np.array([rear_width*math.cos(a),rear_depth*.55,.68*rear_width*math.sin(a)])
            bend=back+np.array([.56*rear_width*math.cos(a+.8),rear_depth*1.35,.48*rear_width*math.sin(a+.8)])
            end=tie+np.array([.006*math.cos(a),.004,.006*math.sin(a)])
            tube("bun_"+str(j),[root,shoulder,bend,end],root_width*.95,.0038,N=96)
        # Simplified ribbon: measured location in rear reference if present,
        # independent folded loops and two tapered cloth tails.
        r=tie+np.array([0,.004,-.007])
        ribbon_length=.16; ribbon_width=.037
        ribbon_measure=None
        if "back" in data:
            hd=data["back"];rgb=hd["rgb"].astype(float);yy,xx=np.indices(rgb.shape[:2]);v=views["back"]
            z=1-(yy*hd["scale"]+hd["offset"][1]-v["q"]["top"])/v["h"]
            x=(xx*hd["scale"]+hd["offset"][0]-v["cx"])/v["h"]
            blue=(rgb[:,:,2]>rgb[:,:,0]+12)&(rgb[:,:,2]>rgb[:,:,1]+5)&(rgb.mean(axis=2)<155)&(abs(x)<.17)&(z<rear_z+.05)&(z>rear_z-.27)&hd["mask"]
            if blue.sum()>=12:
                ribbon_length=float(np.clip(np.quantile(z[blue],.95)-np.quantile(z[blue],.05),.035,.21))
                ribbon_width=float(np.clip((np.quantile(x[blue],.95)-np.quantile(x[blue],.05))/2,.018,.065))
                ribbon_measure={"native_mask_pixels":int(blue.sum()),"observed_x_bounds":[float(x[blue].min()),float(x[blue].max())],"observed_z_bounds":[float(z[blue].min()),float(z[blue].max())],"inferred_anchor":r.tolist(),"tail_length":ribbon_length,"half_width":ribbon_width}
        measure["ribbon_proxy"]=ribbon_measure
        for s in (-1,1):
            tube("ribbon_loop_"+str(s),[r,r+[s*ribbon_width,.008,.018],r+[s*ribbon_width*1.28,.012,-.009],r+[s*.022,.008,-.017],r],.013,.003,mat=1,N=30)
            tube("ribbon_tail_"+str(s),[r,r+[s*.020,.010,-ribbon_length*.25],r+[s*.025,.014,-ribbon_length*.60],r+[s*.032,.02,-ribbon_length]],.012,.002,movable=True,mat=1,N=40)
        tube("ribbon_knot",[r+[-.012,0,0],r+[0,.012,.003],r+[.012,0,0]],.012,.007,mat=1,N=16)
    obj=mesh("Character_hair",np.array(vv),ff,hairmat);obj.data.materials.append(ribbonmat)
    uv=obj.data.uv_layers.new(name="Strand direction")
    for poly,uvface,mat in zip(obj.data.polygons,uvs,mi):
        poly.material_index=mat
        for li,xy in zip(poly.loop_indices,uvface):uv.data[li].uv=xy
    obj.data.update()
    # Overlay estimated guide traces on actual registered native crops.
    pics=[]
    for hd in hairdata:
        n=hd["name"];v=views[n];a=math.radians(hd["angle"]);axis=np.array([math.cos(a),math.sin(a),0.])
        im0=Image.fromarray(hd["rgb"]).resize((hd["rgb"].shape[1]*3,hd["rgb"].shape[0]*3));draw=ImageDraw.Draw(im0)
        for name,p,mat in paths:
            if name.startswith(("temple_","side_","occipital_")) and int(name.split("_")[-1])%3:continue
            if name.startswith("fringe_") and int(name.split("_")[-1])%3:continue
            u=(v["cx"]+(p@axis)*v["h"]-hd["offset"][0])/hd["scale"];y=(v["q"]["top"]+(1-p[:,2])*v["h"]-hd["offset"][1])/hd["scale"]
            draw.line([(float(x*3),float(z*3)) for x,z in zip(u,y)],fill=(100,185,255) if mat else (247,209,94),width=2)
        pics.append((im0,n+" estimated guide projection"))
    montage(pics,"hair_guide_measurement_review.jpg",cols=5,cell=300)
    (O/"hair_groom_dimensions.json").write_text(json.dumps({"source_color_rgb":base.tolist(),"style":style,"native_region_measurements":measure,"estimated_root_width":root_width,"rear_width":rear_width,"rear_depth":rear_depth,"rear_z":rear_z,"parts":spec,"method":"scalp-rooted directional swept locks, braid and independent cloth; inferred hidden depth","native_source_only":True},indent=2))
    montage(pics,"measurement_review.jpg",cols=5,cell=300)
    return obj,spec
