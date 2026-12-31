import test from 'node:test';
import assert from 'node:assert/strict';
import {advanceAvatarPhysics} from '../dev2/ui/base-avatar-physics-state.mjs';
const start={y:0,vy:0,hp:100,maxHp:100,submergedSeconds:0,diveStartHp:100};
test('canonical support stops gravity and never uses decorative layer 3',()=>{
 let s={...start,y:3};
 for(let i=0;i<30;i++)s=advanceAvatarPhysics(s,{dt:.05,supportHeight:0,seaLevel:-10});
 assert.equal(s.y,0);assert.equal(s.vy,0);assert.equal(s.submerged,false);
});
test('dive baseline is not subtracted twice each frame; 25 seconds grace then 30 seconds death',()=>{
 let s={...start,y:-2};
 for(let i=0;i<600;i++)s=advanceAvatarPhysics(s,{dt:.05,supportHeight:-2,seaLevel:0,damagePerSecond:12});
 assert.equal(s.hp,0);assert.equal(s.dead,true);assert.ok(s.submergedSeconds>=30-1e-9);
});
test('surfacing resets oxygen and dive HP baseline without healing damage',()=>{
 let s={...start,y:-2};
 for(let i=0;i<520;i++)s=advanceAvatarPhysics(s,{dt:.05,supportHeight:-2,seaLevel:0,damagePerSecond:12});
 assert.ok(s.hp<100&&s.hp>0);
 s=advanceAvatarPhysics({...s,y:2,vy:0},{dt:.05,supportHeight:1,seaLevel:0});
 assert.equal(s.submergedSeconds,0);assert.equal(s.diveStartHp,s.hp);
 const hp=s.hp;
 s=advanceAvatarPhysics({...s,y:-2,vy:0},{dt:.05,supportHeight:-2,seaLevel:0});
 assert.equal(s.hp,hp);assert.ok(s.submergedSeconds>0);
});
test('rejects invalid state rather than silently creating unregistered physics',()=>{
 assert.throws(()=>advanceAvatarPhysics({...start,y:NaN},{dt:.05,supportHeight:0,seaLevel:0}),/invalid/);
 assert.throws(()=>advanceAvatarPhysics(start,{dt:.2,supportHeight:0,seaLevel:0}),/invalid physics step/);
});

test('exact 25-second and 30-second thresholds remain stable at 20 Hz',()=>{
 let s={...start,y:-2};
 for(let i=0;i<499;i++)s=advanceAvatarPhysics(s,{dt:.05,supportHeight:-2,seaLevel:0});
 assert.equal(s.submergedSeconds,24.95);assert.equal(s.hp,100);assert.equal(s.drowning,false);
 s=advanceAvatarPhysics(s,{dt:.05,supportHeight:-2,seaLevel:0});
 assert.equal(s.submergedSeconds,25);assert.equal(s.drowning,true);assert.equal(s.hp,100);
 for(let i=500;i<600;i++)s=advanceAvatarPhysics(s,{dt:.05,supportHeight:-2,seaLevel:0});
 assert.equal(s.submergedSeconds,30);assert.equal(s.hp,0);assert.equal(s.dead,true);
});
