#!/usr/bin/env python3
"""Deterministic Blender nature candidates, inspired by the accepted branching-tree
pipeline: batched meshes, seeded geometry, 3 LOD, embedded photo PBR, Cycles.
The registry is never edited by a generation run.
"""
import argparse, hashlib, json, math, random, sys
from pathlib import Path
import bpy
from mathutils import Vector, noise

HERE=Path(__file__).resolve().parent
p=argparse.ArgumentParser()
p.add_argument('--sources',type=Path,required=True)
p.add_argument('--output',type=Path,required=True)
p.add_argument('--recipes',type=Path,default=HERE/'recipes.json')
p.add_argument('--keys',nargs='*')
p.add_argument('--render-size',type=int,default=360)
p.add_argument('--samples',type=int,default=24)
p.add_argument('--no-render',action='store_true')
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
LOD={'near':(64,1.0),'mid':(32,.45),'far':(14,.13)}

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def mesh(name,v,f,uv,mat,smooth=True):
    m=bpy.data.meshes.new(name);m.from_pydata(v,[],f);m.update()
    layer=m.uv_layers.new(name='UVMap')
    for poly in m.polygons:
        poly.use_smooth=smooth
        for li in poly.loop_indices:layer.data[li].uv=uv[m.loops[li].vertex_index]
    ob=bpy.data.objects.new(name,m);bpy.context.collection.objects.link(ob);m.materials.append(mat)
    return ob
def principled(name,color,rough=.7):
    m=bpy.data.materials.new(name);m.use_nodes=True
    b=m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value=(*color,1)
    b.inputs['Roughness'].default_value=rough
    return m,b
def texture(m,folder,kind,srgb=False):
    node=m.node_tree.nodes.new('ShaderNodeTexImage')
    node.image=bpy.data.images.load(str(folder/(kind+'.jpg')),check_existing=True)
    if not srgb:node.image.colorspace_settings.name='Non-Color'
    node.extension='REPEAT'
    return node
def photo(folder,name):
    m,b=principled(name,(.3,.3,.3))
    t=texture(m,folder,'color',True);m.node_tree.links.new(t.outputs['Color'],b.inputs['Base Color'])
    t=texture(m,folder,'normal');n=m.node_tree.nodes.new('ShaderNodeNormalMap')
    m.node_tree.links.new(t.outputs['Color'],n.inputs['Color']);m.node_tree.links.new(n.outputs['Normal'],b.inputs['Normal'])
    t=texture(m,folder,'roughness');m.node_tree.links.new(t.outputs['Color'],b.inputs['Roughness'])
    return m
def sampler(folder):
    im=bpy.data.images.load(str(folder/'height.jpg'),check_existing=True);im.colorspace_settings.name='Non-Color'
    w,h=im.size; px=list(im.pixels)
    def sample(u,v):
        x=(u%1)*w;y=(v%1)*h
        i,j=int(x),int(y);fx,fy=x-i,y-j
        def at(ix,iy):return px[4*((iy%h)*w+(ix%w))]
        return ((1-fy)*((1-fx)*at(i,j)+fx*at(i+1,j))+
                fy*((1-fx)*at(i,j+1)+fx*at(i+1,j+1)))-.5
    return sample
def field(p):
    return noise.fractal(Vector(p),1.0,2.0,4)
def grid(name,n,func,mat,repeat=2):
    v=[];uv=[];f=[]
    for j in range(n+1):
        for i in range(n+1):
            u=i/n;w=j/n;v.append(func(u,w));uv.append((u*repeat,w*repeat))
    for j in range(n):
        for i in range(n):
            k=j*(n+1)+i;f.append((k,k+1,k+n+2,k+n+1))
    return mesh(name,v,f,uv,mat)
