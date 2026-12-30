import test from 'node:test';
import assert from 'node:assert/strict';
import {PHYSICS_MOTIONS,motionFactor,missingMotionBones} from '../dev2/ui/animation-master-physics.mjs';
import {readFileSync} from 'node:fs';
const master=JSON.parse(readFileSync(new URL('../dev2/objects/action-master.json',import.meta.url),'utf8'));
test('surface swim, tread and dive are distinct candidate motions',()=>{for(const id of ['swim','swim_tread','dive']){const m=PHYSICS_MOTIONS[id];assert.ok(m);assert.equal(m.loop,true);assert.ok(Object.keys(m.bones).length>=5);assert.ok(Math.abs(motionFactor(id,.2))<=1);assert.deepEqual(missingMotionBones(id,new Set(Object.keys(m.bones))),[]);}});
test('swim and dive action master remain candidate-only until real GLB validation',()=>{for(const id of ['swim','dive']){const a=master.actions.find(x=>x.id===id);assert.ok(a);assert.equal(a.candidateOnly,true);assert.equal(a.contactVerified,false);}});
