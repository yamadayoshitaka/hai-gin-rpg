import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,existsSync} from 'node:fs';
const root=new URL('../',import.meta.url);
const read=p=>readFileSync(new URL(p,root),'utf8');
test('existing animation master has 4 actions and actual playback controls',()=>{
 const html=read('animation-master.html');
 const actions=JSON.parse(read('objects/action-master.json')).actions;
 for(const id of ['fall','land','swim','drown']){
  assert.match(html,new RegExp('value="'+id+'"'));
  assert.ok(actions.some(a=>a.id===id&&a.clipBinding===id),'missing action '+id);
 }
 for(const id of ['play','reset','timeline','prev','next'])assert.match(html,new RegExp('id="'+id+'"'));
 assert.match(html,/\.\/characters\/commander-female\.glb/);
 assert.match(html,/buildCandidateClips\(THREE,model\)/);
});
test('animation and terrain dependencies are present',()=>{
 for(const file of ['ui/animation-master-physics.mjs','ui/animation-master-clip-builder.mjs','ui/terrain-dive.mjs','ui/water-vitals.mjs','ui/character-action-binding-audit.mjs','ui/terrain-swim-transition.mjs','ui/terrain-coast-profile.mjs','ui/terrain-triangle-height.mjs'])assert.ok(existsSync(new URL(file,root)),file);
});
