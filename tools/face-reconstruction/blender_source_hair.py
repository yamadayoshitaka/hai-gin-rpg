"""P302 independent source-traced hair and inferred scalp, neck, ears.
Profile describes source pixels only; not a transferable donor mesh."""
import bpy, math, json, hashlib
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pathlib import Path
from PIL import Image, ImageDraw
from p232_anatomy import material, sphere, mesh
def build(sc,head,p,world,source,scale,texmat,out,cid,a):
    root=Path(__file__).resolve().parents[2]
    profile=root/"assets/face-jobs"/cid/"hair_profile.json"
    if not profile.is_file():
        return [],{"status":"NEEDS_REFERENCE","reason":"No validated source-traced hairstyle profile","requested_views":["hair_only_front","hair_only_side","hair_only_back","bald_front"]}
    h=json.loads(profile.read_text())
    assert h["source_sha256"]==a["source_sha256"] and h["source_dimensions"]==list(source.size)
    w,H=source.size
    # Actual observed hair colors, packed image textures; backside uses the
    # same source swatch with repeated UVs, not invented photographic data.
    crop=source.crop(tuple(h["swatch"]));path=out/"hair_source_swatch.png";crop.save(path)
    im=bpy.data.images.load(str(path));im.pack()
    # Generate a continuous longitudinal texture from the actual source swatch
    # rather than repeatedly projecting entire tufts/face pixels on each lock.
    rgb=np.asarray(crop.convert("RGB"),float)
    med=np.median(rgb.reshape(-1,3),axis=0)
    yy,xx=np.indices((512,512));u=xx/512.;vtex=yy/512.
    fiber=7*np.sin(2*math.pi*(73*u+.17*np.sin(vtex*6)))+4*np.sin(2*math.pi*(137*u+.09*np.sin(vtex*11)))+3*np.cos(2*math.pi*(19*u+.13*np.sin(vtex*4)))
    hairtex=np.clip(med[None,None,:]+(fiber+13*np.sin(2*math.pi*(9*u+.10*np.sin(vtex*5)))+9*np.sin(2*math.pi*(23*u+.12*np.sin(vtex*4))))[:,:,None],0,255).astype(np.uint8)
    path=out/"hair_source_color_fibers.png";Image.fromarray(hairtex).save(path)
    im=bpy.data.images.load(str(path));im.pack()
    hm=material("Source-colored longitudinal fibers",(.35,.29,.26),.36);texmat(hm,im,"HairUV")
    orig=out/"hair_source_projection.png";source.save(orig)
    full=bpy.data.images.load(str(orig));full.pack()
    pm=material("Source traced locks",(.35,.29,.26),.48);texmat(pm,full,"HairUV")
    # Shape sampled from inferred head extents, with hair thicker than skin.
    v=np.array([tuple(x.co) for x in head.data.vertices]);mn=v.min(0);mx=v.max(0)
    span=mx-mn;center=Vector(((mn[0]+mx[0])*.5,(mn[1]+mx[1])*.5,(mn[2]+mx[2])*.5))
    rx=span[0]*.51;ry=span[1]*.51;rz=span[2]*.54
    headtree=BVHTree.FromPolygons([x.co.copy() for x in head.data.vertices],[list(f.vertices) for f in head.data.polygons],all_triangles=False)
    def scalp_point(direction,clearance=.003):
        direction=Vector(direction).normalized()
        hit,normal,idx,dist=headtree.ray_cast(center+direction*.4,-direction,.5)
        if hit is not None:return hit+direction*clearance
        return center+Vector((direction.x*rx,direction.y*ry,direction.z*rz))
    refit=bool(a.get("front_texture_refit") or a.get("material_separation"))
    separated=bool(a.get("material_separation"))
    root_gaps=[]
    hair=[]
    def make(name,vs,fs,uv,mat,motion_weights=None):
        me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs);me.update()
        ob=bpy.data.objects.new(name,me);sc.collection.objects.link(ob);me.materials.append(mat)
        layer=me.uv_layers.new(name="HairUV")
        for poly in me.polygons:
            poly.use_smooth=True
            for li in poly.loop_indices:layer.data[li].uv=uv[me.loops[li].vertex_index]
        hair.append(ob)
        if motion_weights is not None:
            base=ob.shape_key_add(name="Basis");sway=ob.shape_key_add(name="HairSway")
            for i,(v,k) in enumerate(zip(base.data,sway.data)):
                t=motion_weights[i];k.co=v.co+Vector((.015*t,.008*t,-.003*t))
            # Opposite motion retains root attachment as well.
            other=ob.shape_key_add(name="HairSwayOpposite")
            for i,(v,k) in enumerate(zip(base.data,other.data)):
                t=motion_weights[i];k.co=v.co+Vector((-.015*t,.007*t,-.002*t))
        return ob
    # Open front cap: avoid covering the visible forehead/eyes.
    vs=[];uv=[];fs=[];N=96;M=24
    for j in range(M+1):
        t=j/M
        for i in range(N):
            ang=2*math.pi*i/N
            # front -Y, back +Y; back reaches the nape.
            front=max(0.,-math.sin(ang))
            end=2.15-1.60*front**2
            if refit:
                # Sculpt a center-parted hairline instead of a uniform helmet lip.
                end=1.77-1.06*front**2-.13*front**8+.09*math.cos(3*ang)+.035*math.cos(11*ang)*front
            phi=.025+t*end
            direction=Vector((math.sin(phi)*math.cos(ang),math.sin(phi)*math.sin(ang),math.cos(phi)))
            clear=.0017+(.0015*(.5+.5*math.sin(28*ang+1.8*t))) if refit else .0035
            vs.append(tuple(scalp_point(direction,clear)))
            uv.append((i/N*4,t*2))
    for j in range(M):
        for i in range(N):
            n=(i+1)%N;fs.append((j*N+i,j*N+n,(j+1)*N+n,(j+1)*N+i))
    fs.append(tuple(range(N-1,-1,-1)))
    if separated:
        # Smooth the underlying sampled cap independently of the visible locks.
        vgrid=np.asarray(vs).reshape(M+1,N,3)
        for _ in range(5):
            nxt=vgrid.copy()
            nxt[1:-1]=.50*vgrid[1:-1]+.125*(vgrid[:-2]+vgrid[2:]+np.roll(vgrid,1,axis=1)[1:-1]+np.roll(vgrid,-1,axis=1)[1:-1])
            vgrid=nxt
        vs=vgrid.reshape(-1,3).tolist()
    # Preserve the fitted scalp but sculpt continuous directional lock relief.
    if separated:
        for j in range(1,M+1):
            t=j/M
            for i in range(N):
                ang=math.tau*i/N
                q=Vector(vs[j*N+i]);d=(q-center).normalized()
                sweep=ang+.38*t*math.sin(ang)+.20*t
                relief=(.0004+.0011*(.5+.5*math.cos(15*sweep))**2)*math.sin(t*math.pi/2)
                vs[j*N+i]=tuple(q+d*relief)
    cap=make("hair_scalp_inferred",vs,fs,uv,hm)
    # Swept tubes following the real visible hairstyle. The source depth
    # profile is an explicit estimate; root is anchored, tip motion tapered.
    def strand(spec,phase=None):
        pts=np.asarray(spec["points"],float);widths=np.asarray(spec["widths"],float);dep=np.asarray(spec["depth"],float)
        points=[];pix=[];radii=[]
        for j in range(len(pts)-1):
            for k in range(6):
                t=k/6;u=pts[j]*(1-t)+pts[j+1]*t
                d=dep[j]*(1-t)+dep[j+1]*t
                points.append(Vector(world([u[0],u[1],d])));pix.append(u);radii.append((widths[j]*(1-t)+widths[j+1]*t)*scale*.43)
        points.append(Vector(world([*pts[-1],dep[-1]])));pix.append(pts[-1]);radii.append(widths[-1]*scale*.43)
        # Smooth longitudinal paths without shifting endpoints.
        for _ in range(3):
            points=[points[0]]+[points[j-1]*.18+points[j]*.64+points[j+1]*.18 for j in range(1,len(points)-1)]+[points[-1]]
        # Fit crown and braid paths to the actual skull. Move a hanging
        # lock from its measured root to the closest scalp, tapering the
        # correction through the free ends. Do not retain floating roots.
        if spec["moving"]:
            root=points[0];d=root-center
            target=scalp_point(d,.002)
            shift=target-root
            for j in range(len(points)):
                t=j/(len(points)-1);points[j]+=shift*max(0,1-t)**1.4
            # Avoid passing through the eyes: constrain the portion below
            # crown to its corresponding side of the face.
            sign=1 if points[-1].x>=center.x else -1
            for j in range(1,len(points)):
                t=j/(len(points)-1)
                if t>.22 and points[j].z<center.z+rz*.38:
                    lim=center.x+sign*rx*.86
                    points[j].x=max(points[j].x,lim) if sign>0 else min(points[j].x,lim)
            if separated:
                for _ in range(5):points=[points[0]]+[points[j-1]*.23+points[j]*.54+points[j+1]*.23 for j in range(1,len(points)-1)]+[points[-1]]
            root_gaps.append(float((points[0]-target).length))
        else:
            points=[scalp_point(c-center,.0045) for c in points]
        v=[];uv=[];f=[];weights=[];N=12
        for j,c in enumerate(points):
            t=j/(len(points)-1)
            tangent=(points[min(j+1,len(points)-1)]-points[max(0,j-1)]).normalized()
            side=tangent.cross(Vector((0,1,0)))
            if side.length<1e-5:side=tangent.cross(Vector((1,0,0)))
            side.normalize();other=tangent.cross(side).normalized()
            r=max(radii[j],.0006)
            if phase is not None:
                a=phase+math.tau*t*4;c=c+(side*math.cos(a)+other*math.sin(a))*r*.52;r*=.53
            for i in range(N):
                a=math.tau*i/N
                v.append(tuple(c+side*(math.cos(a)*r)+other*(math.sin(a)*r*.40)))
                uv.append((i/N,float(t*3)))
                weights.append(max(0,(t-.18)/.82)**2)
        for j in range(len(points)-1):
            for i in range(N):n=(i+1)%N;f.append((j*N+i,j*N+n,(j+1)*N+n,(j+1)*N+i))
        f.extend([tuple(range(N-1,-1,-1)),tuple((len(points)-1)*N+i for i in range(N))])
        name="hair_"+spec["name"]+("_"+str(round(phase,2)) if phase is not None else "")
        return make(name,v,f,uv,hm,weights if spec["moving"] else None)
    for sp in h["strands"]:
        if sp.get("braid"):
            for phase in (0,math.tau/3,math.tau*2/3):strand(sp,phase)
        else:strand(sp)
    # Inferred braided bun on back. Material is source swatch.
    bun=sphere("hair_bun_inferred",(center.x-rx*.44,center.y+ry*.71,center.z+rz*.20),min(rx,rz)*.67,hm);bun.scale=(.86,.79,1.02) if refit else (.86,.72,1.06)
    # Native sphere provides UVMap; use the expected named layer.
    bun.data.uv_layers.active.name="HairUV";hair.append(bun)
    if separated:
        # Break the spherical bun into a continuous twisted surface, retaining its fitted core.
        for vv in bun.data.vertices:
            q=vv.co;ang=math.atan2(q.z,q.x);r=max(math.hypot(q.x,q.z),1e-8)
            wave=.055*math.cos(11*ang+7*q.y/max(min(rx,rz)*.67,1e-6))+.020*math.cos(23*ang)
            vv.co=q*(1+wave)
        bun.data.update()
    if separated:
        # Tie the swept rear hair into the updo using broad overlapping braided ribbons.
        bc=bun.location.copy();br=min(rx,rz)*.67
        for n in range(3):
            vv=[];uu=[];ff=[];N2=10;M2=45
            for j in range(M2+1):
                t=j/M2;ang=-.40+math.tau*t*.95+n*math.tau/3
                cp=bc+Vector((br*.72*math.cos(ang),br*(.58+.10*math.sin(3*ang)),br*.85*math.sin(ang)))
                rr=br*(.12+.025*math.cos(6*ang))
                for k in range(N2):
                    q=math.tau*k/N2;vv.append(tuple(cp+Vector((rr*math.cos(q)*math.cos(ang),rr*math.sin(q),rr*math.cos(q)*math.sin(ang)))))
                    uu.append((k/N2,t*3))
            for j in range(M2):
                for k in range(N2):
                    kk=(k+1)%N2;ff.append((j*N2+k,j*N2+kk,(j+1)*N2+kk,(j+1)*N2+k))
            ff.extend([tuple(range(N2-1,-1,-1)),tuple(M2*N2+k for k in range(N2))])
            make("hair_rear_braid_inferred_"+str(n),vv,ff,uu,hm)
    # Source hair cleanup mask (visible strands crossing face). Inpaint via
    # local skin samples in source space; explicitly inferred pixels.
    raw=np.asarray(source.convert("RGB")).copy()
    mask=Image.new("L",source.size,0);d=ImageDraw.Draw(mask)
    for poly in h.get("face_hair_masks",[]):d.polygon([tuple(x) for x in poly],fill=255)
    m=np.asarray(mask)>0
    # Nearest unmasked local skin via iterative normalized diffusion.
    if m.any():
        rgb=raw.astype(np.float32);known=~m
        for _ in range(130):
            if known.all():break
            cnt=np.zeros(m.shape,np.float32);acc=np.zeros(rgb.shape,np.float32)
            for axis in (0,1):
                for sh in (-1,1):
                    k=np.roll(known,sh,axis=axis);cnt+=k;acc+=np.roll(rgb,sh,axis=axis)*k[...,None]
            new=(~known)&(cnt>0);rgb[new]=acc[new]/cnt[new,None];known|=new
        raw[m]=np.clip(rgb[m],0,255).astype(np.uint8)
        path=out/"skin_hair_removed_inferred.png";Image.fromarray(raw).save(path)
        cleaned=bpy.data.images.load(str(path));cleaned.pack()
        mat=head.data.materials[0]
        if not refit and not separated:
            for node in mat.node_tree.nodes:
                if node.type=="TEX_IMAGE":node.image=cleaned
        # P313 face is already hair-free; never replace its registered UV texture with the oblique original.
    return hair,{"status":"INFERRED_SOURCE_TRACED_PROTOTYPE","object_count":len(hair),"moving_objects":[o.name for o in hair if o.data.shape_keys],"profile_sha256":hashlib.sha256(profile.read_bytes()).hexdigest(),"removed_hair_texture_pixels":int(m.sum()),"root_lock":"first 18 percent of each moving strand fixed","root_fit_max_error_m":max(root_gaps,default=None),"scalp_fit":"raycast onto actual inferred head mesh","requested_views":["hair_only_side","hair_only_back","bald_front"],"quality_pass":False}
