import test from 'node:test';
import assert from 'node:assert/strict';
import {guardrailSupportHeight} from '../dev2/ui/guardrail-terrain-support.mjs';

test('guardrail support samples canonical terrain at both rail endpoints',()=>{
 const height=(x,z)=>x*.1+z*.05;
 assert.equal(guardrailSupportHeight(height,0,0,1,0),.12);
});
test('guardrail support refuses direction overflow instead of silently using NaN terrain samples',()=>{
 const height=()=>0;
 assert.throws(()=>guardrailSupportHeight(height,0,0,Number.MAX_VALUE,Number.MAX_VALUE),/INVALID_GUARDRAIL_TANGENT/);
});
test('guardrail support rejects nonfinite terrain samples',()=>{
 assert.throws(()=>guardrailSupportHeight(()=>Infinity,0,0,1,0),/INVALID_TERRAIN_SUPPORT_HEIGHT/);
});
