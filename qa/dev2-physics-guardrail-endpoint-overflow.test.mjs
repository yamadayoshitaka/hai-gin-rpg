import test from 'node:test';
import assert from 'node:assert/strict';
import {guardrailSupportHeight} from '../dev2/ui/guardrail-terrain-support.mjs';
test('overflowed guardrail sample positions are rejected before terrain sampling',()=>{
 let calls=0;
 assert.throws(()=>guardrailSupportHeight(()=>{calls++;return 0},Number.MAX_VALUE,0,1,0,Number.MAX_VALUE),/INVALID_GUARDRAIL_SAMPLE_POSITION/);
 assert.equal(calls,0);
});
