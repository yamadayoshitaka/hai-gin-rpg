import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const root=new URL('./',import.meta.url);
const read=name=>readFileSync(new URL(name,root),'utf8');
test('object list imports shared resolver and uses its approval result',()=>{
 const page=read('registry.html');
 assert.match(page,/import \{buildObjectGraph\} from '\.\/object-graph\.mjs'/);
 assert.match(page,/graph\\.resolve\\(x\\.id,\\{allowCandidate:true\\}\\)\\.ok/);
});
test('structure studio imports resolver and legacy adapter',()=>{
 const page=read('structure.html');
 assert.match(page,/normalizeObjectStructure\(data,x\.assetId\)/);
 assert.match(page,/graph\.resolve\(x\.assetId,\{allowCandidate:true\}\)/);
});

test('candidate viewer uses shared graph and safe model path',()=>{
 const page=read('viewer.html');
 assert.match(page,/graph\.resolve\(id,\{allowCandidate:true\}\)/);
 assert.match(page,/candidateURL\.origin!==location\.origin/);
 assert.match(page,/model\.src=candidateURL\.href/);
});

test('physics and action viewer loads catalog via shared graph',()=>{
 const source=read('unified/engine/viewer.mjs');
 assert.match(source,/buildObjectGraph\(registry,transfer\)/);
 assert.match(source,/graph\.resolve\(row\.id,\{allowCandidate:row\.status!=='approved'\}\)/);
 assert.match(source,/resolved\.object\.bindings\.model\.candidate/);
 assert.match(source,/loadVerifiedApprovedObject\(/);
 assert.match(source,/GLTFLoader\(\)\.parse\(/);
});
