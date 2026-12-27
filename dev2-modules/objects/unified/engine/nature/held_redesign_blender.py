"""One-shot held candidate redesign. No canonical registry writes."""
import sys, math, random
from pathlib import Path
import bpy
from mathutils import Vector
import numpy as np

# Original CLI has a top-level loop; import with a nonmatching sentinel key.
requested=sys.argv[sys.argv.index('--')+1:]
sys.argv=sys.argv[:sys.argv.index('--')+1]+requested[:requested.index('--keys')]+['--keys','__isolated_import_only__']
sys.path.insert(0,str(Path(__file__).resolve().parent))
import build_nature_blender as base
import json
recipes=json.loads(base.a.recipes.read_text())['items']
keys=requested[requested.index('--keys')+1:]
assert len(keys)==1 and keys[0] in {r['key'] for r in recipes}
recipe=next(r for r in recipes if r['key']==keys[0])
original_photo=base.photo

def smooth(x):
    x=max(0.,min(1.,x));return x*x*(3-2*x)
def terrain_point(r,sample,u,v):
    x,y=(u-.5)*4,(v-.5)*4
    edge=smooth(min(u,1-u)*8)*smooth(min(v,1-v)*8)
    k=r['key'];rep=r['repeat']
    h=sample(u*rep,v*rep)
    broad=base.field((x*.67,y*.67,19))
    fine=base.field((x*3.9,y*3.9,37))
    if k=='snow':
        # Irregular wind scour and compacted pockets, with photo displacement at centimetre scale.
        drift=.045*math.sin(2.3*x+.8*y+2*broad)+.070*broad
        z=drift+.10*h+.014*fine
    elif k=='sand':
        # Asymmetric, broken wind ripples: shallow slip face on leeward side.
        phase=20*x+7*y+3.5*broad+1.1*base.field((x*1.7,y*1.7,9))
        wave=math.sin(phase)+.31*math.sin(2*phase+.9)
        z=.038*wave*(.4+.6*smooth((broad+.65)*1.3))+.035*broad+.042*h
    elif k=='ice':
        # Frosted solid ice geometry, slight pressure-ridge structure, no animated water.
        ridge=abs(math.sin(x*3.1+y*.9+2*broad))**12
        z=.017*h+.018*ridge+.012*broad
    elif k=='mud':
        # Drainage depressions separated from compacted raised mud banks.
        channel=abs(y-.38*math.sin(x*1.55))
        trough=math.exp(-(channel/.22)**2)
        z=.10*broad+.10*h+.027*fine-.055*trough
    elif k=='wasteland':
        # Fractured dry land with rills and broad erosional relief.
        gully=math.exp(-(abs(x-.50*math.sin(y*1.7))/.20)**2)
        z=.15*broad+.15*h+.045*fine-.075*gully
    elif k=='snowmountain':
        # A single asymmetric alpine ridge with two offset spurs, not duplicated cones.
        axis=x+.38*y+.17*math.sin(y*2.2)
        spine=math.exp(-(axis/.60)**2)*math.exp(-((y+.10)/1.48)**4)
        spur=math.exp(-((x-.55+.36*y)/.36)**2-((y-.75)/.83)**2)
        saddle=math.exp(-((y+.38)/.39)**2)
        z=2.45*spine*(.76+.24*math.sin(y*1.9+.7)-.17*saddle)+.72*spur+.28*broad+.16*fine
        z=max(0,z)
    else: raise ValueError(k)
    return x,y,z*edge

def surface(r,sample,mat,n):
    ob=base.grid('PhotogrammetricRelief',n,lambda u,v:terrain_point(r,sample,u,v),mat,r['repeat'])
    if r['key']=='wasteland':
        level='near' if n>=64 else 'mid' if n>=32 else 'far'
        rock=original_photo(base.a.sources/'Rock051'/'lod'/level,'CC0_Rock051_ErosionClasts')
        rng=random.Random(65190);vs=[];fs=[];uv=[]
        count=190 if level=='near' else 80 if level=='mid' else 24
        sides=7 if level=='near' else 5
        for i in range(count):
            u,v=rng.uniform(.10,.90),rng.uniform(.10,.90);x,y,z=terrain_point(r,sample,u,v)
            radius=rng.uniform(.018,.085);height=radius*rng.uniform(.38,.85);a0=rng.random()*math.tau
            off=len(vs)
            for j in range(sides):
                a=a0+j*math.tau/sides;q=radius*rng.uniform(.75,1.15)
                vs.append((x+q*math.cos(a),y+q*math.sin(a),z-.009));uv.append((.5+.5*math.cos(a),.5+.5*math.sin(a)))
            vs.append((x+radius*.13,y-radius*.17,z+height));uv.append((.5,.5))
            for j in range(sides):fs.append((off+j,off+(j+1)%sides,off+sides))
        base.mesh('PhotoRockErosionClasts',vs,fs,uv,rock)
    return ob

