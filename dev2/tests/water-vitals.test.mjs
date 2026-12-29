import test from 'node:test';
import assert from 'node:assert/strict';
import {stepWaterVitals} from '../ui/water-vitals.mjs';
const initial={stamina:100,air:30,hp:100};
test('surface swimming consumes stamina but not breath',()=>{
 const r=stepWaterVitals(initial,{dt:1,swimming:true,submerged:false,exerting:true});
 assert.deepEqual(r,{stamina:92,air:30,hp:100,drowned:false,exhausted:false});
});
test('underwater drains air and then HP',()=>{
 const r=stepWaterVitals({stamina:10,air:0.5,hp:20},{dt:1,swimming:true,submerged:true});
 assert.equal(r.air,0);assert.equal(r.hp,12.5);
});
test('recovery on land and no negative stats',()=>{
 const r=stepWaterVitals({stamina:0,air:0,hp:5},{dt:1,swimming:false,submerged:false});
 assert.equal(r.stamina,12);assert.equal(r.air,10);
});
test('reject invalid time step',()=>{
 assert.throws(()=>stepWaterVitals(initial,{dt:-1,swimming:false,submerged:false}));
});

test('drowning damage is consistent across frame sizes',()=>{
 const initial={stamina:100,air:0.5,hp:100};
 const once=stepWaterVitals(initial,{dt:1,swimming:true,submerged:true});
 let repeated=initial;
 for(let i=0;i<10;i++)repeated=stepWaterVitals(repeated,{dt:0.1,swimming:true,submerged:true});
 assert.ok(Math.abs(once.hp-repeated.hp)<1e-8);
 assert.ok(Math.abs(once.air-repeated.air)<1e-8);
});
