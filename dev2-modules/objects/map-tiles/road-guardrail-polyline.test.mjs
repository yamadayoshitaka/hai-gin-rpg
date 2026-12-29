import test from 'node:test';
import assert from 'node:assert/strict';
import {planPolylineGuardrails} from './road-guardrail-polyline.mjs';
const guardrail={sourceAssetId:'FIELD_GUARDRAIL_HEWN_MODULAR_V2',designPitchM:2.4,approved:false};
test('straight 12m road yields five instances on each side, provisional only',()=>{
 const r=planPolylineGuardrails({centerline:[{x:0,z:0},{x:0,z:12}],roadWidthM:4,guardrail});
 assert.equal(r.placements.length,10);assert.equal(r.productionReady,false);
 assert.deepEqual(r.placements.slice(0,2).map(p=>[p.x,p.z,p.edge,p.status]),[[-2,1.2,'left','provisional_only'],[2,1.2,'right','provisional_only']]);
});
test('bend follows segment tangent and terrain height',()=>{
 const r=planPolylineGuardrails({centerline:[{x:0,z:0},{x:0,z:4.8},{x:4.8,z:4.8}],roadWidthM:4,guardrail,terrainHeightAt:(x,z)=>x+z});
 assert.equal(r.placements.length,8);
 assert.ok(r.placements.some(p=>p.headingRad>1.5));
 for(const p of r.placements)assert.ok(Math.abs(p.y-p.x-p.z)<1e-9);
});
test('production gate rejects unapproved assets',()=>{
 assert.throws(()=>planPolylineGuardrails({centerline:[{x:0,z:0},{x:0,z:5}],roadWidthM:4,guardrail,approvedOnly:true}),/unapproved/);
});
test('invalid geometry and duplicate edges fail closed',()=>{
 const base={centerline:[{x:0,z:0},{x:0,z:5}],roadWidthM:4,guardrail};
 assert.throws(()=>planPolylineGuardrails({...base,centerline:[{x:0,z:0},{x:0,z:0}]}),/zero-length/);
 assert.throws(()=>planPolylineGuardrails({...base,edges:['left','left']}),/invalid edges/);
 assert.throws(()=>planPolylineGuardrails({...base,terrainHeightAt:()=>NaN}),/terrain height/);
});
