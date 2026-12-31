import test from 'node:test';
import assert from 'node:assert/strict';
import {guardrailSupportHeight} from '../dev2/ui/guardrail-terrain-support.mjs';
test('guardrail support height remains deterministic on flat ground',()=>assert.equal(guardrailSupportHeight(()=>3,10,10,1,0),3));
test('guardrail support caps lift at cliff edge',()=>assert.equal(guardrailSupportHeight((x)=>x>0?10:0,0,0,1,0),.65));
