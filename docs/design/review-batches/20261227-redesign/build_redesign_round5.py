"""Independent recipe V2, attempt 5: final authorized instance, earlier attempts immutable. Only after manual rejection/deferral.
Run blender -b -t 3 --python-exit-code 1 --python build_redesign.py -- KIND MATERIALS EMPTY_OUTPUT
"""
import bpy, math, random, json, sys, hashlib, struct
from pathlib import Path
from mathutils import Vector
import numpy as np
kind,materials,out=sys.argv[sys.argv.index('--')+1:]
materials,out=Path(materials).resolve(),Path(out).resolve()
ids={'ice':'NATURE_ICE_FRACTURED_SOLID_V2','vegetation':'NATURE_OAK_THICKET_BRANCHING_V2','guardrail':'FIELD_GUARDRAIL_HEWN_MODULAR_V2'}
assert kind in ids
out.mkdir(parents=True,exist_ok=True)
if any(out.iterdir()):raise RuntimeError('Refusing to overwrite existing attempt')
evidence=json.loads((materials/'source-evidence.json').read_text())
source_keys={'ice':['ice'],'vegetation':['leaf','bark'],'guardrail':['door','stone']}[kind]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for s in source_keys:
 for v in evidence[s]['maps'].values():assert sha(materials/v['file'])==v['sha256']
def reset():bpy.ops.wm.read_factory_settings(use_empty=True)
def plain(name,color,rough=.8,metal=0):
 m=bpy.data.materials.new(name);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal;return m,p
def packed_generated(name,pixels,noncolor=False):
 # Actual new encoded file: avoids Blender's original packed JPEG reuse bug.
 h,w=pixels.shape[:2]; img=bpy.data.images.new(name,width=w,height=h,alpha=True)
 if noncolor:img.colorspace_settings.name='Non-Color'
 img.pixels.foreach_set(np.ascontiguousarray(pixels.astype(np.float32)).ravel());img.update()
 fmt='JPEG' if ('rgba' not in name and 'rough' not in name and 'arm' not in name) else 'PNG'
 path=out/(name+('.jpg' if fmt=='JPEG' else '.png'));img.filepath_raw=str(path);img.file_format=fmt;bpy.context.scene.render.image_settings.quality=94;img.save()
 bpy.data.images.remove(img);img=bpy.data.images.load(str(path),check_existing=True)
 if noncolor:img.colorspace_settings.name='Non-Color'
 img.pack();return img
def pixels(source,role,limit):
 img=bpy.data.images.load(str(materials/evidence[source]['maps'][role]['file']),check_existing=False)
 # Raw channel samples for baking derived PBR textures. Avoid gamma-changing normal/ARM.
 img.colorspace_settings.name='Non-Color'
 if max(img.size)>limit:
  factor=limit/max(img.size);img.scale(max(1,round(img.size[0]*factor)),max(1,round(img.size[1]*factor)))
 w,h=img.size;data=np.empty(w*h*4,np.float32);img.pixels.foreach_get(data);bpy.data.images.remove(img);return data.reshape(h,w,4)
cache={}
def tex(m,source,role,noncolor=False):
 key=(source,role,level)
 if key not in cache:
  limit={'near':1024,'mid':512,'far':256}[level]
  data=pixels(source,role,limit)
  cache[key]=packed_generated(source+'-'+role+'-'+level,data,noncolor)
 n=m.node_tree.nodes.new('ShaderNodeTexImage');n.image=cache[key];return n
