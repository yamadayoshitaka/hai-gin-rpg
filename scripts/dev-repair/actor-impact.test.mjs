import test from 'node:test';import assert from 'node:assert/strict';import {collisionRecoil,updateStagger} from '../../src/product-game/actor-impact.mjs';
test('both actors recoil in opposite directions',()=>{const r=collisionRecoil({x:0,z:0},{x:.4,z:0});assert(r.a.x<0&&r.b.x>0);assert.equal(r.a.x,-r.b.x);});
test('repeated hits cause down and timed recovery',()=>{let s={};for(let i=0;i<4;i++)s=updateStagger(s,i*.1,{hit:30});assert(s.down);assert(!updateStagger(s,3).down);});
test('no collision outside radii',()=>assert.equal(collisionRecoil({x:0,z:0},{x:2,z:0}),null));
