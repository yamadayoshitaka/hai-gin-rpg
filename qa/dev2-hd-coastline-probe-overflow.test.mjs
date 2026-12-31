import test from 'node:test';
import assert from 'node:assert/strict';
import {classifyCoastalTerrain} from '../dev2/ui/terrain-coast-profile.mjs';
test('coastline rejects overflowed probe coordinates before sampling',()=>{
 let calls=0;
 assert.throws(()=>classifyCoastalTerrain(()=>{calls++;return 0},0,Number.MAX_VALUE,0,{probeM:Number.MAX_VALUE}),/invalid coastline probe coordinates/);
 assert.equal(calls,0);
});
test('coastline rejects probe displacement below representable precision',()=>assert.throws(()=>classifyCoastalTerrain(()=>0,0,1e20,0,{probeM:1}),/invalid coastline probe coordinates/));
test('coastline rejects overflowed gradients',()=>assert.throws(()=>classifyCoastalTerrain((x)=>x>0?1e308:-1e308,0,0,0),/invalid coastline gradient/));