def add_anatomy(sc,head,p,world):
    skin=head.data.materials[1];v=np.asarray([tuple(x.co) for x in head.data.vertices]);mn=v.min(0);mx=v.max(0);span=mx-mn
    # Neck extends behind jaw, independent ear structures are inferred from
    # paired facial perimeter landmarks. Not source-certified or welded.
    chin=Vector(world(p[152]));cy=(mn[1]+mx[1])*.5
    # Neck surface extends into the lower jaw rather than a detached egg.
    vs=[];fs=[];N=64
    for j in range(17):
        t=j/16
        z=chin.z+span[2]*(.24-.43*t) if head.get("p313_refit") else chin.z+span[2]*(.19-.44*t)
        rx=span[0]*(.29+.08*(1-t)**3-.045*math.sin(math.pi*t)+.025*t)
        ry=span[1]*(.24+.07*(1-t)**3-.045*math.sin(math.pi*t))
        y=cy+.004-.008*t
        for i in range(N):
            q=math.tau*i/N;vs.append((chin.x+rx*math.cos(q),y+ry*math.sin(q),z))
    for j in range(16):
        for i in range(N):fs.append((j*N+i,j*N+(i+1)%N,(j+1)*N+(i+1)%N,(j+1)*N+i))
    fs.extend([tuple(range(N-1,-1,-1)),tuple(16*N+i for i in range(N))])
    neck=mesh("neck_tapered_inferred",vs,fs,skin)
    ears=[]
    for label,idx,sgn in (("R",234,-1),("L",454,1)):
        a=Vector(world(p[idx]));a.y=cy
        # One shaped auricle surface with recessed concha; avoid separate
        # torus/sphere assemblies that produced mechanical-looking ears.
        N=64;K=10;vs=[];fs=[];zr=span[2]*.135;yr=span[0]*.095
        a.x-=sgn*span[0]*.026
        for j in range(K+1):
            t=j/K
            for k in range(N):
                q=math.tau*k/N
                yy=yr*math.cos(q)*t*(.88+.12*math.sin(q))
                zz=zr*math.sin(q)*t
                xx=span[0]*(.009+.022*math.exp(-((t-.82)/.21)**2)-.008*(1-t))
                vs.append((a.x+sgn*xx,a.y+yy+.004*math.sin(q)*t,a.z+zz))
        for j in range(K):
            for k in range(N):
                n=(k+1)%N;fs.append((j*N+k,j*N+n,(j+1)*N+n,(j+1)*N+k))
        # Back shell returns inside the scalp, so there is no exposed ring.
        vs.append((a.x-sgn*.006,a.y,a.z));idx=len(vs)-1
        for k in range(N):fs.append((K*N+k,K*N+(k+1)%N,idx))
        ears.append(mesh("ear_auricle_inferred_"+label,vs,fs,skin))
    return [neck]+ears
