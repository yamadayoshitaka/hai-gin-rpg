import {test} from 'node:test';
import assert from 'node:assert/strict';
import {launchRecovery,stepRecovery,GRAVITY} from '../src/product-game/recovery-physics.mjs';
const floor=(a,b)=>b.y<=0?{position:{...b,y:0},normal:{x:0,y:1,z:0}}:null;
test('vertical trajectory and landing',()=>{
 const s=launchRecovery({x:0,y:0,z:0},{x:0,z:0},{speed:0,vertical:6});
 stepRecovery(s,.25,floor);
 assert.ok(Math.abs(s.position.y-(6*.25-GRAVITY*.25**2/2))<1e-8);
 for(let i=0;i<180&&s.phase==='airborne';i++)stepRecovery(s,1/60,floor);
 assert.equal(s.phase,'down');assert.equal(s.position.y,0);
 assert.deepEqual(s.velocity,{x:0,y:0,z:0});
});
test('diagonal launch and wall collision',()=>{
 const s=launchRecovery({x:0,y:0,z:0},{x:1,z:1});
 const sweep=(a,b)=>b.x>0.2?{position:{...b,x:.2},normal:{x:-1,y:0,z:0}}:floor(a,b);
 stepRecovery(s,.25,sweep);
 assert.ok(s.position.x<=.2);assert.equal(s.velocity.x,0);assert.ok(s.position.z>0);
});
test('ceiling removes upward velocity',()=>{
 const s=launchRecovery({x:0,y:0,z:0},{x:0,z:0});
 stepRecovery(s,.25,(a,b)=>b.y>.3?{position:{...b,y:.3},normal:{x:0,y:-1,z:0}}:floor(a,b));
 assert.ok(s.velocity.y<=0);assert.ok(s.position.y<=.3);
});
test('invalid delta rejected',()=>{
 const s=launchRecovery({x:0,y:0,z:0},{x:1,z:0});
 assert.throws(()=>stepRecovery(s,-1,floor),TypeError);
});
