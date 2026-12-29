import test from 'node:test';
import assert from 'node:assert/strict';
import {classifyCoastalTerrain} from '../ui/terrain-coast-profile.mjs';
test('land and seabed are classified from the same terrain surface',()=>{
 const sample=(x,z)=>x;
 const land=classifyCoastalTerrain(sample,0,2,0);
 assert.equal(land.underwater,false);
 assert.equal(land.waterDepthM,0);
 assert.equal(land.supportSurface,'terrain_layer_1');
 const seabed=classifyCoastalTerrain(sample,0,-2,0);
 assert.equal(seabed.underwater,true);
 assert.equal(seabed.waterDepthM,2);
});
test('shoreline transition is detectable and steep sides are not walkable',()=>{
 const sample=(x,z)=>x*2;
 const shore=classifyCoastalTerrain(sample,0,.25,0,{probeM:1,walkableMaxSlopeDeg:40});
 assert.equal(shore.coastlineTransition,true);
 assert.equal(shore.walkable,false);
});
