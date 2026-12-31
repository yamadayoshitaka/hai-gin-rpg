import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createSavedAvatarRuntime} from '../dev2/ui/base-saved-avatar-runtime.mjs';
import {compileTerrainLayer} from '../dev2/ui/terrain-layer-runtime.mjs';
const saved=JSON.parse(readFileSync(new URL('../dev2/erindor-natural-base-placements.json',import.meta.url),'utf8'));
const world={columns:40,rows:20,sectorSize:256};
test('saved-2D runtime derives actual triangle support and lands avatar at the exact terrain',()=>{
 const runtime=createSavedAvatarRuntime({savedBases:saved,world});
 const terrain=compileTerrainLayer(saved,world,8);
 const x=12*256+128,z=7*256+128,ground=terrain.height(x,z);
 assert.equal(runtime.supportAt(x,z),ground);
 let state={y:ground+20,vy:0,hp:100,maxHp:100,submergedSeconds:0,diveStartHp:100};
 let landed=false;
 for(let i=0;i<100;i++){state=runtime.advance(state,{dt:0.05,worldX:x,worldZ:z});landed ||= state.landed;}
 assert.equal(landed,true);assert.equal(state.y,ground);assert.equal(state.vy,0);
});
test('saved runtime rejects incomplete 2D map and invalid terrain resolution',()=>{
 assert.throws(()=>createSavedAvatarRuntime({savedBases:{...saved,basePlacements:saved.basePlacements.slice(1)},world}),/共通ベース区画不足|sector count mismatch/);
 assert.throws(()=>createSavedAvatarRuntime({savedBases:saved,world,segments:0}),/invalid saved avatar runtime inputs/);
});

test('actual ocean-floor support accumulates underwater exposure to the 30-second drowning gate',()=>{
 const runtime=createSavedAvatarRuntime({savedBases:saved,world});
 let ocean=null;
 for(const base of saved.basePlacements){
  const [col,row]=base.geometry.gridIndex;
  const x=(col+0.5)*world.sectorSize,z=(row+0.5)*world.sectorSize;
  const y=runtime.supportAt(x,z);
  if(y<runtime.seaLevel){ocean={x,z,y};break;}
 }
 assert.ok(ocean,'saved canonical map must contain actual seabed below sea level');
 let state={y:ocean.y,vy:0,hp:100,maxHp:100,submergedSeconds:0,diveStartHp:100};
 for(let i=0;i<600;i++)state=runtime.advance(state,{dt:0.05,worldX:ocean.x,worldZ:ocean.z});
 assert.equal(state.y,ocean.y);
 assert.equal(state.submergedSeconds,30);
 assert.equal(state.hp,0);
 assert.equal(state.dead,true);
});

test('canonical movement crosses a saved sector boundary and samples the destination terrain',()=>{
 const runtime=createSavedAvatarRuntime({savedBases:saved,world});
 const x=255.9,z=128;
 const state={x,z,y:runtime.supportAt(x,z)+1,vy:0,hp:100,maxHp:100,submergedSeconds:0,diveStartHp:100};
 const next=runtime.move(state,{dt:0.1,axisX:1,axisZ:0,speed:3});
 assert.ok(next.x>256);
 assert.equal(next.z,z);
 assert.equal(next.y>=runtime.supportAt(next.x,next.z),true);
 assert.equal(state.x,x,'canonical movement must not mutate input state');
});
test('canonical movement refuses outside-world travel and invalid joystick magnitude',()=>{
 const runtime=createSavedAvatarRuntime({savedBases:saved,world});
 const state={x:0.1,z:128,y:100,vy:0,hp:100,maxHp:100,submergedSeconds:0,diveStartHp:100};
 assert.throws(()=>runtime.move(state,{dt:0.1,axisX:-1,axisZ:0,speed:3}),/outside canonical world/);
 assert.throws(()=>runtime.move(state,{dt:0.1,axisX:1,axisZ:1,speed:3}),/invalid avatar movement/);
 assert.equal(state.x,0.1);
});

test('dead avatar cannot move across canonical sectors or revive from joystick input',()=>{
 const runtime=createSavedAvatarRuntime({savedBases:saved,world});
 const x=255.9,z=128;
 const state={x,z,y:runtime.supportAt(x,z),vy:0,hp:0,maxHp:100,submergedSeconds:30,diveStartHp:100,dead:true};
 const next=runtime.move(state,{dt:0.1,axisX:1,axisZ:0,speed:3});
 assert.notEqual(next,state);
 assert.deepEqual(next,state);
 assert.equal(next.x,x);
 assert.equal(next.hp,0);
 assert.equal(next.dead,true);
});
