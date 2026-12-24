import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const root=new URL('./',import.meta.url);
const read=name=>readFileSync(new URL(name,root),'utf8');
test('object list imports shared resolver and uses its approval result',()=>{
 const page=read('registry.html');
 assert.ok(page.includes("import {buildObjectGraph} from './object-graph.mjs'"));
 assert.ok(page.includes('graph.resolve(x.id,{allowCandidate:true}).ok'));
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

test('object list offers candidate-only 3D review and reserves 2D placement for approved assets',()=>{
 const page=read('registry.html');
 assert.match(page,/candidateReview=x\.status==='candidate'&&x\.viewerEnabled===true/);
 assert.match(page,/candidateReview&&x\.categoryId==='map_tile'\?'\.\/viewer\.html\?objectId='/);
 assert.match(page,/if\(canPlace&&\(x\.categoryId==='map_tile'\|\|x\.categoryId==='map_assembly'\)\)/);
 assert.match(page,/品質確認のみ・2D配置不可/);
});
test('3D viewer accepts candidate LOD only through the central registry and rejects invalid paths',()=>{
 const page=read('viewer.html');
 assert.match(page,/graph\.resolve\(id,\{allowCandidate:true\}\)/);
 assert.match(page,/item\.status==='candidate'\?item\.candidateLodModels:item\.lodModels/);
 assert.match(page,/\['retired','deleted','disabled'\]/);
 assert.match(page,/candidateURL\.origin!==location\.origin/);
});
