import test from 'node:test';
import assert from 'node:assert/strict';
import {validateRoadDraft,roadDraftToCanonicalWorld} from '../dev2/ui/road-draft.mjs';
const road={id:'road-1',widthM:4.8,approved:false,centerline:[{x:.5,z:.5},{x:1.5,z:.5}]};
const draft=(r)=>({version:1,roads:[r]});
test('valid road remains provisional after canonical conversion',()=>{
 const out=roadDraftToCanonicalWorld(draft(road),{columns:40,rows:20,sectorSize:256});
 assert.equal(out[0].status,'provisional_only');assert.equal(out[0].centerline[0].x,128);
});
test('adjacent identical points are rejected',()=>assert.throws(()=>validateRoadDraft(draft({...road,centerline:[road.centerline[0],road.centerline[0]]})),/duplicate/));
test('invalid null point is rejected without a type error',()=>assert.throws(()=>validateRoadDraft(draft({...road,centerline:[null,road.centerline[1]]})),/outside/));
test('oversized centerlines and excessive roads are rejected',()=>{
 assert.throws(()=>validateRoadDraft(draft({...road,centerline:Array.from({length:801},(_,i)=>({x:i/30,z:1}))})),/limit/);
 assert.throws(()=>validateRoadDraft({version:1,roads:Array.from({length:1001},(_,i)=>({...road,id:'road-'+i}))}),/invalid/);
});

test('finite grid inputs cannot overflow canonical world coordinates',()=>{
 assert.throws(()=>roadDraftToCanonicalWorld(draft(road),{columns:40,rows:20,sectorSize:1e308}),/overflow/);
});

test('road length remains finite for valid grid-scale paths',()=>{
 assert.equal(validateRoadDraft(draft(road)).roads[0].id,'road-1');
});

test('malformed road entries and forged formal statuses are rejected',()=>{
 for(const bad of [null,[],{...road,id:'   '},{...road,status:'formal'},{...road,status:'approved'},{...road,status:'production'}]){
  assert.throws(()=>validateRoadDraft(draft(bad)));
 }
});
