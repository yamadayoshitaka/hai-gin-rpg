"""P232 Blender anatomical primitives: parametric eyelid and adult tooth crown subsystem.
Input measurements must come from a character's calibrated image landmarks.
This module does not extract landmarks or reconstruct the full head.
Coordinates: metres, +Z up, -Y front, X transverse.
"""
import bpy
import bmesh
import math
from mathutils import Vector

def material(name, color, roughness):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*color,1)
    m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*color,1)
    bs.inputs['Roughness'].default_value=roughness
    return m

def mesh(name,vs,fs,mat):
    me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs);me.update()
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free();me.update()
    ob=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(ob)
    me.materials.append(mat)
    for p in me.polygons:p.use_smooth=True
    return ob

def sphere(name,center,radius,mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=32,radius=radius,location=center)
    ob=bpy.context.object;ob.name=name;ob.data.materials.append(mat)
    for p in ob.data.polygons:p.use_smooth=True
    return ob

def key(ob,name,coords):
    if not ob.data.shape_keys:ob.shape_key_add(name='Basis')
    k=ob.shape_key_add(name=name)
    for a,b in zip(k.data,coords):a.co=b
    return k

def build_eye(label,center,radius,aperture_halfwidth,upper_angle,lower_angle,skin,white,iris,pupil,iris_radius):
    assert 0<aperture_halfwidth<radius and 0<iris_radius<radius
    assert 0<upper_angle<1.1 and -1.1<lower_angle<0
    center=Vector(center)
    globe=sphere('sclera_'+label,center,radius,white)
    # Curved iris and pupil surfaces laid onto the same globe; no flat white lid plate.
    def patch(name,r,rr,mat):
        n=64;vs=[(0,-rr,0)];fs=[]
        for j in range(1,9):
            a=r*j/8
            for i in range(n):
                t=2*math.pi*i/n
                vs.append((a*math.cos(t),-math.sqrt(rr*rr-a*a),a*math.sin(t)))
        for i in range(n):fs.append((0,1+i,1+(i+1)%n))
        for j in range(7):
            st=1+j*n
            for i in range(n):fs.append((st+i,st+n+i,st+n+(i+1)%n,st+(i+1)%n))
        ob=mesh(name,vs,fs,mat);ob.parent=globe;return ob
    patch('iris_'+label,iris_radius,radius+.00008,iris)
    patch('pupil_'+label,iris_radius*.39,radius+.00013,pupil)
    lids=[];seam=[]
    for upper,ang in ((True,upper_angle),(False,lower_angle)):
        nu,nv=81,15
        # Two spherical sheets provide a real rim thickness. Both lids meet
        # at identical inner edges in the closed state.
        def positions(closed):
            out=[]
            for layer in range(2):
                for i in range(nu):
                    t=-1+2*i/(nu-1)
                    phi=math.asin(t*aperture_halfwidth/radius)
                    taper=max(0,1-t*t)**.65
                    neutral=ang*taper
                    closure=-.065*taper
                    rim=closure if closed else neutral
                    outer=neutral+(1 if upper else -1)*(.045+.55*taper)
                    for j in range(nv):
                        u=j/(nv-1)
                        theta=rim*(1-u)+outer*u
                        rr=radius+.00032+layer*.00065
                        out.append(tuple(center+Vector((rr*math.sin(phi),-rr*math.cos(phi)*math.cos(theta),rr*math.cos(phi)*math.sin(theta)))))
            return out
        stride=nu*nv;fs=[]
        for layer in range(2):
            for i in range(nu-1):
                for j in range(nv-1):
                    a=layer*stride+i*nv+j
                    f=(a,a+nv,a+nv+1,a+1)
                    fs.append(f if (upper==bool(layer)) else f[::-1])
        border=[i*nv for i in range(nu)]+[(nu-1)*nv+j for j in range(1,nv)]+[i*nv+nv-1 for i in range(nu-2,-1,-1)]+[j for j in range(nv-2,0,-1)]
        for a,b in zip(border,border[1:]+border[:1]):fs.append((a,b,b+stride,a+stride))
        ob=mesh(('upper' if upper else 'lower')+'_lid_'+label,positions(False),fs,skin)
        k=key(ob,'blink_'+label,positions(True))
        seam.append([Vector(k.data[i*nv].co) for i in range(nu)])
        lids.append(ob)
    gap=max((a-b).length for a,b in zip(*seam))
    # Verify all interpolated lid positions remain outside the eye globe.
    clear=float('inf')
    for ob in lids:
        a=ob.data.shape_keys.key_blocks['Basis'].data
        b=ob.data.shape_keys.key_blocks['blink_'+label].data
        for t in (0,.25,.5,.75,1):
            clear=min(clear,min(((p.co.lerp(q.co,t))-center).length-radius for p,q in zip(a,b)))
    # Curved linear shape-key interpolation can cut the sphere on large motions:
    # fail instead of silently accepting an intersecting lid.
    if gap>1e-6 or clear<0:raise ValueError(f'eye closure/clearance failed {label}: {gap} {clear}')
    return globe,lids,{'closed_rim_gap_m':gap,'min_lid_clearance_m':clear}

