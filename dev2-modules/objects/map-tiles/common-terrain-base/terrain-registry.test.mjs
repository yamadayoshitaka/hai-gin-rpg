import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {resolve,dirname} from 'node:path';
const root=resolve(dirname(fileURLToPath(import.meta.url)),'../../');
const registry=JSON.parse(readFileSync(resolve(root,'registry.json'),'utf8'));
const candidate=registry.items.find(x=>x.id==='COMMON_TERRAIN_LAYERED_V1');
test('real layered terrain candidate is explicitly provisional, not formally approved',()=>{
 assert.ok(candidate);
 assert.equal(candidate.status,'candidate');
 assert.equal(candidate.viewerEnabled,true);
 assert.equal(candidate.approved,false);
 assert.equal(candidate.placementReady,true);
 assert.equal(candidate.temporaryApproval,true);
 assert.equal(candidate.photorealApproved,false);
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

test('all GLB faces point outward, not hidden by back-face culling',()=>{
 const buf=readFileSync(resolve(root,candidate.candidateModel));
 const doc=JSON.parse(buf.toString('utf8',20,20+buf.readUInt32LE(12)));
 const binOffset=20+buf.readUInt32LE(12)+8;
 const expected={face_top:[0,1,0],face_front:[0,0,1],face_right:[1,0,0],face_back:[0,0,-1],face_left:[-1,0,0],face_bottom:[0,-1,0]};
 const vector=(a,b)=>a.map((x,i)=>x-b[i]);
 const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
 for(const mesh of doc.meshes){
  const p=mesh.primitives[0],access=doc.accessors[p.attributes.POSITION],view=doc.bufferViews[access.bufferView];
  const at=i=>[0,1,2].map(j=>buf.readFloatLE(binOffset+(view.byteOffset||0)+(access.byteOffset||0)+i*12+j*4));
  const idx=doc.accessors[p.indices],iv=doc.bufferViews[idx.bufferView],offset=binOffset+(iv.byteOffset||0)+(idx.byteOffset||0);
  const indices=[0,1,2].map(i=>idx.componentType===5123?buf.readUInt16LE(offset+i*2):buf.readUInt32LE(offset+i*4));
  const n=cross(vector(at(indices[1]),at(indices[0])),vector(at(indices[2]),at(indices[0])));
  const dot=n.reduce((sum,v,i)=>sum+v*expected[mesh.name][i],0);
  assert.ok(dot>0,mesh.name+' points inward');
 }
});
