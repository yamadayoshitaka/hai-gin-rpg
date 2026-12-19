import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {createEryndorAreaRegistry} from '../src/world-area-eryndor-adapter.mjs';
import {createWorldAreaRegistry} from '../src/world-area-registry.mjs';
import {createWorldAreaSession} from '../src/world-area-session.mjs';
const terrain=JSON.parse(fs.readFileSync(new URL('../data/map-studio/chapter-01-eryndor-terrain.json',import.meta.url),'utf8'));
const registry=createEryndorAreaRegistry(terrain,{revision:'test',worldSpawn:[0,0],resolveEntrySpawn:()=>[1,0,2],resolveAssetRefs:l=>[l.id]});
const world='eryndor:world';
test('existing supported locations retain IDs and coordinates',()=>{
 const supported=terrain.locations.filter(l=>['capital','town','castle','tower','cave','dungeon'].includes(l.type));
 assert.equal(registry.list(world).length,supported.length);
 for(const l of supported){const a=registry.get('eryndor:'+l.id);assert.deepEqual(a.worldPosition,l.position);assert.equal(registry.nearby(world,l.position,0).some(x=>x.area===a),true);}
 assert.throws(()=>createWorldAreaRegistry([registry.get(world),registry.get(world)]));
});
test('cancel, stale token, entry and return preserve position',()=>{
 const s=createWorldAreaSession(registry,world,[12,34]),a=registry.list(world)[0];
 const first=s.begin(a.areaId);assert.equal(s.cancel(first.token),true);assert.equal(s.snapshot().areaId,world);
 const second=s.begin(a.areaId);assert.equal(s.commit(first.token),false);assert.equal(s.commit(second.token),true);
 assert.deepEqual(s.snapshot().position,[1,0,2]);s.updatePosition([5,0,6]);
 const back=s.begin(world);assert.equal(s.commit(back.token),true);assert.deepEqual(s.snapshot().position,[12,34]);assert.equal(s.snapshot().returnPoint,null);
});
