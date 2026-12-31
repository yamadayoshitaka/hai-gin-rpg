import test from 'node:test';
import assert from 'node:assert/strict';
import {guardrailSupportHeight} from '../dev2/ui/guardrail-terrain-support.mjs';
test('normalized diagonal tangent keeps support sampling finite',()=>{
 const positions=[];
 const result=guardrailSupportHeight((x,z)=>{positions.push([x,z]);return 2},0,0,3,4);
 assert.equal(result,2);
 assert.equal(positions.length,3);
 assert.ok(positions.flat().every(Number.isFinite));
});
