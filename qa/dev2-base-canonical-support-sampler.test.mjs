import test from 'node:test';
import assert from 'node:assert/strict';
import {createCanonicalSupportSampler,advanceAvatarOnCanonicalTerrain} from '../dev2/ui/base-canonical-support-sampler.mjs';
const world={columns:10,rows:10,sectorSize:100};
const sector={geometry:{gridIndex:[2,3]}};
const terrain={seaLevel:0,height:(x,z)=>x/100+z/100};
test('avatar support samples canonical layer-1 world coordinates only',()=>{
 const sampler=createCanonicalSupportSampler({terrain,world,sector});
 assert.equal(sampler.supportAt(25,50),5.75);
 const s={y:8,vy:0,hp:100,maxHp:100,submergedSeconds:0,diveStartHp:100};
 let next=s;
 for(let i=0;i<50;i++)next=advanceAvatarOnCanonicalTerrain(next,{dt:0.05,localX:25,localZ:50,sampler});
 assert.equal(next.y,5.75);
 assert.equal(next.submerged,false);
});
test('out-of-sector and malformed terrain fail closed instead of clamping to adjacent cells',()=>{
 const sampler=createCanonicalSupportSampler({terrain,world,sector});
 assert.throws(()=>sampler.supportAt(-1,5),/outside canonical sector/);
 assert.throws(()=>sampler.supportAt(101,5),/outside canonical sector/);
 assert.throws(()=>sampler.supportAt(NaN,5),/outside canonical sector/);
 assert.throws(()=>createCanonicalSupportSampler({terrain,world,sector:{geometry:{gridIndex:[10,0]}}}),/invalid canonical sector/);
 const broken=createCanonicalSupportSampler({terrain:{seaLevel:0,height:()=>NaN},world,sector});
 assert.throws(()=>broken.supportAt(5,5),/support height invalid/);
});
test('submerged support derives sea level from canonical terrain, not decorative layers',()=>{
 const sampler=createCanonicalSupportSampler({terrain:{seaLevel:2,height:()=>-4},world,sector});
 let s={y:-4,vy:0,hp:100,maxHp:100,submergedSeconds:0,diveStartHp:100};
 for(let i=0;i<600;i++)s=advanceAvatarOnCanonicalTerrain(s,{dt:.05,localX:20,localZ:20,sampler});
 assert.equal(s.hp,0);
 assert.equal(s.dead,true);
});

test('malformed grid dimensions, index arity and coordinate overflow are rejected',()=>{
 for(const bad of [{...world,columns:0},{...world,columns:2.5},{...world,rows:Infinity},{...world,sectorSize:1e308}]){
  assert.throws(()=>createCanonicalSupportSampler({terrain,world:bad,sector}),/invalid canonical sector/);
 }
 for(const gridIndex of [[2],[2,3,4],[-1,3],[2.5,3]]){
  assert.throws(()=>createCanonicalSupportSampler({terrain,world,sector:{geometry:{gridIndex}}}),/invalid canonical sector/);
 }
});

test('huge world bounds fail before calling the terrain sampler',()=>{
 let calls=0;
 const hugeWorld={columns:2,rows:2,sectorSize:1e308};
 const hugeSector={geometry:{gridIndex:[1,1]}};
 const hugeTerrain={seaLevel:0,height:()=>{calls++;return 0;}};
 assert.throws(()=>createCanonicalSupportSampler({terrain:hugeTerrain,world:hugeWorld,sector:hugeSector}),/invalid canonical sector geometry/);
 assert.equal(calls,0);
});

test('sector boundaries have a single canonical owner and never double-sample',()=>{
 const sampler=createCanonicalSupportSampler({terrain,world,sector});
 assert.equal(sampler.supportAt(0,0),5);
 assert.ok(Math.abs(sampler.supportAt(99.999,99.999)-6.99998)<1e-10);
 for(const [x,z] of [[100,0],[0,100],[100,100],[-0.001,0],[0,-0.001]]){
  assert.throws(()=>sampler.supportAt(x,z),/outside canonical sector/);
 }
 const east=createCanonicalSupportSampler({terrain,world,sector:{geometry:{gridIndex:[3,3]}}});
 assert.equal(east.supportAt(0,0),6);
});
