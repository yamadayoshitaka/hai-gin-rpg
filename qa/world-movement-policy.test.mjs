import test from 'node:test';
import assert from 'node:assert/strict';
import {slopeTravel,walkableNormal,movementBudget,MAX_WALK_GRADE} from '../src/world-movement-policy.mjs';
test('ordinary inclines retain flat-ground horizontal speed at 15/30/60 FPS',()=>{for(const fps of [15,30,60])for(const grade of [-.65,-.3,0,.3,.65]){let x=0,y=0;for(let i=0;i<fps*5;i++){const d=5.6/fps,p=slopeTravel(y,y+d*grade,y+(d+.45)*grade,d);assert.ok(p.walkable);assert.ok(!p.blocked);x+=d;y+=p.rise;}assert.ok(Math.abs(x-28)<1e-9);assert.ok(Math.abs(y-x*grade)<1e-9);}});
test('cliffs and missing ground are never traversed by ramp snapping',()=>{assert.ok(slopeTravel(0,1,2,.1).blocked);assert.equal(slopeTravel(0,-1,-2,.1).walkable,false);assert.equal(slopeTravel(0,null,2,.1).walkable,false);assert.equal(slopeTravel(0,.02,null,.1).walkable,false);assert.ok(walkableNormal(1));assert.ok(!walkableNormal(0));assert.ok(MAX_WALK_GRADE<1);});
test('pressure lowers noncritical update frequency, not movement or collision quality',()=>{const a=movementBudget({fps:60,cpu:12,calls:350}),b=movementBudget({fps:28,cpu:30,calls:706});assert.ok(b.detailMs>a.detailMs&&b.visibilityMs>a.visibilityMs&&b.chunkMs>a.chunkMs);assert.equal(a.propsRange,b.propsRange);assert.ok(movementBudget({quality:0}).propsRange<movementBudget({quality:2}).propsRange);});

import {readWalkStick,wallTravel,boxContact} from '../src/world-movement-policy.mjs';
test('stick rejects drift, preserves full forward speed and supports diagonal movement',()=>{
 assert.deepEqual(readWalkStick(.07,.07),{x:0,y:0,axis:''});
 const v=readWalkStick(.15,-1);
 assert.equal(v.x,0);assert.equal(v.y,-1);
 assert.equal(readWalkStick(.21,-1,v.axis).x,0);
 assert.ok(readWalkStick(.34,-1,v.axis).x>0);
 const d=readWalkStick(1,-1);assert.ok(Math.abs(d.x+d.y)<1e-9);
 assert.ok(Math.abs(Math.hypot(d.x,d.y)-1)<1e-9);
 assert.ok(readWalkStick(.5,0).x<1);
});
test('contact projection never moves through a wall or accelerates the character',()=>{
 for(let deg=0;deg<360;deg+=5){
  const nx=Math.cos(deg*Math.PI/180),nz=Math.sin(deg*Math.PI/180);
  const s=wallTravel(-.1*nx-.4*nz,-.1*nz+.4*nx,nx,nz);
  assert.ok(Math.abs(nx*s.x+nz*s.z)<1e-8);
  assert.ok(Math.abs(Math.hypot(s.x,s.z)-.4)<1e-8);
  assert.equal(wallTravel(-nx,-nz,nx,nz),null);
 }
 const body={min:{x:-.2,z:-.2},max:{x:.2,z:.2}},wall={min:{x:.23,z:-5},max:{x:.26,z:5}};
 assert.deepEqual(boxContact(body,wall,.05,.09),{x:-1,z:0});
});
