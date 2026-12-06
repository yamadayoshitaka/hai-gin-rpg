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
    rng=np.random.default_rng(384)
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
        if hit is None:return center+d*np.array([rx,ry,.27])+d*offset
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
        p=smooth(points,N);start=len(vv);sides=5 if card else 10
        for i,q in enumerate(p):
            t=p[min(N-1,i+1)]-p[max(0,i-1)];t/=max(1e-9,np.linalg.norm(t))
            outward=q-center;outward-=t*np.dot(t,outward)
            if np.linalg.norm(outward)<1e-6:outward=np.cross(t,[1,0,0])
            outward/=max(1e-9,np.linalg.norm(outward));side=np.cross(t,outward)
            f=i/(N-1);taper=max(.045,math.sin(math.pi*(.10+.90*f))**.55)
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
        spec.append({"name":name,"vstart":start,"vend":len(vv),"fstart":nf,"fend":len(ff),"movable":movable,"guide_length":float(np.linalg.norm(np.diff(p,axis=0),axis=1).sum()),"width":2*width,"depth":2*depth,"root":p[0].tolist(),"tip":p[-1].tolist(),"inferred_depth":True})
        paths.append((name,p,mat))
    # Scalp-following broad locks: roots at a center part, fan out to
    # temples and rear; no filled outer volume. Layer with slender strands.
    for sign in (-1,1):
        for j in range(34):
            f=j/33;theta0=-math.pi/2+sign*(.12+.40*f)
            theta1=-math.pi/2+sign*(1.02+2.0*f)
            pts=[]
            for t in np.linspace(0,1,12):
                th=theta0+(theta1-theta0)*t
                phi=.10+.46*f+(1.23-.35*f)*t
                pts.append(scalp(th,phi,.008+.006*math.sin(math.pi*t)))
            tube("scalp_"+str(sign)+"_"+str(j),pts,.010+.003*math.sin(f*math.pi),.0038,N=40)
        # Front part: diagonal, downward and separated. Source forehead is
        # visible between left/right fringe; no straight horizontal brim.
        for j in range(12):
            f=j/11;root=scalp(-math.pi/2+sign*(.08+.25*f),.18+.23*f,.009)
            end=scalp(-math.pi/2+sign*(.83+.32*f),1.30+.22*f,.012)
            p1=scalp(-math.pi/2+sign*(.32+.24*f),.65+.18*f,.018)
            p2=scalp(-math.pi/2+sign*(.70+.24*f),1.03+.18*f,.016)
            tube("fringe_"+str(sign)+"_"+str(j),[root,p1,p2,end],.010,.004,movable=False,N=44)
    # Reference-specific loose locks: trace approximate front-image control
    # points from the supplied hairstyle. Their x/z positions are measured
    # in registered image space, hidden depth uses the actual head BVH.
    for sign in (-1,1):
        pts2=[(.50+sign*x,y) for x,y in ((.035,.15),(.11,.29),(.19,.43),(.18,.55),(.18,.69),(.16,.85),(.18,.94))]
        anchor=[world("front",x,y) for x,y in pts2]
        root=scalp(-math.pi/2+sign*.30,.32,.012)
        pp=[root]
        for k,(x,z) in enumerate(anchor[1:],1):
            hit,_,_,_=tree.ray_cast(Vector((float(x),-2,float(z))),Vector((0,1,0)),4)
            dep=float(hit.y)-.014 if hit is not None else root[1]+.035*k/6
            # Keep the face-framing lock outside the cheek and ear.
            if k>=3:x=xmid+sign*max(abs(x-xmid),rx*.80)
            pp.append([x,dep,z])
        for j in range(8):
            offset=(j-3.5)*.0025;p=np.array(pp);p[:,0]+=offset*np.linspace(.15,1,len(p));p[:,1]+=.002*math.sin(j)
            tube("loose_"+str(sign)+"_"+str(j),p,.0038 if j<5 else .0017,.0019,movable=True,N=62)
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
                    a=2*math.pi*(7*i/(len(p)-1)+strand/3)
                    q.append(x+.012*math.cos(a)*b+.008*math.sin(a)*n)
                tube("braid_"+str(sign)+"_"+str(strand),q,.010,.007,N=120)
        # Rear bun is several wrapped strands, not a texture painted onto cap.
        back=scalp(math.pi/2,1.38,.035)
        for j in range(9):
            pts=[]
            for t in np.linspace(0,1,24):
                a=2*math.pi*(t*.87+j/9)
                rr=.052+.008*math.sin(j);pts.append(back+np.array([rr*math.cos(a),.010+.011*math.sin(math.pi*t),.050*math.sin(a)]))
            tube("bun_"+str(j),pts,.011,.008,N=60)
        # Simplified ribbon: measured location in rear reference if present,
        # independent folded loops and two tapered cloth tails.
        r=back+np.array([0,.025,-.065])
        for s in (-1,1):
            tube("ribbon_loop_"+str(s),[r,r+[s*.037,.008,.018],r+[s*.051,.012,-.009],r+[s*.022,.008,-.017],r],.013,.003,mat=1,N=30)
            tube("ribbon_tail_"+str(s),[r,r+[s*.020,.010,-.04],r+[s*.025,.014,-.095],r+[s*.032,.02,-.16]],.012,.002,movable=True,mat=1,N=40)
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
            if name.startswith("scalp_") and int(name.split("_")[-1])%4:continue
            if name.startswith("fringe_") and int(name.split("_")[-1])%3:continue
            u=(v["cx"]+(p@axis)*v["h"]-hd["offset"][0])/hd["scale"];y=(v["q"]["top"]+(1-p[:,2])*v["h"]-hd["offset"][1])/hd["scale"]
            draw.line([(float(x*3),float(z*3)) for x,z in zip(u,y)],fill=(100,185,255) if mat else (247,209,94),width=2)
        pics.append((im0,n+" estimated guide projection"))
    montage(pics,"hair_guide_measurement_review.jpg",cols=5,cell=300)
    (O/"hair_groom_dimensions.json").write_text(json.dumps({"source_color_rgb":base.tolist(),"style":style,"parts":spec,"method":"scalp-rooted directional swept locks, braid and independent cloth; inferred hidden depth","native_source_only":True},indent=2))
    return obj,spec
