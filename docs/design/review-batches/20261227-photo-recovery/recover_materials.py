"""Read-only recovery of verified DEV2 material bytes; never writes to repository originals."""
from pathlib import Path
import hashlib, json, struct, shutil
ROOT=Path(__file__).resolve().parent.parent
SRC=ROOT/'recovery'; OUT=ROOT/'batch'/'materials'; OUT.mkdir(parents=True,exist_ok=True)
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def require(p,s):
 if sha(p)!=s: raise ValueError(f'SHA mismatch: {p.name}')
def glb_images(path,dst,known,roles):
 require(path,known)
 b=path.read_bytes(); magic,version,length=struct.unpack_from('<4sII',b)
 assert (magic,version,length)==(b'glTF',2,len(b))
 n,t=struct.unpack_from('<II',b,12); assert t==0x4e4f534a
 j=json.loads(b[20:20+n]); size,typ=struct.unpack_from('<II',b,20+n); assert typ==0x004e4942
 binary=b[28+n:28+n+size]; dst.mkdir(parents=True,exist_ok=True)
 result={}
 for role,idx in roles.items():
  im=j['images'][idx]; view=j['bufferViews'][im['bufferView']]; off=view.get('byteOffset',0)
  ext={'image/jpeg':'.jpg','image/png':'.png'}[im['mimeType']]
  p=dst/(role+ext); p.write_bytes(binary[off:off+view['byteLength']]); result[role]={'file':str(p.relative_to(OUT)),'sha256':sha(p)}
 return result
def copy_verified(source,dest,expected):
 require(source,expected);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,dest)
 return {'file':str(dest.relative_to(OUT)),'sha256':sha(dest)}
data={}
data['ice']={'source':'ambientCG Ice002 (existing near GLB derivative; not original ZIP)','originalGlbSha256':'581218ab215b3760a46b80a2623182b8b7eda97cec4d0c073f5f1b503c94b62c','maps':glb_images(SRC/'ice-original-near.glb',OUT/'ice','581218ab215b3760a46b80a2623182b8b7eda97cec4d0c073f5f1b503c94b62c',{'normal':0,'color':1,'arm':2})}
data['stone']={'source':'ambientCG Rock051 (existing mid GLB derivative; not original ZIP)','originalGlbSha256':'d67602b1196d78ec7c23e3946b23943af5a6e03b0ce6255131ad16e82c79232b','maps':glb_images(SRC/'rock-original-mid.glb',OUT/'stone','d67602b1196d78ec7c23e3946b23943af5a6e03b0ce6255131ad16e82c79232b',{'normal':0,'color':1,'arm':2})}
leaf=SRC/'17889646412'; pre=json.loads((leaf/'leaf-atlas-preflight.json').read_text())
require(leaf/'official-LeafSet030_1K-JPG.zip','8a1930f98e3888ac6f8ec3e45da1a04adab0a397c74cb6e59cf044009a7a1854')
assert pre['assetId']=='LeafSet030' and pre['license']=='CC0-1.0' and len(pre['regions'])==16
leafmaps={k:copy_verified(leaf/(k+'.jpg'),OUT/'leaf'/(k+'.jpg'),pre['maps'][k]['sha256']) for k in ('color','normal','roughness','opacity')}
leafmaps['rgba']=copy_verified(leaf/'photographed-oak-leaves-alpha.png',OUT/'leaf'/'rgba.png','b43bd3a21f92d2786614d51bfefed32cb16b986cb354aaf5e0c383734bb6d299')
data['leaf']={'source':'ambientCG LeafSet030 authentic photometric stereo CC0','artifact':17889646412,'maps':leafmaps,'regions':pre['regions']}
for kind,art,asset in [('door',17894541079,'large_castle_door'),('bark',17893814855,'island_tree_01')]:
 src=SRC/str(art)/'scan-source'; ev=json.loads((src/'source-evidence.json').read_text())
 assert ev['asset']==asset and ev['licenseReference']=='https://polyhaven.com/license'
 d={p['path']:p['sha256'] for p in ev['files']}
 selected={};prefix=asset+('_branches' if kind=='bark' else '')
 for role,suffix in [('color','diff'),('normal','nor_gl'),('arm','arm')]:
  paths=[p for p in d if Path(p).name.startswith(prefix+'_'+suffix+'_') and p.endswith('.jpg')]
  assert len(paths)==1,(kind,role,paths)
  p=paths[0];selected[role]=copy_verified(src/p,OUT/kind/(role+'.jpg'),d[p])
 data[kind]={'source':ev['source'],'licenseReference':ev['licenseReference'],'captureMethodVerified':ev.get('captureMethodVerified',False),'artifact':art,'maps':selected}
(OUT/'source-evidence.json').write_text(json.dumps(data,ensure_ascii=False,indent=2))
print('RECOVERED',[(k,v['source']) for k,v in data.items()])
