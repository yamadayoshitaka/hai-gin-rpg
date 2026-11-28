import assert from 'node:assert/strict';
import {footPlan,combatEmotion} from '../src/swordsman-regression-v53.mjs';
for(const id of ["ready_sword","sword_guard","high_guard","retreat_guard","parry","riposte","hit_react","victory","sword_salute","step_slash","thrust","slash_down"])for(const hand of ['r','l'])for(let i=0;i<=100;i++){const f=footPlan(id,i/100,hand),m=footPlan(id,i/100,hand==='r'?'l':'r');assert(f.l.contact||f.r.contact);assert(Math.abs(f.l.x+m.r.x)<1e-8);assert(Math.abs(f.l.z-m.r.z)<1e-8);assert(Object.values(f.l).every(x=>typeof x==='boolean'||Number.isFinite(x)));}
assert.equal(combatEmotion('ready_sword',.5).detail,'focus');assert.equal(combatEmotion('sword_guard',.5).detail,'clench');assert.equal(combatEmotion('hit_react',.5).detail,'pain');assert.equal(combatEmotion('victory',1).emotion,'joy');
console.log('v5.3 motion policy pass');
