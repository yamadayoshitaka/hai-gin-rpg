import test from 'node:test';import assert from 'node:assert/strict';import {planNaturalDetailInstances} from './natural-detail-instancing.mjs';
const assets=[{type:'grass',assetId:'ERD_VEGETATION_GRASS_TUFT',densityPerM2:2,lodGlbs:{near:'grass-near.glb',mid:'grass-mid.glb',far:'grass-far.glb'},approved:false}];
const plan=(extra={})=>planNaturalDetailInstances({sectorId:'ERD-L-0001',areaM2:100,assets,seed:17,...extra});
test('near/mid/far reduce instance density',()=>{assert.equal(plan({quality:'near'}).assets[0].instances.length,200);assert.equal(plan({quality:'mid'}).assets[0].instances.length,60);assert.equal(plan({quality:'far'}).assets[0].instances.length,16)});
test('seeded placements reproducible',()=>assert.deepEqual(plan(),plan()));
test('unapproved candidate stays provisional',()=>{assert.equal(plan().productionReady,false);assert.equal(plan().status,'placement_plan_only_not_rendered')});
test('reject near billboard grass',()=>assert.throws(()=>plan({assets:[{...assets[0],billboardOnly:true}]}),/3D mesh/));
test('reject malformed assets and budget overflow',()=>{assert.throws(()=>plan({areaM2:-1}),/invalid area/);assert.throws(()=>plan({assets:[{...assets[0],lodGlbs:{near:'x'}}],quality:'far'}),/invalid detail asset/);assert.throws(()=>plan({areaM2:200000}),/budget/)});
