import test from 'node:test';
import assert from 'node:assert/strict';
import {groundSealRects,containsXZ,safeTravelPosition} from '../src/world-travel-safety.mjs';
test('castle seam fills all unprotected exterior and preserves overlapping floor and portal footprints',()=>{const area=[0,20,0,20],cuts=[[4,8,3,11],[6,14,8,14]],r=groundSealRects(area,cuts,3);for(let x=.25;x<20;x+=.5)for(let z=.25;z<20;z+=.5)assert.equal(r.some(a=>containsXZ(a,x,z)),!cuts.some(a=>containsXZ(a,x,z)));assert.ok(r.length<20);});
test('river remains open and town seams covered',()=>{const r=groundSealRects([-57,57,0,156],[[-57,57,60,66]],6);assert.ok(r.some(a=>containsXZ(a,40,59)));assert.ok(r.some(a=>containsXZ(a,40,67)));assert.ok(!r.some(a=>containsXZ(a,40,63)));});
test('warp searches only valid bounded destinations and refuses water or invalid coordinates',()=>{assert.deepEqual(safeTravelPosition(5,8,()=>2),{x:5,y:2,z:8});assert.deepEqual(safeTravelPosition(0,0,(x,z)=>x>2?3:null,4),{x:3,y:3,z:0});assert.equal(safeTravelPosition(0,0,()=>null,2),null);assert.equal(safeTravelPosition(NaN,0,()=>0),null);});
