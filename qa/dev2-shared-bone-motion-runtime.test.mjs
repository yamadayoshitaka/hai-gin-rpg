import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const html=readFileSync(new URL('../dev2/erindor-walk-prototype.html',import.meta.url),'utf8');
const actions=JSON.parse(readFileSync(new URL('../dev2/objects/action-master.json',import.meta.url),'utf8'));
const characters=JSON.parse(readFileSync(new URL('../dev2/characters/character-master.json',import.meta.url),'utf8'));
test('runtime binds shared real keyframe clips on existing rig without a new GLB',()=>{assert.match(html,/import \{buildCandidateClips\} from/);assert.match(html,/buildCandidateClips\(THREE,commander\)/);assert.match(html,/fetch\('\.\/objects\/motion-master\.json'\)/);assert.match(html,/clips\.push\(generated\.clips\[id\]\)/);assert.match(html,/inspectionIds\.has\(id\)/);assert.match(html,/a\.temporaryInspectionAllowed/);});
test('water actions are candidates, inspection is explicitly authorized',()=>{const c=characters.characters.find(x=>x.id==='ERD_COMMANDER_FEMALE_001');for(const id of ['swim','swim_tread','dive']){const a=actions.actions.find(x=>x.id===id);assert.equal(a.motionId,id);assert.equal(a.candidateOnly,true);assert.equal(a.contactVerified,false);assert.equal(a.temporaryInspectionAllowed,true);assert.ok(c.temporaryMotionInspection.actionIds.includes(id));}});
