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
