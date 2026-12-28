import test from 'node:test';
import assert from 'node:assert/strict';
import {FACE_NORMALS,faceNormal,faceQuaternion} from './face-instance-orientation.mjs';
function rotateUp([x,y,z,w]){
 // q*(0,1,0)*q^-1
 return [2*(x*y-z*w),1-2*(x*x+z*z),2*(y*z+x*w)];
}
test('all six face quaternions rotate +Y to outward normals',()=>{
 for(const face of Object.keys(FACE_NORMALS)){
  const q=faceQuaternion(face),out=rotateUp(q),expected=faceNormal(face);
  assert.equal(q.length,4);
  for(let i=0;i<3;i++)assert.ok(Math.abs(out[i]-expected[i])<1e-10,face+' axis '+i);
 }
});
test('top preserves original upright asset orientation',()=>assert.deepEqual(faceQuaternion('top'),[0,0,0,1]));
test('unknown face is rejected',()=>{
 assert.throws(()=>faceNormal('inside'),/invalid terrain face/);
 assert.throws(()=>faceQuaternion('inside'),/invalid terrain face/);
});
