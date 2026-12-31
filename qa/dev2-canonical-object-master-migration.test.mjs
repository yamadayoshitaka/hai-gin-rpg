import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createObjectMaster} from '../src/dev2/object-master.mjs';

const read=path=>JSON.parse(readFileSync(new URL('../'+path,import.meta.url),'utf8'));
const masterData=read('data/map-studio/objects.json');
const mapRegistry=read('dev2/objects/registry.json');
const world=read('dev2/erindor-natural-base-placements.json');
const roads=read('dev2/erindor-stage-road-network.json');

test('all 35 registered map assets now exist in the single shared object master, without losing legacy objects',()=>{
 const master=createObjectMaster(masterData);
 assert.ok(master.list().length>=249);
 const ids=new Set(master.list().map(x=>x.id));
 assert.equal(ids.size,master.list().length);
 assert.equal(mapRegistry.items.length,35);
 for(const item of mapRegistry.items){
  const shared=master.get(item.id);
  assert.ok(shared,'missing canonical shared object: '+item.id);
  assert.deepEqual(shared,item,'runtime registry must exactly mirror the shared master record: '+item.id);
 }
});

test('every saved surface, terrain base, third-layer nature assembly and road guardrail is registered in shared master',()=>{
 const master=createObjectMaster(masterData);
 const refs=[];
 for(const b of world.basePlacements){
  refs.push(b.baseDefinitionId);
  for(const face of Object.values(b.faces||{}))for(const m of face.materials||[])refs.push(m.assetId);
  for(const p of b.surfaceObjectPlacements||[])refs.push(p.assetId);
 }
 for(const road of roads.roads){
  refs.push(road.guardrailAssetId);
  if(road.surfaceAssetId)refs.push(road.surfaceAssetId);
 }
 assert.equal(world.basePlacements.length,800);
 assert.equal(roads.roads.length,105);
 for(const id of new Set(refs))assert.ok(master.get(id),'unregistered canonical map object: '+id);
});

test('registry migration never converts provisional/failed candidates to photoreal-approved geometry',()=>{
 const master=createObjectMaster(masterData);
 for(const original of mapRegistry.items){
  const mirrored=master.get(original.id);
  assert.equal(mirrored.approved,original.approved,original.id);
  assert.equal(mirrored.photorealApproved,original.photorealApproved,original.id);
  assert.equal(mirrored.temporaryApproval,original.temporaryApproval,original.id);
  assert.equal(mirrored.placementReady,original.placementReady,original.id);
 }
 const notApproved=mapRegistry.items.filter(x=>x.photorealApproved!==true);
 assert.ok(notApproved.length>=1,'visual approval must remain pending');
});
