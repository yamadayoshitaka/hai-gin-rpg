import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const actions=JSON.parse(readFileSync(new URL('../dev2/objects/action-master.json',import.meta.url),'utf8'));
test('swim tread dive cannot be reported formally approved without clip and contact verification',()=>{for(const id of ['swim','swim_tread','dive']){const a=actions.actions.find(x=>x.id===id);assert.ok(a);assert.equal(a.candidateOnly,true);assert.equal(a.contactVerified,false);assert.equal(a.registrationStatus,'unapproved_motion_candidate');}});
