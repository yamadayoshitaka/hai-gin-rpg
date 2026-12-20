import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {bakeBuildings,buildingCollision,buildingGround,buildingBlocked,liftCabinFloor,liftCabinPose,liftShaftEntryBlocked} from '../src/product-game/map-studio-buildings.mjs';
const master=JSON.parse(fs.readFileSync('data/map-studio/objects.json'));
test('royal shaft moved behind stair flights: all original floor holes filled, new platform and stops aligned',()=>{
 const baked=bakeBuildings({buildings:[{id:'castle',objectId:'arch-assembly-royal-castle',position:[0,0,0],yaw:0,scale:1}]},master),parts=buildingCollision(baked),floor=liftCabinFloor(parts,'castle');
 assert.ok(floor);assert.equal(floor.top.x,6);assert.equal(floor.top.z,-25);
 const stops=baked.definitions['arch-assembly-royal-castle'].mapFeatures.filter(f=>f.type==='lift');
 assert.equal(stops.length,8);
 for(const f of stops){const y=f.position[1];assert.equal(f.position[2],-25);
  const moved=liftCabinPose(baked,'castle',y-.5,true);assert.ok(moved);
  assert.equal(liftCabinFloor(moved.collision,'castle').max[1],y);
  assert.equal(liftShaftEntryBlocked(parts,moved.collision,'castle',6,-25,y,y),false);
  assert.ok(Math.abs(buildingGround(parts,6,5,-100,y)-y)<.51,'old stair exit has floor '+y);
  if(y!==-9.5&&y!==.5)assert.ok(buildingGround(parts,6,-25,-100,y)<y-1,'new shaft clear '+y);
  assert.ok(Math.abs(buildingGround(parts,6,-22.5,-100,y)-y)<.51,'adjacent landing '+y);
  const all=[...parts.filter(p=>!p.path.includes('/lift-cabin/')),...moved.collision];for(let z=-25;z<=-22.5;z+=.1){assert.equal(buildingBlocked(all,6,z,y,.28,1.75),false,'open boarding path '+y+' '+z);assert.ok(Math.abs(buildingGround(all,6,z,-100,y)-y)<.51);}
 }
});
