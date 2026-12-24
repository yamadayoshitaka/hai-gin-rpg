/** Fail-closed audit of every GLB referenced by the sole object registry. */
import {readFileSync, existsSync, statSync} from 'node:fs';
import {resolve, dirname, relative, isAbsolute, sep} from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
const root=dirname(fileURLToPath(import.meta.url));
const registry=JSON.parse(readFileSync(resolve(root,'registry.json'),'utf8'));
if(!Array.isArray(registry.items))throw Error('INVALID_REGISTRY_ITEMS');
const ids=new Set(), errors=[];
function check(id,label,reference,expectedSha) {
  if(reference==null)return;
  if(typeof reference!=='string'||!reference.endsWith('.glb')) {
    errors.push([id,label,'INVALID_GLB_REFERENCE',reference]);return;
  }
  const prefix='dev2-modules/objects/';
  const path=reference.startsWith(prefix)?reference.slice(prefix.length):reference;
  const absolute=resolve(root,path), rel=relative(root,absolute);
  if(isAbsolute(path)||rel==='..'||rel.startsWith('..'+sep)||isAbsolute(rel)) {
    errors.push([id,label,'UNSAFE_PATH',reference]);return;
  }
  if(!existsSync(absolute)||!statSync(absolute).isFile()){
    errors.push([id,label,'GLB_MISSING',reference]);return;
  }
  const bytes=readFileSync(absolute);
  if(bytes.length<20||bytes.toString('ascii',0,4)!=='glTF'||bytes.readUInt32LE(4)!==2||bytes.readUInt32LE(8)!==bytes.length){
    errors.push([id,label,'INVALID_GLB_HEADER',reference]);return;
  }
  if(expectedSha && createHash('sha256').update(bytes).digest('hex')!==expectedSha){
    errors.push([id,label,'SHA256_MISMATCH',reference]);
  }
}
for(const x of registry.items){
  if(typeof x?.id!=='string'||!x.id||ids.has(x.id))errors.push([x?.id,'id','INVALID_OR_DUPLICATE_ID']);
  ids.add(x?.id);
  const refs=[
    ['surface',x.surface?.repoPath],
    ['activeModel',x.activeModel,x.activeModelSha256],
    ['candidateModel',x.candidateModel,x.candidateRevision],
    ...Object.entries(x.lodModels??{}).map(([k,v])=>['lodModels.'+k,v?.repoPath,v?.sha256]),
    ...Object.entries(x.candidateLodModels??{}).map(([k,v])=>['candidateLodModels.'+k,v?.repoPath,v?.sha256])
  ];
  if(!refs.some(([,p])=>typeof p==='string'&&p.endsWith('.glb')))errors.push([x.id,'model','NO_GLB_REFERENCE']);
  for(const [label,path,sha] of refs)check(x.id,label,path,sha);
}
for(const e of errors)console.error(...e);
if(errors.length){console.error('FAIL:',errors.length,'GLB integrity violations');process.exitCode=1;}
else console.log('PASS:',registry.items.length,'objects; all referenced GLBs exist, have valid GLB v2 headers and matching declared SHA-256');
