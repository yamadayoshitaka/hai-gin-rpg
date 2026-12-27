"""R2 detachable, parameterized guide/clump hair. Real-head BVH only.
All angular control changes use identical per-LOD vertex/face ordering.
Texture and geometry are original procedural work, not reference pixels.
"""
import math, random, json
import numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

SCHEMA={
    "part_offset":(-.50,.50,.23),"part_width":(.006,.07,.022),
    "part_curve":(-.30,.30,.07),"part_rotation":(-.42,.42,.04),
    "hairline":(-.15,.15,0.),"crown_lift":(.65,1.6,1.0),
    "width":(.85,1.45,1.12),"density":(.75,1.35,1.),"thickness":(.60,1.6,1.0),
    "length":(.55,1.55,1.),"sweep":(-.45,.45,.15),
    "wave":(0.,1.,.28),"layering":(.55,1.6,1.),
    "tip_taper":(.65,1.6,1.),"flyaway":(0.,1.,.35),
    "roughness":(.32,.75,.52),"root_darkness":(0.,.55,.17),
    "strand_detail":(.0,1.,.80)}
REGIONS=("crown","fringe_L","fringe_R","temple_L","temple_R","side_L","side_R","back","nape")
REGION_SCHEMA={"length":(.55,1.6,1.),"width":(.75,1.5,1.),"density":(.75,1.35,1.),"lift":(.60,1.65,1.),
               "sweep":(-.50,.50,0.),"wave":(0.,1.,.30),"tip":(.60,1.6,1.)}

def _checked(obj,schema,label):
    if set(obj)-set(schema): raise ValueError("unknown "+label+": "+str(set(obj)-set(schema)))
    out={}
    for key,(lo,hi,default) in schema.items():
        val=float(obj.get(key,default))
        if not math.isfinite(val) or not lo<=val<=hi:raise ValueError(label+"."+key)
        out[key]=val
    return out

def controls(cfg):
    g=_checked(cfg.get("clumps",{}),SCHEMA,"clumps")
    regs=cfg.get("clump_regions",{})
    if set(regs)-set(REGIONS):raise ValueError("unknown hair region")
    return g,{r:_checked(regs.get(r,{}),REGION_SCHEMA,r) for r in REGIONS}

def smooth(t):
    t=min(1.,max(0.,t));return t*t*(3-2*t)

def angle_diff(a,b):return (a-b+math.pi)%(2*math.pi)-math.pi

def measure(body,rig):
    verts=[v.co.copy() for v in body.data.vertices]
    eyes=[rig.data.bones["eye."+s].head_local for s in ("L","R")]
    eye=(eyes[0]+eyes[1])*.5; ipd=(eyes[0]-eyes[1]).length
    top=max(v.z for v in verts)
    if not .035<ipd<.085:raise ValueError("IPD")
    region=[v for v in verts if v.z>eye.z+ipd*.55]
    mins=np.min([v[:] for v in region],axis=0);maxs=np.max([v[:] for v in region],axis=0)
    center=Vector(((mins[0]+maxs[0])*.5,(mins[1]+maxs[1])*.5,top-ipd*1.60))
    bvh=BVHTree.FromPolygons(verts,[tuple(p.vertices) for p in body.data.polygons],all_triangles=False)
    stats={"top_m":top,"eye_mid_m":list(eye),"ipd_m":ipd,"scalp_bounds_m":[mins.tolist(),maxs.tolist()],
           "ray_center_m":list(center),"source_vertices":len(verts),"source_faces":len(body.data.polygons),
           "rays":0,"misses":0,"centerline_collision_corrections":0}
    return bvh,center,eye,ipd,stats

