# Exact archival crop extraction. Asset provenance remains attached to each variant.
import argparse,hashlib,io,json,re,zipfile,shutil
from pathlib import Path
from PIL import Image
import numpy as np
from scipy import ndimage as ndi
def sha(b):return hashlib.sha256(b).hexdigest()
def mask_isolated(im):
 a=np.array(im.convert('RGBA'));rgb=a[:,:,:3].astype(np.float32);h,w=rgb.shape[:2]
 sw=max(2,min(w,h)//20)
 border=np.concatenate([rgb[:sw].reshape(-1,3),rgb[-sw:].reshape(-1,3),rgb[:,:sw].reshape(-1,3),rgb[:,-sw:].reshape(-1,3)])
 # Most border pixels of isolated cells are background. Use dominant quantized color, allowing soft antialias.
 q=np.clip(np.round(border/16),0,16).astype(int);keys=q[:,0]*289+q[:,1]*17+q[:,2];k=np.bincount(keys,minlength=4913).argmax();dominant=border[keys==k];bg=np.median(dominant,axis=0);bd=np.linalg.norm(border-bg,axis=1);near=float((bd<32).mean())
 if near<.38: return None,{'reason':'mixed-border','backgroundConfidence':round(near,3)}
 dist=np.linalg.norm(rgb-bg,axis=2);threshold=max(19,float(np.quantile(bd[bd<32],.9))+8 if (bd<32).any() else 19)
 # For chroma-green backgrounds remove green even across uneven lighting.
 green=bg[1]>bg[0]+30 and bg[1]>bg[2]+30
 if green: fg=(dist>threshold)&~((rgb[:,:,1]>rgb[:,:,0]*1.22+12)&(rgb[:,:,1]>rgb[:,:,2]*1.22+12))
 else: fg=dist>threshold
 fg &= (a[:,:,3]>30);fg=ndi.binary_closing(fg,iterations=1);lab,n=ndi.label(fg);sizes=np.bincount(lab.ravel());sizes[0]=0;keep=sizes>=max(8,int(sizes.max()*.004));keep[0]=False;fg=keep[lab]
 area=float(fg.mean());edge=float(np.concatenate([fg[0],fg[-1],fg[:,0],fg[:,-1]]).mean())
 if area<.009 or area>.87 or edge>.24:return None,{'reason':'mask-extent','area':round(area,3),'edge':round(edge,3),'backgroundConfidence':round(near,3)}
 a[:,:,:3][~fg]=150;a[:,:,3]=np.where(fg,255,0);c=np.median(rgb[fg],axis=0).astype(int);meta={'area':round(area,4),'backgroundConfidence':round(near,3),'sourceColor':'#'+''.join(f'{v:02x}' for v in c),'bounds':list(map(int,Image.fromarray(fg.astype(np.uint8)*255).getbbox()))}
 return Image.fromarray(a),meta
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--archive-root',type=Path);ap.add_argument('--p615',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args();out=args.out;dest=out/'source-parts';dest.mkdir(parents=True,exist_ok=True)
 result=[];seen={};blocked=[];raw_cache={};roles={'roots':'base','fringe':'fringe','side_left':'side_left','side_right':'side_right','rear_base':'rear_base','nape':'nape','braid':'braid','bun':'bun','clasp':'clasp','ribbon':'ribbon'}
 def add(id,character,role,im,evidence,kind='isolated-candidate'):
  orig=im.convert('RGBA');raw=io.BytesIO();orig.save(raw,format='PNG');digest=sha(raw.getvalue())
  if (role,digest) in seen:
   seen[role,digest]['donors'].append({'character':character,**evidence});return
  slug=id; orig.thumbnail((512,512));orig.convert('RGB').save(dest/(slug+'.webp'),quality=92)
  mask,meta=mask_isolated(orig)
  item={'id':id,'character':character,'role':role,'name':character+' / '+role,'kind':kind,'reference':'source-parts/'+slug+'.webp','nativeSize':list(im.size),'cropSha256':digest,'donors':[{'character':character,**evidence}],'review':'unapproved','analysis':meta,'geometryAvailable':mask is not None}
  if mask:
   mask.save(dest/(slug+'.png'));item['mask']='source-parts/'+slug+'.png'
  else:blocked.append(id)
  result.append(item);seen[role,digest]=item
 # Verified reference images supplied by user. P615 tested lock/braid construction in addition to mask.
 for id,file,role,mode,part in [('p615-fringe','11026.webp','fringe','locks','fringe'),('p615-braid','11023.webp','braid','braid','braid'),('p615-bun','11024.webp','bun','locks','bun')]:
  p=args.p615/'references'/file;im=Image.open(p);add(id,'altea',role,im,{'file':file,'bytesSha256':sha(p.read_bytes()),'scope':'user-supplied-P615'},'p615-verified-projection');item=result[-1];item.update({'p615Mode':mode,'p615Part':part,'p615Params':json.load(open(args.p615/'p615-fit-report.json'))['parts'][part]['modes'][mode]['params']})
  # Preserve original pixels in the mask input for P615 geometry, not a different artwork.
  im=Image.open(p).convert('RGBA');im.thumbnail((768,768),Image.Resampling.LANCZOS);im.save(dest/(id+'-input.png'));item['mask']='source-parts/'+id+'-input.png';item['geometryAvailable']=True
 if args.archive_root:
  for p in sorted((args.archive_root/'assets/face-jobs/current-reference-p545').glob('*/source_manifest.json')):
   doc=json.load(open(p));character=doc['character']
   for slot,ev in doc['slots'].items():
    stage,_,name=slot.partition('/')
    if stage!='hair' or name not in roles:continue
    archive=args.archive_root/ev['source_archive'];key=str(archive)
    if key not in raw_cache:
     b=archive.read_bytes();assert sha(b)==ev['archive_sha256'],key;raw_cache[key]=zipfile.ZipFile(io.BytesIO(b))
    b=raw_cache[key].read(ev['source_member']);assert sha(b)==ev['member_sha256'],(character,slot)
    im=Image.open(io.BytesIO(b)).crop(tuple(ev['crop_box']));assert list(im.size)==ev['native_size'],(character,slot)
    add('p545-'+character+'-'+name,character,roles[name],im,{k:ev[k] for k in ['source_archive','archive_sha256','source_member','member_sha256','crop_box','native_size']})
 report={'schema':'p616-isolated-source-candidates-v1','parts':result,'summary':{'sourceVariants':len(result),'geometryCandidates':sum(t['geometryAvailable'] for t in result),'blockedMasks':len(blocked),'charactersWithSourceParts':len(set(t['character'] for t in result))},'blocked':blocked,'note':'candidate geometry is inferred solely from isolated projected silhouette, not independent calibrated 3D truth; semantic review required'}
 (out/'source-parts.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));print('P616_SOURCES',report['summary'])
if __name__=='__main__':main()
