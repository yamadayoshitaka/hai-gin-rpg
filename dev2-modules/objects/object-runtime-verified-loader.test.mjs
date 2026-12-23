import test from 'node:test';
import assert from 'node:assert/strict';
import {createHash,webcrypto} from 'node:crypto';
import {loadVerifiedApprovedObject} from './object-runtime-verified-loader.mjs';
const bytes=new Uint8Array(24);
const view=new DataView(bytes.buffer);
view.setUint32(0,0x46546c67,true);view.setUint32(4,2,true);view.setUint32(8,24,true);view.setUint32(12,4,true);view.setUint32(16,0x4e4f534a,true);bytes.set([123,125,32,32],20);
const digest=createHash('sha256').update(bytes).digest('hex');
const row={id:'CHAIR_001',status:'approved',activeRevision:'rev',activeModel:'generated/CHAIR_001/approved.glb',candidateModel:'generated/CHAIR_001/candidate.glb',activeModelSha256:digest};
const base={registry:{items:[row]},transfers:{files:[]},objectId:'CHAIR_001',baseUrl:'https://example.test/dev2/objects/',cryptoImpl:webcrypto};
const fetchImpl=async()=>({ok:true,arrayBuffer:async()=>bytes.buffer.slice(0)});
test('approved GLB reaches parser only after SHA256 verification',async()=>{
 let count=0;
 const result=await loadVerifiedApprovedObject({...base,fetchImpl,parseGlb:(buffer,ctx)=>{count++;assert.equal(buffer.byteLength,24);assert.equal(ctx.sha256,digest);return {parsed:true}}});
 assert.equal(result.ok,true);assert.equal(result.loaded,true);assert.equal(count,1);
});
test('tampered GLB never reaches parser',async()=>{
 let count=0;
 await assert.rejects(loadVerifiedApprovedObject({...base,registry:{items:[{...row,activeModelSha256:'0'.repeat(64)}]},fetchImpl,parseGlb:()=>{count++}}),/SHA256_MISMATCH/);
 assert.equal(count,0);
});
test('candidate never fetches or parses',async()=>{
 let count=0;
 const result=await loadVerifiedApprovedObject({...base,registry:{items:[{...row,status:'candidate'}]},fetchImpl:()=>{count++;},parseGlb:()=>{count++;}});
 assert.equal(result.ok,false);assert.equal(count,0);
});

test('non-HTTP runtime base is rejected before network and parsing',async()=>{
 let count=0;
 await assert.rejects(loadVerifiedApprovedObject({...base,baseUrl:'file:///dev2/objects/',fetchImpl:()=>{count++;},parseGlb:()=>{count++;}}),err=>err instanceof TypeError && err.message==='HTTP(S) base URL required');
 assert.equal(count,0);
});
test('approved model with invalid digest never fetches or parses',async()=>{
 let count=0;
 const result=await loadVerifiedApprovedObject({...base,registry:{items:[{...row,activeModelSha256:'invalid'}]},fetchImpl:()=>{count++;},parseGlb:()=>{count++;}});
 assert.equal(result.ok,false);
 assert.equal(result.loaded,false);
 assert.equal(count,0);
 assert.equal(result.diagnostics[0].code,'APPROVED_MODEL_DIGEST_MISSING_OR_INVALID');
});
test('candidate GLB path cannot masquerade as approved model',async()=>{
 let count=0;
 const result=await loadVerifiedApprovedObject({...base,registry:{items:[{...row,activeModel:row.candidateModel}]},fetchImpl:()=>{count++;},parseGlb:()=>{count++;}});
 assert.equal(result.ok,false);
 assert.equal(count,0);
 assert.equal(result.diagnostics[0].code,'CANDIDATE_MODEL_NOT_ALLOWED_IN_RUNTIME');
});

test('GLB parser failure propagates without substituting a candidate model',async()=>{
 let count=0;
 await assert.rejects(loadVerifiedApprovedObject({...base,fetchImpl,parseGlb:()=>{count++;throw new Error('GLB_PARSE_FAILED')}}),/GLB_PARSE_FAILED/);
 assert.equal(count,1);
});
test('invalid runtime object ID cannot fetch or parse an approved model',async()=>{
 let count=0;
 const result=await loadVerifiedApprovedObject({...base,objectId:'UNKNOWN_001',fetchImpl:()=>{count++;},parseGlb:()=>{count++;}});
 assert.equal(result.ok,false);
 assert.equal(result.loaded,false);
 assert.equal(count,0);
});

test('missing parser callback rejects before any fetch',async()=>{
 let calls=0;
 await assert.rejects(loadVerifiedApprovedObject({...base,fetchImpl:()=>{calls++;},parseGlb:undefined}),/parseGlb callback required/);
 assert.equal(calls,0);
});
test('network failure propagates without invoking GLB parser',async()=>{
 let parsed=0;
 await assert.rejects(loadVerifiedApprovedObject({...base,fetchImpl:async()=>{throw new Error('NETWORK_DOWN')},parseGlb:()=>{parsed++;}}),/NETWORK_DOWN/);
 assert.equal(parsed,0);
});
test('unapproved legacy object never fetches or parses',async()=>{
 let calls=0;
 const result=await loadVerifiedApprovedObject({...base,registry:{items:[{...row,status:'legacy-imported'}]},fetchImpl:()=>{calls++;},parseGlb:()=>{calls++;}});
 assert.equal(result.ok,false);
 assert.equal(result.loaded,false);
 assert.equal(calls,0);
});

test('path traversal in approved GLB is blocked before network',async()=>{
 let calls=0;
 const result=await loadVerifiedApprovedObject({...base,registry:{items:[{...row,activeModel:'generated/../secret.glb'}]},fetchImpl:()=>{calls++;},parseGlb:()=>{calls++;}});
 assert.equal(result.ok,false);
 assert.equal(result.loaded,false);
 assert.equal(calls,0);
 assert.equal(result.diagnostics[0].code,'APPROVED_MODEL_PATH_MISSING_OR_INVALID');
});
test('absolute URL in approved model field is blocked before network',async()=>{
 let calls=0;
 const result=await loadVerifiedApprovedObject({...base,registry:{items:[{...row,activeModel:'https://attacker.test/model.glb'}]},fetchImpl:()=>{calls++;},parseGlb:()=>{calls++;}});
 assert.equal(result.ok,false);
 assert.equal(calls,0);
 assert.equal(result.diagnostics[0].code,'APPROVED_MODEL_PATH_MISSING_OR_INVALID');
});

test('module base without trailing slash resolves approved GLB inside module',async()=>{
 let requested;
 const result=await loadVerifiedApprovedObject({...base,baseUrl:'https://example.test/dev2/objects',fetchImpl:async(url)=>{requested=url;return fetchImpl()},parseGlb:()=>({ok:true})});
 assert.equal(result.loaded,true);
 assert.equal(requested,'https://example.test/dev2/objects/generated/CHAIR_001/approved.glb');
});

test('module base URL with query and fragment still resolves approved GLB correctly',async()=>{
 let requested;
 const result=await loadVerifiedApprovedObject({...base,baseUrl:'https://example.test/dev2/objects?cache=old#section',fetchImpl:async(url)=>{requested=url;return fetchImpl()},parseGlb:()=>({parsed:true})});
 assert.equal(result.loaded,true);
 assert.equal(requested,'https://example.test/dev2/objects/generated/CHAIR_001/approved.glb');
});
