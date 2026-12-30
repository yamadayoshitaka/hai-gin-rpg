import test from 'node:test';
import assert from 'node:assert/strict';
import {stepDive} from '../dev2/ui/terrain-dive.mjs';
import {swimFaceState} from '../dev2/ui/swim-face-clearance.mjs';
import {stepWaterVitals} from '../dev2/ui/water-vitals.mjs';

const base={terrainY:-12,waterY:0,neckHeightM:1.6,dt:1,swimming:true,alive:true};
const surface=base.waterY-base.neckHeightM+.12;
test('normal swimmer keeps face above water',()=>{
 let y=surface,v=0;
 for(let i=0;i<10;i++){const s=stepDive({...base,y,velocity:v,diving:false,exhausted:false});y=s.y;v=s.velocity;}
 assert.equal(swimFaceState({feetY:y,faceOffsetM:base.neckHeightM,waterY:0}).submerged,false);
});
test('exhaustion sinks swimmer and face immersion starts breath clock',()=>{
 let y=surface,v=0;
 for(let i=0;i<4;i++){const s=stepDive({...base,y,velocity:v,diving:false,exhausted:true});y=s.y;v=s.velocity;}
 const face=swimFaceState({feetY:y,faceOffsetM:base.neckHeightM,waterY:0});
 assert.equal(face.submerged,true);
 const vitals=stepWaterVitals({hp:100,stamina:0,underwaterSeconds:0},{dt:1,swimming:true,submerged:face.submerged});
 assert.equal(vitals.underwaterSeconds,1);
});
test('shallow seabed prevents false submersion despite exhaustion',()=>{
 const s=stepDive({...base,terrainY:-1,y:surface,velocity:0,diving:false,exhausted:true});
 const face=swimFaceState({feetY:s.y,faceOffsetM:base.neckHeightM,waterY:0});
 assert.equal(face.submerged,false);
});