def hair_texture(g,color):
    # Packed UV-aligned fine striation atlas; sRGB encoding of selected linear color.
    rng=np.random.default_rng(14421);w,h=1024,512
    y,x=np.mgrid[0:h,0:w];u=x/w;v=y/h
    fibers=(np.sin(2*np.pi*(u*183+.13*np.sin(v*8)))+
            .45*np.sin(2*np.pi*(u*311+.21*np.sin(v*17)))+
            .25*np.sin(2*np.pi*(u*63+.30*np.sin(v*21))))
    jitter=rng.normal(0,.018,(h,w))
    bands=.16*np.sin(2*np.pi*(u*23+.1*np.sin(v*9)))+.07*np.sin(2*np.pi*(u*7+.13*np.sin(v*14)))
    root=1-g["root_darkness"]*np.exp(-v*11)
    linear=np.clip(np.asarray(color)[None,None,:]*(root*(1+bands+g["strand_detail"]*(fibers*.13+jitter)))[...,None],.003,.95)
    # Blender image pixels are linear; PNG packed by Blender is sRGB.
    rgba=np.concatenate((linear,np.ones((h,w,1))),axis=2).astype(np.float32)
    im=bpy.data.images.new("V4_R2_HairStriation",width=w,height=h,alpha=True)
    im.pixels.foreach_set(rgba.ravel());im.update();im.pack()
    m=bpy.data.materials.new("Hair_R2_FiberPBR");m.use_nodes=True;m.diffuse_color=(*color,1)
    nodes=m.node_tree.nodes;b=nodes.get("Principled BSDF");b.inputs["Roughness"].default_value=g["roughness"]
    b.inputs["Metallic"].default_value=0.;b.inputs["Specular IOR Level"].default_value=.23
    tex=nodes.new("ShaderNodeTexImage");tex.image=im;m.node_tree.links.new(tex.outputs["Color"],b.inputs["Base Color"])
    # Exportable tangent-space fiber normal and roughness maps. Unlike a
    # Blender-only anisotropic noise shader they survive the actual GLB.
    def packed(name,pixels):
        image=bpy.data.images.new(name,width=w,height=h,alpha=True)
        image.colorspace_settings.name="Non-Color"
        image.pixels.foreach_set(np.concatenate((pixels,np.ones((h,w,1))),axis=2).astype(np.float32).ravel())
        image.update();image.pack();return image
    height=(fibers*.026+bands*.07)*g["strand_detail"]
    gy,gx=np.gradient(height)
    normal=np.stack((-gx*3,-gy*3,np.ones_like(height)),axis=2)
    normal/=np.linalg.norm(normal,axis=2,keepdims=True)
    nm=packed("V4_R2_HairNormal",normal*.5+.5)
    ntex=nodes.new("ShaderNodeTexImage");ntex.image=nm
    normal_node=nodes.new("ShaderNodeNormalMap");normal_node.inputs["Strength"].default_value=.45
    m.node_tree.links.new(ntex.outputs["Color"],normal_node.inputs["Color"])
    m.node_tree.links.new(normal_node.outputs["Normal"],b.inputs["Normal"])
    rough=np.clip(g["roughness"]+.045*fibers*g["strand_detail"],.35,.78)
    rtex=nodes.new("ShaderNodeTexImage");rtex.image=packed("V4_R2_HairRoughness",np.repeat(rough[...,None],3,axis=2))
    m.node_tree.links.new(rtex.outputs["Color"],b.inputs["Roughness"])
    return m

