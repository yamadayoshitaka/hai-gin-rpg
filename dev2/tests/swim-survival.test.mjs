import test from 'node:test';import assert from 'node:assert/strict';
import {swimTick} from '../ui/swim-survival.mjs';
const init=()=>({hp:100,stamina:100,alive:true,underwaterSeconds:0});
const tick=(s,seconds,submerged=true)=>{for(let i=0;i<seconds*4;i++)s=swimTick(s,{depthM:2,faceSubmerged:submerged,dt:.25});return s};
test('face underwater: 25 seconds safe, damage begins after',()=>{let s=tick(init(),25);assert.equal(s.hp,100);s=tick(s,.25);assert.equal(s.hp,95)});
test('face underwater: death at exactly 30 seconds',()=>{let s=tick(init(),29.75);assert.ok(s.hp>0);s=tick(s,.25);assert.equal(s.hp,0);assert.equal(s.alive,false)});
test('surface breath resets timer and prevents drowning',()=>{let s=tick(init(),24);s=tick(s,1,false);assert.equal(s.underwaterSeconds,0);s=tick(s,24);assert.equal(s.hp,100)});
test('water depth without face submersion does not cause drowning',()=>{let s=tick(init(),40,false);assert.equal(s.hp,100);assert.equal(s.underwaterSeconds,0)});
test('stamina drains separately from underwater breath',()=>{let s=tick(init(),5);assert.equal(s.stamina,80);assert.equal(s.hp,100)});
