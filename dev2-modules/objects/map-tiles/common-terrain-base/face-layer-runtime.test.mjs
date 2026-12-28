import test from 'node:test';
import assert from 'node:assert/strict';
import {validateFaceStack,evaluateFaceLayers} from './face-layer-runtime.mjs';
const base={objectId:'COMMON_TERRAIN_BASE_V2',dimensionsM:{width:12,depth:8,height:3},faces:{top:{layers:[{id:'ground',order:0,regionUV:[0,0,1,1],walkable:true},{id:'flower',order:1,parentLayerId:'ground',regionUV:[0.25,0.25,0.5,0.5],destructible:true,collision:{enabled:true}}]},front:{layers:[]},right:{layers:[]}}};
test('independent face stack preserves normalized UV and order',()=>{const r=validateFaceStack(base);assert.equal(r.dimensionsM.width,12);assert.deepEqual(r.faces.top.map(x=>x.id),['ground','flower']);});
test('destroyed layer disables collision but preserves ground',()=>{const r=evaluateFaceLayers(base,{snowCoverage:0.6,wetness:0.2},{flower:{destroyed:true}});assert.equal(r.faces.top[1].active,false);assert.equal(r.faces.top[1].collisionEnabled,false);assert.equal(r.faces.top[0].walkable,true);});
test('missing parent is rejected',()=>{assert.throws(()=>validateFaceStack({...base,faces:{...base.faces,top:{layers:[{id:'orphan',parentLayerId:'missing'}]}}}),/missing parent/);});
test('invalid UV is rejected',()=>{assert.throws(()=>validateFaceStack({...base,faces:{...base.faces,top:{layers:[{id:'bad',regionUV:[0,0,1.1,1]}]}}}),/invalid regionUV/);});
