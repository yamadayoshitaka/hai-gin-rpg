"""Recover PBR bytes from the three known historical GLB artifacts and verify original scan sources.
No new downloads, no source/registry mutation. Run with extracted artifact directories as input.
"""
import argparse, hashlib, json, struct
from pathlib import Path
from io import BytesIO
from PIL import Image
import numpy as np
P=argparse.ArgumentParser();P.add_argument('--artifacts',type=Path,required=True);P.add_argument('--output',type=Path,required=True);P.add_argument('--candidate',choices=['LEAF_LITTER','BOULDER','FERN','RIVERBANK','PATH_FOOT','FOREST_GRASS','SCATTERED_PEBBLES','RIVERBANK_CHANNEL_V2','PATH_FOOT_CARVED_V2','FOREST_GRASS_CLUMPS_V2']);a=P.parse_args()
NEW={'RIVERBANK_CHANNEL_V2':'RIVERBANK','PATH_FOOT_CARVED_V2':'PATH_FOOT','FOREST_GRASS_CLUMPS_V2':'FOREST_GRASS'}
if a.candidate in NEW:a.candidate=NEW[a.candidate]
sha=lambda b:hashlib.sha256(b).hexdigest()
IDs={'forest':17887156598,'road':17887276669,'sparse':17886963789,'rock':17896046426,'boulder':17892448131,'fern':17897414744,'grass':17898651847,'mountain':17898955229}
REQUIRED={'LEAF_LITTER':['forest'],'BOULDER':['boulder'],'FERN':['fern'],'RIVERBANK':['road','rock'],'PATH_FOOT':['forest','road','grass'],'FOREST_GRASS':['forest','sparse','grass'],'SCATTERED_PEBBLES':['road','rock']}
required=set(REQUIRED[a.candidate]) if a.candidate else set(IDs)
def source_dir(k):return a.artifacts/f'github-actions-artifact-{IDs[k]}'
out=a.output;out.mkdir(parents=True,exist_ok=True)
evidence={}
for k in ('forest','road','sparse'):
 if k not in required:continue
 root=source_dir(k);ev=json.loads((root/'source-evidence.json').read_text());assert ev['license']=='CC0-1.0' and ev['captureMethod']=='photogrammetry'
 glb=root/'photoreal-candidate/pass-1/near.glb';raw=glb.read_bytes()
 assert raw[:4]==b'glTF'
 n=struct.unpack_from('<I',raw,12)[0];j=json.loads(raw[20:20+n]);binary=raw[28+n:]
 m=j['materials'][0];mat=m['pbrMetallicRoughness']
 def get(t):
  im=j['images'][j['textures'][t['index']]['source']];v=j['bufferViews'][im['bufferView']];off=v.get('byteOffset',0);return binary[off:off+v['byteLength']]
 maps={'color':get(mat['baseColorTexture']),'normal':get(m['normalTexture']),'arm':get(mat['metallicRoughnessTexture'])}
 assert sha(maps['color'])==ev['maps']['baseColor']['sha256']
 assert sha(maps['normal'])==ev['maps']['normal']['sha256']
 evidence[k]={'artifact':IDs[k],'sourceEvidence':ev,'derivativeGlbSha256':sha(raw),'maps':{t:sha(v) for t,v in maps.items()},'roughnessNote':'Recovered from packed GLB green channel, not original roughness bytes.'}
 for lod,sz in [('near',1024),('mid',512),('far',256)]:
  folder=out/k/lod;folder.mkdir(parents=True,exist_ok=True)
  for role,b in maps.items():
   im=Image.open(BytesIO(b)).convert('RGB')
   if role=='arm':im=im.getchannel('G');role='roughness'
   im.resize((sz,sz),Image.Resampling.LANCZOS).save(folder/(role+'.jpg'),quality=94,subsampling=0)
for k in ('rock','boulder','fern','grass','mountain'):
 if k not in required:continue
 root=source_dir(k)/'scan-source';ev=json.loads((root/'source-evidence.json').read_text());assert ev['licenseReference']=='https://polyhaven.com/license'
 for f in ev['files']:
  assert sha((root/f['path']).read_bytes())==f['sha256'],f['path']
 evidence[k]={'artifact':IDs[k],'sourceEvidence':ev}
# Build terrain transition maps in a single UV domain using photographed source maps.
for mode in ('PATH_FOOT','FOREST_GRASS'):
 if a.candidate and a.candidate!=mode:continue
 for lod,sz in [('near',1024),('mid',512),('far',256)]:
  x,y=np.meshgrid(np.linspace(-2,2,sz,dtype=np.float32),np.linspace(2,-2,sz,dtype=np.float32))
  if mode=='PATH_FOOT':
   d=np.abs(x-.30*np.sin(y*1.45))-(.44+.07*np.cos(y*2.3))+.07*np.sin(x*22+y*17);mask=np.clip(.5-d/.30,0,1);A,B='forest','road'
  else:
   d=x+.27*np.sin(y*1.8)+.16*np.sin(y*5.3+x*3);mask=np.clip(.5+d/.78,0,1);A,B='forest','sparse'
  mask=mask*mask*(3-2*mask);folder=out/mode/lod;folder.mkdir(parents=True,exist_ok=True)
  for role in ('color','normal','roughness'):
   ims=[np.asarray(Image.open(out/k/lod/(role+'.jpg')).convert('RGB'),dtype=np.float32)/255 for k in (A,B)]
   if role=='color':ims=[im**2.2 for im in ims]
   im=ims[0]*(1-mask[...,None])+ims[1]*mask[...,None]
   if role=='color':im=im**(1/2.2)
   if role=='normal':
    v=im*2-1;v/=np.maximum(np.linalg.norm(v,axis=2,keepdims=True),1e-6);im=v*.5+.5
   Image.fromarray(np.rint(np.clip(im,0,1)*255).astype(np.uint8)).save(folder/(role+'.jpg'),quality=94,subsampling=0)
 evidence[mode]={'derivation':'same-UV smooth blend of actual source PBR maps','sourceKeys':[A,B]}
(out/'source-proof.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n')
print('Recovered and hash-verified',len(evidence),'source sets')
