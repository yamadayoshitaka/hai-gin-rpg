"""Isolated photo-input GLBs. Ice is the single final attempt, not an approval.
Autumn broadleaf and guardrail are separate unregistered research candidates.
No registry, canonical map, or frozen assets are modified.
"""
import argparse,hashlib,json,math,random,sys
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
p=argparse.ArgumentParser();p.add_argument('--group',choices=['ice','vegetation','roadside'],required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
a.out.mkdir(parents=True,exist_ok=True)
sys.argv=sys.argv[:sys.argv.index('--')+1]+['--sources',str(a.source),'--output',str(a.out),'--keys','__isolated_import_only__','--render-size','400','--samples','48']
import build_nature_blender as base
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
q=json.loads((a.source/'qualification.json').read_text());assert q['group']==a.group and q['visualApproved'] is False and q['registryMutation'] is False
for row in q.get('photos',[]): assert sha(a.source/row['file'])==row['sha256']
for row in q.get('maps',{}).values():assert sha(a.source/row['file'])==row['sha256']
for row in q.get('sources',[]):
 for item in [*row['images'].values(),*(v for x in row['lodImages'].values() for v in x.values())]:assert sha(a.source/row['asset']/item['file'])==item['sha256']
def photo(asset,lod):return base.photo(a.source/asset/'lod'/lod,asset)
def plain(name,c,r,m=0):
 mat,b=base.principled(name,c,r);b.inputs['Metallic'].default_value=m;return mat
def mesh(name,vs,fs,uv,mat,smooth=True):return base.mesh(name,vs,fs,uv,mat,smooth)
def tube_append(V,F,U,points,radii,sides):
 off=len(V);dist=0.
 for i,pos in enumerate(points):
  if i:dist+=(pos-points[i-1]).length
  axis=(points[min(i+1,len(points)-1)]-points[max(0,i-1)]).normalized()
  side=axis.cross(Vector((0,1,0)))
  if side.length<.001:side=axis.cross(Vector((1,0,0)))
  side.normalize();up=axis.cross(side)
  for j in range(sides+1):
   t=j/sides;ang=math.tau*t;V.append(tuple(pos+radii[i]*(math.cos(ang)*side+math.sin(ang)*up)));U.append((t,dist*.8))
 for i in range(len(points)-1):
  for j in range(sides):
   k=off+i*(sides+1)+j;F.append((k,k+1,k+sides+2,k+sides+1))
def ice(lod,n):
 m,b=base.principled('SolidBaikalIce_PhotoDerived',(.2,.4,.5),.3)
 b.inputs['IOR'].default_value=1.31;b.inputs['Coat Weight'].default_value=.37;b.inputs['Coat Roughness'].default_value=.12
 for k,file in [('color','tile-color.png'),('normal','normal-hypothesis.png'),('roughness','roughness-hypothesis.png')]:
  img=bpy.data.images.load(str(a.source/file),check_existing=True)
  if k!='color':img.colorspace_settings.name='Non-Color'
  res={'near':1024,'mid':512,'far':256}[lod];img.scale(res,res);img.pack()
  node=m.node_tree.nodes.new('ShaderNodeTexImage');node.image=img
  if k=='normal':
   nn=m.node_tree.nodes.new('ShaderNodeNormalMap');nn.inputs['Strength'].default_value=.65;m.node_tree.links.new(node.outputs['Color'],nn.inputs['Color']);m.node_tree.links.new(nn.outputs['Normal'],b.inputs['Normal'])
  else:m.node_tree.links.new(node.outputs['Color'],b.inputs['Base Color' if k=='color' else 'Roughness'])
 mask=bpy.data.images.load(str(a.source/'crack-mask.png'),check_existing=True);mask.colorspace_settings.name='Non-Color';w,h=mask.size;pix=np.empty(w*h*4,dtype=np.float32);mask.pixels.foreach_get(pix);arr=pix[0::4].reshape(h,w)
 def point(u,v):
  edge=min(1,8*min(u,v,1-u,1-v));edge=edge*edge*(3-2*edge)
  z=.055*(float(arr[round(v*(h-1)),round(u*(w-1))])-.35)*edge
  return ((u-.5)*4,(v-.5)*4,z)
 base.grid('PhotogrammetricRelief_PhotoDerivedNotMeasured',n,point,m,1)
 # Consistent solid 16cm ice section: outer top edges z=0 at every LOD.
 side=plain('SolidIceSection',(.12,.27,.34),.27);bs=side.node_tree.nodes.get('Principled BSDF');bs.inputs['IOR'].default_value=1.31
 pts=[(-2,-2),(2,-2),(2,2),(-2,2)];vs=[];uv=[];fs=[]
 for i,(x,y) in enumerate(pts):
  xx,yy=pts[(i+1)%4];k=len(vs);vs.extend([(x,y,0),(xx,yy,0),(xx,yy,-.16),(x,y,-.16)]);uv.extend([(0,0),(1,0),(1,1),(0,1)]);fs.append((k,k+1,k+2,k+3))
 mesh('SolidIceThickness',vs,fs,uv,side,False)
def vegetation(lod,n):
 bark=photo('Bark005',lod);leaf=photo('LeafSet030',lod);regions=base.photo_alpha_atlas(leaf,a.source/'LeafSet030'/'lod'/lod)
 V=[];F=[];U=[];lv=[];lf=[];lu=[];sides={'near':10,'mid':6,'far':4}[lod];rows={'near':3,'mid':3,'far':2}[lod];cols={'near':3,'mid':2,'far':2}[lod];count={'near':13,'mid':7,'far':3}[lod]
 trunk=[Vector((.12*math.sin(t*1.8),.08*math.sin(t*2.5),t)) for t in np.linspace(0,7.4,13)];tube_append(V,F,U,trunk,[.31*(1-i/13)**1.1+.025 for i in range(13)],sides)
 for k in range(30):
  rng=random.Random(12871+k*171);z=2.35+4.6*(k/29);ang=k*2.399963+rng.uniform(-.35,.35);span=3.0*math.sin(math.pi*(.18+.78*k/29))**.6*rng.uniform(.75,1.13);d=Vector((math.cos(ang),math.sin(ang),0));origin=Vector((.12*math.sin(z*1.8),.08*math.sin(z*2.5),z));tip=origin+d*span+Vector((0,0,.65+rng.uniform(.2,.8)));mid=origin.lerp(tip,.47)+Vector((0,0,-.13));rad=.108*(1-.7*k/29);tube_append(V,F,U,[origin,mid,tip],[rad,rad*.57,.012],sides)
  for j in range(6):
   rr=random.Random(99731+k*61+j*37);t=.30+.65*(j/5);p0=mid.lerp(tip,t);theta=ang+(-1)**j*rr.uniform(.6,1.6);direction=Vector((math.cos(theta),math.sin(theta),rr.uniform(.3,.85))).normalized();p1=p0+direction*rr.uniform(.45,.85);tube_append(V,F,U,[p0,p1],[.018,.003],max(4,sides//2))
   for i in range(count):
    r=random.Random(98117+k*997+j*61+i);center=p0.lerp(p1,.12+.83*(i+.5)/13)+Vector((r.uniform(-.13,.13),r.uniform(-.13,.13),r.uniform(-.09,.09)));theta2=theta+(-1)**i*r.uniform(.5,1.8);axis=Vector((math.cos(theta2),math.sin(theta2),r.uniform(-.6,.55))).normalized();right=axis.cross(Vector((0,0,1))).normalized();normal=right.cross(axis).normalized();length=r.uniform(.13,.22)*(1.25 if lod=='far' else 1);u0,v0,u1,v1,aspect=regions[r.randrange(len(regions))];width=length/max(.9,min(2.6,aspect));off=len(lv)
    for iy in range(rows):
     x=iy/(rows-1)
     for ix in range(cols):
      y=ix/(cols-1);q=(y-.5)*2;lv.append(tuple(center+axis*length*(x-.5)+right*width*q*.5+normal*(.016*math.sin(math.pi*x)-.009*q*q)));lu.append((u0+(u1-u0)*x,v0+(v1-v0)*y))
    for iy in range(rows-1):
     for ix in range(cols-1):
      a0=off+iy*cols+ix;lf.append((a0,a0+1,a0+cols+1,a0+cols))
 mesh('OakTaperedTrunkAndBranchHierarchy',V,F,U,bark);mesh('IndividualCurvedPhotoOakLeafMeshes',lv,lf,lu,leaf)
def roadside(lod,n):
 wood=photo('Wood080',lod);stone=photo('Rock051',lod);iron=plain('IronPhysicalHypothesis_NoPhoto',(.19,.19,.18),.48,.8)
 pts=[Vector((x,.045*x*x+.18*x,.06*x+.016*x*x)) for x in [-4,-2,0,2,4]]
 # Shared mitered continuous rail corners, UV along actual cumulative distance.
 for h in (.56,1.02):
  V=[];F=[];U=[];dist=0
  for i,p0 in enumerate(pts):
   if i:dist+=(p0-pts[i-1]).length
   before=(p0-pts[max(0,i-1)]).normalized() if i else (pts[1]-pts[0]).normalized();after=(pts[min(len(pts)-1,i+1)]-p0).normalized() if i<len(pts)-1 else before
   side=Vector((-before.y,before.x,0)).normalized()+Vector((-after.y,after.x,0)).normalized();side.normalize()
   for j,(w,z) in enumerate([(-.075,-.07),(.075,-.07),(.075,.07),(-.075,.07),(-.075,-.07)]):V.append(tuple(p0+side*w+Vector((0,0,h+z))));U.append((j/4,dist*.7))
  for i in range(len(pts)-1):
   for j in range(4):k=i*5+j;F.append((k,k+1,k+6,k+5))
  mesh('ContinuousMiterRail',V,F,U,wood,False)
 def cube(name,p,dim,mat,bevel):
  bpy.ops.mesh.primitive_cube_add(size=1,location=p);o=bpy.context.object;o.name=name;o.dimensions=dim;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mat)
  if bevel:
   b=o.modifiers.new('WornEdges','BEVEL');b.width=bevel;b.segments=2 if lod=='near' else 1
   o.modifiers.new('WeightedNormals','WEIGHTED_NORMAL')
 for i,p0 in enumerate(pts):
  cube('WeatheredTimberPost',p0+Vector((0,0,.62)),(.20,.20,1.15),wood,.018 if lod!='far' else 0)
  cube('StoneFooting',p0+Vector((0,0,.07)),(.34,.32,.23),stone,.035 if lod!='far' else 0)
  cube('IronPostCap',p0+Vector((0,0,1.22)),(.23,.23,.055),iron,.007 if lod=='near' else 0)
  if lod!='far':
   for height in (.56,1.02):
    tangent=pts[min(i+1,4)]-pts[max(0,i-1)];side=Vector((-tangent.y,tangent.x,0)).normalized()
    bpy.ops.mesh.primitive_cylinder_add(vertices=6,radius=.026,depth=.02,location=p0+side*.115+Vector((0,0,height)));o=bpy.context.object;o.name='AlignedHexFastener';o.rotation_euler=side.to_track_quat('Z','Y').to_euler();o.data.materials.append(iron)
models=[]
for lod,n in [('near',96),('mid',40),('far',16)]:
 bpy.ops.wm.read_factory_settings(use_empty=True)
 globals()[a.group](lod,n)
 objs=[o for o in bpy.context.scene.objects if o.type=='MESH'];assert objs
 bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();tris=0
 for o in objs:
  ob=o.evaluated_get(dg);me=ob.to_mesh();me.calc_loop_triangles();tris+=len(me.loop_triangles);ob.to_mesh_clear()
 f=a.out/(lod+'.glb');bpy.ops.export_scene.gltf(filepath=str(f),export_format='GLB',export_yup=True,export_apply=True,export_texcoords=True,export_normals=True,export_tangents=True)
 models.append({'level':lod,'file':f.name,'sha256':sha(f),'bytes':f.stat().st_size,'triangles':tris})
 bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(f));base.render(a.out/(lod+'.png'),[o for o in bpy.context.scene.objects if o.type=='MESH'],extra_views=lod=='near')
meta={'group':a.group,'attemptCycle':5 if a.group=='ice' else None,'sourceQualification':q,'models':models,'visualApproved':False,'approved':False,'registryMutation':False,'placementAllowed':False,'publicationAllowed':False,'reviewEvidence':{v:sha(a.out/(v+'.png')) for v in ['near','mid','far','near-opposite','near-detail']}}
(a.out/'candidate.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n')
