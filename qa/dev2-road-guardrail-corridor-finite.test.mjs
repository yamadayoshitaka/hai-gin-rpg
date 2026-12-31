import test from 'node:test';
import assert from 'node:assert/strict';
import {guardrailClearsOtherRoadCorridors} from '../dev2/ui/road-junction-guardrail.mjs';
const candidate={x:0,z:0};
const road={id:'crossing',widthM:4,centerline:[{x:0,z:-10},{x:0,z:10}]};
test('guardrail corridor checks a finite registered road',()=>{
 assert.equal(guardrailClearsOtherRoadCorridors(candidate,'owner',[road]),false);
});
test('guardrail corridor rejects nonfinite half rail',()=>{
 for(const half of [Infinity,NaN,-1])
  assert.throws(()=>guardrailClearsOtherRoadCorridors(candidate,'owner',[road],half),/INVALID_GUARDRAIL_CORRIDOR/);
});
test('guardrail corridor rejects malformed road width',()=>{
 for(const widthM of [Infinity,NaN,0])
  assert.throws(()=>guardrailClearsOtherRoadCorridors(candidate,'owner',[{...road,widthM}]),/INVALID_REGISTERED_ROAD_CORRIDOR/);
});
