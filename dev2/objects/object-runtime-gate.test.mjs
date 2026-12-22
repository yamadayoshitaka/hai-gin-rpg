import test from 'node:test';
import assert from 'node:assert/strict';
import {resolveRuntimeModel} from './object-runtime-gate.mjs';
const transfers={files:[]};
const row={id:'CHAIR_001',status:'candidate',activeRevision:null,candidateModel:'generated/CHAIR_001/candidate.glb'};
const check=overrides=>resolveRuntimeModel({items:[{...row,...overrides}]},transfers,'CHAIR_001');
test('candidate is blocked even if stale active revision exists',()=>{
 assert.equal(check({activeRevision:'old'}).ok,false);
});
test('approved without separate active model path fails closed',()=>{
 const result=check({status:'approved',activeRevision:'rev1'});
 assert.equal(result.ok,false);
 assert.equal(result.diagnostics[0].code,'APPROVED_MODEL_PATH_MISSING_OR_INVALID');
});
test('approved runtime cannot load candidate path',()=>{
 const result=check({status:'approved',activeRevision:'rev1',activeModel:row.candidateModel});
 assert.equal(result.ok,false);
 assert.equal(result.diagnostics[0].code,'CANDIDATE_MODEL_NOT_ALLOWED_IN_RUNTIME');
});
test('approved revision and separate safe model path resolves',()=>{
 const result=check({status:'approved',activeRevision:'rev1',activeModel:'generated/CHAIR_001/approved.glb',activeModelSha256:'a'.repeat(64)});
 assert.equal(result.ok,true);
 assert.equal(result.revision,'rev1');
});
test('path traversal and missing object are blocked',()=>{
 assert.equal(check({status:'approved',activeRevision:'rev1',activeModel:'generated/../private.glb'}).ok,false);
 assert.equal(resolveRuntimeModel({items:[]},transfers,'CHAIR_001').ok,false);
});

test('approved model without reviewed digest fails closed',()=>{
 const result=check({status:'approved',activeRevision:'rev1',activeModel:'generated/CHAIR_001/approved.glb'});
 assert.equal(result.ok,false);
 assert.equal(result.diagnostics[0].code,'APPROVED_MODEL_DIGEST_MISSING_OR_INVALID');
});