def node_images(mat):
    b=mat.node_tree.nodes.get('Principled BSDF')
    return {'color':b.inputs['Base Color'].links[0].from_node,
            'normal':b.inputs['Normal'].links[0].from_node.inputs['Color'].links[0].from_node,
            'roughness':b.inputs['Roughness'].links[0].from_node}
def img_array(image):
    w,h=image.size;a=np.empty(w*h*4,dtype=np.float32);image.pixels.foreach_get(a);return a.reshape(h,w,4)
def derived(node,arr,name,colorspace):
    h,w,_=arr.shape;image=bpy.data.images.new(name,width=w,height=h,alpha=False)
    image.colorspace_settings.name=colorspace;image.pixels.foreach_set(np.ascontiguousarray(arr,dtype=np.float32).ravel());image.pack();node.image=image
def photo(folder,name):
    mat=original_photo(folder,name)
    b=mat.node_tree.nodes.get('Principled BSDF')
    nodes=node_images(mat)
    if recipe['key']=='mud':
        # Physically wet material adjustment derived solely from photographed maps.
        c=img_array(nodes['color'].image);c[:,:,:3]*=.60
        rr=img_array(nodes['roughness'].image);rr[:,:,:3]=np.clip(rr[:,:,:3]*.64,.13,.66)
        derived(nodes['color'],c,'SourceWetMudColor','sRGB');derived(nodes['roughness'],rr,'SourceWetMudRoughness','Non-Color')
    if recipe['key']=='ice':
        # Preserve photo frost detail; cool the photographed compressed snow/ice and lower roughness.
        c=img_array(nodes['color'].image);c[:,:,:3]=np.clip(c[:,:,:3]*np.array([.78,.91,1.0]),0,1)
        rr=img_array(nodes['roughness'].image);rr[:,:,:3]=np.clip(rr[:,:,:3]*.53,.15,.58)
        derived(nodes['color'],c,'SourceFrostedIceColor','sRGB');derived(nodes['roughness'],rr,'SourceFrostedIceRoughness','Non-Color')
        b.inputs['IOR'].default_value=1.31
    if recipe['key'] in ('snow','snowmountain'):
        b.inputs['IOR'].default_value=1.31
    return mat

