import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const root=new URL('./',import.meta.url);
const read=name=>readFileSync(new URL(name,root),'utf8');
test('object list imports shared resolver and uses its approval result',()=>{
 const page=read('registry.html');
 assert.match(page,/import \{buildObjectGraph\} from '\.\/object-graph\.mjs'/);
 assert.match(page,/graph\.resolve\(x\.id\)\.ok/);
});
test('structure studio imports resolver and legacy adapter',()=>{
 const page=read('structure.html');
 assert.match(page,/normalizeObjectStructure\(data,x\.assetId\)/);
 assert.match(page,/graph\.resolve\(x\.assetId,\{allowCandidate:true\}\)/);
});
