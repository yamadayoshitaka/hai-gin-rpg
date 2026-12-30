import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';

const html=readFileSync(new URL('../dev2/erindor-walk-prototype.html',import.meta.url),'utf8');
const terrain=JSON.parse(readFileSync(new URL('../dev2/erindor-natural-base-placements.json',import.meta.url),'utf8'));

test('walking viewer compiles canonical 800-sector terrain and uses its height for capsule sweep',()=>{
 assert.match(html,/fetch\('\.\/erindor-natural-base-placements\.json'/);
 assert.match(html,/bases\.basePlacements\.length!==800/);
 assert.match(html,/const layer1=compileTerrainLayer\(bases,WORLD,8\)/);
 assert.match(html,/const \{vertexHeight,height,normalAt,seaLevel,oceanFloor\}=layer1/);
 assert.match(html,/const safeHeight=\(x,z\)=>height\(/);
 assert.match(html,/sweepCapsule\(\{x,z,y:avatarY,targetX:slideForest\.x,targetZ:slideForest\.z,height:safeHeight,normalAt/);
});

test('gravity and water physics use the same terrain collision support and sea level',()=>{
 assert.match(html,/const terrainY=sweep\.supportY/);
 assert.match(html,/const waterSurfaceY=seaLevel/);
 assert.match(html,/shouldEnterSwimming\(\{waterY:waterSurfaceY,terrainY,avatarY/);
 assert.match(html,/stepDive\(\{y:avatarY,velocity:verticalSpeed,terrainY,waterY:waterSurfaceY/);
 assert.match(html,/stepGroundVertical\(\{y:avatarY,velocity:verticalSpeed,fallStartY,supportY:terrainY/);
});

test('terrain base collision remains registered and all 800 sectors have three layers',()=>{
 assert.equal(terrain.basePlacements.length,800);
 for(const base of terrain.basePlacements){
  assert.equal(base.geometry.collision.mode,'heightfield',base.sectorId);
  assert.deepEqual(base.layerStack.map(layer=>layer.layer),[1,2,3],base.sectorId);
 }
});
