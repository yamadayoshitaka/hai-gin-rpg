"""Isolated DEV2 review models, from recovered existing material bytes.
Usage: blender -b -t 3 --python-exit-code 1 --python build_review_candidates.py -- TYPE MATERIALS OUT
Does not alter registry, 2D, originals or approval. Actual GLBs are reimported for QA renders.
"""
import bpy, math, random, json, sys, hashlib, struct
from pathlib import Path
from mathutils import Vector
args=sys.argv[sys.argv.index('--')+1:]
kind,materials,out=args[0],Path(args[1]).resolve(),Path(args[2]).resolve()
evidence=json.loads((materials/'source-evidence.json').read_text());out.mkdir(parents=True,exist_ok=True)
assert kind in ('ice','vegetation','guardrail')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for k in {'ice':['ice'],'vegetation':['leaf','bark'],'guardrail':['door','stone']}[kind]:
 for v in evidence[k]['maps'].values():
  f=materials/v['file'];assert f.is_file() and sha(f)==v['sha256'],str(f)

def reset():
 bpy.ops.wm.read_factory_settings(use_empty=True)
def plain(name,color,rough=.75,metal=0):
 m=bpy.data.materials.new(name);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF')
 p.inputs['Base Color'].default_value=(*color,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough
 return m,p
def texture(m,source,role,noncolor=False):
 img=bpy.data.images.load(str(materials/evidence[source]['maps'][role]['file']),check_existing=True)
 if noncolor:img.colorspace_settings.name='Non-Color'
 limit={'near':1024,'mid':512,'far':256}[level]
 if max(img.size)>limit:
  factor=limit/max(img.size);img.scale(max(1,round(img.size[0]*factor)),max(1,round(img.size[1]*factor)))
 img.pack();n=m.node_tree.nodes.new('ShaderNodeTexImage');n.image=img;n.interpolation='Linear';return n
def pbr(source,name,normal_strength=.8,metal=None,alpha=False):
 m,p=plain(name,(.4,.4,.4));n=m.node_tree.nodes;l=m.node_tree.links
 col=texture(m,source,'rgba' if alpha else 'color');l.new(col.outputs['Color'],p.inputs['Base Color'])
 if alpha:l.new(col.outputs['Alpha'],p.inputs['Alpha'])
 nor=texture(m,source,'normal',True);nm=n.new('ShaderNodeNormalMap');nm.inputs['Strength'].default_value=normal_strength
 l.new(nor.outputs['Color'],nm.inputs['Color']);l.new(nm.outputs['Normal'],p.inputs['Normal'])
 if 'arm' in evidence[source]['maps']:
  ar=texture(m,source,'arm',True);s=n.new('ShaderNodeSeparateColor');l.new(ar.outputs['Color'],s.inputs['Color']);l.new(s.outputs['Green'],p.inputs['Roughness'])
  if metal is None:l.new(s.outputs['Blue'],p.inputs['Metallic'])
  else:p.inputs['Metallic'].default_value=metal
 else:
  rr=texture(m,source,'roughness',True);l.new(rr.outputs['Color'],p.inputs['Roughness']);p.inputs['Metallic'].default_value=0 if metal is None else metal
 return m,p
def mesh(name,vs,fs,uvs,mat,smooth=True):
 me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs);me.update();o=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(o)
 me.materials.append(mat);layer=me.uv_layers.new(name='UVMap')
 for poly in me.polygons:
  poly.use_smooth=smooth
  for li in poly.loop_indices:layer.data[li].uv=uvs[me.loops[li].vertex_index]
 return o
def cylinder(name,a,b,r1,r2,seg,mat,rect=None):
 a,b=Vector(a),Vector(b);d=b-a
 if d.length<.0001:return
 up=d.normalized();side=up.cross(Vector((0,1,0)))
 if side.length<.01:side=up.cross(Vector((1,0,0)))
 side.normalize();front=side.cross(up).normalized()
 vs=[];uv=[];faces=[]
 for t,r in [(0,r1),(1,r2)]:
  for j in range(seg+1):
   ang=j*math.tau/seg;v=a+d*t+side*(math.cos(ang)*r)+front*(math.sin(ang)*r);vs.append(v)
   u=j/seg
   if rect:x0,y0,x1,y1=rect;uv.append((x0+(x1-x0)*t,y0+(y1-y0)*u))
   else:uv.append((u,t))
 for j in range(seg):faces.append((j,j+1,j+1+seg+1,j+seg+1))
 faces.extend([tuple(reversed(range(seg))),tuple(range(seg+1,2*seg+1))])
 return mesh(name,vs,faces,uv,mat)
