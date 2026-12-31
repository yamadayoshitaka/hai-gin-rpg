import test from 'node:test';
import assert from 'node:assert/strict';
import {roadJunctions} from '../dev2/ui/road-junction-guardrail.mjs';
test('junction scanner rejects malformed road and vertex',()=>{
 for(const roads of [[null],[{id:'a',centerline:[null,{x:1,z:1}]}],[{id:'a',centerline:[{x:0,z:0}]}]])
  assert.throws(()=>roadJunctions(roads),/INVALID_JUNCTION_ROAD/);
});
test('junction scanner rejects overflowed segment length',()=>assert.throws(()=>roadJunctions([{id:'a',centerline:[{x:-1e308,z:0},{x:1e308,z:0}]}]),/INVALID_JUNCTION_SEGMENT/));
test('ordinary intersecting roads preserve junction',()=>{
 const roads=[{id:'a',centerline:[{x:-10,z:0},{x:10,z:0}]},{id:'b',centerline:[{x:0,z:-10},{x:0,z:10}]}];
 assert.deepEqual(roadJunctions(roads),[{x:0,z:0}]);
});
