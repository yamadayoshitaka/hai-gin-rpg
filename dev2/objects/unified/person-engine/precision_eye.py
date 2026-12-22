"""Reusable DEV2 precision eye-area geometry. Blender-only, metric, front=-Y.
No learned models or extra asset licenses. Landmark/likeness fitting remains pending.
"""
from math import sin, cos, pi, sqrt
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def spherical_band(center, radius, inner, outer, *, lift=.00012, segments=96, rings=8):
    """Concentric surface on eyeball, not intersecting flattened ellipsoids."""
    assert 0 <= inner < outer < radius and segments >= 16 and rings >= 1
    cx,cy,cz=center
    verts=[]; faces=[]
    if inner == 0:
        verts.append((cx,cy-radius-lift,cz))
    for j in range(0 if inner else 1,rings+1):
        rr=inner+(outer-inner)*j/rings
        for k in range(segments):
            t=2*pi*k/segments
            verts.append((cx+rr*cos(t),cy-sqrt(radius*radius-rr*rr)-lift,cz+rr*sin(t)))
    if inner == 0:
        faces.extend((0,1+k,1+(k+1)%segments) for k in range(segments))
        offset=1
        bands=rings-1
    else:
        offset=0
        bands=rings
    for j in range(bands):
        for k in range(segments):
            a=offset+j*segments+k
            b=offset+j*segments+(k+1)%segments
            faces.append((a,a+segments,b+segments,b))
    return verts,faces

def surface_sampler(head):
    # Use actual morphed head triangles, excluding eyes and hair.
    tree=BVHTree.FromPolygons([v.co.copy() for v in head.data.vertices],
                              [tuple(p.vertices) for p in head.data.polygons])
    def front(x,z):
        loc,normal,_,_=tree.ray_cast(Vector((x,-2,z)),Vector((0,1,0)),4)
        return loc if loc is not None else None
    return front

def lid_boundary(front,c,r,dx,sign):
    """Detect where the head skin begins to occlude the globe along its meridian.
    Missing or ambiguous landmarks are skipped rather than fabricated.
    """
    extent=sqrt(max(0,r*r-dx*dx))
    def occluded(dz):
        loc=front(c.x+dx,c.z+sign*dz)
        eye_y=c.y-sqrt(max(0,extent*extent-dz*dz))
        return loc if loc is not None and loc.y <= eye_y+.00025 else None
    if occluded(0) is not None:
        return None
    prev=0
    for k in range(1,25):
        dz=extent*k/24
        loc=occluded(dz)
        if loc is not None:
            lo,hi=prev,dz
            for _ in range(10):
                mid=(lo+hi)/2
                if occluded(mid) is None:lo=mid
                else:hi=mid
            return occluded(hi)
        prev=dz
    return None

def build_eye_area(*, head, joints, rig, sphere, meshpart, tube, mat, radius=.013,
                   iris_color=(.050,.065,.075), hair_color=(.015,.014,.017)):
    """Create individually named, skinned precision components.
    Returns fitted/skipped counts; never claims source image matching.
    """
    if not .009 <= radius <= .016:raise ValueError('eye radius (m) out of anatomical range')
    mat('PRECISION_IRIS_DARK',tuple(x*.44 for x in iris_color),.32)
    mat('PRECISION_IRIS_LIGHT',tuple(min(1,x*1.65) for x in iris_color),.32)
    mat('PRECISION_IRIS',iris_color,.29)
    mat('PRECISION_LASH',hair_color,.56)
    mat('PRECISION_LID',(.48,.26,.19),.55)
    front=surface_sampler(head)
    evidence={}
    for side in ('L','R'):
        bone='eye.'+side
        c=joints[rig['bones'][bone]['head']]
        eye=sphere('EYEBALL_'+side,'eyes',c,(radius,)*3,'EYE_WHITE',bone,64)
        # Existing sphere helper has twelve rings; replace underlying geometry
        # via spherical bands for iris and pupil. Avoid opaque "cornea" overlay.
        ir=.46*radius; pu=.205*radius
        verts,faces=spherical_band(c,radius,pu,ir)
        ob=meshpart('IRIS_'+side,'eyes',verts,faces,'PRECISION_IRIS',fixed=bone)
        # Material slots provide genuine radial iris striation.
        import bpy
        for key in ('PRECISION_IRIS_DARK','PRECISION_IRIS_LIGHT'):
            ob.data.materials.append(bpy.data.materials[key])
        for idx,p in enumerate(ob.data.polygons):
            ring,k=divmod(idx,96)
            p.material_index=1 if ring==7 or (k*37)%17<3 else (2 if (k*13)%19<5 else 0)
        verts,faces=spherical_band(c,radius,0,pu,lift=.00016,rings=5)
        meshpart('PUPIL_'+side,'eyes',verts,faces,'EYE_PUPIL',fixed=bone)
        # Brow follows real head surface; each tapered hair has its own root.
        brow=0
        for i in range(30):
            t=i/29; x=c.x+(t-.5)*radius*2.6
            z=c.z+radius*(1.50+.40*sin(pi*t))
            loc=front(x,z)
            if loc is None:continue
            loc=loc+Vector((0,-.00035,0))
            direction=1 if c.x>0 else -1
            d=Vector((direction*.0025,-.00065,.0015*(1-t)))
            tube('BROW_'+side+'_%02d'%i,'eyebrows',[tuple(loc),tuple(loc+d*.55),tuple(loc+d)],[.00027,.00023,.00006],'PRECISION_LASH','head',5)
            brow+=1
        counts={'browHairs':brow,'upperLashes':0,'lowerLashes':0}
        for sign,label,n in ((1,'UPPER',18),(-1,'LOWER',12)):
            points=[]
            for i in range(n):
                t=i/(n-1); dx=(2*t-1)*radius*.78
                loc=lid_boundary(front,c,radius,dx,sign)
                if loc is None:
                    points.append(None)
                    continue
                root=loc+Vector((0,-.00025,0))
                points.append(root)
                length=(.0035 if sign==1 else .0018)*(0.60+.40*sin(pi*t))
                d=Vector((dx*.10,-length*.68,sign*length*.65))
                tube('LASH_'+label+'_'+side+'_%02d'%i,'eyelashes',[tuple(root),tuple(root+d*.48+Vector((0,-length*.12,0))),tuple(root+d)],[.00017,.00011,.000025],'PRECISION_LASH','head',5)
                counts['upperLashes' if sign==1 else 'lowerLashes']+=1
            # Only build continuous short spans, never bridge missing landmarks.
            span=[]
            for p in points+[None]:
                if p is not None and (not span or (p-span[-1]).length<.004):
                    span.append(p);continue
                if len(span)>=3:
                    tube('LID_'+label+'_'+side+'_%02d'%len(span)+'_'+str(len(evidence))+'_'+str(round(span[0].x*100000)),'eyelids',[tuple(q) for q in span],[.00045]*len(span),'PRECISION_LID','head',7)
                span=[p] if p is not None else []
        evidence[side]=counts
    return evidence
