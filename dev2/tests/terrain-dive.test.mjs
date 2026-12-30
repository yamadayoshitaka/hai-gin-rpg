import test from 'node:test';import assert from 'node:assert/strict';import {stepDive} from '../ui/terrain-dive.mjs';
const base={terrainY:-18,waterY:-5,neckHeightM:1.5,swimming:true,alive:true};
function evolve(start,seconds,overrides={}){let s={y:start,velocity:0};for(let i=0;i<seconds*10;i++)s=stepDive({...base,...s,...overrides,dt:.1});return s}
test('diving submerges face, no teleport',()=>{const r=evolve(-6.38,2,{diving:true});assert.ok(r.y<-7);assert.equal(r.submerged,true)});
test('buoyancy returns to surface equilibrium',()=>{const r=evolve(-9,10,{diving:false});assert.ok(Math.abs(r.y+6.38)<.001);assert.equal(r.submerged,false)});
test('seabed supports feet',()=>{const r=evolve(-16,10,{diving:true});assert.ok(Math.abs(r.y+17.85)<1e-6);assert.equal(r.velocity,0)});
test('dead does not teleport',()=>{const r=stepDive({...base,y:-11,dt:.1,alive:false});assert.equal(r.y,-11);assert.equal(r.submerged,true)});
test('exhausted swimmer resurfaces after dive release',()=>{const r=evolve(-9,10,{exhausted:true,diving:false});assert.ok(Math.abs(r.y+6.38)<.001);assert.equal(r.submerged,false)});
test('exhausted swimmer cannot pass shallow seabed',()=>{assert.ok(evolve(-6.38,10,{terrainY:-6.8,exhausted:true}).y>=-6.65)});
test('fall entry retains downward velocity without snapping',()=>{const r=stepDive({...base,y:-5,velocity:-4,dt:.05});assert.ok(r.y<-5&&r.y>-5.3);assert.ok(r.velocity<0)});
