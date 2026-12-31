import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
test('audio management audits registered action effects and labels unverified action master',()=>{
 const html=readFileSync(new URL('../dev2/objects/audio-management.html',import.meta.url),'utf8');
 assert.match(html,/id="actionEffectAudit"/);
 assert.match(html,/id="actionEffectBindings"/);
 assert.match(html,/async function renderActionEffects\(\)/);
 assert.match(html,/bindings\.actionBindings\|\|\[\]/);
 assert.match(html,/asset\.category==='effect'/);
 assert.match(html,/アクション正本未照合/);
 assert.match(html,/\[renderActionEffects,'actionEffectAudit'\]/);
});
