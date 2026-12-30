import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createLayer3ContactRuntime} from '../dev2/objects/map-tiles/common-terrain-base/layer3-contact-runtime.mjs';
const registry=JSON.parse(readFileSync(new URL('../dev2/objects/registry.json',import.meta.url),'utf8'));
const network=JSON.parse(readFileSync(new URL('../dev2/erindor-stage-road-network.json',import.meta.url),'utf8'));
const bases=JSON.parse(readFileSync(new URL('../dev2/erindor-natural-base-placements.json',import.meta.url),'utf8'));
test('registered road guardrail has base-owned provisional post and crossbar components',()=>{
 const rail=registry.items.find(x=>x.id==='FIELD_GUARDRAIL_HEWN_MODULAR_V2');
 assert.ok(rail?.placementReady);assert.equal(rail.approved,false);
 for(const shape of ['registered_guardrail_post_radius','registered_guardrail_crossbar_radius']){
  const c=rail.collisionComponents?.find(x=>x.shape===shape);
  assert.ok(c?.componentId);assert.ok(c?.materialId);assert.ok(c.radiusM>0);
 }
});
test('105 registered roads resolve canonical 800-base coordinates and stage endpoints',()=>{
 assert.equal(network.roads.length,105);assert.equal(bases.basePlacements.length,800);
 const stages=new Set(network.stages.map(s=>s.id));
 const baseIndex=new Map(bases.basePlacements.map(b=>[b.geometry.gridIndex.join(':'),b]));
 for(const road of network.roads){
  assert.ok(stages.has(road.fromStageId));assert.ok(stages.has(road.toStageId));
  assert.equal(road.guardrailAssetId,'FIELD_GUARDRAIL_HEWN_MODULAR_V2');
  for(const p of road.centerline){
   assert.ok(Number.isFinite(p.x)&&Number.isFinite(p.z));
   assert.ok(baseIndex.has(Math.floor(p.x/256)+':'+Math.floor(p.z/256)),road.id);
  }
 }
});
test('layer3 rail material contact is resolved and removable by component identity',()=>{
 const runtime=createLayer3ContactRuntime();
 const identity={baseId:'ERD-BP-0001',placementId:'ERD-ROAD-001',componentId:'crossbar-1',materialId:'timber-oak'};
 runtime.register(10,10,.18,identity);
 const hit=runtime.sweep(9,10,11,10);
 assert.ok(Math.hypot(hit.x-11,hit.z-10)>.01);
 assert.equal(runtime.removeComponent(identity),1);
 assert.deepEqual(runtime.sweep(9,10,11,10),{x:11,z:10});
});
