import assert from 'node:assert/strict';
import {sweepCapsule,stepGroundVertical,capsuleSupport} from './terrain-capsule-physics.mjs';
import {baseSupportTransition,carrySlideMomentum} from './base-contact-physics.mjs';
import {shouldEnterSwimming} from './terrain-swim-transition.mjs';
import {stepDive} from './terrain-dive.mjs';
import {stepWaterVitals} from './water-vitals.mjs';
const dt=1/60;
const cliff=x=>x<0?12:0;
const support=capsuleSupport(cliff,-1,0);
let y=support,velocity=0,fallStartY=null,fallSeconds=0,hp=100;
const sweep=sweepCapsule({x:-1,z:0,y,targetX:1,targetZ:0,height:cliff,normalAt:()=>[0,1,0]});
assert.ok(sweep.x>.5,'capsule can pass a downward cliff ledge');
assert.ok(baseSupportTransition({feetY:y,supportY:sweep.supportY}).airborne,'cliff removes foot support');
const carried=carrySlideMomentum({velocityX:2,velocityZ:0,dt,airborne:true});
assert.ok(carried.dx>0,'fall retains slope horizontal momentum');
let landed=false;
for(let i=0;i<240;i++){
 const step=stepGroundVertical({y,velocity,fallStartY,fallSeconds,supportY:sweep.supportY,dt,hp});
 y=step.y;velocity=step.velocity;fallStartY=step.fallStartY;fallSeconds=step.fallSeconds;hp=step.hp;
 if(step.landed){landed=true;break;}
}
assert.ok(landed,'fall reaches ground');
assert.ok(Math.abs(y-sweep.supportY)<1e-5,'feet rest on canonical support');
assert.equal(hp,100,'short fall safely lands without damage');
let longLanding={y:1,velocity:-20,fallStartY:90,fallSeconds:3.1,hp:100,landed:false};
for(let i=0;i<12&&!longLanding.landed;i++)longLanding=stepGroundVertical({...longLanding,supportY:0,dt});
assert.ok(longLanding.landed,'high-speed fall must reach support after multiple physics ticks');
assert.ok(longLanding.hp<=100,'landing must not restore HP');
const airborne=stepGroundVertical({y:500,velocity:-20,fallStartY:600,fallSeconds:2.99,supportY:0,dt:.03,hp:100});
assert.equal(airborne.hp,90,'unsupported falling damages HP at three seconds before landing');
const airborneNext=stepGroundVertical({y:airborne.y,velocity:airborne.velocity,fallStartY:airborne.fallStartY,fallSeconds:airborne.fallSeconds,supportY:0,dt:.03,hp:airborne.hp});
assert.equal(airborneNext.hp,90,'same second cannot charge fall damage twice');
// Exhausted divers must regain surface buoyancy once the dive input is released.
let recoveryY=-5,recoveryV=-1;
for(let i=0;i<240;i++){const r=stepDive({y:recoveryY,velocity:recoveryV,terrainY:-18,waterY:0,neckHeightM:1.5,dt:1/60,diving:false,swimming:true,alive:true,exhausted:true});recoveryY=r.y;recoveryV=r.velocity;}
assert.ok(recoveryY>-1.5,'released dive returns to breathable surface even when stamina is exhausted');
const waterY=5,terrainY=0,neckHeightM=1.5;
assert.equal(shouldEnterSwimming({waterY,terrainY,avatarY:12,neckHeightM}),false,'fall above sea is not swimming');
assert.equal(shouldEnterSwimming({waterY,terrainY,avatarY:3.5,neckHeightM}),true,'neck crossing sea surface enters swimming');
let diveY=3.5,diveVelocity=-3;
for(let i=0;i<90;i++){
 const step=stepDive({y:diveY,velocity:diveVelocity,terrainY,waterY,neckHeightM,dt,diving:false,swimming:true});
 diveY=step.y;diveVelocity=step.velocity;
}
assert.ok(diveY>=terrainY+.15,'buoyancy never penetrates seabed');
assert.ok(diveY<=waterY,'buoyancy remains in water');
let vitals={stamina:100,hp:100,air:30,underwaterSeconds:0};
for(let i=0;i<30;i++)vitals=stepWaterVitals(vitals,{dt:1,swimming:true,submerged:true});
assert.equal(vitals.hp,0,'30 seconds continuously submerged causes drowning');
assert.equal(vitals.air,0);
let recovered=stepWaterVitals({stamina:60,hp:100,air:20,underwaterSeconds:10},{dt:1,swimming:true,submerged:false});
assert.equal(recovered.air,30,'surfacing resets breath clock');
assert.equal(shouldEnterSwimming({waterY:1,terrainY:0,avatarY:0,neckHeightM}),false,'shallow shoreline cannot swim');
console.log('T04/T05 cliff, fall, landing, swim, buoyancy and drowning E2E passed');
