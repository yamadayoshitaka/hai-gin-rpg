import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const read=p=>readFileSync(new URL(p,import.meta.url),'utf8');
test('object list uses central graph and exposes 3D viewer',()=>{
 const page=read('registry.html');
 assert.match(page,/buildObjectGraph/);
 assert.match(page,/viewer\\.html\\?objectId/);
 assert.match(page,/承認操作不要/);
});
test('viewer reads central registry and validates local GLB path',()=>{
 const page=read('viewer.html');
 assert.match(page,/graph\\.resolve\\(id,\\{allowCandidate:true\\}\\)/);
 assert.match(page,/candidateURL\\.origin!==location\\.origin/);
 assert.match(page,/model\\.src=candidateURL\\.href/);
});
