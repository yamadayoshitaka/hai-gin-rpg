import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,statSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {resolve,dirname} from 'node:path';

const root=resolve(dirname(fileURLToPath(import.meta.url)),'..');
test('walk viewer retains a user-gesture BGM control and region selection',()=>{
 const html=readFileSync(resolve(root,'dev2/erindor-walk-prototype.html'),'utf8');
 assert.match(html,/id="walk-bgm-toggle"/);
 assert.match(html,/walkBgmAudio\.play\(\)/);
 assert.match(html,/function chooseWalkBgm\(/);
 assert.match(html,/walkBgmAudio\.pause\(\)/);
});
test('all referenced DEV2 walking BGM files exist and are nonempty',()=>{
 const html=readFileSync(resolve(root,'dev2/erindor-walk-prototype.html'),'utf8');
 const tracks=[...html.matchAll(/(?:snow|coast|field):'\.\.\/assets\/audio\/battle\/([^']+)'/g)];
 assert.equal(tracks.length,3);
 for(const [,file] of tracks){
  const p=resolve(root,'assets/audio/battle',file);
  assert.ok(statSync(p).size>1000,file+' is missing or empty');
 }
});
