import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {guardrailSupportHeight} from '../dev2/ui/guardrail-terrain-support.mjs';
const viewer=readFileSync(new URL('../dev2/erindor-walk-prototype.html',import.meta.url),'utf8');
const roads=JSON.parse(readFileSync(new URL('../dev2/erindor-stage-road-network.json',import.meta.url),'utf8'));
test('all registered roads preserve their guardrail master references',()=>{
 assert.equal(roads.roads.length,105);
 for(const road of roads.roads){assert.ok(road.guardrailAssetId);assert.ok(road.guardrailPitchM>0);}
 assert.match(viewer,/registryItems\.find\(item=>item\.id===road\.guardrailAssetId\)/);
});
test('guardrail GLB uses baked node transforms and minimum support vertex, never center',()=>{
 assert.match(viewer,/gltf\.scene\.updateMatrixWorld\(true\)/);
 assert.match(viewer,/geometry\.applyMatrix4\(sourceMesh\.matrixWorld\)/);
 assert.match(viewer,/bounds\.union\(entry\.geometry\.boundingBox\)/);
 assert.match(viewer,/groundOffsetY=bounds\.min\.y\*scale/);
 assert.match(viewer,/position\.set\(c\.x,c\.y-entry\.groundOffsetY\+\.035,c\.z\)/);
 assert.doesNotMatch(viewer,/offsetY=bounds\.getCenter/);
 assert.doesNotMatch(viewer,/c\.y-entry\.offsetY\*entry\.scale/);
});
test('guardrail geometry is shared by InstancedMesh with 96-instance streaming cap',()=>{
 assert.match(viewer,/new THREE\.InstancedMesh\(entry\.geometry,entry\.material,96\)/);
 assert.match(viewer,/\.slice\(0,96\)/);
 assert.match(viewer,/guardrailStreamContact=nextContact/);
});

test('guardrail support samples its footprint and avoids hillside post burial',()=>{
 const slope=(x,z)=>.25*x+.1*z;
 assert.equal(guardrailSupportHeight(slope,10,5,1,0),slope(10,5)+.3);
 assert.equal(guardrailSupportHeight(slope,10,5,0,1),slope(10,5)+.12);
 assert.equal(guardrailSupportHeight(()=>3,10,5,1,0),3);
 assert.equal(guardrailSupportHeight((x)=>x,0,0,1,0),.65);
 assert.throws(()=>guardrailSupportHeight(()=>NaN,0,0,1,0),/INVALID_TERRAIN_SUPPORT_HEIGHT/);
 assert.match(viewer,/guardrailSupportHeight\(safeHeight,gx,gz,dx,dz\)/);
});
