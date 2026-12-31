import test from 'node:test';
import assert from 'node:assert/strict';
import {createCanonicalWorldSupport} from '../dev2/ui/base-canonical-world-support.mjs';
const world={columns:2,rows:2,sectorSize:100};
const sector=(x,z)=>({geometry:{gridIndex:[x,z]}});
const terrain={seaLevel:0,height:(x,z)=>x/10+z/10};
test('cross-sector movement resolves registered canonical support at boundary',()=>{
 const support=createCanonicalWorldSupport({terrain,world,sectors:[sector(0,0),sector(1,0)]});
 assert.equal(support.supportAt(99.9,10),10.99);
 assert.equal(support.supportAt(100,10),11);
 let state={y:30,vy:0,hp:100,maxHp:100,submergedSeconds:0,diveStartHp:100};
 for(let i=0;i<60;i++)state=support.advance(state,{dt:.05,worldX:100,worldZ:10});
 assert.equal(state.y,11);assert.equal(state.landed,false);
});
test('unregistered sectors, duplicates and world edges fail closed',()=>{
 assert.throws(()=>createCanonicalWorldSupport({terrain,world,sectors:[sector(0,0),sector(0,0)]}),/duplicate canonical sector/);
 const support=createCanonicalWorldSupport({terrain,world,sectors:[sector(0,0)]});
 assert.throws(()=>support.supportAt(100,0),/unregistered canonical sector/);
 assert.throws(()=>support.supportAt(-1,0),/outside canonical world/);
 assert.throws(()=>support.supportAt(200,0),/outside canonical world/);
 assert.throws(()=>support.supportAt(NaN,0),/outside canonical world/);
});
test('water timer survives canonical sector crossing',()=>{
 const wet={seaLevel:3,height:()=>-2};
 const support=createCanonicalWorldSupport({terrain:wet,world,sectors:[sector(0,0),sector(1,0)]});
 let state={y:-2,vy:0,hp:100,maxHp:100,submergedSeconds:0,diveStartHp:100};
 for(let i=0;i<600;i++)state=support.advance(state,{dt:.05,worldX:i<300?99:101,worldZ:20});
 assert.equal(state.submergedSeconds,30);assert.equal(state.hp,0);assert.equal(state.dead,true);
});

test('world bounds overflow is rejected without sampling terrain',()=>{
 let calls=0;
 const untouched={seaLevel:0,height:()=>{calls++;return 0;}};
 assert.throws(()=>createCanonicalWorldSupport({terrain:untouched,world:{columns:2,rows:2,sectorSize:1e308},sectors:[sector(0,0)]}),/invalid canonical world bounds/);
 assert.equal(calls,0);
});

test('invalid canonical world terrain is rejected before any sector sample',()=>{
 for(const invalid of [null,{}, {seaLevel:0,height:42}, {seaLevel:NaN,height:()=>0}, {seaLevel:Infinity,height:()=>0}]){
  assert.throws(()=>createCanonicalWorldSupport({terrain:invalid,world,sectors:[sector(0,0)]}),/canonical terrain|canonical world sectors/);
 }
});
test('shared boundary is sampled only from the adjacent registered sector',()=>{
 const observed=[];
 const traced={seaLevel:0,height:(x,z)=>{observed.push([x,z]);return x+z;}};
 const support=createCanonicalWorldSupport({terrain:traced,world,sectors:[sector(0,0),sector(1,0)]});
 assert.equal(support.supportAt(100,25),125);
 assert.deepEqual(observed,[[100,25]]);
});