def build_teeth(label,center,width,depth,occlusal_z,upper,dimensions,enamel):
    # Dimensions are calibrated or estimated per tooth: 7 teeth from midline
    # on each side, third molars optional. No two-front-tooth approximation.
    assert len(dimensions) in (7,8)
    cx,cy=center
    root=bpy.data.objects.new('upper_dental_root' if upper else 'lower_dental_root',None)
    bpy.context.collection.objects.link(root)
    sign=-1 if upper else 1
    teeth=[]
    for side in (-1,1):
        for i,(w,d,h) in enumerate(dimensions):
            assert min(w,d,h)>0
            # Elliptic dental arch, front incisors to posterior molars.
            a=(i+.5)*1.52/len(dimensions)
            x=cx+side*width*math.sin(a)
            y=cy-depth*math.cos(a)
            # tangent and normal in the horizontal plane
            tangent=Vector((side*width*math.cos(a),depth*math.sin(a),0)).normalized()
            normal=Vector((-tangent.y,tangent.x,0))
            n=48;vs=[];fs=[]
            # Crown tapers to cervical region. Cross sections blend squared
            # incisors, pointed canines and multi-cusped posterior teeth.
            rings=[(0,.63),(.12,.83),(.40,1.0),(.72,.98),(.94,.82),(1,.45)]
            for j,(t,scale) in enumerate(rings):
                for k in range(n):
                    theta=2*math.pi*k/n
                    co,si=math.cos(theta),math.sin(theta)
                    exponent=.57 if i<2 else .80
                    u=math.copysign(abs(co)**exponent,co)*w*.5*scale
                    v=math.copysign(abs(si)**exponent,si)*d*.5*scale
                    cusp=0
                    if j>=4:
                        if i==2:cusp=.14*h*max(0,math.cos(theta))**5
                        elif i>=3:cusp=.09*h*(.5+.5*math.cos((2 if i<5 else 4)*theta))
                    z=occlusal_z-sign*h*(1-t)+sign*cusp
                    p=Vector((x,y,z))+tangent*u+normal*v
                    vs.append(tuple(p))
            for j in range(len(rings)-1):
                for k in range(n):
                    a0=j*n+k;b0=j*n+(k+1)%n
                    fs.append((a0,b0,b0+n,a0+n))
            fs.extend([tuple(range(n-1,-1,-1)),tuple((len(rings)-1)*n+k for k in range(n))])
            kind=['central_incisor','lateral_incisor','canine','premolar_1','premolar_2','molar_1','molar_2','molar_3'][i]
            ob=mesh(f'{label}_{"L" if side<0 else "R"}_{kind}',vs,fs,enamel)
            ob.parent=root;teeth.append(ob)
    return root,teeth
