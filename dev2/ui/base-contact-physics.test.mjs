import assert from 'node:assert/strict';
import {terrainContact,projectToContactPlane,resolveBaseMotion,slopeGravityStep,baseSurfaceFriction,baseSupportTransition,carrySlideMomentum,WORLD_GRAVITY_MPS2} from './base-contact-physics.mjs';
const flat={height:()=>0,normalAt:()=>[0,1,0]};
assert.equal(WORLD_GRAVITY_MPS2,9.81);
assert.deepEqual(projectToContactPlane([2,-3,4],[0,1,0]),[2,0,4]);
assert.equal(resolveBaseMotion({layer:flat,x:0,z:0,targetX:1,targetZ:1}).x,1);
const steep={height:(x)=>x*2,normalAt:()=>[-2/Math.sqrt(5),1/Math.sqrt(5),0]};
assert.ok(terrainContact(steep,0,0).slopeDeg>60);
const blocked=resolveBaseMotion({layer:steep,x:0,z:0,targetX:1,targetZ:0});
assert.equal(blocked.blocked,true);
assert.equal(blocked.x,0);
const sliding=resolveBaseMotion({layer:steep,x:1,z:0,targetX:0,targetZ:0});
assert.equal(sliding.sliding,true);
assert.ok(sliding.x<1);
console.log('Base contact physics tests passed');

const steepSlide=slopeGravityStep({normal:[-2,1,0],dt:1/60});
assert.equal(steepSlide.sliding,true);
assert.ok(steepSlide.dx<0,'gravity slides downhill along negative X');
assert.ok(steepSlide.velocityX<0);
assert.equal(slopeGravityStep({normal:[0,1,0],dt:1/60}).sliding,false);
assert.equal(slopeGravityStep({normal:[-2,1,0],dt:0}).dx,0);

assert.ok(baseSurfaceFriction('ERD_SURFACE_ROCK')<baseSurfaceFriction('ERD_SURFACE_SAND'));
assert.equal(baseSurfaceFriction('unknown'),.55);
const rockSlide=slopeGravityStep({normal:[-2,1,0],dt:1/60,friction:baseSurfaceFriction('ERD_SURFACE_ROCK')});
const sandSlide=slopeGravityStep({normal:[-2,1,0],dt:1/60,friction:baseSurfaceFriction('ERD_SURFACE_SAND')});
assert.ok(Math.abs(rockSlide.dx)>Math.abs(sandSlide.dx));

assert.equal(baseSupportTransition({feetY:5,supportY:1}).airborne,true);
assert.equal(baseSupportTransition({feetY:5,supportY:4.8}).airborne,false);
assert.equal(baseSupportTransition({feetY:5,supportY:5}).dropM,0);

const airborneCarry=carrySlideMomentum({velocityX:3,velocityZ:-2,dt:1/60,airborne:true});
assert.ok(airborneCarry.dx>0&&airborneCarry.dz<0);
assert.ok(airborneCarry.velocityX>0&&airborneCarry.velocityX<3);
assert.equal(carrySlideMomentum({velocityX:3,airborne:false}).dx,0);
assert.equal(carrySlideMomentum({velocityX:3,airborne:true,swimming:true}).dx,0);
