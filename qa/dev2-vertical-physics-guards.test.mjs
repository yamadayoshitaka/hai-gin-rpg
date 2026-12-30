import test from 'node:test';
import assert from 'node:assert/strict';
import {stepGroundVertical} from '../dev2/ui/terrain-capsule-physics.mjs';
const base={y:5,velocity:0,fallStartY:null,supportY:0,dt:1/60,hp:100};
test('invalid frame durations and corrupted physics state fail before integration',()=>{
 for(const values of [{dt:0},{dt:-1},{dt:Infinity},{dt:2},{hp:NaN},{supportY:Infinity},{y:NaN},{velocity:Infinity},{fallStartY:NaN}]){
  assert.throws(()=>stepGroundVertical({...base,...values}),/Invalid vertical physics/);
 }
});
test('ordinary falling integrates and landing remains supported',()=>{
 const falling=stepGroundVertical(base);
 assert.ok(falling.y<5&&falling.y>0);
 const landed=stepGroundVertical({...base,y:0,velocity:-2,fallStartY:5});
 assert.equal(landed.y,0);
 assert.equal(landed.landed,true);
 assert.ok(landed.hp<100);
});
