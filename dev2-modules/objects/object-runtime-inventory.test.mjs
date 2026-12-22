import test from 'node:test';
import assert from 'node:assert/strict';
import {auditRuntimeInventory} from './object-runtime-inventory.mjs';
test('candidate-only inventory remains preview-only and reports no runtime-ready models',()=>{
 const report=auditRuntimeInventory({items:[{id:'A',status:'candidate',candidateModel:'generated/A/candidate.glb',activeModelSha256:'a'.repeat(64)}]},{files:[]});
 assert.equal(report.ok,true);assert.equal(report.runtimeReady,0);assert.equal(report.previewOnly,1);
});
test('approved record missing active model fails audit rather than silently shipping',()=>{
 const report=auditRuntimeInventory({items:[{id:'A',status:'approved',activeRevision:'v1'}]},{files:[]});
 assert.equal(report.ok,false);assert.equal(report.rejected.length,1);
});
test('approved model is counted only when separate from candidate',()=>{
 const report=auditRuntimeInventory({items:[{id:'A',status:'approved',activeRevision:'v1',activeModel:'generated/A/approved.glb',candidateModel:'generated/A/candidate.glb',activeModelSha256:'a'.repeat(64)}]},{files:[]});
 assert.equal(report.ok,true);assert.equal(report.runtimeReady,1);assert.equal(report.previewOnly,0);
});
