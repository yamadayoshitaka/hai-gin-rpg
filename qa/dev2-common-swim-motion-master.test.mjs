import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {PHYSICS_MOTIONS} from '../dev2/ui/animation-master-physics.mjs';
const master=JSON.parse(readFileSync(new URL('../dev2/objects/motion-master.json',import.meta.url),'utf8'));
test('shared motion master maps action IDs to bone-keyframe definitions without a duplicate character GLB',()=>{for(const m of master.motions){assert.ok(PHYSICS_MOTIONS[m.id]);assert.equal(m.duration,PHYSICS_MOTIONS[m.id].duration);assert.equal(m.approval,'candidate');assert.ok(Object.keys(PHYSICS_MOTIONS[m.id].bones).length>=5)}assert.equal(master.requirements.placementAllowed,false)});
