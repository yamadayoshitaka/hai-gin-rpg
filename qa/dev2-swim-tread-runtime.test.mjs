import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const html=readFileSync(new URL('../dev2/erindor-walk-prototype.html',import.meta.url),'utf8');
const master=JSON.parse(readFileSync(new URL('../dev2/objects/action-master.json',import.meta.url),'utf8'));
test('surface idle chooses tread-water only with a real assigned clip, moving chooses swim',()=>{assert.match(html,/!isMoving&&actionClips\.swim_tread\?'swim_tread':'swim'/);assert.match(html,/if\(actionClips\[swimId\]\)playCommanderAction\(swimId\)/);assert.ok(master.actions.find(x=>x.id==='swim_tread'&&x.candidateOnly===true));});
test('dive overrides tread and does not fall back to walking',()=>{assert.match(html,/\(diveHeld\|\|keys\.has\(' '\)\|\|waterVitals\.exhausted\)\?'dive'/);assert.match(html,/activeAction=null;/);});
