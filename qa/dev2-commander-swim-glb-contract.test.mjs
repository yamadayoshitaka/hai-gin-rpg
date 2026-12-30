import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const binder=readFileSync(new URL('../dev2/objects/unified/engine/bind_commander_physics_clips.py',import.meta.url),'utf8');
const characters=JSON.parse(readFileSync(new URL('../dev2/characters/character-master.json',import.meta.url),'utf8'));
const actions=JSON.parse(readFileSync(new URL('../dev2/objects/action-master.json',import.meta.url),'utf8'));
test('registered commander requests all three water actions',()=>{const c=characters.characters.find(x=>x.id==='ERD_COMMANDER_FEMALE_001');assert.ok(c);for(const id of ['swim','swim_tread','dive']){assert.ok(c.requestedActions.includes(id));assert.ok(actions.actions.find(a=>a.id===id&&a.clipBinding===id));}});
test('GLB binder includes tread-water keyframes and retains original GLB sections',()=>{assert.match(binder,/'swim_tread':1\.4/);assert.match(binder,/if action=='swim_tread':/);assert.match(binder,/protected GLB section changed/);assert.match(binder,/source binary modified/);assert.match(binder,/status':'candidate_not_quality_approved/);});