def join_by_mat():
 for m in list(bpy.data.materials):
  objs=[o for o in bpy.context.scene.objects if o.type=='MESH' and len(o.data.materials)==1 and o.data.materials[0]==m]
  if not objs:continue
  bpy.ops.object.select_all(action='DESELECT')
  for o in objs:o.select_set(True)
  bpy.context.view_layer.objects.active=objs[0]
  if len(objs)>1:bpy.ops.object.join()
  objs[0].name=m.name

def ice(level):
 n={'near':64,'mid':32,'far':16}[level];m,p=pbr('ice','Ice002 recovered PBR, dielectric frozen surface',.48,0)
 p.inputs['IOR'].default_value=1.31;p.inputs['Coat Weight'].default_value=.27;p.inputs['Coat Roughness'].default_value=.17
 # Same 4.7 m footprint on all LODs; exact coincident border heights, no raised isolated disk.
 vs=[];uv=[];faces=[]
 for j in range(n+1):
  for i in range(n+1):
   u=i/n;v=j/n; edge=math.sin(math.pi*u)*math.sin(math.pi*v)
   z=edge*(.009*math.sin(math.tau*(3*u+1.3*v))+.006*math.sin(math.tau*(1.5*u-2*v)))
   vs.append(((u-.5)*4.7,(v-.5)*4.7,z));uv.append((u,v))
 for j in range(n):
  for i in range(n):
   k=j*(n+1)+i;faces.append((k,k+1,k+n+2,k+n+1))
 mesh('contiguous_ice_tile',vs,faces,uv,m)
 return 4.7

def vegetation(level):
 # Recovered source leaf silhouettes. Curved polygonal leaves follow the silhouette, not a flat rectangle.
 lmat,p=pbr('leaf','CC0 LeafSet030 oak photographed curved leaves',.6,0,alpha=True)
 if hasattr(lmat,'surface_render_method'):lmat.surface_render_method='DITHERED'
 bark,_=pbr('bark','Poly Haven island_tree_01 branch texture (capture unverified)',.65,0)
 img=bpy.data.images.load(str(materials/evidence['leaf']['maps']['opacity']['file']),check_existing=True)
 width,height=img.size; pix=img.pixels[:]
 regions=evidence['leaf']['regions']; rng=random.Random(197117)
 nrows={'near':7,'mid':4,'far':3}[level];cross={'near':2,'mid':1,'far':1}[level];count={'near':9,'mid':6,'far':4}[level]
 seg={'near':8,'mid':6,'far':5}[level];scale={'near':1.0,'mid':1.20,'far':1.48}[level]
 # Sample the actual opaque silhouette along each longitudinal strip rather than drawing a rectangle.
 outlines=[]
 for r in regions:
  x0,y0,x1,y1=r['pixelBounds'];bounds=[]
  for i in range(nrows+1):
   xx=round(x0+(x1-x0-1)*i/nrows)
   ys=[yy for yy in range(y0,y1) if pix[((height-1-yy)*width+xx)*4]>.40]
   if not ys:lo=hi=(y0+y1)/2
   else:lo,hi=min(ys),max(ys)
   bounds.append((xx,lo,hi))
  outlines.append((r,bounds))
 def leaf(pos,angle,length,reg_index,tilt):
  reg,outline=outlines[reg_index];x0,y0,x1,y1=reg['pixelBounds'];cx=(x0+x1)/2;cy=(y0+y1)/2
  direction=Vector((math.cos(angle),math.sin(angle),tilt)).normalized();across=Vector((-math.sin(angle),math.cos(angle),0));up=direction.cross(across)
  vs=[];uv=[];faces=[]
  for ii,(xx,lo,hi) in enumerate(outline):
   t=ii/nrows
   for jj in range(cross+1):
    q=jj/cross;yy=lo+(hi-lo)*q;w=(yy-cy)/(x1-x0)*length
    z=math.sin(math.pi*t)*length*.115+(1-abs(2*q-1))*length*.037
    v=pos+direction*((t-.18)*length)+across*w+up*z
    vs.append(v);uv.append((xx/width,1-yy/height))
  for ii in range(nrows):
   for jj in range(cross):
    k=ii*(cross+1)+jj;faces.append((k,k+cross+1,k+cross+2,k+1))
  return vs,faces,uv
 allv=[];allf=[];allu=[]
 base=Vector((0,0,.015))
 for b in range(12):
  ang=b*2.3999632297+.13;spread=.42+.10*math.sin(b*2.8);h=.64+.36*(.5+.5*math.sin(b*1.57))
  tip=Vector((spread*math.cos(ang),spread*math.sin(ang),h)); elbow=tip*.55+Vector((0,0,.045))
  cylinder('branch',base,elbow,.023,.010,seg,bark);cylinder('branch',elbow,tip,.010,.003,seg,bark)
  for k in range(3):
   t=.52+k*.225;center=elbow.lerp(tip,t)
   sideang=ang+(.95 if k%2 else -.95)
   cluster=center+Vector((.115*math.cos(sideang),.115*math.sin(sideang),.065))
   if level!='far':cylinder('twig',center,cluster,.0045,.0018,seg,bark)
   for j in range(count):
    # All LODs preserve every cluster, reducing only per-cluster leaf count.
    a=j*2.3999632297+ang+k*.7;off=Vector((math.cos(a)*(.06+.075*(j%3)/2),math.sin(a)*(.06+.075*(j%3)/2),.085*math.sin(j*1.7)))
    length=(.112+.022*math.sin((b*17+k*7+j)*1.37))*scale
    vs,fs,uvs=leaf(cluster+off,a,length,(b*7+k*3+j)%len(outlines),.32*math.sin(j*1.2+k))
    offset=len(allv);allv.extend(vs);allu.extend(uvs);allf.extend(tuple(offset+i for i in f) for f in fs)
 mesh('three_dimensional_oak_leaf_surfaces',allv,allf,allu,lmat)
 join_by_mat()
 return 1.45
