#!/usr/bin/env python3
"""Generate isolated UNAPPROVED 3D field prototypes; never edit the canonical registry.
Geometry-only review candidates: not photographic PBR and not production-ready.
"""
import argparse,json,math,struct,hashlib,mimetypes
from pathlib import Path

SPECS={
 "broadleaf_tree":("広葉樹", "nature/tree", 5.5),
 "conifer_tree":("針葉樹", "nature/tree", 6.8),
 "shrub":("低木", "nature/vegetation", 1.6),
 "boulder":("巨岩", "nature/rock", 2.3),
 "fallen_log":("倒木", "nature/wood", 3.6),
}
COLORS={"bark":[.25,.14,.08,1],"leaves":[.16,.32,.12,1],"rock":[.38,.37,.34,1]}

def build(name,path,texture_root=None,texture_manifest=None,lod="near"):
 verts=[];normals=[];uvs=[];indices=[];parts=[]
 def mesh(pts,faces,material):
  start=len(verts)//3
  verts.extend(v for p in pts for v in p)
  uvs.extend(coord for x,y,z in pts for coord in (x*.25+.5,z*.25+.5))
  first=len(indices)
  local_normals=[[0.,0.,0.] for _ in pts]
  for face in faces:
   a,b,c=(pts[k] for k in face)
   u=[b[k]-a[k] for k in range(3)];v=[c[k]-a[k] for k in range(3)]
   cross=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]]
   for k in face:
    for axis in range(3):local_normals[k][axis]+=cross[axis]
  for vec in local_normals:
   length=math.sqrt(sum(x*x for x in vec)) or 1.
   normals.extend(x/length for x in vec)
  indices.extend(start+i for face in faces for i in face)
  parts.append((first,len(indices)-first,material))
 def cylinder(radius,height,y=0,axis="y",sides=10,material="bark"):
  pts=[]
  for h in (0,height):
   for i in range(sides):
    t=2*math.pi*i/sides
    if axis=="y":pts.append((radius*math.cos(t),y+h,radius*math.sin(t)))
    else:pts.append((h-height/2,y+radius*math.cos(t),radius*math.sin(t)))
  faces=[]
  for i in range(sides):
   j=(i+1)%sides;faces.extend(((i,j,sides+j),(i,sides+j,sides+i)))
  mesh(pts,faces,material)
 def crown(radius,y,height,material="leaves",sides=12,x=0,z=0):
  pts=[(0,y+height,0)]
  for j in range(1,4):
   phi=math.pi*j/4
   for i in range(sides):
    t=2*math.pi*i/sides
    rough=1+.08*math.sin(i*4.7+j*3.2)
    pts.append((radius*math.sin(phi)*math.cos(t)*rough,y+height*math.cos(phi),radius*math.sin(phi)*math.sin(t)*rough))
  pts.append((0,y-height,0));faces=[]
  for i in range(sides):faces.append((0,1+i,1+(i+1)%sides))
  for j in range(2):
   a=1+j*sides;b=a+sides
   for i in range(sides):
    k=(i+1)%sides;faces.extend(((a+i,b+i,a+k),(a+k,b+i,b+k)))
  end=len(pts)-1;last=1+2*sides
  for i in range(sides):faces.append((last+i,end,last+(i+1)%sides))
  mesh([(px+x,py,pz+z) for px,py,pz in pts],faces,material)
 if lod not in ("near","mid","far"):raise ValueError("invalid LOD")
 if name=="broadleaf_tree":
  cylinder(.22,3.1,sides={"near":12,"mid":8,"far":6}[lod]);crown(1.45,3.85,1.55,sides={"near":16,"mid":10,"far":6}[lod])
  if lod in ("near","mid"):
   crown(1.05,3.35,1.05,sides={"near":12,"mid":8}[lod],x=-.9,z=.45)
  if lod=="near":
   crown(.95,3.55,1.1,sides=12,x=.85,z=-.55)
   crown(.72,4.5,.8,sides=10,x=.35,z=.65)
 elif name=="conifer_tree":
  cylinder(.2,5.4,sides={"near":12,"mid":8,"far":6}[lod])
  # Offset and overlap branch whorls instead of a symmetric stack of spheres.
  tiers=[(2.0,1.55),(2.75,1.4),(3.5,1.15),(4.2,.92),(4.85,.67),(5.35,.43)]
  if lod=="mid":tiers=tiers[::2]
  if lod=="far":tiers=tiers[::3]
  for i,(y,r) in enumerate(tiers):
   offset=.14*math.sin(i*2.35) if lod!="far" else 0
   crown(r,y,.88 if lod=="near" else 1.02,sides={"near":14,"mid":10,"far":6}[lod],x=offset,z=-offset*.65)
 elif name=="shrub":
  cylinder(.09,.45,sides={"near":10,"mid":8,"far":6}[lod]);crown(.72,.85,.62,sides={"near":14,"mid":10,"far":6}[lod])
  if lod in ("near","mid"):
   crown(.5,.66,.43,sides={"near":10,"mid":8}[lod],x=-.43,z=.24)
  if lod=="near":
   crown(.48,.7,.46,sides=10,x=.39,z=-.27)
 elif name=="boulder":
  # Uneven rock silhouette: deterministic, bounded displacement, fewer faces at distance.
  sides={"near":20,"mid":12,"far":6}[lod]
  rings={"near":5,"mid":4,"far":3}[lod]
  pts=[(0,2.15,0)]
  for j in range(1,rings+1):
   phi=math.pi*j/(rings+1)
   for i in range(sides):
    t=2*math.pi*i/sides
    noise=.13*math.sin(i*2.41+j*1.71)+.08*math.cos(i*4.13-j*2.03)
    r=1.1*(1+noise)
    pts.append((r*math.sin(phi)*math.cos(t),1.05+1.05*math.cos(phi)+.06*math.sin(i*3+j),.85*r*math.sin(phi)*math.sin(t)))
  pts.append((0,0,0))
  faces=[]
  for i in range(sides):faces.append((0,1+i,1+(i+1)%sides))
  for j in range(rings-1):
   a=1+j*sides;b=a+sides
   for i in range(sides):
    k=(i+1)%sides
    faces.extend(((a+i,b+i,a+k),(a+k,b+i,b+k)))
  end=len(pts)-1;last=1+(rings-1)*sides
  for i in range(sides):faces.append((last+i,end,last+(i+1)%sides))
  mesh(pts,faces,"rock")
 elif name=="fallen_log":
  # Tapered fallen trunk with slight deterministic bends and closed end caps.
  sides={"near":16,"mid":10,"far":6}[lod]
  sections={"near":6,"mid":4,"far":2}[lod]
  pts=[]
  for j in range(sections+1):
   t=j/sections
   radius=.38*(1-.34*t)*(1+.035*math.sin(j*2.4))
   x=-1.8+3.6*t
   cy=.42+.055*math.sin(t*math.pi*1.6)
   cz=.075*math.sin(t*math.pi)
   for i in range(sides):
    angle=2*math.pi*i/sides
    pts.append((x,cy+radius*math.cos(angle),cz+radius*math.sin(angle)))
  faces=[]
  for j in range(sections):
   a=j*sides;b=(j+1)*sides
   for i in range(sides):
    k=(i+1)%sides
    faces.extend(((a+i,a+k,b+i),(a+k,b+k,b+i)))
  pts.extend(((-1.8,.42,0),(1.8,.42+.055*math.sin(math.pi*1.6),0)))
  left=len(pts)-2;right=len(pts)-1
  for i in range(sides):
   k=(i+1)%sides
   faces.append((left,k,i))
   end=sections*sides
   faces.append((right,end+i,end+k))
  mesh(pts,faces,"bark")
 else:raise ValueError(name)
 vb=struct.pack("<"+"f"*len(verts),*verts)
 nb=struct.pack("<"+"f"*len(normals),*normals)
 ub=struct.pack("<"+"f"*len(uvs),*uvs)
 ib=struct.pack("<"+"I"*len(indices),*indices)
 blob=vb+nb+ub+ib
 views=[{"buffer":0,"byteOffset":0,"byteLength":len(vb),"target":34962},{"buffer":0,"byteOffset":len(vb),"byteLength":len(nb),"target":34962},{"buffer":0,"byteOffset":len(vb)+len(nb),"byteLength":len(ub),"target":34962},{"buffer":0,"byteOffset":len(vb)+len(nb)+len(ub),"byteLength":len(ib),"target":34963}]
 n=len(verts)//3
 acc=[{"bufferView":0,"componentType":5126,"count":n,"type":"VEC3","min":[min(verts[i::3]) for i in range(3)],"max":[max(verts[i::3]) for i in range(3)]},{"bufferView":1,"componentType":5126,"count":n,"type":"VEC3"},{"bufferView":2,"componentType":5126,"count":n,"type":"VEC2"}]
 primitives=[]
 for first,count,mat in parts:
  acc.append({"bufferView":3,"byteOffset":first*4,"componentType":5125,"count":count,"type":"SCALAR"})
  primitives.append({"attributes":{"POSITION":0,"NORMAL":1,"TEXCOORD_0":2},"indices":len(acc)-1,"material":list(COLORS).index(mat),"mode":4})
 doc={"asset":{"version":"2.0","generator":"DEV2 unapproved geometry prototype"},"scene":0,"scenes":[{"nodes":[0]}],"nodes":[{"mesh":0}],"meshes":[{"primitives":primitives}],"materials":[{"pbrMetallicRoughness":{"baseColorFactor":c,"metallicFactor":0,"roughnessFactor":1},"doubleSided":True} for c in COLORS.values()],"buffers":[{"byteLength":len(blob)}],"bufferViews":views,"accessors":acc}
 if texture_root is not None:
  assert texture_manifest is not None
  for mat_name,entry in texture_manifest.get("materials",{}).items():
   if mat_name not in COLORS:raise ValueError("unknown material: "+mat_name)
   mat=doc["materials"][list(COLORS).index(mat_name)]
   for role in ("baseColor","normal","metallicRoughness"):
    relative=entry.get(role)
    if not relative:continue
    source=(texture_root/relative).resolve()
    if not source.is_relative_to(texture_root.resolve()) or not source.is_file():raise ValueError("invalid texture path")
    data=source.read_bytes()
    digest=hashlib.sha256(data).hexdigest()
    expected=entry.get("sha256") if role=="baseColor" else entry.get(role+"Sha256")
    if digest!=expected:raise ValueError("texture checksum mismatch")
    mime=mimetypes.guess_type(str(source))[0]
    if mime not in ("image/jpeg","image/png"):raise ValueError("unsupported texture format")
    if mime=="image/png":
     if len(data)<24 or data[:8]!=b"\\x89PNG\\r\\n\\x1a\\n" or data[12:16]!=b"IHDR":raise ValueError("invalid PNG texture header")
     width,height=struct.unpack_from(">II",data,16)
    else:
     if len(data)<4 or data[:3]!=b"\\xff\\xd8\\xff" or data[-2:]!=b"\\xff\\xd9":raise ValueError("invalid JPEG texture header")
     width=height=1  # JPEG dimensions require marker parsing; not inferred here.
    if not width or not height or width>8192 or height>8192:raise ValueError("texture dimensions out of range")
    blob+=bytes([0])*((-len(blob))%4)
    offset=len(blob);blob+=data
    doc["bufferViews"].append({"buffer":0,"byteOffset":offset,"byteLength":len(data)})
    doc.setdefault("images",[]).append({"bufferView":len(doc["bufferViews"])-1,"mimeType":mime})
    doc.setdefault("textures",[]).append({"source":len(doc["images"])-1})
    texture_index=len(doc["textures"])-1
    if role=="baseColor":
     mat["pbrMetallicRoughness"]["baseColorTexture"]={"index":texture_index}
     # glTF multiplies sampled color by baseColorFactor; do not darken photos.
     mat["pbrMetallicRoughness"]["baseColorFactor"]=[1,1,1,1]
    elif role=="normal":mat["normalTexture"]={"index":texture_index}
    else:
     # glTF 2.0 requires roughness in G and metallic in B; input must be packed.
     mat["pbrMetallicRoughness"]["metallicRoughnessTexture"]={"index":texture_index}
     mat["pbrMetallicRoughness"]["metallicFactor"]=0
  doc["buffers"][0]["byteLength"]=len(blob)
 js=json.dumps(doc,separators=(",",":")).encode()
 js+=b" "*((-len(js))%4);blob+=bytes([0])*((-len(blob))%4)
 size=12+8+len(js)+8+len(blob)
 path.write_bytes(struct.pack("<4sII",b"glTF",2,size)+struct.pack("<I4s",len(js),b"JSON")+js+struct.pack("<I4s",len(blob),bytes([66,73,78,0]))+blob)
 return {"candidateKey":name,"lod":lod,"label":SPECS[name][0],"category":SPECS[name][1],"glb":path.name,"status":"candidate","approved":False,"quality":"vertex normals; optional verified photographic baseColor; LOD, collision and visual review pending","vertexCount":n,"triangleCount":len(indices)//3}

def main():
 p=argparse.ArgumentParser();p.add_argument("out",type=Path);p.add_argument("--texture-root",type=Path);p.add_argument("--texture-manifest",type=Path);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 if bool(a.texture_root)!=bool(a.texture_manifest):p.error("texture root and manifest must be supplied together")
 manifest=json.loads(a.texture_manifest.read_text()) if a.texture_manifest else None
 if manifest and (manifest.get("license") not in ("CC0-1.0","CC-BY-4.0") or not manifest.get("sourceUrl")):p.error("texture provenance and license required")
 rows=[build(name,a.out/(name+".glb"),a.texture_root,manifest) for name in SPECS]
 lods={name:{"near":next(x for x in rows if x["candidateKey"]==name)} for name in SPECS}
 for lod in ("mid","far"):
  for name in SPECS:
   row=build(name,a.out/(name+"_"+lod+".glb"),a.texture_root,manifest,lod=lod)
   lods[name][lod]=row
 for name in SPECS:
  lods[name]={level:{"glb":row["glb"],"triangleCount":row["triangleCount"]} for level,row in lods[name].items()}
 (a.out/"manifest.json").write_text(json.dumps({"schemaVersion":1,"source":"isolated-review-only","registryMutation":False,"entries":rows,"lods":lods,"textureProvenance":({"license":manifest["license"],"sourceUrl":manifest["sourceUrl"],"materials":manifest.get("materials",{})} if manifest else None),"qualityGates":{"photographicPbrVerified":False,"geometryVisualApproved":False,"collisionVerified":False,"runtimeLodVerified":False,"mobilePerformanceVerified":False,"publishEligible":False}},ensure_ascii=False,indent=2))
 print(json.dumps({"candidates":len(rows),"triangles":sum(x["triangleCount"] for x in rows),"approved":0}))
if __name__=="__main__":main()
