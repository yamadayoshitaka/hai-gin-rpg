import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {spawnSync} from 'node:child_process';
import {deriveRuntimeRegistry,assertRuntimeRegistryMatches} from '../dev2/objects/registry-sync.mjs';

const read=path=>JSON.parse(readFileSync(new URL('../'+path,import.meta.url),'utf8'));
const master=read('data/map-studio/objects.json');
const snapshot=read('dev2/objects/registry.json');

test('runtime map registry is a read-only identical snapshot of canonical shared master',()=>{
 const derived=assertRuntimeRegistryMatches(master,snapshot);
 assert.equal(derived.items.length,35);
 assert.deepEqual(derived.items,snapshot.items);
 assert.equal(snapshot.items.length,35);
 const run=spawnSync(process.execPath,[new URL('../dev2/objects/registry-sync.mjs',import.meta.url).pathname,'--check'],{encoding:'utf8'});
 assert.equal(run.status,0,run.stderr);
 assert.match(run.stdout,/35 objects/);
});
test('a single approval or model URL change requires regenerating runtime registry from master',()=>{
 const altered=structuredClone(master);
 const id=snapshot.items[0].id;
 const shared=altered.objects.find(x=>x.id===id);
 shared.approved=!shared.approved;
 assert.throws(()=>assertRuntimeRegistryMatches(altered,snapshot),/RUNTIME_REGISTRY_DRIFT_FROM_SHARED_MASTER/);
 const updated=deriveRuntimeRegistry(altered,snapshot);
 assert.equal(updated.items[0].approved,!snapshot.items[0].approved);
 assert.equal(snapshot.items[0].id,id);
 assert.equal(master.objects.find(x=>x.id===id).approved,snapshot.items[0].approved);
});
test('missing IDs or duplicate source IDs are not quietly minted by legacy runtime',()=>{
 const altered=structuredClone(master);
 altered.objects=altered.objects.filter(x=>x.id!==snapshot.items[0].id);
 assert.throws(()=>deriveRuntimeRegistry(altered,snapshot),/UNREGISTERED_SHARED_MAP_OBJECT/);
 assert.throws(()=>deriveRuntimeRegistry(master,{items:[snapshot.items[0],snapshot.items[0]]}),/INVALID_RUNTIME_ID_MANIFEST/);
 assert.throws(()=>deriveRuntimeRegistry({objects:[master.objects[0],master.objects[0]]},snapshot),/INVALID_SHARED_MASTER_ID/);
});
