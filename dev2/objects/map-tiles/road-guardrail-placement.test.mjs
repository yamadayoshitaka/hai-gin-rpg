import test from 'node:test';import assert from 'node:assert/strict';import {planRoadGuardrails} from './road-guardrail-placement.mjs';
const guardrail={sourceAssetId:'FIELD_GUARDRAIL_HEWN_MODULAR_V2',designPitchM:2.4,approved:false};
test('road edges create reusable instances without approving asset',()=>{const r=planRoadGuardrails({roadLengthM:12,roadWidthM:6,guardrail});assert.equal(r.placements.length,10);assert.equal(r.productionReady,false);assert.deepEqual([...new Set(r.placements.map(x=>x.edge))],['left','right']);assert.equal(r.placements[0].offsetFromCenterM,-3);assert.equal(r.placements[5].offsetFromCenterM,3);});
test('reject unapproved production guardrail',()=>assert.throws(()=>planRoadGuardrails({roadLengthM:12,roadWidthM:6,guardrail,approvedOnly:true}),/not formally approved/));
test('approved asset is production ready',()=>{const r=planRoadGuardrails({roadLengthM:4.8,roadWidthM:4,guardrail:{...guardrail,approved:true},approvedOnly:true});assert.equal(r.productionReady,true);assert.equal(r.placements.length,4);});
test('reject invalid dimensions, pitch and duplicate edges',()=>{const args={roadLengthM:12,roadWidthM:4,guardrail};assert.throws(()=>planRoadGuardrails({...args,roadLengthM:-1}),RangeError);assert.throws(()=>planRoadGuardrails({...args,guardrail:{...guardrail,designPitchM:0}}),RangeError);assert.throws(()=>planRoadGuardrails({...args,edges:['left','left']}),/invalid road edges/);});

test('reject runaway guardrail instancing and missing master asset ID',()=>{
 const args={roadLengthM:12,roadWidthM:4,guardrail};
 assert.throws(()=>planRoadGuardrails({...args,roadLengthM:1e308,guardrail:{...guardrail,designPitchM:1e-308}}),/limit/);
 assert.throws(()=>planRoadGuardrails({...args,roadLengthM:120000}),/limit/);
 assert.throws(()=>planRoadGuardrails({...args,guardrail:{...guardrail,sourceAssetId:''}}),/source/);
});

test('registry-backed guardrail placement rejects absent, disabled, and material-only assets',()=>{
 const args={roadLengthM:12,roadWidthM:4,guardrail};
 const item={id:guardrail.sourceAssetId,placementReady:true,materialOnly:false,status:'candidate'};
 assert.equal(planRoadGuardrails({...args,registry:{items:[item]}}).placements.length,10);
 assert.throws(()=>planRoadGuardrails({...args,registry:{items:[]}}),/not placement-ready/);
 for(const change of [{placementReady:false},{materialOnly:true},{status:'deleted'}])
  assert.throws(()=>planRoadGuardrails({...args,registry:{items:[{...item,...change}]}}),/not placement-ready/);
 assert.throws(()=>planRoadGuardrails({...args,registry:{items:[{...item,temporaryApproval:true}]},approvedOnly:true,guardrail:{...guardrail,approved:true}}),/provisional/);
});

test('guardrail components have distinct stable material-fracture identities',()=>{
 const args={roadLengthM:7.2,roadWidthM:6,guardrail};
 const a=planRoadGuardrails(args).placements;
 const b=planRoadGuardrails(args).placements;
 assert.deepEqual(a.map(x=>[x.placementId,x.componentId]),b.map(x=>[x.placementId,x.componentId]));
 assert.equal(new Set(a.map(x=>x.placementId)).size,a.length);
 assert.equal(new Set(a.map(x=>x.componentId)).size,a.length);
});
