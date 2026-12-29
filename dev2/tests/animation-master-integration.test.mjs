import test from 'node:test';import assert from 'node:assert/strict';import {readFileSync,existsSync} from 'node:fs';import {auditCharacterActionBindings} from '../ui/character-action-binding-audit.mjs';
const root=new URL('../',import.meta.url),read=p=>readFileSync(new URL(p,root),'utf8');
const actions=JSON.parse(read('objects/action-master.json')).actions,c=JSON.parse(read('characters/character-master.json')).characters[0];
const ids=['fall','land','down','recover','swim','dive','drown'];
test('existing action management uses real clip assignment, old URL redirects',()=>{
 const html=read('action-management.html'),walk=read('erindor-walk-prototype.html');
 for(const id of ids){assert.ok(c.requestedActions.includes(id));assert.ok(actions.some(a=>a.id===id&&a.clipBinding===id))}
 for(const x of ['viewer-play','viewer-stop','mixer.clipAction(clip)','auditCharacterActionBindings','playBody(action'])assert.ok(html.includes(x),x);
 assert.match(read('animation-master.html'),/action-management\.html\?profile=test/);
 assert.ok(walk.includes('auditCharacterActionBindings'));assert.ok(existsSync(new URL('objects/unified/engine/bind_commander_physics_clips.py',root)));
});
test('candidate temporarily playable only if real clip and explicit assignment',()=>{
 const subset=ids.map(id=>actions.find(a=>a.id===id));
 assert.deepEqual(auditCharacterActionBindings(c,subset,ids).ready.filter(id=>ids.includes(id)).sort(),ids.slice().sort());
 assert.ok(!auditCharacterActionBindings(c,subset,[]).ready.includes('swim'));
 assert.ok(!auditCharacterActionBindings({...c,temporaryMotionInspection:null},subset,ids).ready.includes('swim'));
 assert.ok(subset.find(a=>a.id==='swim').candidateOnly);
});
