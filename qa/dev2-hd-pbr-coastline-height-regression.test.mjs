import test from 'node:test';
import assert from 'node:assert/strict';
import {classifyCoastalTerrain} from '../dev2/ui/terrain-coast-profile.mjs';
test('canonical coastline remains classified from finite terrain samples',()=>{
 const result=classifyCoastalTerrain(()=>3,0,0,0);
 assert.equal(result.walkable,true);
 assert.equal(result.underwater,false);
});
test('invalid sampled heights cannot be treated as walkable',()=>{
 for(const bad of [NaN,Infinity,-Infinity])
  assert.throws(()=>classifyCoastalTerrain(()=>bad,0,0,0),/invalid coastline height/);
});
test('invalid walkable slope limits are rejected',()=>{
 for(const limit of [-1,91])
  assert.throws(()=>classifyCoastalTerrain(()=>0,0,0,0,{walkableMaxSlopeDeg:limit}),/invalid coastline probe/);
});
