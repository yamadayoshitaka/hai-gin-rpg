import test from 'node:test';import assert from 'node:assert/strict';
import {swimTick,SWIM_RULES} from '../ui/swim-survival.mjs';
const init=()=>({hp:100,stamina:100,alive:true});
test('swimming drains stamina; shallow water recovers',()=>{
 let s=init();for(let i=0;i<10;i++)s=swimTick(s,{depthM:2,dt:1/2});
 assert.equal(s.stamina,80);assert.equal(s.hp,100);
 for(let i=0;i<10;i++)s=swimTick(s,{depthM:0,dt:.25});
 assert.equal(s.stamina,100);
});
test('continuous swimming eventually causes drowning and death',()=>{
 let s=init();for(let i=0;i<200;i++)s=swimTick(s,{depthM:2,dt:.25});
 assert.equal(s.stamina,0);assert.equal(s.hp,0);assert.equal(s.alive,false);
});
test('stamina depletion starts damage at the correct fractional second',()=>{
 let s={...init(),stamina:.5};
 s=swimTick(s,{depthM:2,dt:.25});
 assert.equal(s.stamina,0);assert.equal(s.hp,98.75);
});
test('dead characters do not regain HP on land',()=>{
 let s={...init(),hp:0,stamina:0};s=swimTick(s,{depthM:0,dt:.25});
 assert.equal(s.hp,0);assert.equal(s.alive,false);
});
