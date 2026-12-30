import test from 'node:test';
import assert from 'node:assert/strict';
import {swimFaceState} from '../ui/swim-face-clearance.mjs';
test('T05 rejects overflowing face clearance instead of misclassifying breathing',()=>{
 assert.throws(()=>swimFaceState({feetY:1e308,faceOffsetM:1e308,waterY:0}),/overflow/);
 assert.throws(()=>swimFaceState({feetY:1e308,faceOffsetM:1,waterY:-1e308}),/overflow/);
});
test('T05 normal face clearance identifies submerged and breathing',()=>{
 assert.equal(swimFaceState({feetY:-2,faceOffsetM:1.5,waterY:0}).submerged,true);
 assert.equal(swimFaceState({feetY:0,faceOffsetM:1.5,waterY:0}).breathable,true);
});
