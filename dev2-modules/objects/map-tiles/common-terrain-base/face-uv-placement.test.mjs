import test from 'node:test';
import assert from 'node:assert/strict';
import {faceUVToLocal,faceInstancePreview} from './face-uv-placement.mjs';
const d={width:10,depth:8,height:2};
test('six faces UV center maps to outward-facing surface',()=>{
 const expected={top:[0,0,0],front:[0,-1,4],right:[5,-1,0],back:[0,-1,-4],left:[-5,-1,0],bottom:[0,-2,0]};
 for(const [face,position] of Object.entries(expected))assert.deepEqual(faceUVToLocal(face,[.5,.5],d),position);
});
test('UV edges scale with dimensions',()=>{
 assert.deepEqual(faceUVToLocal('top',[0,1],d),[-5,0,4]);
 assert.deepEqual(faceUVToLocal('front',[1,1],d),[5,0,4]);
 assert.deepEqual(faceUVToLocal('right',[1,0],d),[5,-2,-4]);
});
test('offset points outside each face',()=>{
 assert.deepEqual(faceUVToLocal('top',[.5,.5],d,.02),[0,.02,0]);
 assert.deepEqual(faceUVToLocal('bottom',[.5,.5],d,.02),[0,-2.02,0]);
});
test('invalid UV, dimensions, and face rejected',()=>{
 assert.throws(()=>faceUVToLocal('unknown',[.5,.5],d));
 assert.throws(()=>faceUVToLocal('top',[1.1,.5],d));
 assert.throws(()=>faceUVToLocal('top',[.5,.5],{...d,width:0}));
});
test('only active instanced layers become preview candidates',()=>{
 const layers={dimensionsM:d,faces:{top:[{id:'grass',type:'instanced_object',active:true,assetId:'pending',regionUV:[.1,.1,.9,.9]},{id:'removed',type:'instanced_object',active:false,regionUV:[0,0,1,1]}]}};
 const result=faceInstancePreview(layers);
 assert.equal(result.length,1);
 assert.deepEqual(result[0].position,[0,.02,0]);
 assert.equal(result[0].renderable,false);
});

test('missing region defaults to full face, malformed regions fail',()=>{
 const base={dimensionsM:d,faces:{top:[{id:'default',type:'instanced_object',active:true}]}};
 const result=faceInstancePreview(base);
 assert.deepEqual(result[0].regionUV,[0,0,1,1]);
 assert.deepEqual(result[0].position,[0,.02,0]);
 base.faces.top[0].regionUV=[.9,.1,.1,.9];
 assert.throws(()=>faceInstancePreview(base),/invalid regionUV/);
});
