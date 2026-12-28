import test from 'node:test';
import assert from 'node:assert/strict';
import {validateFaceStack,evaluateFaceLayers} from './face-layer-runtime.mjs';
const base={objectId:'COMMON_TERRAIN_BASE_V2',dimensionsM:{width:12,depth:8,height:3},faces:{top:{layers:[{id:'ground',order:0,regionUV:[0,0,1,1],walkable:true},{id:'flower',order:1,parentLayerId:'ground',regionUV:[0.25,0.25,0.5,0.5],destructible:true,collision:{enabled:true}}]},front:{layers:[]},right:{layers:[]}}};
test('independent face stack preserves normalized UV and order',()=>{const r=validateFaceStack(base);assert.equal(r.dimensionsM.width,12);assert.deepEqual(r.faces.top.map(x=>x.id),['ground','flower']);});
test('destroyed layer disables collision but preserves ground',()=>{const r=evaluateFaceLayers(base,{snowCoverage:0.6,wetness:0.2},{flower:{destroyed:true}});assert.equal(r.faces.top[1].active,false);assert.equal(r.faces.top[1].collisionEnabled,false);assert.equal(r.faces.top[0].walkable,true);});
test('missing parent is rejected',()=>{assert.throws(()=>validateFaceStack({...base,faces:{...base.faces,top:{layers:[{id:'orphan',parentLayerId:'missing'}]}}}),/missing parent/);});
test('invalid UV is rejected',()=>{assert.throws(()=>validateFaceStack({...base,faces:{...base.faces,top:{layers:[{id:'bad',regionUV:[0,0,1.1,1]}]}}}),/invalid regionUV/);});

test('six faces supported with separate local layer IDs',()=>{
 const c={...base,objectId:'COMMON_TERRAIN_LAYERED_V1',faces:{...base.faces,back:{layers:[{id:'ground'}]},left:{layers:[]},bottom:{layers:[]}}};
 const result=validateFaceStack(c);
 assert.equal(Object.keys(result.faces).length,6);
 assert.equal(result.faces.back[0].id,'ground');
});
test('parent destruction cascades to children even when order is reversed',()=>{
 const c={...base,faces:{...base.faces,top:{layers:[{id:'flower',parentLayerId:'ground',collision:{enabled:true}},{id:'ground',destructible:true,walkable:true}]}}};
 const result=evaluateFaceLayers(c,{}, {top:{ground:{destroyed:true}}});
 assert.equal(result.faces.top[0].active,false);
 assert.equal(result.faces.top[0].collisionEnabled,false);
 assert.equal(result.faces.top[1].walkable,false);
});
test('cycle and malformed layer structures rejected',()=>{
 assert.throws(()=>validateFaceStack({...base,faces:{top:{layers:[{id:'a',parentLayerId:'b'},{id:'b',parentLayerId:'a'}]}}}),/cyclic/);
 assert.throws(()=>validateFaceStack({...base,faces:{top:{layers:{}}}}),/invalid layers/);
 assert.throws(()=>validateFaceStack({...base,faces:{top:{layers:[{id:'bad',regionUV:'invalid'}]}}}),/invalid regionUV/);
});
test('face-scoped destruction does not affect same layer ID on other faces',()=>{
 const c={...base,faces:{top:{layers:[{id:'stone',destructible:true}]},front:{layers:[{id:'stone',destructible:true}]}}};
 const result=evaluateFaceLayers(c,{}, {top:{stone:{destroyed:true}}});
 assert.equal(result.faces.top[0].active,false);
 assert.equal(result.faces.front[0].active,true);
});
test('environment values outside normalized range rejected',()=>{
 assert.throws(()=>evaluateFaceLayers(base,{snowCoverage:1.2}),/snowCoverage/);
});