POINTS=[Vector(p) for p in [(-4,0,0),(-2,.25,.05),(0,.8,.25),(2,1.55,.6),(4,2.65,.9)]]
def door_uv(rect):x,y,X,Y=rect;return x/1024,1-Y/1024,X/1024,1-y/1024
WOOD=door_uv((350,121,615,158));IRON=door_uv((969,15,984,190))
def timber(a,b,mat,rad,bevel,rect):
 a,b=Vector(a),Vector(b);d=b-a;mid=(a+b)*.5
 bpy.ops.mesh.primitive_cube_add(size=1,location=mid);o=bpy.context.object
 o.dimensions=(rad*2,rad*2,d.length+.025);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 # Align wooden photographed grain along the actual beam axis.
 for poly in o.data.polygons:
  for li in poly.loop_indices:
   v=o.data.vertices[o.data.loops[li].vertex_index].co
   t=max(0,min(1,v.z/(d.length+.025)+.5));q=(v.x if abs(poly.normal.y)>.5 else v.y)/(2*rad)+.5
   x0,y0,x1,y1=rect;o.data.uv_layers.active.data[li].uv=(x0+(x1-x0)*t,y0+(y1-y0)*q)
 o.rotation_euler=d.to_track_quat('Z','Y').to_euler();o.data.materials.append(mat)
 if bevel:
  mod=o.modifiers.new('weathered edges','BEVEL');mod.width=.012 if rad>.08 else .008;mod.segments=bevel
  bpy.context.view_layer.objects.active=o;bpy.ops.object.modifier_apply(modifier=mod.name)
 return o
def guardrail(level):
 # Existing source atlas: verified source bytes, capture-method not established. Metal is not called photogrammetry.
 wood,_=pbr('door','Castle door timber atlas UV region',.7,0)
 iron,_=pbr('door','Castle door iron atlas UV region',.65,None)
 stone,_=pbr('stone','Rock051 recovered stone PBR',.8,0)
 bevel={'near':2,'mid':1,'far':0}[level];seg={'near':12,'mid':8,'far':6}[level]
 for i,(a,b) in enumerate(zip(POINTS,POINTS[1:])):
  for h in (.53,.99):timber(a+Vector((0,0,h)),b+Vector((0,0,h)),wood,.059,bevel,WOOD)
 for i,p in enumerate(POINTS):
  # Footing intersects design ground at grade; post is buried within stone, not suspended.
  cylinder('stone plinth buried',p+Vector((0,0,-.22)),p+Vector((0,0,.115)),.20,.155,seg,stone)
  timber(p+Vector((0,0,.025)),p+Vector((0,0,1.10)),wood,.086,bevel,WOOD)
  cylinder('metal cap',p+Vector((0,0,1.085)),p+Vector((0,0,1.145)),.105,.086,seg,iron,IRON)
  tan=(POINTS[min(i+1,len(POINTS)-1)]-POINTS[max(i-1,0)]);tan.z=0;tan.normalize();side=Vector((tan.y,-tan.x,0))
  for h in (.53,.99):
   if level!='far':
    for sg in (-1,1):
     a=p+Vector((0,0,h))+side*(.09*sg);b=a+side*(.023*sg)
     cylinder('tangent aligned iron fastener',a,b,.026,.023,6,iron,IRON)
 join_by_mat()
 return 9.0
