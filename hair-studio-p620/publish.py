"""Publish immutable run directory, merge shared part and output master, retain prior files."""
from pathlib import Path
import sys,json,shutil,hashlib,os,re
root,src,ui=map(Path,sys.argv[1:4]);rid=sys.argv[4];assert re.fullmatch(r'\d+-\d+',rid)
studio=root/'hair-studio/studio';studio.mkdir(parents=True,exist_ok=True)
req=json.loads((src/'request.json').read_text());audit=json.loads((src/'audit.json').read_text());parts=json.loads((src/'parts.json').read_text())
historyfile=studio/'results.json';history=json.loads(historyfile.read_text()) if historyfile.exists() else {'schema':1,'outputs':[],'parts':[]}
prefix=req['name']+'-'+rid;relative='hair-studio/studio/runs/'+prefix;dest=root/relative
assert not dest.exists(), 'Run version already exists'
shutil.copytree(src,dest)
for part in parts:
    p=dest/part['file'];assert p.is_file() and p.open('rb').read(4)==b'glTF'
    id=prefix+'-'+part['slot'];history['parts'].append({'id':id,'name':req['name']+' · '+part['slot'],'slot':part['slot'],'bounds':part['bounds'],'source':{'type':'pages','path':relative+'/'+part['file']},'head':req['head']['id'],'reference':req['reference']['id'],'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
if (dest/'hair.glb').is_file():
    history['outputs'].append({'id':prefix,'name':req['name']+' '+rid,'source':{'type':'pages','path':relative+'/hair.glb'},'head':req['head']['id'],'reference':req['reference']['id'],'baseline':req['baseline']['id'] if req['baseline'] else None,'partIds':[p['id'] for p in req['parts']]+[prefix+'-'+p['slot'] for p in parts],'audit':relative+'/audit.json','sha256':hashlib.sha256((dest/'hair.glb').read_bytes()).hexdigest(),'active':True})
assert len({x['id'] for x in history['outputs']})==len(history['outputs'])
assert len({x['id'] for x in history['parts']})==len(history['parts'])
historyfile.write_text(json.dumps(history,indent=2,ensure_ascii=False))
shutil.copyfile(ui/'index.html',studio/'index.html');shutil.copyfile(ui/'registry.json',studio/'registry.json')
for path,href in [('hair-studio/index.html','./studio/'),('hair-studio/catalog/index.html','../studio/'),('hair-studio/parts/index.html','../studio/'),('hair-studio/parts/altea-p619/index.html','../../studio/')]:
    p=root/path
    if not p.is_file():continue
    html=p.read_text();link=f'<a href="{href}">P620 Hair Assembly Studio</a>'
    if link not in html:
        if '</header>' in html:html=html.replace('</header>',link+'</header>',1)
        elif '</body>' in html:html=html.replace('</body>',link+'</body>',1)
        else:html+=link
        p.write_text(html)
print('Registered',len(parts),'parts;',len(history['outputs']),'total output versions')
