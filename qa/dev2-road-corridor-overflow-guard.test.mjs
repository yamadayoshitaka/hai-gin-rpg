import test from 'node:test';
import assert from 'node:assert/strict';
import {guardrailClearsOtherRoadCorridors} from '../dev2/ui/road-junction-guardrail.mjs';
const p={x:0,z:0};
test('corridor rejects null, malformed and overflowed roads',()=>{
 for(const roads of [[null],[{id:'a',widthM:4,centerline:[null,{x:1,z:1}]}],[{id:'a',widthM:4,centerline:[{x:-1e308,z:0},{x:1e308,z:0}]}]])
  assert.throws(()=>guardrailClearsOtherRoadCorridors(p,'other',roads),/INVALID_REGISTERED_ROAD_CORRIDOR/);
});
test('corridor rejects missing candidate',()=>assert.throws(()=>guardrailClearsOtherRoadCorridors(null,'other',[]),/INVALID_GUARDRAIL_CORRIDOR/));
