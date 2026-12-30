import test from 'node:test';
import assert from 'node:assert/strict';
import {createLayer3ContactRuntime} from '../dev2/objects/map-tiles/common-terrain-base/layer3-contact-runtime.mjs';

test('layer3 sweep rejects unbounded and nonfinite moves before iteration',()=>{
 const runtime=createLayer3ContactRuntime();
 for(const coords of [[0,0,1e308,0],[0,0,Infinity,0],[0,0,101,0],[1e308,0,-1e308,0]]){
  assert.throws(()=>runtime.sweep(...coords));
 }
});
test('layer3 sweep retains normal movement and collider response',()=>{
 const runtime=createLayer3ContactRuntime();
 assert.deepEqual(runtime.sweep(0,0,2,0),{x:2,z:0});
 runtime.register(1,0,.5);
 const hit=runtime.sweep(0,0,2,0);
 assert.ok(Number.isFinite(hit.x)&&Number.isFinite(hit.z));
});
