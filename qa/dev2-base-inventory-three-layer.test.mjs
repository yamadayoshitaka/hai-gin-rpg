import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';

const html=readFileSync(new URL('../dev2/objects/registry.html',import.meta.url),'utf8');
const world=JSON.parse(readFileSync(new URL('../dev2/erindor-natural-base-placements.json',import.meta.url),'utf8'));
const registry=JSON.parse(readFileSync(new URL('../dev2/objects/registry.json',import.meta.url),'utf8'));

test('800-sector inventory always derives the three visible layers from saved bases',()=>{
 const bases=world.basePlacements,ids=new Set(registry.items.map(item=>item.id));
 assert.equal(bases.length,800);
 assert.equal(new Set(bases.map(b=>b.sectorId)).size,800);
 for(const b of bases){
  assert.ok(ids.has(b.baseDefinitionId),'unregistered layer-1 base: '+b.sectorId);
  assert.deepEqual(b.layerStack.map(layer=>layer.layer),[1,2,3]);
  for(const face of Object.values(b.faces||{}))
   for(const material of face?.materials||[])assert.ok(ids.has(material.assetId),'unregistered layer-2 surface: '+b.sectorId);
  for(const item of b.surfaceObjectPlacements||[])
   assert.ok(ids.has(item.assetId),'unregistered layer-3 placement: '+b.sectorId);
 }
 assert.match(html,/const baseRecords=bases\.basePlacements;/);
 assert.match(html,/for\(const base of baseRecords\)/);
 assert.match(html,/id='all-placed-bases'|sectorDetails\.id='all-placed-bases'/);
 assert.match(html,/info\.textContent='第1層: '\+b\.baseDefinitionId\+' \/ 第2層: '/);
 assert.match(html,/' \/ 第3層: '/);
 assert.match(html,/sectorSearch\.oninput=showSectorRows/);
 assert.match(html,/base-placement-2d\.html\?sector=/);
});

test('inventory presents missing registry references as non-placeable errors',()=>{
 assert.match(html,/status:'missing_registry'/);
 assert.match(html,/viewerEnabled:false/);
 assert.match(html,/const registeredIds=new Set\(items\.map\(x=>x\.id\)\)/);
 assert.match(html,/assigned\.has\(x\.id\)/);
});
