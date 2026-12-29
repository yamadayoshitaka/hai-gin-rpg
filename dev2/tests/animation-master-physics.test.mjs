import test from 'node:test';
import assert from 'node:assert/strict';
import {PHYSICS_MOTIONS,motionFactor,missingMotionBones} from '../ui/animation-master-physics.mjs';
test('T04/T05 animation master exposes four distinct bone poses',()=>{
 assert.deepEqual(Object.keys(PHYSICS_MOTIONS),['fall','land','swim','drown']);
 for(const [id,motion] of Object.entries(PHYSICS_MOTIONS)){
  assert.ok(motion.duration>0);
  assert.ok(Object.keys(motion.bones).length>=4,id);
  assert.ok(Object.values(motion.bones).every(v=>v.length===3&&v.every(Number.isFinite)));
  assert.equal(missingMotionBones(id,new Set(Object.keys(motion.bones))).length,0);
 }
});
test('animation master rejects missing bones and invalid action',()=>{
 assert.ok(missingMotionBones('land',new Set(['spine03'])).includes('lowerleg01L'));
 assert.throws(()=>motionFactor('unknown',0));
 assert.throws(()=>motionFactor('swim',-1));
});
test('swim loops while landing returns to neutral',()=>{
 assert.ok(Math.abs(motionFactor('swim',.3)-motionFactor('swim',1.5))<1e-10);
 assert.ok(Math.abs(motionFactor('land',.6))<1e-10);
});
