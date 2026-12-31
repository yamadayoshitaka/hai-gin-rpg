import test from 'node:test';
import assert from 'node:assert/strict';
import {guardrailClearsJunction} from '../dev2/ui/road-junction-guardrail.mjs';
test('valid clearance excludes intersection',()=>assert.equal(guardrailClearsJunction({x:0,z:0},[{x:1,z:1}],5),false));
test('malformed junctions and radius fail closed',()=>{
 for(const [point,junctions,radius] of [[null,[],5],[{x:0,z:0},[null],5],[{x:0,z:0},[],Infinity],[{x:0,z:0},[], -1]])
  assert.throws(()=>guardrailClearsJunction(point,junctions,radius),/INVALID_GUARDRAIL_POSITION/);
});
