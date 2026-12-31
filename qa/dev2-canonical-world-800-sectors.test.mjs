import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createCanonicalWorldSupport,createSavedBaseWorldSupport} from '../dev2/ui/base-canonical-world-support.mjs';
import {compileTerrainLayer} from '../dev2/ui/terrain-layer-runtime.mjs';
const saved=JSON.parse(readFileSync(new URL('../dev2/erindor-natural-base-placements.json',import.meta.url),'utf8'));
const plan=JSON.parse(readFileSync(new URL('../dev2/erindor-800-sectors.json',import.meta.url),'utf8'));
const world={columns:40,rows:20,sectorSize:256};
test('all 800 saved 2D base sectors are the only canonical support inputs',()=>{
 assert.equal(saved.basePlacements.length,800);
 assert.equal(plan.sectors.length,800);
 const keys=new Set(plan.sectors.map(s=>s.index.join(',')));
 assert.equal(keys.size,800);
 const ids=new Set(saved.basePlacements.map(s=>s.sectorId));
 assert.equal(ids.size,800);
 for(const base of saved.basePlacements){
  assert.ok(keys.has(base.geometry.gridIndex.join(',')),base.sectorId);
  assert.equal(base.geometry.sizeM[0],world.sectorSize);
  assert.equal(base.geometry.sizeM[1],world.sectorSize);
 }
 let calls=0;
 const terrain={seaLevel:0,height:(x,z)=>{calls++;return x+z;}};
 const support=createCanonicalWorldSupport({terrain,world,sectors:saved.basePlacements});
 assert.equal(support.supportAt(0,0),0);
 assert.equal(support.supportAt(255.9,0),255.9);
 assert.equal(support.supportAt(256,0),256);
 assert.equal(support.supportAt(39*256+128,19*256+128),59*256);
 assert.equal(calls,4);
 assert.throws(()=>support.supportAt(40*256,0),/outside canonical world/);
 assert.equal(calls,4);
});
test('removing a saved sector makes its location unwalkable, not implicitly generated',()=>{
 const missing=saved.basePlacements.find(s=>s.geometry.gridIndex[0]===12&&s.geometry.gridIndex[1]===7);
 assert.ok(missing);
 const remaining=saved.basePlacements.filter(s=>s!==missing);
 const support=createCanonicalWorldSupport({terrain:{seaLevel:0,height:()=>0},world,sectors:remaining});
 assert.throws(()=>support.supportAt(12*256+10,7*256+10),/unregistered canonical sector/);
});

test('actual canonical terrain triangle height is used for support on both sides of a saved sector boundary',()=>{
 const terrain=compileTerrainLayer(saved,world,8);
 const support=createCanonicalWorldSupport({terrain,world,sectors:saved.basePlacements});
 for(const [x,z] of [[256-0.01,128],[256,128],[256+0.01,128],[12*256+128,7*256+128],[39*256+128,19*256+128]]){
  const expected=terrain.height(x,z);
  assert.ok(Number.isFinite(expected));
  assert.equal(support.supportAt(x,z),expected);
 }
});

test('actual 800-sector triangle terrain supports falling avatar without using layer-3 geometry',()=>{
 const terrain=compileTerrainLayer(saved,world,8);
 const support=createCanonicalWorldSupport({terrain,world,sectors:saved.basePlacements});
 const x=12*256+128,z=7*256+128,ground=terrain.height(x,z);
 let state={y:ground+20,vy:0,hp:100,maxHp:100,submergedSeconds:0,diveStartHp:100};
 let landed=false;
 for(let i=0;i<100;i++){
  state=support.advance(state,{dt:0.05,worldX:x,worldZ:z});
  landed ||= state.landed;
 }
 assert.equal(landed,true);
 assert.equal(state.y,ground);
 assert.equal(state.vy,0);
});

test('every one of 800 saved sector centers resolves to the same triangle height as the rendered layer-1 terrain',()=>{
 const terrain=compileTerrainLayer(saved,world,8);
 const support=createCanonicalWorldSupport({terrain,world,sectors:saved.basePlacements});
 for(const base of saved.basePlacements){
  const [col,row]=base.geometry.gridIndex;
  const x=(col+0.5)*world.sectorSize,z=(row+0.5)*world.sectorSize;
  const expected=terrain.height(x,z);
  assert.ok(Number.isFinite(expected),base.sectorId);
  assert.equal(support.supportAt(x,z),expected,base.sectorId);
 }
});

test('saved-2D-to-avatar support bridge accepts complete real canonical map and fails closed on partial saves',()=>{
 const terrain=compileTerrainLayer(saved,world,8);
 const support=createSavedBaseWorldSupport({savedBases:saved,terrain,world});
 const x=12*256+128,z=7*256+128;
 assert.equal(support.supportAt(x,z),terrain.height(x,z));
 assert.throws(()=>createSavedBaseWorldSupport({savedBases:{basePlacements:saved.basePlacements.slice(1)},terrain,world}),/sector count mismatch/);
 assert.throws(()=>createSavedBaseWorldSupport({savedBases:saved,terrain:{seaLevel:0},world}),/compiled canonical terrain required/);
});