def sha_glb(path):
 b=path.read_bytes();n=struct.unpack_from('<I',b,12)[0];j=json.loads(b[20:20+n]);assert b[:4]==b'glTF' and struct.unpack_from('<I',b,8)[0]==len(b)
 t=sum(j['accessors'][pr['indices']]['count']//3 if 'indices'in pr else j['accessors'][pr['attributes']['POSITION']]['count']//3 for m in j['meshes'] for pr in m['primitives'] if pr.get('mode',4)==4)
 return {'file':path.name,'bytes':len(b),'sha256':sha(path),'triangles':t,'images':len(j.get('images',[])),'materials':len(j.get('materials',[])),'meshes':len(j.get('meshes',[]))}
def render(path,level,view='front'):
 reset();bpy.ops.import_scene.gltf(filepath=str(path))
 scene=bpy.context.scene;ground,_=plain('DIAGNOSTIC ONLY neutral ground',(.18,.20,.16),.93)
 if kind=='guardrail':
  # Grade follows the exact guardrail source polyline and continues laterally; not a game-map placement.
  vs=[];uv=[];fs=[]
  for p in POINTS:
   for y in (-3,3):vs.append((p.x,p.y+y,p.z-.006));uv.append((p.x,y))
  for i in range(len(POINTS)-1):k=i*2;fs.append((k,k+2,k+3,k+1))
  mesh('diagnostic sloped roadside strip',vs,fs,uv,ground)
  target=Vector((0,.95,.55));cam=(8,-10,5.6) if view=='front' else (-8,8,5.8);ortho=11.3
 elif kind=='ice':
  # four reimported copies only for diagnostic seam check, never stored as 2D or 3D layout.
  if view=='seam':
   obj=[o for o in scene.objects if o.type=='MESH'][0]
   for x,y in [(4.7,0),(0,4.7),(4.7,4.7)]:
    cp=obj.copy();cp.data=obj.data;scene.collection.objects.link(cp);cp.location+=Vector((x,y,0))
   target=Vector((2.35,2.35,0));cam=(9,-7,10);ortho=12
  else:target=Vector((0,0,0));cam=(5,-6,3.2);ortho=6.2
  bpy.ops.mesh.primitive_plane_add(size=30,location=(0,0,-.022));bpy.context.object.data.materials.append(ground)
 else:
  bpy.ops.mesh.primitive_plane_add(size=10,location=(0,0,0));bpy.context.object.data.materials.append(ground)
  target=Vector((0,0,.53));cam=(2.4,-3.4,1.9) if view=='front' else (-2.6,3.1,1.9);ortho=1.7
 bpy.ops.object.camera_add(location=cam);camera=bpy.context.object;camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.type='ORTHO';camera.data.ortho_scale=ortho;scene.camera=camera
 scene.world=bpy.data.worlds.new('soft blue sky');scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.64,.72,.88,1);scene.world.node_tree.nodes['Background'].inputs[1].default_value=.32
 bpy.ops.object.light_add(type='SUN',location=(4,-3,8));sun=bpy.context.object;sun.rotation_euler=(.46,-.48,-.42);sun.data.energy=2.25;sun.data.angle=.15
 bpy.ops.object.light_add(type='AREA',location=(-3,4,6));light=bpy.context.object;light.rotation_euler=(target-light.location).to_track_quat('-Z','Y').to_euler();light.data.energy=375 if kind!='vegetation' else 125;light.data.shape='DISK';light.data.size=5
 scene.render.engine='CYCLES';scene.cycles.samples=32;scene.cycles.use_denoising=False;scene.render.resolution_x=640;scene.render.resolution_y=480;scene.render.resolution_percentage=100
 scene.view_settings.view_transform='AgX';scene.render.image_settings.file_format='JPEG';scene.render.image_settings.quality=92;scene.render.filepath=str(out/(level+'-'+view+'.jpg'))
 bpy.ops.render.render(write_still=True);return {'file':Path(scene.render.filepath).name,'sha256':sha(Path(scene.render.filepath))}
build={'ice':ice,'vegetation':vegetation,'guardrail':guardrail}[kind]
rows=[]
for level in ('near','mid','far'):
 reset();build(level);p=out/(level+'.glb')
 bpy.ops.export_scene.gltf(filepath=str(p),export_format='GLB',export_image_format='AUTO',export_apply=True)
 row=sha_glb(p);row['level']=level;row['renders']=[render(p,level)]
 if level=='near':row['renders'].append(render(p,level,'seam' if kind=='ice' else 'rear'))
 rows.append(row)
assert rows[0]['triangles']>rows[1]['triangles']>rows[2]['triangles']>0,rows
(out/'review.json').write_text(json.dumps({'kind':kind,'approved':False,'placementAllowed':False,'publicationAllowed':False,'manualVisualReviewRequired':True,'devicePerformanceVerified':False,'sources':{k:evidence[k]['source'] for k in {'ice':['ice'],'vegetation':['leaf','bark'],'guardrail':['door','stone']}[kind]},'lod':rows},ensure_ascii=False,indent=2))
print('UNAPPROVED_REVIEW_COMPLETE',kind,[(r['level'],r['triangles'],r['bytes']) for r in rows],flush=True)
