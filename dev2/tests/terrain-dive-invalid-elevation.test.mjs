import test from 'node:test';
import assert from 'node:assert/strict';
import {stepDive} from '../ui/terrain-dive.mjs';
const state={y:-5,velocity:0,terrainY:-20,waterY:0,neckHeightM:1.5,dt:1/60,diving:false,swimming:true};
test('T05 rejects corrupted elevation instead of silently teleporting to surface',()=>{
 for(const y of [NaN,Infinity,-Infinity,'-5'])assert.throws(()=>stepDive({...state,y}),/invalid dive state/);
});
test('T05 valid swimming preserves continuous height and initial spawn remains supported',()=>{
 const moving=stepDive(state);
 assert.ok(Number.isFinite(moving.y)&&Math.abs(moving.y-state.y)<1);
 const spawn=stepDive({...state,y:null});
 assert.ok(Number.isFinite(spawn.y));
});
