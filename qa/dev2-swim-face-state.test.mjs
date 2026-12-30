import test from 'node:test';
import assert from 'node:assert/strict';
import {swimFaceState,SURFACE_FACE_CLEARANCE_M} from '../dev2/ui/swim-face-clearance.mjs';
test('normal kicking with 12cm nose clearance is breathable',()=>{const s=swimFaceState({feetY:3.62,faceOffsetM:1.5,waterY:5});assert.equal(s.mode,'surface_swim');assert.equal(s.breathable,true);assert.ok(s.clearanceM>=SURFACE_FACE_CLEARANCE_M-.001)});
test('diving is based on actual face submersion',()=>{const s=swimFaceState({feetY:3,faceOffsetM:1.5,waterY:5,diving:true});assert.equal(s.mode,'dive');assert.equal(s.submerged,true)});
