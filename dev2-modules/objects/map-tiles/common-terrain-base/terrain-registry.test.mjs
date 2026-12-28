import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {resolve,dirname} from 'node:path';
const root=resolve(dirname(fileURLToPath(import.meta.url)),'../../');
const registry=JSON.parse(readFileSync(resolve(root,'registry.json'),'utf8'));
const candidate=registry.items.find(x=>x.id==='COMMON_TERRAIN_LAYERED_V1');
test('real layered terrain candidate registered and viewable, never placeable',()=>{
 assert.ok(candidate);
 assert.equal(candidate.status,'candidate');
 assert.equal(candidate.viewerEnabled,true);
 assert.equal(candidate.approved,false);
 assert.equal(candidate.placementReady,false);
 assert.equal(candidate.modelAvailability,'verified');
 assert.match(candidate.candidateModel,/^map-tiles\/common-terrain-base\/[A-Za-z0-9_-]+\.glb$/);
});
test('registered GLB contains six named meshes with independent UV attributes',()=>{
 const file=resolve(root,candidate.candidateModel);
 const buf=readFileSync(file);
 assert.equal(buf.toString('ascii',0,4),'glTF');
 assert.equal(buf.readUInt32LE(4),2);
 assert.equal(buf.readUInt32LE(8),buf.length);
 const jsonLength=buf.readUInt32LE(12);
 assert.equal(buf.toString('ascii',16,20),'JSON');
 const doc=JSON.parse(buf.toString('utf8',20,20+jsonLength));
 assert.deepEqual(doc.meshes.map(x=>x.name),['face_top','face_front','face_right','face_back','face_left','face_bottom']);
 for(const mesh of doc.meshes){
  const primitive=mesh.primitives[0];
  assert.ok(Number.isInteger(primitive.attributes.POSITION));
  assert.ok(Number.isInteger(primitive.attributes.TEXCOORD_0));
  assert.equal(doc.accessors[primitive.attributes.TEXCOORD_0].count,4);
  assert.equal(doc.accessors[primitive.indices].count,6);
 }
});
test('read-only quality viewer allows registered common terrain path',()=>{
 const viewer=readFileSync(resolve(root,'viewer.html'),'utf8');
 assert.match(viewer,/common-terrain-base/);
 assert.match(viewer,/candidateModel/);
});
