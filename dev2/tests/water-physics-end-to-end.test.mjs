import test from 'node:test';
import assert from 'node:assert/strict';
import {shouldEnterSwimming} from '../ui/terrain-swim-transition.mjs';
import {stepDive} from '../ui/terrain-dive.mjs';
import {stepWaterVitals} from '../ui/water-vitals.mjs';

test('T05 end-to-end: swim, exhaustion, sinking, breath loss, death, no teleport',()=>{
 const waterY=-5,terrainY=-18,neckHeightM=1.5,dt=0.05;
 let y=waterY-neckHeightM+0.12,wasSwimming=true;
 let vitals={stamina:100,air:30,hp:100};
 let submergedSeen=false,exhaustionSeen=false,deathSeen=false;
 for(let i=0;i<3000;i++){
  const swimming=shouldEnterSwimming({waterY,terrainY,avatarY:y,neckHeightM,wasSwimming});
  assert.equal(swimming,true,'deep water must not toggle swimming off');
  const dive=stepDive({y,terrainY,waterY,neckHeightM,dt,diving:false,swimming,alive:vitals.hp>0,exhausted:vitals.stamina<=0});
  y=dive.y;
  vitals=stepWaterVitals(vitals,{dt,swimming,submerged:dive.submerged,exerting:true});
  wasSwimming=swimming;
  assert.ok(y>=terrainY+0.15-1e-8,'avatar must not penetrate seabed');
  if(vitals.stamina===0)exhaustionSeen=true;
  if(dive.submerged)submergedSeen=true;
  if(vitals.hp===0){deathSeen=true;break;}
 }
 assert.ok(exhaustionSeen,'stamina must deplete');
 assert.ok(submergedSeen,'exhaustion must lead to submersion');
 assert.ok(deathSeen,'breath depletion must eventually lead to death');
 const deadY=y;
 const after=stepDive({y,terrainY,waterY,neckHeightM,dt,diving:false,swimming:true,alive:false,exhausted:true});
 assert.equal(after.y,deadY,'death must not teleport to surface');
});

test('T05 surface swimming does not consume breath',()=>{
 let state={stamina:100,air:30,hp:100};
 for(let i=0;i<200;i++)state=stepWaterVitals(state,{dt:0.05,swimming:true,submerged:false,exerting:false});
 assert.equal(state.air,30);
 assert.equal(state.hp,100);
});