def terrain_point(recipe,sample,u,v):
    shape=recipe['shape'];amp=recipe['relief']
    x=(u-.5)*4;y=(v-.5)*4
    # Ground GLB and the 2D 4-metre cell share an exact square footprint.
    # Natural outlines belong to separate overlay seam meshes, never to the
    # underlying walkable base. Rounded-off corners left physical holes.
    def fade(t):
        q=max(0.,min(1.,min(t,1.-t)*8.))
        return q*q*(3.-2.*q)
    edge=fade(u)*fade(v) if shape=='ground' else math.sin(math.pi*u)*math.sin(math.pi*v)
    # Photogrammetry microrelief plus multiscale landform, shared zero microrelief edges.
    key=recipe['key']
    repeat=1 if key in ('ice','sand','snow') else 2
    micro=sample(u*repeat,v*repeat)*amp
    # Source maps remain photographic. These geometric profiles add physically
    # meaningful landform relief; no generated replacement texture is used.
    broad=field((x*1.1,y*1.1,2)); fine=field((x*4.5,y*4.5,23))
    if key=='cobblestone':
        # Final cobblestone revision: preserve the photographed mortar layout.
        # Smooth contrast through the source displacement separates low joints
        # from rounded stone crowns instead of adding unrelated procedural stones.
        raw=sample(u*repeat,v*repeat)
        t=max(0.,min(1.,(raw+.14)/.30))
        crown=t*t*(3.-2.*t)-.5
        detail=.21*raw+.115*crown+.010*broad+.004*fine
        detail=max(-.12,min(.13,detail))
    elif key=='forestfloor':
        detail=1.45*micro+.105*broad+.035*fine
    elif key=='sand':
        wind=math.sin(2.8*x+.95*y+.7*broad)
        ripples=math.sin(17.0*x+5.0*y+1.7*broad)
        detail=1.05*micro+.077*wind+.055*broad+.018*ripples
    elif key=='snow':
        drift=math.sin(1.65*x+.8*y+.9*broad)
        sastrugi=math.sin(10*x+3.2*y+1.2*broad)
        detail=1.20*micro+.14*drift+.08*broad+.014*sastrugi
    elif key=='ice':
        detail=.65*micro+.022*broad+.008*fine
    elif key=='mud':
        detail=2.0*micro+.12*broad+.035*fine-.035*max(0.,-broad)
    elif key=='wasteland':
        detail=1.9*micro+.15*broad+.065*fine
    elif key=='lava':
        detail=2.5*micro+.15*broad+.065*fine
    else:
        detail=micro+.09*field((x*.9,y*.9,2))
    z=detail*edge
    if shape=='mountain':
        # Three separate asymmetrical ridge summits with distinct saddles.
        # Max-envelope prevents overlapping peaks forming one smooth central cone.
        ridge=max(0,1-math.hypot((x+.05)*.38,(y+.1)*.40))**1.2
        peak_a=max(0,1-math.hypot((x+.82)*1.0,(y+.25)*1.15))**1.15
        peak_b=max(0,1-math.hypot((x-.73)*1.1,(y-.15)*.90))**1.2
        peak_c=max(0,1-math.hypot((x-.1)*1.35,(y+.82)*1.15))**1.35
        summit=max(2.85*peak_a,2.50*peak_b,1.85*peak_c)
        ridge+=.32*max(0.,1-abs(y+.28*x)*1.4)*max(0.,1-abs(x)*.50)
        erosion=(.28*field((x*2.1,y*2.1,5))+.13*field((x*5,y*5,7)))*ridge
        z+=edge*(1.10*ridge+summit+erosion)
    if shape=='cliff':
        # Short, steep escarpment with three irregular rock ledges rather than
        # a single inclined textured sheet. Taper the lateral and back margins.
        center=.42+.065*math.sin(x*1.8)+.045*field((x*2.3,0,9))
        def smoothstep(lo,hi,value):
            t=max(0.,min(1.,(value-lo)/(hi-lo)))
            return t*t*(3.-2.*t)
        rise1=smoothstep(center-.075,center-.015,v)
        rise2=smoothstep(center+.015,center+.065,v)
        rise3=smoothstep(center+.12,center+.18,v)
        height=1.10*rise1+.85*rise2+.55*rise3
        lateral=smoothstep(0.,.18,u)*(1.-smoothstep(.82,1.,u))
        back=1-smoothstep(.79,1.,v)
        ledges=.27*field((x*3.9,v*9,17))*(rise1-rise3)+.12*field((x*6.5,v*4.5,25))*rise2
        z+=lateral*back*(height+ledges)
    if shape=='ground' and recipe['key']=='road':
        # Fifth and final candidate: model a roadbed cross-section, not a
        # flat rectangular texture sheet. The two long outer margins feather
        # to the shared ground elevation for overlapping terrain tiles.
        # Use a smooth longitudinal taper at the open ends.
        longitudinal=math.sin(math.pi*v)**.45
        lateral=min(1.0,max(0.0,(2.05-abs(x))/.42))
        feather=lateral*lateral*(3-2*lateral)
        # Wheel tracks, compacted central crown and displaced gravel shoulders.
        crown=.17*math.exp(-(x/.96)**2)
        rut_a=math.exp(-((x-.68)/.24)**2)
        rut_b=math.exp(-((x+.68)/.24)**2)
        ruts=-.125*(rut_a+rut_b)
        shoulder=.24*math.exp(-((abs(x)-1.52)/.32)**2)
        drainage=-.065*math.exp(-((abs(x)-1.94)/.16)**2)
        erosion=.065*field((x*2.8,y*2.4,13))+.032*field((x*7.5,y*8.1,19))
        # The actual mesh, not just its normal map, carries the relief.
        z+=longitudinal*feather*(crown+ruts+shoulder+drainage+erosion)
        # Avoid the previous raised slab silhouette: both road margins
        # return continuously to the surrounding terrain at tile edges.
        z*=.38+.62*feather
    if shape in ('river','shallows'):
        # Revision 4: a continuous excavated cross-section. Bank slopes
        # rise smoothly from the wetted channel into the terrain envelope.
        # No independent rectangular grey bank slab is exported.
        center=.18*math.sin(y*.82)+.07*math.sin(y*1.9)
        distance=abs(x-center)
        half_width=1.04+.10*math.sin(y*1.3)
        t=max(0.,min(1.,(distance-half_width)/.72))
        blend=t*t*(3.-2.*t)
        channel_depth=.31 if shape=='river' else .13
        z-=channel_depth*(1.-blend)
        z+=edge*.035*field((x*1.4,y*1.1,17))*blend
        z+=.09*y
    if shape=='waterfall':
        # Undulating steep rock face with a ledge and irregular rock wall.
        return (x,1.15-1.7*v+.22*field((x,v*6,7)),v*3.6+z)
    return x,y,z

def surface(recipe,sample,mat,n):
    repeat=1 if recipe['key'] in ('ice','sand','snow') else 2
    obj=grid(name='PhotogrammetricRelief',n=n,func=lambda u,v:terrain_point(recipe,sample,u,v),mat=mat,repeat=repeat)
    if recipe['shape']=='cliff':
        # Arc-length UVs follow the steep rock surface instead of projecting
        # the top-down map onto a vertical face, which stretched the strata.
        coords=[]
        for i in range(n+1):
            length=0.
            for j in range(n+1):
                idx=j*(n+1)+i
                if j:length+=(obj.data.vertices[idx].co-obj.data.vertices[idx-n-1].co).length
                coords.append((idx,(i/n*2.,length*.5)))
        uv=dict(coords);layer=obj.data.uv_layers.active
        for loop in obj.data.loops:layer.data[loop.index].uv=uv[loop.vertex_index]
    return obj
