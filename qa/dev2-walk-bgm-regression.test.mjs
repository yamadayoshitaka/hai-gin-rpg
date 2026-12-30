import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,statSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {resolve,dirname} from 'node:path';
const root=resolve(dirname(fileURLToPath(import.meta.url)),'..');
const html=readFileSync(resolve(root,'dev2/erindor-walk-prototype.html'),'utf8');
const bgm=JSON.parse(readFileSync(resolve(root,'dev2/objects/bgm-master.json'),'utf8'));
const stages=JSON.parse(readFileSync(resolve(root,'dev2/objects/stage-bgm-bindings.json'),'utf8'));
test('walking BGM is resolved through stage ID and registered BGM ID',()=>{
 assert.match(html,/id="walk-bgm-toggle"/);
 assert.match(html,/walkBgmAudio\.play\(\)/);
 assert.match(html,/walkBgmAudio\.pause\(\)/);
 assert.match(html,/stageBgmSource\(track\)/);
 assert.match(html,/stage-bgm-bindings\.json/);
 assert.match(html,/bgm-master\.json/);
});
test('all stage BGM references resolve to nonempty packaged audio',()=>{
 const tracks=new Map(bgm.tracks.map(t=>[t.id,t.src]));
 assert.equal(stages.stages.length,3);
 for(const stage of stages.stages){
  const src=tracks.get(stage.bgmId);
  assert.ok(src,'unknown BGM ID '+stage.bgmId);
  const path=resolve(root,'dev2',src);
  assert.ok(statSync(path).size>1000,stage.id+' audio missing or empty');
 }
});