def build_clumps(cfg,lod,body,rig,mesh,bind):
    g,regs=controls(cfg);bvh,center,eyes,ipd,stats=measure(body,rig)
    scale=ipd/.063
    color=cfg.get("color",[.24,.23,.22])
    if len(color)!=3 or any(not 0<=float(c)<=1 for c in color):raise ValueError("hair color")
    mat=hair_texture(g,color)
    def direction(th,ph):return Vector((math.sin(ph)*math.cos(th),math.sin(ph)*math.sin(th),math.cos(ph)))
    def sample(d,extra):
        d=d.normalized();stats["rays"]+=1
        hit,n,_,_=bvh.ray_cast(center+d*.35,-d,.5)
        if hit is None:stats["misses"]+=1;raise ValueError("missed actual scalp")
        return hit+d*extra
    def clear(p,margin):
        hit,n,_,dist=bvh.find_nearest(p)
        if hit is not None and (p-hit).dot(n)<margin:
            stats["centerline_collision_corrections"]+=1
            p=hit+n*margin
        return p
    # The part runs along an explicitly curved, offset front-to-back line and
    # never collapses all roots onto one crown pole.
    def root_direction(th,layer):
        longitudinal=math.sin(th)*(.85- .08*layer)+.045*math.sin(th*11+layer)
        x=g["part_offset"]*(.72+.28*math.cos(longitudinal)) + g["part_curve"]*longitudinal**2
        # narrow staggered root band on both sides of parting
        side=1 if math.cos(th)>=0 else -1
        x+=side*(g["part_width"]*.5+.007*layer+.018*math.sin(th*7+layer))
        y=longitudinal+g["part_rotation"]*x
        return Vector((x,y,1.)).normalized()
    bins={r:([],[],[]) for r in REGIONS}
    rng=random.Random(280612)
    # Fixed count per layer per LOD; parameter changes alter positions only.
    n=[120,60,30][lod];steps=[29,19,13][lod];sides=[6,6,4][lod]
    def tube(region,pts,widths,depths,offset_uv,frame_normals):
        vs,fs,uvs=bins[region];base=len(vs)
        frames=[]
        for j,p in enumerate(pts):
            tangent=(pts[min(j+1,len(pts)-1)]-pts[max(j-1,0)]).normalized()
            normal=frame_normals[j]
            across=tangent.cross(normal)
            if across.length<1e-6:across=tangent.cross(Vector((0,1,0)))
            across.normalize()
            if frames and across.dot(frames[-1][0])<0:across=-across
            normal=across.cross(tangent).normalized()
            frames.append((across,normal))
            for k in range(sides):
                ang=2*math.pi*k/sides
                point=p+across*(widths[j]*math.cos(ang))+normal*(depths[j]*math.sin(ang))
                hit,nrm,_,dist=bvh.find_nearest(point)
                if hit is not None and (point-hit).dot(nrm)<.00005:
                    point=hit+nrm*.00005
                    stats["mesh_vertex_corrections"]=stats.get("mesh_vertex_corrections",0)+1
                vs.append(tuple(point))
        for j in range(len(pts)-1):
            for k in range(sides):
                a=base+j*sides+k;b=base+j*sides+(k+1)%sides
                fs.append((a,b,b+sides,a+sides))
                u0=offset_uv+k/(sides*7);u1=offset_uv+(k+1)/(sides*7)
                v0=j/(len(pts)-1);v1=(j+1)/(len(pts)-1)
                uvs.append(((u0,v0),(u1,v0),(u1,v1),(u0,v1)))
        # closed ends, consistent winding
        fs.append(tuple(base+k for k in range(sides-1,-1,-1)))
        uvs.append(tuple((offset_uv+k/(sides*7),0) for k in range(sides-1,-1,-1)))
        fs.append(tuple(base+(len(pts)-1)*sides+k for k in range(sides)))
        uvs.append(tuple((offset_uv+k/(sides*7),1) for k in range(sides)))
        return frames
    # Two full layers of clumps, with shorter crown and fringe overlay.
    for layer in range(3):
        for i in range(n):
            th=-math.pi+(i+.5+(layer*.33))/n*2*math.pi
            front=max(0.,-math.sin(th));back=max(0.,math.sin(th));side=1 if math.cos(th)>0 else -1
            if layer==2 and front<.18:region="crown"
            elif front>.70:region="fringe_L" if side>0 else "fringe_R"
            elif front>.24:region="temple_L" if side>0 else "temple_R"
            elif back>.65:region="nape" if layer==0 else "back"
            else:region="side_L" if side>0 else "side_R"
            r=regs[region]
            # Sweep front locks sideways through the hairline rather than
            # straight down across both eyes. Longer dominant-side asymmetry.
            asym=1 if g["part_offset"]>=0 else -1
            drift=(g["sweep"]+r["sweep"])*side
            target_th=th+drift
            if front>.28:
                target_th += side*(.14+.19*front)*(1.13 if side==-asym else .82)
            # In direction convention -pi/2 = front. Positive x side sweeps toward 0.
            phi=(1.40+.37*back-.13*front+g["hairline"]+.12*math.sin(i*1.77+layer))
            # Layer 0 starts slightly nearer actual perimeter; layer 2 breaks silhouette.
            root=root_direction(th,layer)
            end=direction(target_th,phi)
            points=[];normals=[];widths=[];depths=[]
            rand=rng.uniform(-1,1);phase=rng.random()*math.tau
            hang=(.124+.067*back-.022*front)*g["length"]*r["length"]*scale
            if layer==0:hang*=1.03
            if layer==2:hang*=.70+.15*front
            if region.startswith("fringe"):
                hang*=.58 if side==asym else .78
            hang*=1+.19*rand*g["layering"]
            extra=(.0021+layer*.0025+.0013*rand)*g["crown_lift"]*r["lift"]*scale
            # End clump must have nonzero 3D volume all the way from root to tip.
            # Width grows as the radial fan opens and tapers toward the tip.
            span=2*math.pi*.076/n
            transition=.60+.10*math.sin(i*2.39+layer*.87)
            endpoint=sample(end,extra)
            prev=(root*.055+end*.945).normalized()
            tangent=(endpoint-sample(prev,extra)).normalized()
            for j in range(steps):
                t=j/(steps-1);a=min(1,t/transition)
                blend=a
                d=(root*(1-blend)+end*blend).normalized()
                d.x+=.025*(g["wave"]+r["wave"])*math.sin(phase+blend*4)*math.sin(math.pi*blend)
                d.normalize()
                lift=extra*(.70+.30*smooth(a))+.004*math.sin(math.pi*a)*g["crown_lift"]*scale
                p=sample(d,lift)
                if t>transition:
                    q=(t-transition)/(1-transition)
                    # Preserve the tangent through the scalp-to-tail transition.
                    p=endpoint+tangent*(hang*.23*q*(1-q)**2)
                    p.z-=hang*q*(.42+.58*q)
                    p.x+=side*(.008+.018*back)*q*(1-.35*q)*scale
                    p.y+=.009*back*q*scale
                    wv=(g["wave"]+r["wave"])*.5
                    p.x+=.011*wv*math.sin(phase+q*4.2)*q*scale
                    p.y+=.008*wv*math.sin(phase+q*5.1)*q*scale
                    if front>.28:p.y-=.015*q*scale
                # Fine control of shape without tearing the clump topology.
                body_width=span*(.38+.88*smooth(a))*g["width"]*r["width"]*g["density"]*r["density"]*(1+.14*rand)*(1.23 if layer==0 else 1.)
                taper=max(.055,1-smooth((t-.70)/.30)**(g["tip_taper"]*r["tip"]))
                width=max(.00018,body_width*taper)
                depth=max(.00016,(.00065+layer*.00009)*g["thickness"]*scale*taper)
                # Conservative centerline margin; root follows actual scalp, not a cap.
                p=clear(p,depth+.00035)
                # Use local outward reference, not a fixed global binormal.
                outward=Vector((p.x-center.x,p.y-center.y, max(.015,p.z-center.z)*.45))
                if outward.length<1e-5:outward=d
                points.append(p);normals.append(outward.normalized());widths.append(width);depths.append(depth)
            # Smooth interior samples, including where gravity starts; prevent kinks.
            for _ in range(2):
                points=[points[0]]+[(points[j-1]+points[j]*2+points[j+1])*.25 for j in range(1,len(points)-1)]+[points[-1]]
            points=[clear(p,depths[j]+.00035) for j,p in enumerate(points)]
            frames=tube(region,points,widths,depths,rng.uniform(0,.84),normals)
            # Fine detached fibers follow the same guide instead of being random
            # primitive strokes. Their count stays fixed for each LOD.
            if i%2==0 and lod<2:
                fine=[]
                for j,(p,(across,normal)) in enumerate(zip(points,frames)):
                    t=j/(steps-1)
                    fine.append(clear(p+normal*(depths[j]+.00023+g["flyaway"]*.0015*math.sin(math.pi*t)**2)
                                      +across*(widths[j]*.5*math.sin(phase+t*4)),.00015))
                fine_width=[max(.00007,.00020*(1-t/(steps-1)*.7)) for t in range(steps)]
                tube(region,fine,fine_width,[w*.65 for w in fine_width],rng.uniform(0,.84),normals)
    # Dedicated crossing fringe, with long diagonal front-to-temple guides.
    # Part stays adjustable and roots are distributed along the front portion
    # of that part line; no center apex or opaque cap is needed.
    fringe_count=[75,39,19][lod]
    for side in (-1,1):
        region="fringe_L" if side>0 else "fringe_R";r=regs[region]
        asym=1 if g["part_offset"]>=0 else -1
        major=side==-asym
        for i in range(fringe_count):
            u=(i+.5)/fringe_count;phase=rng.random()*math.tau
            root=Vector((g["part_offset"]+side*(g["part_width"]*.5+u*.055),
                         -.22-.62*u+g["part_rotation"]*u,1.)).normalized()
            th=-math.pi/2+side*((.09+1.00*u) if major else (.44+.68*u))
            phi=(1.22+.46*u if major else 1.10+.44*u)+.035*math.sin(i*2.1)+g["hairline"]*.5
            end=direction(th,phi)
            mid=Vector((g["part_offset"]*.35+side*.30*u,-1.0,.60-.12*u)).normalized()
            pts=[];normals=[];widths=[];depths=[]
            for j in range(steps):
                t=j/(steps-1);a=min(1,t/.78)
                d=(root*(1-a)**2+mid*2*a*(1-a)+end*a*a).normalized()
                lift=(.0055+.004*math.sin(math.pi*a)+.0015*u)*scale*r["lift"]
                p=sample(d,lift)
                # Sweep along forehead and taper into a short, irregular tail.
                p.x+=side*.008*math.sin(math.pi*a)*scale
                if t>.78:
                    q=(t-.78)/.22
                    p.z-=(.019+.052*u)*q*g["length"]*r["length"]*scale
                    p.x+=side*.013*q*scale
                    p.y-=.004*q*scale
                # Clear central eye aperture at eye height, while permitting wisps
                # over the forehead and temple. Do not snap the upper path.
                eye_mask=smooth((eyes.z+.008-p.z)/.016)
                p.x+=side*max(0.,ipd*.78-side*p.x)*eye_mask
                taper=max(.035,1-smooth((t-.69)/.31)**g["tip_taper"])
                w=(.0017+.0010*math.sin(math.pi*t))*g["width"]*r["width"]*g["density"]*r["density"]*taper
                dep=max(.00014,.00055*taper*g["thickness"])
                p=clear(p,dep+.00035)
                pts.append(p);normals.append(d);widths.append(max(.00014,w));depths.append(dep)
            for _ in range(2):
                pts=[pts[0]]+[(pts[j-1]+pts[j]*2+pts[j+1])*.25 for j in range(1,len(pts)-1)]+[pts[-1]]
            pts=[clear(p,depths[j]+.00035) for j,p in enumerate(pts)]
            tube(region,pts,widths,depths,rng.uniform(0,.84),normals)
    results=[]
    for region,(v,f,uv) in bins.items():
        if not v:continue
        ob=mesh("Hair_R2_"+region,v,f,mat)
        layer=ob.data.uv_layers.new(name="HairFlowUV")
        for p,coords in zip(ob.data.polygons,uv):
            for li,coord in zip(p.loop_indices,coords):layer.data[li].uv=coord
        bind(ob,rig,fixed="head");ob["controls"]=json.dumps(regs[region]);ob["detachable_wig"]=True
        results.append(ob)
    # Actual scalp radial coverage proxy, separate anatomical sectors.
    # This detects exposed scalp but is not a semantic segmentation or approval.
    av=[];af=[]
    for ob in results:
        off=len(av);av.extend(v.co.copy() for v in ob.data.vertices)
        af.extend(tuple(off+k for k in p.vertices) for p in ob.data.polygons)
    wig_bvh=BVHTree.FromPolygons(av,af,all_triangles=False)
    coverage={}
    for name,lo,hi in (("front",-2.25,-.89),("left",-.89,.89),("rear",.89,2.25),("right",2.25,4.03)):
        covered=total=0
        for th in np.linspace(lo,hi,20):
            for ph in (.12,.33,.57,.80,.95,1.08):
                d=direction(float(th),ph)
                h,_,_,dist=bvh.ray_cast(center+d*.35,-d,.5)
                w,_,_,wd=wig_bvh.ray_cast(center+d*.35,-d,.5)
                if h is None:continue
                total+=1;covered+=int(w is not None and wd<dist+.0002)
        coverage[name]={"covered":covered,"sampled":total,"fraction":covered/max(1,total)}
    stats["scalp_radial_coverage"]=coverage
    stats.update({"lod":lod,"layers":3,"clumps":3*n+2*fringe_count,"fine_fibers":3*((n+1)//2) if lod<2 else 0,"samples_per_clump":steps,"section_sides":sides,
                  "vertices":sum(len(o.data.vertices) for o in results),"faces":sum(len(o.data.polygons) for o in results),
                  "approved":False,"publicationAllowed":False})
    for o in results:o["hair_r2_measurement"]=json.dumps(stats)
    return results,stats
