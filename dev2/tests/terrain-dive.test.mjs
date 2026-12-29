import test from 'node:test';
import assert from 'node:assert/strict';
import {stepDive} from '../ui/terrain-dive.mjs';
const state={terrainY:-18,waterY:-5,neckHeightM:1.5,swimming:true,alive:true};
test('diving submerges the head after sustained input',()=>{
 let y=-6.38,r;
 for(let i=0;i<20;i++){r=stepDive({...state,y,dt:0.1,diving:true});y=r.y}
 assert.equal(r.submerged,true);
});
test('buoyancy returns to surface and cannot rise above it',()=>{
 let y=-9,r;
 for(let i=0;i<100;i++){r=stepDive({...state,y,dt:0.1,diving:false});y=r.y}
 assert.ok(Math.abs(y-(-6.38))<1e-6);assert.equal(r.submerged,false);
});
test('seabed blocks diving through the registered terrain',()=>{
 let y=-16,r;
 for(let i=0;i<100;i++){r=stepDive({...state,y,dt:0.1,diving:true});y=r.y}
 assert.equal(y,-17.85);
});

test('death underwater preserves depth rather than teleporting to surface',()=>{
 const r=stepDive({...state,y:-11,dt:0.1,diving:false,alive:false});
 assert.equal(r.y,-11);assert.equal(r.submerged,true);
});

test('exhausted swimmer sinks even without dive input and remains above seabed',()=>{
 let y=-6.38,r;
 for(let i=0;i<1000;i++){r=stepDive({...state,y,dt:0.1,diving:false,exhausted:true});y=r.y}
 assert.equal(r.y,-17.85);
 assert.equal(r.submerged,true);
});

test('exhaustion cannot force movement below the actual shallow seabed',()=>{
 const shallow={...state,terrainY:-6.8};
 let y=-6.38;
 for(let i=0;i<100;i++)y=stepDive({...shallow,y,dt:0.1,diving:false,exhausted:true}).y;
 assert.ok(y>=shallow.terrainY+0.15);
});
