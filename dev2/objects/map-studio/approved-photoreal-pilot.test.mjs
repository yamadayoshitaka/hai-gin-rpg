import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {planApprovedPilot,REQUIRED} from './approved-photoreal-pilot.mjs';
const read=u=>JSON.parse(readFileSync(new URL(u,import.meta.url),'utf8'));
const layout=read('./erindor-field.json');
const registry=read('../registry.json');

test('the current 22 unapproved assets NEVER enter the 2D canonical field',()=>{
 const before=JSON.stringify(layout);
 const r=planApprovedPilot(layout,registry);
 assert.equal(r.ok,false);
 assert.deepEqual(new Set(r.blocked),new Set(Object.values(REQUIRED)));
 assert.equal(r.placements.length,0);
 assert.equal(JSON.stringify(layout),before);
});
test('existing user placements never overwritten even if later approvals exist',()=>{
 const r=planApprovedPilot({...layout,placements:[{assetId:'SAVED_USER_OBJECT',x:1,z:1}]},registry);
 assert.equal(r.ok,false);assert.deepEqual(r.blocked,['CANONICAL_2D_HAS_USER_PLACEMENTS']);
});
test('a fully approved synthetic contract can compile but is NOT committed to the real registry',()=>{
 const q={photorealistic:true,geometry:true,pbrMaterials:true,seams:true,mobilePerformance:true,evidence:'UNIT_TEST_FIXTURE_NOT_REAL_APPROVAL'};
 const rows=Object.values(REQUIRED).map(id=>({
  id,categoryId:'map_tile',status:'approved',approved:true,active:true,
  qualityReview:q,activeModel:'generated/'+id+'/near.glb',
  activeModelSha256:'a'.repeat(64),
  surface:{repoPath:'dev2-modules/objects/generated/'+id+'/near.glb'},
  lodModels:Object.fromEntries(['near','mid','far'].map(l=>[l,{repoPath:'dev2-modules/objects/generated/'+id+'/'+l+'.glb'}])),
  collision:{walkable:true}
 }));
 const r=planApprovedPilot(layout,{items:rows});
 assert.equal(r.ok,true);assert.equal(r.placements.length,576);
 assert(r.compiledCount>=576);
 assert.equal(registry.items.filter(x=>x.approved).length,0);
});
