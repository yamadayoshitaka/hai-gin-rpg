import test from 'node:test';
import assert from 'node:assert/strict';
import {sweepCapsule} from '../dev2/ui/terrain-capsule-physics.mjs';
const defaults={x:0,z:0,y:0,targetX:1,targetZ:0,height:()=>0};
test('capsule sweep rejects unsafe distances and excessive samples',()=>{
 for(const options of [{targetX:101},{targetX:Infinity},{radius:1e-8},{radius:0},{maxSlopeDeg:90}]){
  assert.throws(()=>sweepCapsule({...defaults,...options}));
 }
});
test('capsule sweep retains normal flat-terrain movement',()=>{
 const result=sweepCapsule(defaults);
 assert.ok(Math.abs(result.x-1)<1e-9);
 assert.equal(result.supportY,0);
});
