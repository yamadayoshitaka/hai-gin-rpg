import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
const page=readFileSync(fileURLToPath(new URL('./approved-instance-preview.html',import.meta.url)),'utf8');
const parent=readFileSync(fileURLToPath(new URL('../../viewer.html',import.meta.url)),'utf8');
test('viewer loads real GLB with Three.js and orbit controls',()=>{
 assert.match(page,/GLTFLoader/);assert.match(page,/OrbitControls/);assert.match(page,/loader\.load/);
 assert.match(page,/COMMON_TERRAIN_LAYERED_V1\.glb/);
});
test('vegetation loading uses strict approval gate, not candidates',()=>{
 assert.match(page,/resolveApprovedFaceInstances/);assert.match(page,/gated\.filter\(x=>x\.renderable\)/);
 assert.doesNotMatch(page,/candidateModel\s*\?\?/);
});
test('real GLB placement uses face-derived coordinates and same-origin restriction',()=>{
 assert.match(page,/faceInstancePreview\(evaluated\)/);assert.match(page,/gltf\.scene\.position\.set\(\.\.\.item\.position\)/);
 assert.match(page,/url\.origin!==location\.origin/);
});
test('quality viewer links to scene without changing placement state',()=>{
 assert.match(parent,/approved-instance-preview\.html/);
 assert.doesNotMatch(page,/placementReady\s*=|approved\s*=/);
});