def pbr(s,name,normal=.65,metal=0,alpha=False):
 m,p=plain(name,(.4,.4,.4));p.inputs['Metallic'].default_value=metal if metal is not None else 0
 n=m.node_tree.nodes;l=m.node_tree.links;c=tex(m,s,'rgba' if alpha else 'color');l.new(c.outputs['Color'],p.inputs['Base Color'])
 if alpha:l.new(c.outputs['Alpha'],p.inputs['Alpha'])
 nm=n.new('ShaderNodeNormalMap');nm.inputs['Strength'].default_value=normal;l.new(tex(m,s,'normal',True).outputs['Color'],nm.inputs['Color']);l.new(nm.outputs['Normal'],p.inputs['Normal'])
 if 'arm'in evidence[s]['maps']:
  ar=n.new('ShaderNodeSeparateColor');l.new(tex(m,s,'arm',True).outputs['Color'],ar.inputs['Color']);l.new(ar.outputs['Green'],p.inputs['Roughness'])
  if metal is None:l.new(ar.outputs['Blue'],p.inputs['Metallic'])
 else:l.new(tex(m,s,'roughness',True).outputs['Color'],p.inputs['Roughness'])
 return m,p
def mesh(name,vs,fs,uvs,mat,smooth=True):
 me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs);me.update();o=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(o);me.materials.append(mat)
 uv=me.uv_layers.new(name='UVMap')
 for poly in me.polygons:
  poly.use_smooth=smooth
  for li in poly.loop_indices:uv.data[li].uv=uvs[me.loops[li].vertex_index]
 return o
def cylinder(name,a,b,r1,r2,seg,mat,rect=None):
 a,b=Vector(a),Vector(b);d=b-a
 if d.length<1e-6:return
 axis=d.normalized();side=axis.cross(Vector((0,1,0)))
 if side.length<.05:side=axis.cross(Vector((1,0,0)))
 side.normalize();front=side.cross(axis).normalized()
 vs=[];uv=[];fs=[]
 for t,r in [(0,r1),(1,r2)]:
  for j in range(seg+1):
   ang=j*math.tau/seg;vs.append(a+d*t+side*(math.cos(ang)*r)+front*(math.sin(ang)*r));u=j/seg
   if rect:
    x,y,X,Y=rect;uv.append((x+(X-x)*t,y+(Y-y)*u))
   else:uv.append((u,t))
 for j in range(seg):fs.append((j,j+1,j+seg+2,j+seg+1))
 fs.extend([tuple(reversed(range(seg))),tuple(range(seg+1,2*seg+1))])
 return mesh(name,vs,fs,uv,mat)
def join_by_mat():
 for m in list(bpy.data.materials):
  objs=[o for o in bpy.context.scene.objects if o.type=='MESH' and len(o.data.materials)==1 and o.data.materials[0]==m]
  if not objs:continue
  bpy.ops.object.select_all(action='DESELECT')
  for o in objs:o.select_set(True)
  bpy.context.view_layer.objects.active=objs[0]
  if len(objs)>1:bpy.ops.object.join()
  objs[0].name=m.name