def mountain_rock_faces(obj, rock):
    """Assign snow to accumulation areas and actual rock PBR to exposed slopes."""
    obj.data.materials.append(rock)
    exposed=0
    layer=obj.data.uv_layers.active
    for poly in obj.data.polygons:
        p=poly.center;n=poly.normal
        steep=abs(n.z)<.76+.10*field((p.x*2,p.y*2,p.z*2))
        if steep and p.z>.43:
            poly.material_index=1;exposed+=1
            for li in poly.loop_indices:
                v=obj.data.vertices[obj.data.loops[li].vertex_index].co
                layer.data[li].uv=(v.y*.55,v.z*.55) if abs(n.x)>abs(n.y) else (v.x*.55,v.z*.55)
    if exposed==0 or exposed==len(obj.data.polygons):
        raise ValueError("MOUNTAIN_SNOW_ROCK_MATERIAL_SPLIT_MISSING")
    return exposed


def photo_alpha_atlas(mat,folder):
    """Pack verified original photo + its opacity into one GLB-compatible RGBA."""
    import numpy as np
    b=mat.node_tree.nodes.get('Principled BSDF')
    color=b.inputs['Base Color'].links[0].from_node
    alpha=texture(mat,folder,'opacity').image
    w,h=color.image.size
    if tuple(alpha.size)!=(w,h):raise ValueError("PHOTO_ATLAS_DIMENSIONS_MISMATCH")
    c=np.empty(w*h*4,dtype=np.float32);m=np.empty(w*h*4,dtype=np.float32)
    color.image.pixels.foreach_get(c);alpha.pixels.foreach_get(m)
    mask=m[0::4].reshape((h,w))
    if not (.025<float((mask>.5).mean())<.95):raise ValueError("INVALID_PHOTO_ALPHA")
    c[3::4]=m[0::4]
    rgba=bpy.data.images.new('VerifiedPhotographicLeafRGBA',width=w,height=h,alpha=True)
    rgba.pixels.foreach_set(c);rgba.pack();color.image=rgba
    mat.node_tree.links.new(color.outputs['Alpha'],b.inputs['Alpha'])
    mat.surface_render_method='DITHERED';mat.use_backface_culling=False
    regions=[]
    for j in range(4):
        for i in range(4):
            x0,x1=round(i*w/4),round((i+1)*w/4);y0,y1=round(j*h/4),round((j+1)*h/4)
            ys,xs=np.where(mask[y0:y1,x0:x1]>.5)
            if len(xs)<max(4,w*h//1200):continue
            l,r=x0+int(xs.min()),x0+int(xs.max())+1
            bot,top=y0+int(ys.min()),y0+int(ys.max())+1
            if r-l<3 or top-bot<3:continue
            regions.append((l/w,bot/h,r/w,top/h,(r-l)/(top-bot)))
    if len(regions)<8:raise ValueError("PHOTO_ATLAS_TOO_FEW_LEAF_REGIONS")
    return regions


def fallen_leaf_litter(terrain,folder,fraction):
    from mathutils.bvhtree import BVHTree
    mat=photo(folder,'CC0_LeafSet030_OrganicLitter')
    regions=photo_alpha_atlas(mat,folder)
    bvh=BVHTree.FromObject(terrain,bpy.context.evaluated_depsgraph_get())
    count=620 if fraction>.9 else 220 if fraction>.2 else 84
    rows,cols=(3,4) if fraction>.9 else (3,3) if fraction>.2 else (2,2)
    vs=[];fs=[];uv=[]
    rng=random.Random(986341)
    for i in range(count):
        u0,v0,u1,v1,aspect=regions[rng.randrange(len(regions))]
        # Preserve the same sampled clusters across LODs, with unoccupied soil patches.
        cluster=rng.randrange(42);crng=random.Random(67021+cluster)
        x=crng.uniform(-1.65,1.65)+rng.gauss(0,.20)
        y=crng.uniform(-1.65,1.65)+rng.gauss(0,.20)
        ang=rng.random()*math.tau;dx,dy=math.cos(ang),math.sin(ang)
        span=rng.uniform(.085,.22);width=span/max(.55,min(2.5,aspect))
        curl=rng.uniform(.004,.018);ridge=rng.uniform(.002,.008)
        points=[];coords=[]
        for j in range(rows):
            t=j/(rows-1)
            for k in range(cols):
                q=k/(cols-1);a=(q-.5)*span;b=(t-.5)*width
                xx=x+dx*a-dy*b;yy=y+dy*a+dx*b
                hit,_,_,_=bvh.ray_cast(Vector((xx,yy,5)),Vector((0,0,-1)),10)
                if hit is None:break
                z=hit.z+.004+curl*math.sin(math.pi*q)**2+ridge*math.sin(math.pi*t)
                points.append((xx,yy,z));coords.append((u0+(u1-u0)*q,v0+(v1-v0)*t))
            if len(points)!=(j+1)*cols:break
        if len(points)!=rows*cols:continue
        off=len(vs);vs.extend(points);uv.extend(coords)
        for j in range(rows-1):
            for k in range(cols-1):
                n=off+j*cols+k;fs.append((n,n+1,n+cols+1,n+cols))
    if not fs:raise ValueError("NO_TERRAIN_ROOTED_LEAF_LITTER")
    return mesh('TerrainRootedRealOakLeafLitter',vs,fs,uv,mat)


def lava_emission(mat,folder):
    """Prefer an original emissive map. Else derive an emissive channel from real color."""
    import numpy as np
    b=mat.node_tree.nodes.get('Principled BSDF')
    if (folder/'emission.jpg').is_file():
        node=texture(mat,folder,'emission',True)
        provenance='original_cc0_emission'
    else:
        color=b.inputs['Base Color'].links[0].from_node.image
        w,h=color.size;arr=np.empty(w*h*4,dtype=np.float32);color.pixels.foreach_get(arr)
        pixels=arr.reshape(-1,4);red=pixels[:,0];green=pixels[:,1];blue=pixels[:,2]
        hot=np.clip((red-np.maximum(green,blue)*1.35-.035)*3.5,0,1)
        out=np.zeros_like(pixels);out[:,0]=hot;out[:,1]=hot*.18;out[:,2]=hot*.025;out[:,3]=1
        im=bpy.data.images.new('SourceColorDerivedLavaEmission',width=w,height=h,alpha=False)
        im.pixels.foreach_set(out.ravel());im.pack()
        node=mat.node_tree.nodes.new('ShaderNodeTexImage');node.image=im
        provenance='emission_derived_from_verified_source_color'
    mat.node_tree.links.new(node.outputs['Color'],b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value=1.7
    return provenance


def boulder(sample,mat,n):
    # Closed stratified boulder mesh: displace a sphere using the photograph height and
    # coherent angular variation. No primitive-only final shape and no pole degeneracy.
    bands=max(8,n//2); segments=n
    v=[(0,0,.05)];uv=[(.5,0)];f=[]
    for j in range(1,bands):
        lat=math.pi*j/bands
        for i in range(segments+1):
            u=i/segments;theta=2*math.pi*u
            x=math.sin(lat)*math.cos(theta);y=math.sin(lat)*math.sin(theta);z=-math.cos(lat)
            # Keep texture UV continuous along each ring. Warping UV by 3D
            # noise caused obvious marble-like swirls and LOD texture tearing.
            # Irregularity belongs in geometry, not the photographic UV lookup.
            # Avoid repeating the source photograph twice around the boulder:
            # the repeated polar texture created a visibly stretched swirl.
            tex_u=u
            tex_v=j/bands
            macro=.28*field((x*2.1+2.4,y*2.5,z*2.8))
            detail=.12*field((x*7.2,y*6.1,z*6.8))
            # Latitude-aligned photo height generated unnatural stacked ledges.
            # Keep photo height subordinate to orientation-independent 3D relief.
            q=max(.62,1+macro+detail+.018*sample(tex_u,tex_v))
            v.append((x*q*1.4+.17*z,y*q*1.0,.95+z*q*.85));uv.append((tex_u,tex_v))
    top=len(v);v.append((0,0,1.82));uv.append((.5,1))
    for i in range(segments):f.append((0,1+i+1,1+i))
    for j in range(bands-2):
        for i in range(segments):
            k=1+j*(segments+1)+i;f.append((k,k+1,k+segments+2,k+segments+1))
    for i in range(segments):k=1+(bands-2)*(segments+1)+i;f.append((k,k+1,top))
    ob=mesh('StratifiedRock',v,f,uv,mat)
    bpy.context.view_layer.objects.active=ob;ob.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.normals_make_consistent(inside=False);bpy.ops.object.mode_set(mode='OBJECT')
    return ob
def green_blades(recipe,photo_mat,fraction,flowers=False,shrub=False,terrain=None):
    """Build curved blades / leafy clusters in a single mesh per material."""
    rng=random.Random(62013)
    # Raycast each grass root onto the *actual* displaced terrain surface. A fixed
    # z=0.01 produces visibly floating/buried grass when the tile is uneven.
    terrain_bvh=None
    if terrain is not None:
        from mathutils.bvhtree import BVHTree
        terrain_bvh=BVHTree.FromObject(terrain,bpy.context.evaluated_depsgraph_get())
    v=[];f=[];uv=[]
    base_count=3600 if recipe['shape']=='ground' else 1250
    if shrub:base_count=850
    # The release gate enforces <=4000 triangles for far LOD.
    # Preserve near-field density, but cap distant individual blades instead
    # of weakening the mobile polygon budget.
    count=max(24,int(base_count*(fraction**.65)))
    if fraction<.2:count=min(count,420 if recipe['shape']=='ground' else 500)
    for i in range(count):
        az=rng.random()*math.tau
        if recipe['shape']=='ground':
            cluster=rng.randrange(190);crng=random.Random(90001+cluster)
            cx,cy=crng.uniform(-1.85,1.85),crng.uniform(-1.85,1.85)
            x=max(-1.94,min(1.94,cx+rng.gauss(0,.105)))
            y=max(-1.94,min(1.94,cy+rng.gauss(0,.105)));z=.01
            if terrain_bvh is not None:
                hit,normal,face,distance=terrain_bvh.ray_cast(Vector((x,y,10)),Vector((0,0,-1)),30)
                if hit is None:continue  # no blades beyond the irregular terrain envelope
                z=hit.z+.004
            # Avoid a straight, uniformly tall fringe at the square scatter bounds.
            # Gradually reduce blade height/density near the tile envelope; the
            # ground mesh itself remains unchanged and overlaps adjacent tiles.
            edge_dist=min(1.9-abs(x),1.9-abs(y))
            fringe=max(0.,min(1.,edge_dist/.35))
            if rng.random()>fringe:continue
            h=rng.uniform(.055,.34)*(.45+.55*fringe);width=rng.uniform(.007,.023)
        elif shrub:
            ang=rng.random()*math.tau;r=.65*(rng.random()**.5);x,y=r*math.cos(ang),r*math.sin(ang)
            z=rng.uniform(.25,.85)*(1-.33*r);h=rng.uniform(.10,.24);width=rng.uniform(.025,.055)
        else:
            ang=rng.random()*math.tau;r=.45*(rng.random()**.5);x,y=r*math.cos(ang),r*math.sin(ang);z=0
            h=rng.uniform(.13,.55);width=rng.uniform(.009,.025)
        d=Vector((math.cos(az),math.sin(az),0));side=Vector((-d.y,d.x,0))
        lean=rng.uniform(.24,1.1);offset=len(v)
        points=5 if fraction>.4 else 4
        # Tangential UV samples vary over the licensed photo.
        s,t=rng.random(),rng.random()
        for j in range(points):
            q=j/(points-1);center=Vector((x,y,z+h*(q-.18*q*q)))+d*h*lean*q*q
            w=width*(1-q**1.35)*(.75+.25*math.sin(math.pi*q))+.00015
            v.extend((tuple(center-side*w),tuple(center+side*w)))
            uv.extend(((s,t+q*.10),(s+.025,t+q*.10)))
            if j:
                k=offset+(j-1)*2;f.append((k,k+1,k+3,k+2))
    ob=mesh('LeafBladeBatch',v,f,uv,photo_mat)
    photo_mat.use_backface_culling=False
    if flowers:
        petal,b=principled('WildflowerPetal',(.78,.54,.27),.65)
        pv=[];pf=[];pu=[];stem_v=[];stem_f=[];stem_uv=[]
        for i in range(max(12,int(245*(fraction**.65)))):
            patch=rng.randrange(24);patch_rng=random.Random(44000+patch)
            x=max(-1.8,min(1.8,patch_rng.uniform(-1.65,1.65)+rng.gauss(0,.20)))
            y=max(-1.8,min(1.8,patch_rng.uniform(-1.65,1.65)+rng.gauss(0,.20)))
            z=rng.uniform(.11,.31)
            # Feather flower density at the perimeter, matching the grass fringe.
            # This avoids a rectangular blossom border on adjacent map tiles.
            flower_edge=min(1.8-abs(x),1.8-abs(y))
            if rng.random()>max(0.,min(1.,flower_edge/.35)):continue
            if terrain_bvh is not None:
                hit,normal,face,distance=terrain_bvh.ray_cast(Vector((x,y,10)),Vector((0,0,-1)),30)
                if hit is None:continue
                z+=hit.z
            # A blossom must connect to its own terrain-rooted stem, not float
            # above the surface as an isolated yellow petal cluster.
            root_z=hit.z+.004 if terrain_bvh is not None else .004
            stem_height=max(.025,z-root_z)
            stem_off=len(stem_v)
            for t in (0,.5,1):
                bend=.016*t*t;center=Vector((x+bend,y,z-stem_height*(1-t)))
                radius=.006*(1-.55*t)
                stem_v.extend((tuple(center+Vector((-radius,0,0))),tuple(center+Vector((radius,0,0)))))
                stem_uv.extend(((.1,.1+t*.1),(.12,.1+t*.1)))
            stem_f.extend(((stem_off,stem_off+1,stem_off+3,stem_off+2),(stem_off+2,stem_off+3,stem_off+5,stem_off+4)))
            for k in range(5):
                q=k*math.tau/5+rng.uniform(-.18,.18);d=Vector((math.cos(q),math.sin(q),0));s=Vector((-d.y,d.x,0))
                c=Vector((x,y,z));idx=len(pv)
                pv.extend([tuple(c),tuple(c+d*.035+s*.014+Vector((0,0,.007))),tuple(c+d*.058+Vector((0,0,.015))),tuple(c+d*.035-s*.014+Vector((0,0,.007)))])
                pu.extend([(0,.5),(.5,1),(1,.5),(.5,0)]);pf.append((idx,idx+1,idx+2,idx+3))
        mesh('WildflowerPetalBatch',pv,pf,pu,petal)
        if stem_f:mesh('TerrainRootedFlowerStems',stem_v,stem_f,stem_uv,photo_mat)
    if shrub:
        # Tapered clustered branches sharing a compact mesh; no floating crown.
        bark,b=principled('ShrubTwig',(.095,.054,.027),.92)
        vs=[];fs=[];us=[]
        for j in range(32 if fraction>.4 else 12):
            t=j*2.399963
            end=Vector((.68*math.cos(t),.68*math.sin(t),rng.uniform(.40,.95)))
            start=Vector((0,0,.07));axis=(end-start).normalized()
            u=axis.cross(Vector((0,0,1))).normalized();w=axis.cross(u)
            off=len(vs)
            for center,r in [(start,.018),(end,.002)]:
                for k in range(5):vs.append(tuple(center+r*(math.cos(k*math.tau/5)*u+math.sin(k*math.tau/5)*w)));us.append((k/5,0 if center==start else 1))
            for k in range(5):fs.append((off+k,off+(k+1)%5,off+5+(k+1)%5,off+5+k))
        mesh('TaperedTwigBatch',vs,fs,us,bark)
def leafy_shrub(photo_mat,folder,fraction):
    """Curved twig endpoints carry individual photographed, masked leaves."""
    import numpy as np
    rng=random.Random(62014)
    nodes=photo_mat.node_tree.nodes;links=photo_mat.node_tree.links
    b=nodes.get('Principled BSDF')
    c=b.inputs['Base Color'].links[0].from_node
    alpha=texture(photo_mat,folder,'opacity').image
    w,h=c.image.size
    col=np.empty(w*h*4,dtype=np.float32);mask=np.empty(w*h*4,dtype=np.float32)
    c.image.pixels.foreach_get(col);alpha.pixels.foreach_get(mask)
    col[3::4]=mask[0::4]
    rgba=bpy.data.images.new('PhotographedLeafRGBA',width=w,height=h,alpha=True)
    rgba.pixels.foreach_set(col);rgba.pack();c.image=rgba
    links.new(c.outputs['Alpha'],b.inputs['Alpha'])
    photo_mat.surface_render_method='DITHERED';photo_mat.use_backface_culling=False
    bark,_=principled('ShrubBranch',(.095,.052,.025),.87)
    V=[];F=[];U=[];lv=[];lf=[];lu=[]
    # Pixel-normalized bounds of six measured leaves in LeafSet001 atlas, from its opacity image.
    boxes=[(.055,.535,.247,.973),(.378,.625,.53,.87),(.678,.535,.865,.916),
           (.066,.065,.238,.45),(.39,.037,.585,.457),(.72,.055,.893,.44)]
    sides=6 if fraction>.9 else 5 if fraction>.2 else 4
    leaf_rows=3 if fraction>.9 else 3 if fraction>.2 else 2
    leaf_cols=3 if fraction>.9 else 2
    subset=tuple(range(14)) if fraction>.9 else (0,2,3,5,7,9,10,12,13) if fraction>.2 else (0,3,5,8,11,13)
    def twig(start,end,r):
        axis=(end-start).normalized();side=axis.cross(Vector((0,0,1)))
        if side.length<.001:side=Vector((1,0,0))
        side.normalize();up=axis.cross(side);off=len(V)
        for q in range(2):
            center=start if q==0 else end
            for j in range(sides):
                t=j*math.tau/sides
                V.append(tuple(center+(side*math.cos(t)+up*math.sin(t))*r*(1 if q==0 else .25)))
                U.append((j/sides,q))
        for j in range(sides):
            F.append((off+j,off+(j+1)%sides,off+sides+(j+1)%sides,off+sides+j))
    # Keep all main branch locations in every LOD. A stable per-branch and
    # per-leaf seed preserves crown distribution instead of removing sectors.
    for j in range(36):
        brng=random.Random(62014+j*1777)
        az=j*2.399963+brng.uniform(-.24,.24);reach=brng.uniform(.28,.66)
        base=Vector((brng.uniform(-.065,.065),brng.uniform(-.065,.065),.025))
        crown=brng.uniform(.40,.83)*(1.04-.16*reach)
        end=Vector((reach*math.cos(az),reach*math.sin(az),crown))
        mid=base.lerp(end,.52)+Vector((0,0,.10));twig(base,mid,brng.uniform(.010,.016));twig(mid,end,.006)
        for k in subset:
            lrng=random.Random(62014+j*1777+k*101+123)
            at=.35+.65*(k+1)/14;stem=mid.lerp(end,at)
            angle=az+((-1)**k)*lrng.uniform(.65,1.65)
            direction=Vector((math.cos(angle),math.sin(angle),lrng.uniform(-.45,.55))).normalized()
            side=direction.cross(Vector((0,0,1))).normalized()
            stem2=stem+direction*lrng.uniform(.035,.082);twig(stem,stem2,.002)
            length=lrng.uniform(.095,.20);width=length*lrng.uniform(.39,.53)
            u0,v0,u1,v1=boxes[(j+k)%6];off=len(lv)
            for q in range(leaf_rows):
                t=q/(leaf_rows-1);center=stem2+direction*length*t+Vector((0,0,.035*math.sin(t*math.pi)))
                for col in range(leaf_cols):
                    x=2*col/(leaf_cols-1)-1
                    lv.append(tuple(center+side*(width*.5*x)+Vector((0,0,-.011*abs(x)*math.sin(math.pi*t)))))
                    lu.append((u0+(x+1)/2*(u1-u0),v0+t*(v1-v0)))
            for y in range(leaf_rows-1):
                for x in range(leaf_cols-1):
                    k0=off+y*leaf_cols+x;lf.append((k0,k0+1,k0+1+leaf_cols,k0+leaf_cols))
    mesh('BranchConnectedPhotographicLeaves',lv,lf,lu,photo_mat)
    mesh('TaperedShrubBranches',V,F,U,bark)

def liquid(recipe,n,folder):
    # River revision 5: separate pale, reflective water from the dark riverbed.
    # Revision 4's low transmission and high roughness made the entire channel
    # resemble a grey granular slab. Preserve the physical water IOR.
    is_river=recipe['shape'] in ('river','shallows')
    is_shallows=recipe['shape']=='shallows'
    mat,b=principled('WaterOpticalSurface',(.83,.92,.94) if is_shallows else ((.72,.88,.91) if is_river else (.78,.91,.94)),
                    .045 if is_shallows else (.075 if is_river else .11))
    b.inputs['IOR'].default_value=1.333
    b.inputs['Transmission Weight'].default_value=.90 if is_shallows else (.72 if is_river else .48)
    # Rev5 shallows: alpha blending must expose the actual underlying bed
    # in glTF viewers; transmission alone looked like an opaque grey slab.
    b.inputs['Alpha'].default_value=.28 if is_shallows else 1.0
    if is_shallows:
        mat.surface_render_method='DITHERED'
    mat.diffuse_color=(.72,.88,.91,.28 if is_shallows else 1)
    mat.use_backface_culling=False
    shape=recipe['shape']
    def point(u,v):
        width=1.86+.13*math.sin(v*math.tau)+.07*math.sin(v*math.tau*2.7)
        y=(v-.5)*4
        x=(u-.5)*width+.18*math.sin(y*.82)+.07*math.sin(y*1.9)
        # Low-amplitude coherent surface ripples: prevent granular high-frequency
        # water appearance in Cycles and the baked mobile GLB normal map.
        wave=.0055*math.sin(v*9+u*2)+.0028*math.sin(v*17-u*3)
        if shape=='waterfall':
            # Revision 4: broken, tapered fall ribbons instead of a uniform
            # striped curtain. Keep water in front of the sculpted rock face.
            ribbon=math.sin(7*math.pi*u+1.8*math.sin(5*v))
            turbulence=(.045+.065*(1-v))*math.sin(19*v+9*u)
            recession=.07*math.sin(3*math.pi*u+4*v)
            return (x+(.035+.045*(1-v))*ribbon,
                    1.15-1.7*v+.22*field((x,v*6,7))-.11+recession+turbulence,
                    3.6*v)
        if shape=='shallows':
            # Rev5: expose the riverbed through a transparent, shallow lens.
            # Curved banks and an irregular longitudinal end taper remove
            # the hard rectangular water-slab silhouette.
            bank=max(0.,min(1.,(abs(u-.5)-.30)/.20))
            end=max(0.,min(1.,(abs(v-.5)-.43)/.07))
            x+=.09*math.sin(v*13+u*7)*bank
            return x,y,.09*y-.082+wave*(1-.65*bank)+.018*(bank+end)

        return x,y,.09*y+wave-.10
    ob=grid('RefractingFlowSurface',n,point,mat,repeat=1)
    # Bake original rippling bump into tangent-space normal for mobile glTF.
    nodes=mat.node_tree.nodes;links=mat.node_tree.links
    tex=nodes.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=3.2;tex.inputs['Detail'].default_value=1.5
    coords=nodes.new('ShaderNodeTexCoord');links.new(coords.outputs['UV'],tex.inputs['Vector'])
    bump=nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.025;bump.inputs['Distance'].default_value=.0008
    links.new(tex.outputs['Fac'],bump.inputs['Height']);links.new(bump.outputs['Normal'],b.inputs['Normal'])
    image=bpy.data.images.new('BakedWaterNormal',width=256 if n<30 else 512,height=256 if n<30 else 512,alpha=False)
    image.colorspace_settings.name='Non-Color'
    target=nodes.new('ShaderNodeTexImage');target.image=image
    bpy.ops.object.select_all(action='DESELECT');bpy.context.view_layer.objects.active=ob;ob.select_set(True)
    nodes.active=target;target.select=True
    bpy.context.scene.render.engine='CYCLES';bpy.context.scene.cycles.samples=4
    bpy.ops.object.bake(type='NORMAL',normal_space='TANGENT',margin=8)
    image.pack()
    links.remove(b.inputs['Normal'].links[0])
    normal=nodes.new('ShaderNodeNormalMap');links.new(target.outputs['Color'],normal.inputs['Color']);links.new(normal.outputs['Normal'],b.inputs['Normal'])
    if shape=='shallows':
        # Revision 3: visible shallow-bed pebbles and a broken, natural wet margin.
        # Keep separate geometry for water/bed; never replace the canonical river.
        gravel,gb=principled('ShallowBedPebbles',(.28,.27,.23),.92)
        rng=random.Random(306)
        pv=[];pf=[];pu=[]
        for i in range(max(48,int(n*4))):
            u=rng.uniform(.12,.88);v=rng.uniform(.04,.96)
            cx,cy,cz=point(u,v)
            radius=rng.uniform(.026,.085)
            off=len(pv)
            for j in range(6):
                angle=2*math.pi*j/6
                pv.append((cx+radius*math.cos(angle),cy+radius*.65*math.sin(angle),cz-.026+.004*math.sin(j+i)))
                pu.append((j/5,0))
            pf.append(tuple(range(off,off+6)))
        mesh('SubmergedPebbleBed',pv,pf,pu,gravel)
    if shape=='waterfall':
        rng=random.Random(792)
        foam,fb=principled('AeratedWhitewater',(.85,.91,.90),.36)
        fb.inputs['Alpha'].default_value=.86;foam.surface_render_method='DITHERED'
        fv=[];ff=[];fu=[]
        for i in range(max(45,int(n*5))):
            u=rng.uniform(.08,.92);v0=rng.uniform(.02,.92);length=rng.uniform(.025,.12);width=rng.uniform(.003,.014)
            off=len(fv)
            for j in range(5):
                t=j/4;v=min(.995,v0+t*length)
                for side in (-1,1):
                    x,y,z=point(u+side*width*(.35+.65*math.sin(math.pi*t)),v)
                    fv.append((x,y-.012-.015*math.sin(math.pi*t),z));fu.append((side*.5+.5,t))
            for j in range(4):
                k=off+j*2;ff.append((k,k+1,k+3,k+2))
        mesh('AeratedFlowStreaks',fv,ff,fu,foam)
        # Rev5: independent turbulent splash plume and connected plunge pool.
        # Keep foam as real low-poly geometry, not an opaque white waterfall card.
        splash_v=[];splash_f=[];splash_uv=[]
        for i in range(max(28,int(n*2))):
            angle=rng.uniform(0,math.tau);radius=rng.uniform(.05,.78)
            cx=radius*math.cos(angle);cy=1.08+radius*.42*math.sin(angle)
            h=rng.uniform(.025,.23)*(1-radius*.45)
            w=rng.uniform(.012,.048);off=len(splash_v)
            splash_v.extend([(cx-w,cy,0.025),(cx+w,cy,0.025),
                             (cx+w*.3,cy-.03,h),(cx-w*.3,cy-.03,h)])
            splash_uv.extend([(0,0),(1,0),(1,1),(0,1)])
            splash_f.append((off,off+1,off+2,off+3))
        mesh('PlungePoolSpray',splash_v,splash_f,splash_uv,foam)
        pool,bp=principled('PlungePoolSurface',(.22,.42,.46),.14)
        bp.inputs['Alpha'].default_value=.64
        pool.surface_render_method='DITHERED'
        def pool_point(u,v):
            xx=(u-.5)*2.45;yy=1.03+(v-.5)*1.85
            rr=math.hypot(xx/1.25,(yy-1.03)/.93)
            return (xx,yy,.008+.018*math.sin(11*u+8*v)*(1-min(1,rr)))
        grid('ConnectedPlungePool',max(8,n//2),pool_point,pool,repeat=1)
    return ob

def render(path,mesh_objects,extra_views=False):
    # Re-import the exact GLB before calling this function; review exported bytes, not only authoring scene.
    scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=a.samples
    scene.cycles.use_denoising=True;scene.render.resolution_x=a.render_size;scene.render.resolution_y=a.render_size
    scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.filepath=str(path)
    scene.world=bpy.data.worlds.new('Daylight');scene.world.use_nodes=True
    bg=scene.world.node_tree.nodes.get('Background');bg.inputs['Color'].default_value=(.65,.78,1,1);bg.inputs['Strength'].default_value=.48
    bpy.ops.object.light_add(type='SUN',location=(2,-3,5))
    sun=bpy.context.object;sun.rotation_euler=Vector((-2,3,-5)).to_track_quat('-Z','Y').to_euler()
    sun.data.energy=2.2;sun.data.angle=math.radians(4)
    sun.data.color=(1.0,.91,.79)
    # Neutral infinity ground, physically lit and not part of exported asset.
    verts=[o.matrix_world@Vector(c) for o in mesh_objects for c in o.bound_box]
    lo=Vector(tuple(min(x[i] for x in verts) for i in range(3)));hi=Vector(tuple(max(x[i] for x in verts) for i in range(3)))
    center=(lo+hi)/2;size=max(hi-lo)
    bpy.ops.mesh.primitive_plane_add(size=size*200,location=(0,0,lo.z-.05))
    ground,b=principled('NeutralBackdrop',(.16,.18,.15),.9);bpy.context.object.data.materials.append(ground)
    bpy.ops.object.camera_add(location=center+Vector((1.2,-1.8,1.5))*size)
    cam=bpy.context.object;cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=size*1.36;cam.data.clip_end=size*250;scene.camera=cam
    scene.view_settings.view_transform='AgX';scene.view_settings.exposure=-.15
    bpy.ops.render.render(write_still=True)
    if extra_views:
        # Comparison views target the same re-imported GLB (never the authoring scene).
        cam.location=center+Vector((-1.2,1.8,1.25))*size
        cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
        scene.render.filepath=str(path.with_name('near-opposite.png'))
        bpy.ops.render.render(write_still=True)
        cam.location=center+Vector((1.3,-1.8,.9))*size
        cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
        cam.data.ortho_scale=size*.58
        scene.render.filepath=str(path.with_name('near-detail.png'))
        bpy.ops.render.render(write_still=True)

def run(recipe):
    root=a.output/recipe['key'];root.mkdir(parents=True,exist_ok=True)
    folder=a.sources/recipe['source'];source=json.loads((folder/'source.json').read_text())
    for info in [*source['images'].values(),*(i for m in source['lodImages'].values() for i in m.values())]:
        if sha(folder/info['file'])!=info['sha256']:raise ValueError('PBR digest mismatch')
    extra_sources={}
    for extra in recipe.get('additionalSources',[]):
        efolder=a.sources/extra
        emeta=json.loads((efolder/'source.json').read_text())
        for info in [*emeta['images'].values(),*(i for m in emeta['lodImages'].values() for i in m.values())]:
            if sha(efolder/info['file'])!=info['sha256']:raise ValueError('Extra PBR digest mismatch')
        extra_sources[extra]=emeta
    rows=[];surface_relief=None;review_evidence={};material_evidence={}
    for level,(n,fraction) in LOD.items():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        mat=photo(folder/'lod'/level,'CC0_'+recipe['source']);s=recipe['shape']
        if recipe['key'] in ('cobblestone','forestfloor','wasteland','lava','sand','snow','mud','cliff'):
            n={'near':96,'mid':40,'far':16}[level]
        if recipe['key']=='cobblestone':
            # Retain the source normal/roughness/color; reduce double-counting
            # of slopes already represented by the geometry, without erasing grain.
            normal=next(node for node in mat.node_tree.nodes if node.bl_idname=='ShaderNodeNormalMap')
            normal.inputs['Strength'].default_value=0.9
            material_evidence[level]={'heightSource':'verified_photo_displacement','normalStrength':0.9,'uvRepeatPer4m':2}
        if recipe['key']=='lava':material_evidence[level]={'emission':lava_emission(mat,folder/'lod'/level)}
        shader=mat.node_tree.nodes.get('Principled BSDF')
        if recipe['key'] in ('mud','ice','lava'):
            coat={'mud':(.23,.20),'ice':(.35,.09),'lava':(.12,.32)}[recipe['key']]
            shader.inputs['Coat Weight'].default_value=coat[0]
            shader.inputs['Coat Roughness'].default_value=coat[1]
        h=sampler(folder)
        if level=='near' and s in ('ground','cliff','mountain'):
            surface_relief=[round(terrain_point(recipe,h,i/4,j/4)[2],6) for j in range(5) for i in range(5)]
        if s=='boulder':boulder(h,mat,n)
        elif s=='shrub':leafy_shrub(mat,folder/'lod'/level,fraction)
        elif s=='grass':green_blades(recipe,mat,fraction)
        else:
            terrain=surface(recipe,h,mat,n)
            if recipe['key']=='snowmountain':
                rock=photo(a.sources/'Rock051'/'lod'/level,'CC0_Rock051_ExposedSnowMountain')
                material_evidence[level]={'exposedRockFaces':mountain_rock_faces(terrain,rock)}
            if recipe['key']=='forestfloor':
                fallen_leaf_litter(terrain,a.sources/'LeafSet030'/'lod'/level,fraction)
            if s in ('river','shallows','waterfall'):liquid(recipe,n,folder)
            elif recipe.get('scatter'):green_blades(recipe,mat,fraction,flowers=recipe['scatter']=='flowers',terrain=terrain)
        objects=[o for o in bpy.context.scene.objects if o.type=='MESH']
        tris=sum(len(p.vertices)-2 for o in objects for p in o.data.polygons)
        path=root/(level+'.glb')
        bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',export_yup=True,export_apply=True,export_texcoords=True,export_normals=True,export_tangents=True)
        rows.append({'level':level,'file':path.name,'bytes':path.stat().st_size,'sha256':sha(path),'triangles':tris})
        if not a.no_render:
            bpy.ops.wm.read_factory_settings(use_empty=True)
            bpy.ops.import_scene.gltf(filepath=str(path))
            render(root/(level+'.png'),[o for o in bpy.context.scene.objects if o.type=='MESH'],extra_views=level=='near')
    if not a.no_render:
        for view in ('near','mid','far','near-opposite','near-detail'):
            path=root/(view+'.png');review_evidence[view]={'file':path.name,'sha256':sha(path),'bytes':path.stat().st_size}
    meta={'recipe':recipe,'source':source,'additionalSources':extra_sources,'reviewEvidence':review_evidence,'materialEvidence':material_evidence,'models':rows,'visualApproved':False,'approved':False,'registryMutation':False,'cyclesRendered':not a.no_render,'surfaceRelief':surface_relief}
    (root/'candidate.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n')
    print('DONE',recipe['key'],flush=True)

a.output.mkdir(parents=True,exist_ok=True)
recipes=json.loads(a.recipes.read_text())['items']
for r in recipes:
    if not a.keys or r['key'] in a.keys:run(r)
