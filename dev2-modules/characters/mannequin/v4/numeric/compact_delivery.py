"""Compact delivery GLB: keep current shape and both directions of fitted controls.
Full common base and full profile GLB remain intact. No geometry/UV/texture changes.
"""
import sys,json,copy
from pathlib import Path
import numpy as np
from audit_anatomy_glb_v4 import glb,read
from numeric_core import pack
src,dst=map(Path,sys.argv[1:]);old,b=glb(src);d=copy.deepcopy(old);defs=d['extras']['v4_numeric_schema']['controls'];values=d['extras']['v4_numeric_values'];selected={k:v for k,v in defs.items() if v['type']!='morph' or abs(values.get(k,0))>1e-9};keepnames={t for a in selected.values() if a['type']=='morph' for t in a['targets']}
for i,m in enumerate(d['meshes']):
 ns=m.get('extras',{}).get('targetNames',[]);w=m.get('weights',[])
 ids=[j for j,(n,x) in enumerate(zip(ns,w)) if x or n in keepnames];m['weights']=[w[j] for j in ids];m['extras']['targetNames']=[ns[j] for j in ids]
 for p in m['primitives']:
  ts=p.get('targets',[]);p['targets']=[ts[j] for j in ids]
  if not p['targets']:p.pop('targets')
 if not ids:m.pop('weights');m['extras'].pop('targetNames')
 for node in d['nodes']:
  if node.get('mesh')==i and 'weights' in node:
   node['weights']=[node['weights'][j] for j in ids]
   if not ids:node.pop('weights')
d['extras']['v4_numeric_schema']['controls']=selected
d['extras']['r13_delivery_compact']={'full_profile_retained_separately':True,'inactive_unfitted_morphs_omitted':True,'topology_uv_rig_texture_unchanged':True,'approved':False}
A=set()
for m in d['meshes']:
 for p in m['primitives']:
  A.update(p['attributes'].values());A.add(p['indices'])
  for t in p.get('targets',[]):A.update(t.values())
for s in d['skins']:A.add(s['inverseBindMatrices'])
amap={x:i for i,x in enumerate(sorted(A))};d['accessors']=[d['accessors'][i] for i in sorted(A)]
V=set()
for a in d['accessors']:
 if 'bufferView'in a:V.add(a['bufferView'])
 if 'sparse'in a: V.update([a['sparse']['indices']['bufferView'],a['sparse']['values']['bufferView']])
for i in d['images']:V.add(i['bufferView'])
vmap={x:i for i,x in enumerate(sorted(V))};views=[];buf=bytearray()
for i in sorted(V):
 v=copy.deepcopy(d['bufferViews'][i]);o=v.get('byteOffset',0);buf.extend(b'\0'*(-len(buf)%4));v['byteOffset']=len(buf);buf.extend(b[o:o+v['byteLength']]);views.append(v)
d['bufferViews']=views
for a in d['accessors']:
 if 'bufferView'in a:a['bufferView']=vmap[a['bufferView']]
 if 'sparse'in a:
  for k in ('indices','values'):a['sparse'][k]['bufferView']=vmap[a['sparse'][k]['bufferView']]
for m in d['meshes']:
 for p in m['primitives']:
  p['attributes']={k:amap[i] for k,i in p['attributes'].items()};p['indices']=amap[p['indices']]
  p['targets']=[{k:amap[i] for k,i in t.items()} for t in p.get('targets',[])]
  if not p['targets']:p.pop('targets')
for s in d['skins']:s['inverseBindMatrices']=amap[s['inverseBindMatrices']]
for i in d['images']:i['bufferView']=vmap[i['bufferView']]
pack(d,buf,dst);new,nb=glb(dst)
def active(doc,bb,m,p):
 q=read(doc,bb,p['attributes']['POSITION']).astype('float64')
 for w,t in zip(m.get('weights',[]),p.get('targets',[])):
  if w:q+=w*read(doc,bb,t['POSITION'])
 return q
for m,n in zip(old['meshes'],new['meshes']):
 for p,q in zip(m['primitives'],n['primitives']):
  for k in p['attributes']:assert np.array_equal(read(old,b,p['attributes'][k]),read(new,nb,q['attributes'][k])),k
  assert np.array_equal(read(old,b,p['indices']),read(new,nb,q['indices']))
  assert np.array_equal(active(old,b,m,p),active(new,nb,n,q)),m['name']
for x,y in zip(old['images'],new['images']):
 def imagebytes(doc,bb,i):
  v=doc['bufferViews'][i['bufferView']];o=v.get('byteOffset',0);return bb[o:o+v['byteLength']]
 assert imagebytes(old,b,x)==imagebytes(new,nb,y)
for x,y in zip(old['skins'],new['skins']):
 assert x['joints']==y['joints'];assert np.array_equal(read(old,b,x['inverseBindMatrices']),read(new,nb,y['inverseBindMatrices']))
print('Exact active positions, all vertex attributes/indices, textures, joints and inverse bind matrices match.',dst.stat().st_size,'bytes',len(selected),'controls')
