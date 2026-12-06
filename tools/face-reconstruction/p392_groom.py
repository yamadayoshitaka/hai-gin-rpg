"""Source-guided hair grooming: no silhouette shell. Blender mesh guides, strand UVs,
swept tapered volumes, overlapping curved cards, three-strand braids and cloth ribbon.
Hair-only images or legacy inferred masks drive geometry; hidden depth remains inferred.
"""
import bpy,math,json,os,numpy as np
from PIL import Image,ImageDraw
from scipy.interpolate import PchipInterpolator
from scipy import ndimage as ndi
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def build(headV,headF,hairdata,views,mesh,material,O,montage,style):
    rng=np.random.default_rng(386)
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
        if hit is None:
            hit,_,_,_=tree.find_nearest(Vector(center+d*np.array([rx,ry,.27])))
            if hit is None:raise RuntimeError("scalp guide has no head surface")
        p=np.array(hit);return p+d*offset
    from pathlib import Path
    source_dir=Path(os.environ["FACE_SHEET"]).parent/"hair_only"
    manifest=source_dir/"manifest.json"
    cfg=json.loads(manifest.read_text()) if manifest.is_file() else {}
    explicit=bool(cfg)
    assert explicit,"Dedicated hair primary source required; no fallback"
    if explicit:
        assert cfg.get("version")==1 and cfg.get("coordinate_space")=="native_hair_crop", "hair manifest coordinate space"
        assert all(n in cfg.get("views",{}) for n in data), "missing dedicated hair view"
    colors=[];maskpics=[];refs={};parts2d={}
    for n,hd in data.items():
        rgb=hd["rgb"].astype(float);hh,ww=rgb.shape[:2];yy,xx=np.indices((hh,ww));v=views[n]
        z=1-(yy*hd["scale"]+hd["offset"][1]-v["q"]["top"])/v["h"]
        if explicit:
            entry=cfg["views"][n]
            path=source_dir/entry["image"];assert path.resolve().is_relative_to(source_dir.resolve())
            loaded=bpy.data.images.load(str(path.resolve()),check_existing=False)
            im=Image.open(path);assert im.mode=="RGBA" and im.size==(ww,hh) and tuple(loaded.size)==im.size,"hair-only must be registered RGBA native crop"
            arr=np.array(im);m=arr[:,:,3]>127;rgb=arr[:,:,:3].astype(float)
            assert m.any(),"empty hair-only mask"
        else:
            # Legacy sheets: conservative proxy; skin and accessories may be
            # confused. Never treat this as a dedicated reference or approval.
            chrom=rgb[:,:,0]-rgb[:,:,2];sat=rgb.max(axis=2)-rgb.min(axis=2)
            m=hd["mask"]&(z>.33)&(chrom>4)&(sat<85)&(rgb.mean(axis=2)>55)
            # Above bald silhouette is strong evidence even on dark hair.
            bald=views[n]["q"]["mask"];bx=xx*hd["scale"]+hd["offset"][0];by=yy*hd["scale"]+hd["offset"][1]
            bm=ndi.map_coordinates(bald.astype(float),[by,bx],order=0,mode="constant",cval=0)>.5
            m|=hd["mask"]&~bm&(z>.62)
            m=ndi.binary_closing(m,iterations=1)
        hd["color_mask"]=m;refs[n]=m
        top=m&(z>.86)
        if top.sum()>10:colors.extend(rgb[top].tolist())
        pic=np.zeros((hh,ww,4),np.uint8);pic[:,:,:3]=np.uint8(rgb);pic[:,:,3]=m*255
        out=O/"hair_only";out.mkdir(exist_ok=True);Image.fromarray(pic).save(out/(n+".png"))
        preview=Image.new("RGB",(ww,hh),(45,45,45));preview.paste(Image.fromarray(pic),mask=Image.fromarray(pic[:,:,3]))
        maskpics.append((preview,n+(" explicit" if explicit else " inferred proxy")))
        if explicit:
            for label,filename in cfg["views"][n].get("parts",{}).items():
                assert label in ("fringe","sideburn","braid","bun","ribbon","loose","tail"),"unknown part label"
                p=source_dir/filename;assert p.resolve().is_relative_to(source_dir.resolve())
                pm=Image.open(p).convert("L");assert pm.size==(ww,hh)
                parts2d.setdefault(label,{})[n]=np.array(pm)>127
    montage(maskpics,"hair_source_mask_review.jpg",cols=5,cell=240)
    base=np.median(np.array(colors),axis=0) if colors else np.median(data["front"]["rgb"][refs["front"]],axis=0)
    assert np.isfinite(base).all()
    def project(n,p):
        hd=data[n];v=views[n];a=math.radians(hd["angle"]);axis=np.array([math.cos(a),math.sin(a),0.])
        return ((v["cx"]+float(p@axis)*v["h"]-hd["offset"][0])/hd["scale"],(v["q"]["top"]+(1-p[2])*v["h"]-hd["offset"][1])/hd["scale"])
    def sample(n,p,mask=None):
        m=refs[n] if mask is None else mask;x,y=project(n,p);i,j=int(round(y)),int(round(x))
        return 0<=i<m.shape[0] and 0<=j<m.shape[1] and bool(m[i,j])
    def visible(n,p):
        a=math.radians(data[n]["angle"]);d=Vector((math.sin(a),-math.cos(a),0))
        hit,_,_,_=tree.ray_cast(Vector(p)+d*2,-d,3)
        return hit is not None and (hit-Vector(p)).length<.027
    # Determine a continuous hairline on the actual scalp, using the
    # lowest contiguous crown-connected observed hair per azimuth.
    theta=np.linspace(-math.pi/2,3*math.pi/2,128,endpoint=False)
    phis=np.linspace(.16,2.15,75);edge=[];conf=[];raw_edges=[]
    for th in theta:
        votes=[]
        for ph in phis:
            p=scalp(th,ph,0)
            obs=[sample(n,p) for n in refs if visible(n,p)]
            votes.append(float(np.mean(obs)) if obs else np.nan)
        valid=np.flatnonzero(np.isfinite(votes))
        if len(valid)<5:edge.append(np.nan);conf.append(0);raw_edges.append(None);continue
        vv=np.interp(np.arange(len(phis)),valid,np.array(votes)[valid]);vv=ndi.gaussian_filter1d(vv,1.3)
        hits=np.flatnonzero(vv>=.5)
        if len(hits)<3:edge.append(np.nan);conf.append(0);raw_edges.append(None);continue
        # Stop at first sustained loss after the crown, not at an isolated tail.
        j=int(hits[0]);end=j
        while end+1<len(vv) and (vv[end+1]>=.45 or (end+2<len(vv) and vv[end+2]>=.5)):end+=1
        edge.append(float(phis[end]));conf.append(int(len(valid)));raw_edges.append(float(phis[end]))
    ed=np.array(edge);ok=np.isfinite(ed);assert ok.sum()>=12,"insufficient hairline evidence"
    ix=np.arange(len(ed));ed=np.interp(ix,np.r_[ix[ok]-len(ed),ix[ok],ix[ok]+len(ed)],np.tile(ed[ok],3));ed=ndi.gaussian_filter1d(ed,2,mode="wrap")
    ed=np.clip(ed,.70,2.05)
    baseline=np.array([scalp(t,p,0) for t,p in zip(theta,ed)])
    evidence={"explicit_hair_only":explicit,"source_dir":str(source_dir),"observed_azimuth_fraction":float(ok.mean()),"raw_phi":raw_edges,"baseline_xyz":baseline.tolist(),"confidence_observations":conf,"hidden_segments_interpolated":bool(not ok.all()),"parts_present":sorted(parts2d)}
    (O/"hairline_dimensions.json").write_text(json.dumps(evidence,indent=2))
    lines=[]
    for n,hd in data.items():
        im=Image.fromarray(hd["rgb"]).resize((hd["rgb"].shape[1]*4,hd["rgb"].shape[0]*4));dr=ImageDraw.Draw(im)
        for i,p in enumerate(baseline):
            if not visible(n,p):continue
            x,y=project(n,p);dr.ellipse((x*4-2,y*4-2,x*4+2,y*4+2),fill=(80,255,125) if ok[i] else (255,180,60))
        lines.append((im,n+" baseline projection"))
    montage(lines,"hairline_source_review.jpg",cols=5,cell=300)
    measure=evidence
    # Source-derived color, directional strand texture. Not photograph wrapped
    # around a sphere. UV runs along the actual guide tangent.
    H,W=512,256;u=np.arange(W)[None,:]/W;v=np.arange(H)[:,None]/H
    wave=.35*np.sin(u*2*np.pi*47+np.sin(v*8)*.35)+.18*np.sin(u*2*np.pi*91+v*2)
    fine=rng.normal(0,.10,(1,W));shade=.98+.08*wave+.035*fine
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
    def tube(name,points,width,depth,movable=False,mat=0,N=54,card=False,width_profile=None,depth_profile=None):
        p=smooth(points,N);start=len(vv);sides=5 if card else 20
        for i,q in enumerate(p):
            t=p[min(N-1,i+1)]-p[max(0,i-1)];t/=max(1e-9,np.linalg.norm(t))
            outward=q-center;outward-=t*np.dot(t,outward)
            if np.linalg.norm(outward)<1e-6:outward=np.cross(t,[1,0,0])
            outward/=max(1e-9,np.linalg.norm(outward));side=np.cross(t,outward)
            f=i/(N-1);taper=max(.045,(.55+.45*math.sin(math.pi*min(f*1.8,1)))*(1-f)**.35)
            if mat==1:taper=.92+.08*math.sin(f*math.pi)
            for j in range(sides):
                a=2*math.pi*j/sides if not card else -math.pi/2+math.pi*j/(sides-1)
                ww=width if width_profile is None else float(np.interp(f,np.linspace(0,1,len(width_profile)),width_profile));dd=depth if depth_profile is None else float(np.interp(f,np.linspace(0,1,len(depth_profile)),depth_profile));factor=taper if width_profile is None else 1.;candidate=q+factor*(side*ww*math.cos(a)+outward*dd*math.sin(a))
                # Constrain each generated cross-section vertex before mesh creation.
                hit,normal,_,_=tree.find_nearest(Vector(candidate))
                if hit is not None and (Vector(candidate)-hit).dot(normal)<.001:
                    candidate=np.array(hit+normal*.0015)
                vv.append(candidate)
        nf=len(ff)
        for i in range(N-1):
            for j in range(sides-1 if card else sides):
                k=(j+1)%sides;ff.append((start+i*sides+j,start+i*sides+k,start+(i+1)*sides+k,start+(i+1)*sides+j));mi.append(mat)
                uvs.append([(j/sides,i/(N-1)),((j+1)/sides,i/(N-1)),((j+1)/sides,(i+1)/(N-1)),(j/sides,(i+1)/(N-1))])
        if not card:
            ff.extend([tuple(start+i for i in range(sides-1,-1,-1)),tuple(start+(N-1)*sides+i for i in range(sides))]);mi.extend([mat,mat]);uvs.extend([[(.5,0)]*sides,[(.5,1)]*sides])
        spec.append({"name":name,"vstart":start,"vend":len(vv),"fstart":nf,"fend":len(ff),"movable":movable,"guide_length":float(np.linalg.norm(np.diff(p,axis=0),axis=1).sum()),"width":2*width,"depth":2*depth,"root":p[0].tolist(),"tip":p[-1].tolist(),"root_width":2*width*.55,"guide_points":p.tolist(),"ring_sides":sides,"inferred_depth":True})
        paths.append((name,p,mat))
    # Build broad curved independent locks from boundary to crown.
    # Thickness is estimated by projecting offset samples into all
    # available reference silhouettes, not by a fixed hairstyle name.
    def envelope(th,ph):
        p=scalp(th,ph,0);d=p-center;d/=max(1e-9,np.linalg.norm(d))
        good=.003
        for off in np.linspace(.003,.12,25):
            q=p+d*off
            if sum(sample(n,q) for n in refs)>=max(2,len(refs)-1):good=float(off)
            else:break
        return p,d,good
    def linephi(th):
        return float(np.interp((th+math.pi/2)%(2*math.pi),np.r_[np.linspace(0,2*math.pi,128,endpoint=False),2*math.pi],np.r_[ed,ed[0]]))
    # Native panel widths drive the angular spacing, not a fixed bundle count.
    panel=Image.open(Path("work/p389/part_fringe.png")).convert("RGBA");pm=np.asarray(panel)[:,:,3]>127
    py,px=np.nonzero(pm);assert len(px)>10,"missing fringe panel silhouette"
    span=float(np.ptp(px)+1);rows=np.flatnonzero(pm.any(axis=1));profile=np.array([pm[y].sum() for y in rows],float);profile/=max(1,profile.max())
    # Width calibration is an estimate: independent part panel has no common ruler.
    front_width=np.median([np.count_nonzero(row) for row in refs["front"] if row.any()])
    panel_fill=span/max(1,pm.shape[1]);count=int(np.clip(round(2*math.pi*max(rx,ry)/max(.014,(front_width*data["front"]["scale"]/views["front"]["h"])*panel_fill*.17)),10,34))
    (O/"p392_hair_panel_ratio.json").write_text(json.dumps({"adaptive_count":count,"fringe_panel_width":span,"fringe_panel_fill":panel_fill,"independent_scale_inferred":True},indent=2))
    for j in range(count):
        th=-math.pi/2+(j+.5)*2*math.pi/count;ph0=linephi(th)
        points=[];widths=[];depths=[]
        for t in np.linspace(0,1,25):
            ph=.045*(1-t)+ph0*t;ang=th+.22*math.sin(math.pi*t)+.035*math.sin(j*2.4)*t
            p,d,thick=envelope(ang,ph)
            dep=max(.0015,min(.010,thick*.34))
            taper=max(.07, min(1.,(1-t)*5.0, t*7.0))
            points.append(p+d*(dep-.0005))
            widths.append(max(.001,math.sin(ph)*max(rx,ry)*math.pi/count*1.06*taper*(.65+.35*float(np.interp(t,np.linspace(0,1,len(profile)),profile)))))
            depths.append(max(.0008,dep*taper))
        # Broad ribbon-like elliptical meshes, individually closed, with
        # scalp contact and overlap calculated from angular spacing.
        frontdist=min(j,count-1-j);family="fringe_center" if frontdist<2 else ("fringe_side" if frontdist<4 else ("side" if frontdist<8 else "occipital"))
        tube(family+"_"+str(j),points,max(widths),max(depths),N=84,width_profile=widths,depth_profile=depths)
    # Semantic masks optionally define independent hanging / tied / braided
    # components. No ribbon or braid is invented for a character without it.
    # Triangulate centerline from front/back and lateral masks at matched z.
    def row_centers(n,m):
        hd=data[n];v=views[n];result=[]
        for y in np.flatnonzero(m.any(axis=1)):
            xs=np.flatnonzero(m[y]);z=1-(y*hd["scale"]+hd["offset"][1]-v["q"]["top"])/v["h"]
            result.append((z,(float(xs.mean())*hd["scale"]+hd["offset"][0]-v["cx"])/v["h"],float(len(xs))*hd["scale"]/v["h"]))
        return np.array(sorted(result))
    for label,ms in parts2d.items():
        if len(ms)<2:continue
        primary="front" if "front" in ms else ("back" if "back" in ms else None)
        side="left90" if "left90" in ms else ("right90" if "right90" in ms else None)
        if primary is None or side is None:continue
        components,nc=ndi.label(ms[primary]);regions=[]
        for i in range(1,nc+1):
            m=components==i
            if m.sum()>=8:regions.append(m)
        lateral=row_centers(side,ms[side])
        if len(lateral)<3:continue
        for j,m in enumerate(regions):
            q=row_centers(primary,m)
            if len(q)<3:continue
            lo=max(q[0,0],lateral[0,0]);hi=min(q[-1,0],lateral[-1,0])
            if hi-lo<.018:continue
            zz=np.linspace(hi,lo,24);xs=np.interp(zz,q[:,0],q[:,1])*(1 if primary=="front" else -1)
            ys=np.interp(zz,lateral[:,0],lateral[:,1])*(1 if side=="left90" else -1)
            pts=np.stack((xs,ys,zz),axis=1);width=float(np.clip(np.median(q[:,2])*.48,.004,.085));dep=float(np.clip(np.median(lateral[:,2])*.48,.003,.06))
            if label not in ("ribbon","bun","braid"):
                hit,_,_,_=tree.find_nearest(Vector(pts[0]))
                if hit is not None and (hit-Vector(pts[0])).length<.12:pts[0]=np.array(hit)
            movable=label in ("sideburn","loose","tail","ribbon","braid")
            if label=="braid":
                p=smooth(pts,120)
                for k in range(3):
                    strand=[]
                    for i,x in enumerate(p):
                        t=p[min(i+1,len(p)-1)]-p[max(i-1,0)];t/=max(np.linalg.norm(t),1e-9);n=np.cross(t,[1,0,0])
                        if np.linalg.norm(n)<1e-6:n=np.cross(t,[0,1,0])
                        n/=np.linalg.norm(n);u=np.cross(t,n);a=2*math.pi*(4*i/(len(p)-1)+k/3)
                        strand.append(x+width*.54*math.cos(a)*u+dep*.54*math.sin(2*a)*n)
                    tube("braid_"+str(j)+"_"+str(k),strand,width*.34,dep*.42,movable=True,N=160)
            else:tube(label+"_"+str(j),pts,width,dep,movable=movable,mat=int(label=="ribbon"),N=80)
    rear_width=None;rear_depth=None;rear_z=None;root_width=None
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
            if False:continue
            if False:continue
            u=(v["cx"]+(p@axis)*v["h"]-hd["offset"][0])/hd["scale"];y=(v["q"]["top"]+(1-p[:,2])*v["h"]-hd["offset"][1])/hd["scale"]
            draw.line([(float(x*3),float(z*3)) for x,z in zip(u,y)],fill=(100,185,255) if mat else (247,209,94),width=2)
        pics.append((im0,n+" estimated guide projection"))
    montage(pics,"hair_guide_measurement_review.jpg",cols=5,cell=300)
    (O/"hair_groom_dimensions.json").write_text(json.dumps({"source_color_rgb":base.tolist(),"style":style,"native_region_measurements":measure,"estimated_root_width":root_width,"rear_width":rear_width,"rear_depth":rear_depth,"rear_z":rear_z,"parts":spec,"method":"scalp-rooted directional swept locks, braid and independent cloth; inferred hidden depth","native_source_only":True},indent=2))
    montage(pics,"measurement_review.jpg",cols=5,cell=300)
    return obj,spec
