# Rebuild the roster from the recovered R53 measured catalog; not an identity assertion.
import json,sys
from pathlib import Path
src=json.load(open(sys.argv[1]));out=Path(sys.argv[2])
# Visual review of R53 historical model captures (unapproved); Lucia and Altea are revised from P615 supplied art.
style={
 'commander-male':('spike','short','short','#292322'),'commander-female':('middle','long','long','#b89a67'),
 'lucia':('middle','half','long','#c5bcd8'),'garan':('short','short','short','#aaa8a5'),'iris':('centre','bob','wave','#9b794d'),
 'shion':('left','short','long','#262733'),'kai':('spike','short','short','#302924'),'leon':('right','short','short','#583b2c'),
 'fio':('left','short','short','#b79b6d'),'edo':('centre','short','short','#a1a0a1'),'mina':('blunt','long','long','#927347'),
 'noel':('centre','wave','wave','#c3ac7d'),'raizen':('left','short','short','#50433b'),'vald':('spike','short','short','#a5a5a7'),
 'selika':('centre','long','long','#a64c34'),'zahar':('right','short','short','#aaa7a5'),'grad':('left','short','short','#483c32'),
 'altea':('centre','up','wave','#d4bca0'),'orphe':('short','short','short','#333238'),'meve':('blunt','bob','short','#382a29'),
 'elne':('middle','short','short','#c8c4c9'),'vess':('spike','bob','short','#c6c7cb'),
}
fem=[('blunt','long','long'),('centre','bob','wave'),('right','bob','short'),('left','short','short'),('centre','long','long'),('centre','wave','wave'),('middle','long','long'),('blunt','bob','short'),('middle','short','short'),('centre','long','wave')]
male=[('spike','short','short'),('wave','short','short'),('short','short','short'),('short','up','short'),('left','short','long'),('right','short','short'),('spike','short','short'),('short','short','short'),('centre','short','short'),('blunt','short','short')]
for i,(a,b,c) in enumerate(fem,1):style[f'mob_female_{i:02}']=(a,b,c,'#a68b6d')
for i,(a,b,c) in enumerate(male,1):style[f'mob_male_{i:02}']=(a,b,c,'#967c63')
assert len(src['characters'])==42
portraits={p.stem for p in out.parent.joinpath('originals').glob('*.webp')}
data=[]
for c in src['characters']:
 id=c['id'];fr,re,si,color=style[id]
 ids=['base-'+('part' if fr in ['centre','middle'] else 'short' if re=='short' else 'long'),'fringe-'+fr,'side-'+si+'-l','side-'+si+'-r','rear-'+re,'nape-'+('short' if re in ['short','up','bob'] else 'long')]
 if id=='altea':ids[1]='p615-fringe';ids+=['braid-left','braid-right','p615-bun','clasp-gold']
 if id=='lucia':ids+=['braid-left','braid-right','bun-round','clasp-gold','ribbon-bow','ribbon-tail']
 if id=='mob_male_04':ids+=['bun-round']
 if id=='mob_female_10':ids+=['braid-hanging']
 parts=[]
 for i,t in enumerate(ids):
  col='#ba9147' if t.startswith('clasp') else '#322456' if t.startswith('ribbon') and id=='lucia' else color
  parts.append({'instanceId':f'{id}-{i+1}','template':t,'color':col,'scale':[1,1,1],'rotation':[0,0,0],'offset':[0,0,0],'visible':True})
 data.append({'id':id,'name':c['name'],'role':c['role'],'group':c['group'],'sex':c['sex'],'hairBoundsCm':(c.get('measurements') or {}).get('hair',{}).get('widthHeightDepthCm'),'legacyModelReference':{k:v for k,v in c['modelReference'].items() if k in ['runId','artifactId','front','face']},'originalCandidate':f'assets/face-jobs/{id}/source.webp' if id in portraits else None,'sourcePolicy':'p615-user-supplied' if id in ['lucia','altea'] else 'portrait-candidate-unverified' if id in portraits else 'legacy-model-only','draft':{'parts':parts,'headScale':[1,1,1],'review':'manual-seed-not-approved'}})
out.write_text(json.dumps({'schema':'p616-roster-v1','source':'R53_character_catalog_measured.json / 42 entries','characters':data},ensure_ascii=False,indent=2))