def mountain_blend(obj,rock):
    # Bake a continuous, height/slope-driven mask into the existing photographic
    # PBR images. All LOD use the same domain, no per-face snow/rock sawtooth.
    snow=obj.data.materials[0];sn=node_images(snow);rn=node_images(rock)
    sample=base.sampler(base.a.sources/recipe['source'])
    def field(n):
        a=np.array([[terrain_point(recipe,sample,i/(n-1),j/(n-1))[2] for i in range(n)] for j in range(n)],dtype=np.float32)
        dy,dx=np.gradient(a,4/(n-1));slope=np.sqrt(dx*dx+dy*dy)
        # High and shallow surfaces collect more snow; steep exposed faces retain rock.
        m=np.clip((a-.18)*1.1+(1.15-slope)*.72,0,1)
        return m*m*(3-2*m)
    mask=field(129);count=int((mask<.5).sum())
    assert 0<count<mask.size
    for key in sn:
        a=img_array(sn[key].image);b=img_array(rn[key].image);h,w,_=a.shape
        yi=np.linspace(0,128,h);xi=np.linspace(0,128,w)
        m=np.array([np.interp(xi,np.arange(129),row) for row in mask])
        m=np.array([np.interp(yi,np.arange(129),m[:,j]) for j in range(w)]).T[:,:,None]
        yy=(np.arange(h)*2*b.shape[0]//h)%b.shape[0];xx=(np.arange(w)*2*b.shape[1]//w)%b.shape[1]
        out=a*m+b[yy[:,None],xx[None,:]]*(1-m)
        if key=='normal':
            v=out[:,:,:3]*2-1;v/=np.maximum(np.linalg.norm(v,axis=2,keepdims=True),1e-5);out[:,:,:3]=v*.5+.5
        derived(sn[key],out,'PhotoSnowRock_'+key,'sRGB' if key=='color' else 'Non-Color')
    return count

def shrub(mat,folder,fraction):
    # Stable hierarchical branching: 14 stems, 5 twig clusters per stem,
    # far LOD retains every cluster and uses fewer leaves/segments.
    regions=base.photo_alpha_atlas(mat,folder)
    bark=original_photo(base.a.sources/'Bark005'/'lod'/folder.name,'CC0_Bark005')
    V=[];F=[];U=[];lv=[];lf=[];lu=[]
    sides=6 if fraction>.9 else 5 if fraction>.2 else 4
    rows=3 if fraction>.2 else 2;cols=3 if fraction>.9 else 2
    count=11 if fraction>.9 else 7 if fraction>.2 else 4
    def tube(points,radius):
        off=len(V)
        for i,p in enumerate(points):
            axis=(points[min(i+1,len(points)-1)]-points[max(0,i-1)]).normalized()
            side=axis.cross(Vector((0,0,1)))
            if side.length<.001:side=Vector((1,0,0))
            side.normalize();up=axis.cross(side)
            for j in range(sides):
                ang=j*math.tau/sides
                V.append(tuple(p+radius*(1-.72*i/(len(points)-1))*(side*math.cos(ang)+up*math.sin(ang))))
                U.append((j/sides,i/(len(points)-1)))
        for i in range(len(points)-1):
            for j in range(sides):
                k=off+i*sides;F.append((k+j,k+(j+1)%sides,k+sides+(j+1)%sides,k+sides+j))
    for j in range(14):
        rng=random.Random(8193+j*710);az=j*2.399963+rng.uniform(-.20,.20)
        start=Vector((rng.uniform(-.08,.08),rng.uniform(-.08,.08),.02))
        end=Vector((math.cos(az)*rng.uniform(.37,.65),math.sin(az)*rng.uniform(.37,.65),rng.uniform(.62,1.03)))
        mid=start.lerp(end,.46)+Vector((0,0,.16));tube([start,mid,end],rng.uniform(.008,.012))
        for k in range(5):
            cr=random.Random(80001+j*341+k*91);t=.24+k*.17;origin=mid.lerp(end,t)
            angle=az+(-1)**k*cr.uniform(.57,1.28);d=Vector((math.cos(angle),math.sin(angle),cr.uniform(.18,.75))).normalized()
            tip=origin+d*cr.uniform(.13,.25);bend=origin.lerp(tip,.57)+Vector((0,0,.025))
            tube([origin,bend,tip],.0038)
            for i in range(count):
                # Same first leaves in every LOD, retaining all crown sectors.
                lr=random.Random(67001+j*719+k*131+i*47)
                p=origin.lerp(tip,.30+.70*(i+.5)/11)
                a=angle+(-1)**i*lr.uniform(.75,2.15);direction=Vector((math.cos(a),math.sin(a),lr.uniform(-.32,.8))).normalized()
                side=direction.cross(Vector((0,0,1))).normalized()
                l=lr.uniform(.08,.15)*(1.12 if fraction<.2 else 1.)
                u0,v0,u1,v1,aspect=regions[lr.randrange(len(regions))]
                width=l*max(.35,min(.80,aspect));off=len(lv)
                for q in range(rows):
                    t=q/(rows-1);center=p+direction*l*t+Vector((0,0,.018*math.sin(math.pi*t)))
                    for col in range(cols):
                        x=2*col/(cols-1)-1
                        lv.append(tuple(center+side*(width*.5*x)+Vector((0,0,-.009*abs(x)*math.sin(math.pi*t)))))
                        lu.append((u0+(x+1)/2*(u1-u0),v0+t*(v1-v0)))
                for q in range(rows-1):
                    for c in range(cols-1):
                        b=off+q*cols+c;lf.append((b,b+1,b+1+cols,b+cols))
    base.mesh('HierarchicalPhotographicLeafCrown',lv,lf,lu,mat)
    base.mesh('CurvedPhotoBarkBranches',V,F,U,bark)

base.terrain_point=terrain_point;base.surface=surface;base.photo=photo
base.mountain_rock_faces=mountain_blend;base.leafy_shrub=shrub
base.run(recipe)
