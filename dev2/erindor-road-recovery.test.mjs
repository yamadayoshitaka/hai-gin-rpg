import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const html=readFileSync(new URL('./erindor-walk-prototype.html',import.meta.url),'utf8');
test('road mesh creation remains independent of provisional guardrail approval',()=>{
 assert.match(html,/const guardrailReady=/);
 assert.match(html,/if\(guardrailReady&&Math\.hypot/);
 assert.match(html,/mesh\.name='registered-erindor-stage-road-network'/);
 assert.doesNotMatch(html,/if\(!guardrailItem\|\|!guardrailItem\.placementReady\|\|!\(guardrailItem\.temporaryApproval\|\|guardrailItem\.approved\)\)throw/);
});
test('guardrail GLB failure is isolated from road surface',()=>{
 assert.match(html,/catch\(error\)\{console\.warn\('ガードレールGLB読込失敗/);
 assert.match(html,/if\(!source\.length\)\{console\.warn/);
});