# Ice: rigid, shallow opaque frozen-ground slab, periodic geometry + baked frost and long fracture lines.
def ice():
 limit={'near':1024,'mid':512,'far':256}[level];raw=pixels('ice','color',limit);h,w=raw.shape[:2]
 fmeta=json.loads((materials.parent.parent/'redesign'/'frost-check'/'materials-near'/'source-evidence.json').read_text())
 frostpath=materials.parent.parent/'redesign'/'frost-check'/'materials-near'/fmeta['maps']['color']['file'];assert sha(frostpath)==fmeta['maps']['color']['sha256']
 fimg=bpy.data.images.load(str(frostpath),check_existing=False);fimg.colorspace_settings.name='Non-Color';fimg.scale(w,h);fraw=np.empty(w*h*4,np.float32);fimg.pixels.foreach_get(fraw);bpy.data.images.remove(fimg);photo_frost=fraw.reshape(h,w,4)[:,:,:3].mean(axis=2)
 u,v=np.meshgrid(np.arange(w)/w,np.arange(h)/h);tau=np.pi*2
 rng=np.random.default_rng(88341);cloud=np.zeros_like(u)
 for amplitude,rate,nwaves in ((.42,3,8),(.14,12,12),(.04,37,10)):
  for _ in range(nwaves):
   i,j=rng.integers(-rate,rate+1,2);phase=rng.uniform(0,tau);cloud+=amplitude*np.sin(tau*(u*i+v*j)+phase)
 frost=np.clip((cloud+.50)*.40,0,1);frost=frost*frost*(3-2*frost);photo=raw[:,:,:3].mean(axis=2)
 # long narrow non-caustic, branched fissures; periodic positions so borders match.
 crack=np.ones((h,w),np.float32)*5
 lines=[[(.02,.21),(.18,.27),(.34,.39),(.52,.37),(.76,.49),(1.02,.21)],[(.13,.0),(.20,.20),(.34,.39),(.41,.66),(.62,.80),(.13,1)],[(.52,.37),(.58,.17),(.76,.11)],[(.41,.66),(.24,.75),(.12,.90)],[(.76,.49),(.84,.66),(.9,.87)]]
 # Continuous branched fractures, not a disconnected dashed procedural line.
 rng2=random.Random(308875)
 for line in lines:
  jagged=[line[0]]
  for aa,bb in zip(line,line[1:]):
   ax,ay=aa;bx,by=bb;dx,dy=bx-ax,by-ay;length=math.hypot(dx,dy)
   cnt=max(3,int(length*27))
   for k in range(1,cnt):
    f=k/cnt;delta=rng2.uniform(-.009,.009)*math.sin(math.pi*f);jagged.append((ax+dx*f-dy/length*delta,ay+dy*f+dx/length*delta))
   jagged.append(bb)
  for aa,bb in zip(jagged,jagged[1:]):
   ax,ay=aa;bx,by=bb;dx,dy=bx-ax,by-ay;den=dx*dx+dy*dy
   if den<1e-10:continue
   for ox in (-1,0,1):
    for oy in (-1,0,1):
     x0=max(0,int((min(ax,bx)+ox-.015)*w));x1=min(w,int((max(ax,bx)+ox+.015)*w)+1)
     y0=max(0,int((min(ay,by)+oy-.015)*h));y1=min(h,int((max(ay,by)+oy+.015)*h)+1)
     if x1<=x0 or y1<=y0:continue
     px=u[y0:y1,x0:x1]-ax-ox;py=v[y0:y1,x0:x1]-ay-oy;t=np.clip((px*dx+py*dy)/den,0,1)
     dist=np.sqrt((px-t*dx)**2+(py-t*dy)**2);crack[y0:y1,x0:x1]=np.minimum(crack[y0:y1,x0:x1],dist)
 thick=max(.00125,.65/w)
 stroke=np.exp(-(crack/thick)**2);rim=np.exp(-((crack-thick*1.6)/(thick*.8))**2)
 # Existing photo content is subdued, not labeled a new photograph. Frost/line networks are authored.
 col=np.empty_like(raw)
 # Open blue-gray ice between measured snow/frost patches. Authored ice detail
 # and Snow006 real photographic surface maps remain explicitly distinguished.
 icegray=.29+.26*photo;icecol=np.stack([icegray*.92,icegray,icegray*1.045+.018],axis=2)
 frostgray=.13+.76*photo_frost;frostcol=np.stack([frostgray*.96,frostgray,frostgray*1.035],axis=2)
 micro=np.clip((photo_frost-.45)*1.3,-.22,.22);mix=np.clip(.26+.54*frost+micro,0,1)
 col[:,:,:3]=np.clip(icecol*(1-mix[:,:,None])+frostcol*mix[:,:,None]+stroke[:,:,None]*.13*(1-.46*mix[:,:,None])+rim[:,:,None]*.04,0,1);col[:,:,3]=1
 rough=np.empty_like(raw);scratch=np.clip(np.sin(tau*(u*62+v*29)+.7*np.sin(tau*(u*8-v*13))),.89,1)-.89; r=np.clip(.18+.38*mix+.12*stroke+micro*.16+scratch*.34,.18,.76);rough[:,:,:3]=r[:,:,None];rough[:,:,3]=1
 m,p=plain('Photogrammetric Snow006 frost plus procedural Ice002 derivative',(.5,.56,.63),.55,0);p.inputs['IOR'].default_value=1.31;p.inputs['Coat Weight'].default_value=.21;p.inputs['Coat Roughness'].default_value=.22
 n=m.node_tree.nodes;l=m.node_tree.links
 for data,name,slot,nc in [(col,'frozen-color','Base Color',False),(rough,'frozen-rough','Roughness',True)]:
  node=n.new('ShaderNodeTexImage');node.image=packed_generated(name+'-'+level,data,nc);l.new(node.outputs['Color'],p.inputs[slot])
 fnpath=frostpath.parent/fmeta['maps']['normal']['file'];assert sha(fnpath)==fmeta['maps']['normal']['sha256'];fn=bpy.data.images.load(str(fnpath),check_existing=False);fn.colorspace_settings.name='Non-Color';fn.scale(w,h);nr=np.empty(w*h*4,np.float32);fn.pixels.foreach_get(nr);bpy.data.images.remove(fn);nr=nr.reshape(h,w,4);inr=pixels('ice','normal',limit);norm=(nr[:,:,:3]*2-1)*.94+(inr[:,:,:3]*2-1)*.06;norm/=np.maximum(1e-7,np.linalg.norm(norm,axis=2,keepdims=True));nr[:,:,:3]=norm*.5+.5;nr[:,:,3]=1
 node=n.new('ShaderNodeTexImage');node.image=packed_generated('frost-photo-normal-'+level,nr,True);nm=n.new('ShaderNodeNormalMap');nm.inputs['Strength'].default_value=.64;l.new(node.outputs['Color'],nm.inputs['Color']);l.new(nm.outputs['Normal'],p.inputs['Normal'])
 edge,_=plain('Dense blue gray frozen cross section',(.19,.28,.34),.62);size=4.;N={'near':52,'mid':26,'far':13}[level]
 vs=[];uv=[];fs=[]
 for j in range(N+1):
  for i in range(N+1):
   x,y=i/N,j/N;z=math.sin(math.pi*x)*math.sin(math.pi*y)*(.009*math.sin(math.tau*(x*3+y))+.006*math.sin(math.tau*(y*5-x*2))+.0025*math.sin(math.tau*(x*19+y*17)))
   vs.append(((x-.5)*size,(y-.5)*size,z));uv.append((x,y))
 for j in range(N):
  for i in range(N):
   k=j*(N+1)+i;fs.append((k,k+1,k+N+2,k+N+1))
 mesh('Closed level playing face',vs,fs,uv,m)
 ev=[];eu=[];ef=[]
 # Physical thickness under zero-level playing face; neighbor tiles share exact boundary.
 for a,b in [((-2,-2),(2,-2)),((2,-2),(2,2)),((2,2),(-2,2)),((-2,2),(-2,-2))]:
  k=len(ev);ev.extend([(a[0],a[1],0),(b[0],b[1],0),(b[0],b[1],-.17),(a[0],a[1],-.17)]);eu.extend([(0,1),(1,1),(1,0),(0,0)]);ef.append((k,k+1,k+2,k+3))
 mesh('Buried solid section',ev,ef,eu,edge,False)
