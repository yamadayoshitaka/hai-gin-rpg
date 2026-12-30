import test from 'node:test';
import assert from 'node:assert/strict';
import {stepWaterVitals,SWIM_RULES} from '../dev2/ui/water-vitals.mjs';
import {swimTick} from '../dev2/ui/swim-survival.mjs';

const initial=()=>({stamina:100,hp:100,underwaterSeconds:0});
const tick=(state,dt,submerged,swimming=true)=>stepWaterVitals(state,{dt,submerged,swimming});

test('exhaustion at surface does not consume air or HP',()=>{
 let s={stamina:0,hp:100,underwaterSeconds:12};
 s=tick(s,1,false,true);
 assert.equal(s.underwaterSeconds,0);
 assert.equal(s.air,SWIM_RULES.deathSeconds);
 assert.equal(s.hp,100);
 assert.equal(s.exhausted,true);
 assert.equal(s.drowned,false);
});

test('continuous face submersion damages after 25 seconds and kills at 30',()=>{
 let s=initial();
 for(let i=0;i<25;i++)s=tick(s,1,true);
 assert.equal(s.underwaterSeconds,25);
 assert.equal(s.hp,100);
 s=tick(s,1,true);
 assert.equal(s.underwaterSeconds,26);
 assert.equal(s.hp,80);
 for(let i=0;i<4;i++)s=tick(s,1,true);
 assert.equal(s.underwaterSeconds,30);
 assert.equal(s.hp,0);
 assert.equal(s.drowned,true);
});

test('surfacing resets breath timer without resetting damage',()=>{
 let s=initial();
 for(let i=0;i<27;i++)s=tick(s,1,true);
 const damagedHp=s.hp;
 s=tick(s,1,false);
 assert.equal(s.underwaterSeconds,0);
 assert.equal(s.air,30);
 assert.equal(s.hp,damagedHp);
});

test('compatibility swimTick uses face submersion rather than depth alone',()=>{
 let s=swimTick(initial(),{depthM:2,dt:1,faceSubmerged:false});
 assert.equal(s.swimming,true);
 assert.equal(s.submerged,false);
 assert.equal(s.underwaterSeconds,0);
 s=swimTick(s,{depthM:2,dt:1,faceSubmerged:true});
 assert.equal(s.underwaterSeconds,1);
});

test('custom swim depth threshold applies to default face submersion',()=>{
 const rules={...SWIM_RULES,swimDepthM:3};
 const shallow=swimTick(initial(),{depthM:2,dt:1,rules});
 assert.equal(shallow.swimming,false);
 assert.equal(shallow.submerged,false);
 assert.equal(shallow.underwaterSeconds,0);
 const deep=swimTick(shallow,{depthM:4,dt:1,rules});
 assert.equal(deep.swimming,true);
 assert.equal(deep.submerged,true);
 assert.equal(deep.underwaterSeconds,1);
});

test('quarter-second frames preserve 25/30-second drowning boundaries',()=>{
 let s=initial();
 for(let i=0;i<100;i++)s=tick(s,.25,true);
 assert.equal(s.underwaterSeconds,25);
 assert.equal(s.hp,100);
 for(let i=0;i<20;i++)s=tick(s,.25,true);
 assert.equal(s.underwaterSeconds,30);
 assert.equal(s.hp,0);
 assert.equal(s.drowned,true);
});
