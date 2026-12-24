/** Central object master is authoritative: every registered object must have an existing GLB. */
import {readFileSync,existsSync} from 'node:fs';
import {resolve,dirname,sep} from 'node:path';
import {fileURLToPath} from 'node:url';
const root=dirname(fileURLToPath(import.meta.url));
const registry=JSON.parse(readFileSync(resolve(root,'registry.json'),'utf8'));
const ids=new Set();let failed=false;
for(const x of registry.items){
 if(ids.has(x.id)){console.error('DUPLICATE_ID',x.id);failed=true;}ids.add(x.id);
 const refs=[x.surface?.repoPath,x.activeModel,x.candidateModel,x.lodModels?.near?.repoPath,x.candidateLodModels?.near?.repoPath].filter(v=>typeof v==='string'&&v.endsWith('.glb'));
 const paths=[...new Set(refs.map(v=>v.startsWith('dev2-modules/objects/')?v.slice('dev2-modules/objects/'.length):v))];
 const good=paths.some(v=>{const abs=resolve(root,v);return abs.startsWith(root+sep)&&existsSync(abs);});
 if(!good){console.error('GLB_MISSING',x.id,paths);failed=true;}
}
if(failed)process.exitCode=1;
else console.log('PASS: all',registry.items.length,'objects have existing GLB in the single central registry');