# Vegetation: layered multi-stem shrub, curved petiole-oriented leaves on many distinct branchlets.
def vegetation():
 bark,_=pbr('bark','Island tree branch PBR (capture unknown)',.8)
 leafmat,p=pbr('leaf','LeafSet030 autumn oak photographed',.47,0,True)
 p.inputs['Roughness'].default_value=.72
 if hasattr(leafmat,'surface_render_method'):leafmat.surface_render_method='DITHERED'
 regions=evidence['leaf']['regions'];N={'near':2,'mid':1,'far':1}[level];M={'near':2,'mid':2,'far':1}[level]
 leaves={'near':12,'mid':7,'far':4}[level];ls={'near':1.,'mid':1.26,'far':1.55}[level]
 seg={'near':7,'mid':4,'far':3}[level];rng=random.Random(711201)
 vs=[];uv=[];faces=[]
 def leaf(base,angle,tilt,length,ridx):
  r=regions[ridx];x0,y0,x1,y1=r['pixelBounds'];asp=(y1-y0)/(x1-x0)
  d=Vector((math.cos(angle),math.sin(angle),tilt)).normalized();ac=Vector((-math.sin(angle),math.cos(angle),0));up=d.cross(ac).normalized()
  k=len(vs)
  # Actual leaf starts at rightmost petiole of the verified atlas, with a curved midrib.
  for i in range(N+1):
   t=i/N
   for j in range(M+1):
    q=j/M;w=(q-.5)*length*asp;curl=math.sin(math.pi*t)*length*.12+(1-abs(2*q-1))*length*.045
    vs.append(base+d*(length*t)+ac*w+up*curl)
    uv.append(((x1-1-(x1-x0-2)*t)/1024,1-(y0+1+(y1-y0-2)*q)/1024))
  for i in range(N):
   for j in range(M):
    f=k+i*(M+1)+j;faces.append((f,f+M+1,f+M+2,f+1))
 for b in range(10):
  az=b*2.399963+.23;rad=(.13+.10*rng.random()) if b<3 else (.30+.19*rng.random());height=(.91+.21*rng.random()) if b<3 else (.59+.43*rng.random());base=Vector((.07*math.cos(az),.065*math.sin(az),-.02))
  trunk=[base,Vector((rad*.28*math.cos(az+.27),rad*.28*math.sin(az+.27),height*.27)),Vector((rad*.68*math.cos(az-.24),rad*.68*math.sin(az-.24),height*.65)),Vector((rad*math.cos(az+.12),rad*math.sin(az+.12),height))]
  radii=[.018,.011,.0055,.0018]
  for a in range(3):cylinder('Curved primary stem',trunk[a],trunk[a+1],radii[a],radii[a+1],seg,bark)
  # outer lower, middle, inner middle, high, crown branch clusters; all LODs maintain positions
  for c,t in enumerate((.10,.28,.43,.58,.72,.87,.98)):
   anchor=trunk[1].lerp(trunk[2],t*2) if t<=.5 else trunk[2].lerp(trunk[3],(t-.5)*2);an=az+(1.05 if c%2 else -.92)+rng.uniform(-.23,.23)
   if c in (2,5):an=az+(2.6 if c==2 else -2.5)
   length=.14+.13*rng.random()
   elbow=anchor+Vector((math.cos(an)*length*.53,math.sin(an)*length*.53,.055))
   tip=anchor+Vector((math.cos(an)*length,math.sin(an)*length,.035+.085*rng.random()))
   if level!='near':cylinder('Single continuous simplified twig',anchor,tip,.0058,.0012,seg,bark)
   else:
    cylinder('Secondary curved twig',anchor,elbow,.0058,.0028,seg,bark)
    cylinder('Twig ending',elbow,tip,.0028,.0012,seg,bark)
   # Deterministic positions independent of LOD; far uses spaced representative leaves.
   local=random.Random(1087*b+43*c+811)
   for j in range(leaves):
    f=(j+.4)/leaves;pt=elbow.lerp(tip,f) if f>=.22 else anchor.lerp(elbow,.50+f*2.1)
    a=an+(j*2.399963)+(local.random()-.5)*.8;off=.035+.035*local.random()
    if level!='near':pt=anchor.lerp(tip,.35+.65*f)
    length=(.103+.045*local.random())*ls
    leaf(pt,a,.80*math.sin(j*1.3+c)+.18,length,(b*7+c*3+j)%len(regions))
 # dense basal branching, connected to trunk ground, no floating leaves
 mesh('Curved photographed leaf surfaces',vs,faces,uv,leafmat)
 join_by_mat()
