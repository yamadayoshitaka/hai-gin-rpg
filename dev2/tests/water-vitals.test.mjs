import test from 'node:test';
import assert from 'node:assert/strict';
import {stepWaterVitals} from '../ui/water-vitals.mjs';
const initial={stamina:100,air:30,underwaterSeconds:0,hp:100};
const tick=(state,dt,submerged=true,swimming=true)=>stepWaterVitals(state,{dt,swimming,submerged});
test('surface swimming consumes stamina but never breath',()=>{const r=tick(initial,1,false);assert.equal(r.stamina,96);assert.equal(r.air,30);assert.equal(r.hp,100)});
test('25/30 seconds exact boundaries',()=>{let s=initial;for(let i=0;i<25;i++)s=tick(s,1);assert.equal(s.hp,100);s=tick(s,.25);assert.equal(s.hp,95);for(let i=0;i<19;i++)s=tick(s,.25);assert.equal(s.hp,0);assert.equal(s.underwaterSeconds,30);assert.equal(s.drowned,true)});
test('surface resets immediately and land recovers separately',()=>{const r=tick({stamina:0,air:0.5,hp:5},1,false,false);assert.equal(r.stamina,12);assert.equal(r.air,30);assert.equal(r.underwaterSeconds,0)});
test('invalid time rejected',()=>assert.throws(()=>tick(initial,-1)));
test('subdividing elapsed time preserves damage',()=>{const s={...initial,underwaterSeconds:24.5,air:5.5};const a=tick(s,1);let b=s;for(let i=0;i<10;i++)b=tick(b,.1);assert.ok(Math.abs(a.hp-b.hp)<1e-8);assert.ok(Math.abs(a.underwaterSeconds-b.underwaterSeconds)<1e-8)});

test('exhausted surface swimmer loses breath and eventually HP',()=>{let s={...initial,stamina:0};for(let i=0;i<30;i++)s=tick(s,1,false,true);assert.equal(s.air,0);assert.equal(s.hp,0);assert.equal(s.drowned,true)});
test('breath resets after exhausted swimmer reaches land',()=>{const s=tick({stamina:0,air:15,underwaterSeconds:15,hp:100},1,false,false);assert.equal(s.air,30);assert.equal(s.stamina,12)});
