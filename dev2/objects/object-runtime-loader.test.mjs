import test from 'node:test';
import assert from 'node:assert/strict';
import {loadApprovedRuntimeObject} from './object-runtime-loader.mjs';
const transfer={files:[]};
const row={id:'CHAIR_001',status:'approved',activeRevision:'r1',activeModel:'generated/CHAIR_001/approved.glb',candidateModel:'generated/CHAIR_001/candidate.glb',activeModelSha256:'a'.repeat(64)};
const args={registry:{items:[row]},transfers:transfer,objectId:row.id,baseUrl:'https://example.com/dev2/objects/'};
test('approved runtime loads only approved path and retains revision',async()=>{
 let called=0;
 const result=await loadApprovedRuntimeObject({...args,loadModel:async(url,ctx)=>{called++;assert.equal(url,'https://example.com/dev2/objects/generated/CHAIR_001/approved.glb');assert.equal(ctx.revision,'r1');return {mesh:true}}});
 assert.equal(result.ok,true);assert.equal(result.loaded,true);assert.equal(called,1);
});
test('candidate cannot call model loader',async()=>{
 let called=0;
 const result=await loadApprovedRuntimeObject({...args,registry:{items:[{...row,status:'candidate'}]},loadModel:()=>{called++;}});
 assert.equal(result.ok,false);assert.equal(called,0);
});
test('unapproved missing and invalid models fail without loader calls',async()=>{
 let called=0;
 for(const item of [{...row,activeModel:row.candidateModel},{...row,activeModel:'generated/../escape.glb'}]){
  const result=await loadApprovedRuntimeObject({...args,registry:{items:[item]},loadModel:()=>{called++}});
  assert.equal(result.ok,false);
 }
 assert.equal(called,0);
});
test('missing loadModel callback is rejected',async()=>{
 await assert.rejects(loadApprovedRuntimeObject(args),TypeError);
});