# Guardrail: modular 2.4 m hewn timber/strapped assembly, UV varied per face, stone socked below grade.
def rect(q):x,y,X,Y=q;return x/1024,1-Y/1024,X/1024,1-y/1024
woodrects=[rect(q) for q in [(225,129,419,161),(436,132,636,163),(140,652,331,685),(342,652,672,686),(202,846,574,869),(199,897,672,930),(215,949,658,980)]]
ironrect=rect((969,15,984,190))
def beam(a,b,rx,ry,mat,index):
 a,b=Vector(a),Vector(b);d=b-a;axis=d.normalized();side=axis.cross(Vector((0,1,0)))
 if side.length<.05:side=axis.cross(Vector((1,0,0)))
 side.normalize();up=side.cross(axis).normalized()
 # Chamfered section with subtle hewn taper & asymmetric surface.
 cham=.011 if min(rx,ry)>.05 else .006
 sec=[(-rx+cham,-ry),(rx-cham,-ry),(rx,-ry+cham),(rx,ry-cham),(rx-cham,ry),(-rx+cham,ry),(-rx,ry-cham),(-rx,-ry+cham)]
 rows={'near':5,'mid':3,'far':2}[level];vs=[];uv=[];fs=[];rng=random.Random(index+170)
 for j in range(rows):
  t=j/(rows-1)
  for i,(x,z) in enumerate(sec):
   n=(rng.random()-.5)*(.008 if level=='near' else .004);vs.append(a+d*t+side*(x+n)+up*(z+n));uv.append((0,0))
 for j in range(rows-1):
  for i in range(8):fs.append((j*8+i,j*8+(i+1)%8,(j+1)*8+(i+1)%8,(j+1)*8+i))
 fs.extend([tuple(reversed(range(8))),tuple(range((rows-1)*8,rows*8))])
 o=mesh('Hand hewn beam',vs,fs,uv,mat,False)
 for p in o.data.polygons:
  face=p.index%8;xx,yy,XX,YY=woodrects[(index+face*2)%len(woodrects)]
  for li in p.loop_indices:
   idx=o.data.loops[li].vertex_index;t=(idx//8)/(rows-1);q=0 if idx%8==face else 1
   o.data.uv_layers.active.data[li].uv=(xx+(XX-xx)*(t if index%2 else 1-t),yy+(YY-yy)*q)
 return o
def rock(a,b,r,mat,index):
 rng=random.Random(index);seg={'near':10,'mid':7,'far':5}[level];vs=[];uv=[];fs=[]
 for row,t in enumerate([0,.35,.8,1]):
  for j in range(seg+1):
   ang=math.tau*j/seg;rad=r*(1+.16*math.sin(3*ang+index)+.09*math.cos(5*ang+row));rad*= [1,.99,.82,.69][row]
   vs.append((a[0]+rad*math.cos(ang),a[1]+rad*math.sin(ang),a[2]+(b[2]-a[2])*t+.015*math.sin(ang*3+row)));uv.append((j/seg,t))
 for row in range(3):
  for j in range(seg):
   k=row*(seg+1)+j;fs.append((k,k+1,k+seg+2,k+seg+1))
 fs.extend([tuple(reversed(range(seg))),tuple(range(3*(seg+1),3*(seg+1)+seg))])
 mesh('Weathered stone post socket',vs,fs,uv,mat)
def guardrail():
 wood,_=pbr('door','Varied timber scan atlas UV',.85);metal,_=pbr('door','Iron oxide scan atlas UV',.55,None);stone,_=pbr('stone','Rock051 embedded derivative',.9)
 ps=[Vector((-.98,0,0)),Vector((.98,.18,.12))]
 for i,p in enumerate(ps):
  rock(p+Vector((0,0,-.20)),p+Vector((0,0,.095)),.19,stone,220+i)
  beam(p+Vector((0,0,-.055)),p+Vector((0,0,1.14)),.088,.085,wood,12+i)
  # Iron cap + iron fastening bands seated on wood, no floating hardware.
  cylinder('Wrought cap',p+Vector((0,0,1.13)),p+Vector((0,0,1.17)),.112,.098,8,metal,ironrect)
  for k,h in enumerate((.43,.91)):
   cylinder('Iron strap',p+Vector((0,0,h-.034)),p+Vector((0,0,h+.034)),.115,.115,8,metal,ironrect)
   if level!='far':
    for sign in (-1,1):
     a=p+Vector((0,.111*sign,h));b=a+Vector((0,.026*sign,0));cylinder('Iron rivet head',a,b,.018,.014,6,metal,ironrect)
 for i,h in enumerate((.43,.91)):
  a=ps[0]+Vector((-.22,-.020,-.013+h));b=ps[1]+Vector((.22,.020,.013+h))
  beam(a,b,.052,.073,wood,30+i)
 join_by_mat()
def glbinfo(path):
 b=path.read_bytes();assert b[:4]==b'glTF' and struct.unpack_from('<I',b,8)[0]==len(b)
 n=struct.unpack_from('<I',b,12)[0];j=json.loads(b[20:20+n]);t=sum(j['accessors'][p['indices']]['count']//3 for m in j['meshes'] for p in m['primitives'])
 return {'file':path.name,'bytes':len(b),'sha256':sha(path),'triangles':t,'images':len(j.get('images',[])),'materials':len(j.get('materials',[]))}
def render(path,view):
 reset();bpy.ops.import_scene.gltf(filepath=str(path));scene=bpy.context.scene
 ground,_=plain('Diagnostic ground only',(.16,.18,.12) if kind!='ice' else (.23,.25,.27),.95)
 if kind=='guardrail':
  # Grade extends past the ends of both stone socks.
  vs=[(-3,-3,-.10),(3,-3,.22),(3,3,.22),(-3,3,-.10)];mesh('slope',vs,[(0,1,2,3)],[(0,0),(1,0),(1,1),(0,1)],ground)
  target=Vector((0,.09,.55));ortho=3.35;cams={'front':(2.8,-5,2.3),'rear':(-2.8,5,2.3),'left':(-5,-.3,2.2),'right':(5,.6,2.2),'detail':(.1,-3,1.4),'seam':(3,-7,3.3)}
  if view=='detail':target=Vector((1.0,.15,.6));ortho=1.45
  if view=='seam':
   originals=[o for o in scene.objects if o.type=='MESH' and o.name!='slope']
   for o in originals:
    cp=o.copy();cp.data=o.data;scene.collection.objects.link(cp);cp.location+=Vector((2.4,.22,.146))
   vs=[(-3,-3,-.10),(5.5,-3,.40),(5.5,3,.40),(-3,3,-.10)];mesh('slope extension',vs,[(0,1,2,3)],[(0,0),(1,0),(1,1),(0,1)],ground);target=Vector((1.2,.2,.62));ortho=5.8
 elif kind=='ice':
  target=Vector((0,0,-.025));ortho=5.5;cams={'front':(5,-6,3.8),'rear':(-5,6,4.0),'left':(-6,-.3,3.8),'right':(6,.3,3.8),'seam':(9,-8,11),'section':(5,-6,3.8),'detail':(1.1,-2.8,1.7)}
  if view=='detail':target=Vector((.22,-.38,0));ortho=1.65
  if view=='seam':
   originals=[o for o in scene.objects if o.type=='MESH']
   for x,y in [(4,0),(0,4),(4,4)]:
    for o in originals:
     cp=o.copy();cp.data=o.data;scene.collection.objects.link(cp);cp.location+=Vector((x,y,0))
   target=Vector((2,2,0));ortho=10
  bpy.ops.mesh.primitive_plane_add(size=30,location=(0,0,-.175 if view=='section' else -.028));bpy.context.object.data.materials.append(ground)
 else:
  bpy.ops.mesh.primitive_plane_add(size=20,location=(0,0,-.006));bpy.context.object.data.materials.append(ground)
  target=Vector((0,0,.56));ortho=1.9;cams={'front':(2.4,-3.4,1.75),'rear':(-2.6,3.1,1.8),'left':(-4,-.1,1.7),'right':(4,.1,1.7),'detail':(1.4,-2.7,2.)}
  if view=='detail':target=Vector((.15,.05,.68));ortho=.95
 bpy.ops.object.camera_add(location=cams[view]);cam=bpy.context.object;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=ortho;scene.camera=cam
 scene.world=bpy.data.worlds.new('soft daylight');scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.68,.76,.87,1);scene.world.node_tree.nodes['Background'].inputs[1].default_value=.45
 bpy.ops.object.light_add(type='SUN');sun=bpy.context.object;sun.rotation_euler=(.49,-.52,-.4);sun.data.energy=2.3;sun.data.angle=.14
 bpy.ops.object.light_add(type='AREA',location=(-2,4,5));area=bpy.context.object;area.rotation_euler=(target-area.location).to_track_quat('-Z','Y').to_euler();area.data.energy=100 if kind=='vegetation' else 230;area.data.shape='DISK';area.data.size=4
 scene.render.engine='CYCLES';scene.cycles.samples=40 if level=='near' and view in ('front','detail') else 24;scene.cycles.use_denoising=False;scene.render.resolution_x=768 if view in ('front','detail','section') and level=='near' else 640;scene.render.resolution_y=576 if view in ('front','detail','section') and level=='near' else 480;scene.render.resolution_percentage=100;scene.view_settings.view_transform='AgX'
 scene.render.image_settings.file_format='JPEG';scene.render.image_settings.quality=93;scene.render.filepath=str(out/(level+'-'+view+'.jpg'));bpy.ops.render.render(write_still=True)
 f=Path(scene.render.filepath);return {'file':f.name,'sha256':sha(f)}
rows=[]
for level in ('near','mid','far'):
 reset();cache.clear();{'ice':ice,'vegetation':vegetation,'guardrail':guardrail}[kind]();path=out/(level+'.glb')
 bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',export_image_format='AUTO',export_apply=True)
 if kind=='vegetation':
  b=path.read_bytes();n0=struct.unpack_from('<I',b,12)[0];j=json.loads(b[20:20+n0]);
  for m in j['materials']:
   if m.get('alphaMode')=='BLEND':m['alphaMode']='MASK';m['alphaCutoff']=.43
  jb=json.dumps(j,separators=(',',':')).encode();jb+=b' '*((-len(jb))%4);tail=b[20+n0:];path.write_bytes(struct.pack('<4sII',b'glTF',2,20+len(jb)+len(tail))+struct.pack('<I4s',len(jb),b'JSON')+jb+tail)
 row=glbinfo(path);row['level']=level
 views=['front','rear']+(['left','right','seam' if kind=='ice' else 'detail']+(['seam'] if kind=='guardrail' else (['section','detail'] if kind=='ice' else [])) if level=='near' else [])
 row['renders']=[render(path,v) for v in views];rows.append(row);print('FINISHED',kind,level,row['triangles'],row['bytes'],flush=True)
# Preserve evidence even if a numeric gate fails; no automatic approval.
budgets=[12000,4000,1500]
report={'id':ids[kind],'design':'new geometry, separate ID; separately authorized maximum five manual reviews','attempt':5,'limit':5,'oldCandidateUnchanged':True,'approved':False,'placementAllowed':False,'publicationAllowed':False,'devicePerformanceVerified':False,'manualReviewRequired':True,'sources':{**{k:evidence[k]['source'] for k in source_keys},**({'frost':'Snow006 surface photogrammetry, existing GLB embedded derivative'} if kind=='ice' else {})},'triangleBudgetPassed':all(r['triangles']<=b for r,b in zip(rows,budgets)),'lod':rows}
(out/'review.json').write_text(json.dumps(report,indent=2));print('NEW_DESIGN_REVIEW_READY',kind,flush=True)
