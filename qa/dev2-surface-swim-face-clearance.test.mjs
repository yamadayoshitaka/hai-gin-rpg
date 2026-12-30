import test from 'node:test';
import assert from 'node:assert/strict';
import {stepDive} from '../dev2/ui/terrain-dive.mjs';
import {stepWaterVitals} from '../dev2/ui/water-vitals.mjs';
const waterY=5,terrainY=0,neckHeightM=1.5,dt=1/60;
function simulate(diving,seconds=4){let y=3.2,velocity=0;for(let i=0;i<seconds*60;i++){const s=stepDive({y,velocity,terrainY,waterY,neckHeightM,dt,diving,swimming:true});y=s.y;velocity=s.velocity;}return {y,faceY:y+neckHeightM};}
test('ordinary kicking/swimming keeps the face above water and restores breathing',()=>{const s=simulate(false);assert.ok(s.faceY>=waterY+0.08,'face must remain above the waterline');const v=stepWaterVitals({stamina:80,hp:100,air:15,underwaterSeconds:15},{dt:1,swimming:true,submerged:s.faceY<waterY});assert.equal(v.air,30);});
test('holding dive submerges face and starts underwater clock',()=>{const s=simulate(true);assert.ok(s.faceY<waterY,'diving must submerge the face');const v=stepWaterVitals({stamina:80,hp:100,air:30,underwaterSeconds:0},{dt:1,swimming:true,submerged:s.faceY<waterY});assert.equal(v.air,29);});
test('release dive restores face to surface',()=>{let y=simulate(true).y,velocity=0;for(let i=0;i<240;i++){const s=stepDive({y,velocity,terrainY,waterY,neckHeightM,dt,diving:false,swimming:true});y=s.y;velocity=s.velocity;}assert.ok(y+neckHeightM>waterY+.08);});
