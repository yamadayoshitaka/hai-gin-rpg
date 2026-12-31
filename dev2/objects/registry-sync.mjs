// Runtime inventory is a deploy snapshot. Canonical fields come from the shared
// data/map-studio/objects.json, not from a second editable approval source.
import {readFileSync,writeFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
const root=resolve(fileURLToPath(new URL('../../',import.meta.url)));
export function deriveRuntimeRegistry(master,runtime){
 if(!Array.isArray(master?.objects)||!Array.isArray(runtime?.items))throw Error('INVALID_REGISTRY_SYNC_INPUT');
 const objects=new Map();
 for(const o of master.objects){
  if(!o?.id||objects.has(o.id))throw Error('INVALID_SHARED_MASTER_ID');
  objects.set(o.id,o);
 }
 const ids=runtime.items.map(x=>x.id);
 if(new Set(ids).size!==ids.length)throw Error('INVALID_RUNTIME_ID_MANIFEST');
 const items=ids.map(id=>{
  const shared=objects.get(id);
  if(!shared)throw Error('UNREGISTERED_SHARED_MAP_OBJECT: '+id);
  return structuredClone(shared);
 });
 return {...runtime,items};
}
export function assertRuntimeRegistryMatches(master,runtime){
 const derived=deriveRuntimeRegistry(master,runtime);
 if(JSON.stringify(derived.items)!==JSON.stringify(runtime.items))
  throw Error('RUNTIME_REGISTRY_DRIFT_FROM_SHARED_MASTER');
 return derived;
}
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 const masterPath=resolve(root,'data/map-studio/objects.json');
 const targetPath=resolve(root,'dev2/objects/registry.json');
 const master=JSON.parse(readFileSync(masterPath,'utf8')),runtime=JSON.parse(readFileSync(targetPath,'utf8'));
 if(process.argv[2]==='--check'){
  assertRuntimeRegistryMatches(master,runtime);
  console.log('Runtime registry matches canonical shared object master:',runtime.items.length,'objects');
 }else if(process.argv[2]==='--write'){
  const derived=deriveRuntimeRegistry(master,runtime);
  writeFileSync(targetPath,JSON.stringify(derived,null,2)+'\n','utf8');
  console.log('Wrote derived map registry; review and commit via isolated map branch');
 }else throw Error('Use --check (CI read only) or --write (local explicit generation)');
}
