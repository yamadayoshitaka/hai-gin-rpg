import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {compileTerrainLayer} from '../dev2/ui/terrain-layer-runtime.mjs';
import {sweepCapsule,stepGroundVertical} from '../dev2/ui/terrain-capsule-physics.mjs';
import {shouldEnterSwimming} from '../dev2/ui/terrain-swim-transition.mjs';
import {stepDive} from '../dev2/ui/terrain-dive.mjs';

const bases=JSON.parse(readFileSync(new URL('../dev2/erindor-natural-base-placements.json',import.meta.url),'utf8'));
const world={columns:40,rows:20,sectorSize:256};
const layer=compileTerrainLayer(bases,world,8);
const height=(x,z)=>layer.height(Math.max(0,Math.min(x,10240)),Math.max(0,Math.min(z,5120)));

test('actual terrain compiler exposes finite collision heights and normalized normals',()=>{
 for(const [x,z] of [[0,0],[256,256],[2048,1024],[5120,2560],[10240,5120]]){
  const y=height(x,z),n=layer.normalAt(x,z);
  assert.ok(Number.isFinite(y));
  assert.ok(n.every(Number.isFinite));
  assert.ok(Math.abs(Math.hypot(...n)-1)<1e-6);
 }
});

test('real layer-one terrain height is used by swept capsule support',()=>{
 const x=256,z=256,y=height(x,z)+.3;
 const result=sweepCapsule({x,z,y,targetX:x+.1,targetZ:z+.1,height,normalAt:layer.normalAt});
 assert.ok(Number.isFinite(result.supportY));
 assert.ok(result.supportY>=height(result.x,result.z)-1e-5);
});

test('gravity integration reaches shared terrain support without passing through it',()=>{
 const supportY=height(256,256);
 let y=supportY+5,velocity=0,fallStartY=null,landed=false;
 for(let i=0;i<100;i++){
  const result=stepGroundVertical({y,velocity,fallStartY,supportY,dt:1/60,hp:100});
  y=result.y;velocity=result.velocity;fallStartY=result.fallStartY;
  assert.ok(y>=supportY-1e-5);
  if(result.landed){landed=true;break;}
 }
 assert.equal(landed,true);
 assert.ok(y===supportY);
});

test('actual sea level and ocean floor provide valid water transition and dive floor',()=>{
 assert.ok(layer.oceanFloor<layer.seaLevel);
 const terrainY=layer.oceanFloor,waterY=layer.seaLevel,neckHeightM=1.6;
 assert.equal(shouldEnterSwimming({waterY,terrainY,avatarY:waterY-2,neckHeightM}),true);
 const result=stepDive({y:waterY-neckHeightM,velocity:0,terrainY,waterY,neckHeightM,dt:.5,diving:true,swimming:true});
 assert.ok(result.y>=terrainY+.15);
 assert.ok(Number.isFinite(result.velocity));
});
