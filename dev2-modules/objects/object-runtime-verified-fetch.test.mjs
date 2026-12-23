import test from 'node:test';
import assert from 'node:assert/strict';
import {createHash,webcrypto} from 'node:crypto';
import {fetchVerifiedRuntimeGlb} from './object-runtime-verified-fetch.mjs';
const bytes=new Uint8Array(24);
const view=new DataView(bytes.buffer);
view.setUint32(0,0x46546c67,true);view.setUint32(4,2,true);view.setUint32(8,24,true);view.setUint32(12,4,true);view.setUint32(16,0x4e4f534a,true);
bytes.set([123,125,32,32],20);
const sha256=createHash('sha256').update(bytes).digest('hex');
const fetchImpl=async()=>({ok:true,arrayBuffer:async()=>bytes.buffer.slice(0)});
test('verified approved GLB fetch returns validated bytes',async()=>{
 const result=await fetchVerifiedRuntimeGlb('https://example.test/a.glb',{sha256,fetchImpl,cryptoImpl:webcrypto});
 assert.equal(result.byteLength,24);
});
test('tampered digest fails before parsing',async()=>{
 await assert.rejects(fetchVerifiedRuntimeGlb('https://example.test/a.glb',{sha256:'0'.repeat(64),fetchImpl,cryptoImpl:webcrypto}),/SHA256_MISMATCH/);
});
test('invalid GLB fails even when SHA256 matches',async()=>{
 const invalid=new Uint8Array(24);
 const digest=createHash('sha256').update(invalid).digest('hex');
 await assert.rejects(fetchVerifiedRuntimeGlb('https://example.test/a.glb',{sha256:digest,fetchImpl:async()=>({ok:true,arrayBuffer:async()=>invalid.buffer}),cryptoImpl:webcrypto}),/INVALID_GLB_HEADER/);
});

test('GLB with out-of-bounds JSON chunk is rejected',async()=>{
 const malformed=bytes.slice();
 new DataView(malformed.buffer).setUint32(12,4096,true);
 const hash=createHash('sha256').update(malformed).digest('hex');
 await assert.rejects(fetchVerifiedRuntimeGlb('https://example.test/a.glb',{sha256:hash,fetchImpl:async()=>({ok:true,arrayBuffer:async()=>malformed.buffer}),cryptoImpl:webcrypto}),/INVALID_GLB_HEADER/);
});
test('verified GLB requests bypass HTTP cache',async()=>{
 let opts;
 await fetchVerifiedRuntimeGlb('https://example.test/a.glb',{sha256,fetchImpl:async(_url,options)=>{opts=options;return fetchImpl()},cryptoImpl:webcrypto});
 assert.equal(opts.cache,'no-store');
});

test('missing or malformed approved digest is rejected before network access',async()=>{
 let called=false;
 const network=async()=>{called=true;throw new Error('network must not be called')};
 for(const sha256 of [undefined,'invalid','A'.repeat(64)]){
  await assert.rejects(fetchVerifiedRuntimeGlb('https://example.test/a.glb',{sha256,fetchImpl:network,cryptoImpl:webcrypto}),/DIGEST_MISSING_OR_INVALID/);
 }
 assert.equal(called,false);
});
test('failed HTTP response is rejected before parsing',async()=>{
 await assert.rejects(fetchVerifiedRuntimeGlb('https://example.test/missing.glb',{sha256,fetchImpl:async()=>({ok:false,status:404}),cryptoImpl:webcrypto}),/APPROVED_MODEL_FETCH_FAILED/);
});
test('unavailable SHA256 API rejects before network access',async()=>{
 let called=false;
 await assert.rejects(fetchVerifiedRuntimeGlb('https://example.test/a.glb',{sha256,cryptoImpl:{},fetchImpl:async()=>{called=true;return fetchImpl()}}),/SHA256_UNAVAILABLE/);
 assert.equal(called,false);
});
test('GLB declared length mismatch rejects even with matching digest',async()=>{
 const invalid=bytes.slice();
 new DataView(invalid.buffer).setUint32(8,28,true);
 const digest=createHash('sha256').update(invalid).digest('hex');
 await assert.rejects(fetchVerifiedRuntimeGlb('https://example.test/a.glb',{sha256:digest,fetchImpl:async()=>({ok:true,arrayBuffer:async()=>invalid.buffer}),cryptoImpl:webcrypto}),/INVALID_GLB_HEADER/);
});

test('truncated GLB is rejected before hashing or parsing',async()=>{
 const truncated=new Uint8Array(12);
 const digest=createHash('sha256').update(truncated).digest('hex');
 await assert.rejects(fetchVerifiedRuntimeGlb('https://example.test/short.glb',{sha256:digest,fetchImpl:async()=>({ok:true,arrayBuffer:async()=>truncated.buffer}),cryptoImpl:webcrypto}),/INVALID_GLB_SIZE/);
});
test('oversized GLB is rejected before hashing or parsing',async()=>{
 const oversized={byteLength:128*1024*1024+1};
 await assert.rejects(fetchVerifiedRuntimeGlb('https://example.test/huge.glb',{sha256,fetchImpl:async()=>({ok:true,arrayBuffer:async()=>oversized}),cryptoImpl:webcrypto}),/INVALID_GLB_SIZE/);
});
test('non-aligned GLB JSON chunk is rejected',async()=>{
 const malformed=bytes.slice();
 new DataView(malformed.buffer).setUint32(12,5,true);
 const digest=createHash('sha256').update(malformed).digest('hex');
 await assert.rejects(fetchVerifiedRuntimeGlb('https://example.test/unaligned.glb',{sha256:digest,fetchImpl:async()=>({ok:true,arrayBuffer:async()=>malformed.buffer}),cryptoImpl:webcrypto}),/INVALID_GLB_HEADER/);
});

test('approved GLB request uses same-origin credentials only',async()=>{
 let options;
 await fetchVerifiedRuntimeGlb('https://example.test/a.glb',{sha256,cryptoImpl:webcrypto,fetchImpl:async(_url,opts)=>{options=opts;return fetchImpl()}});
 assert.equal(options.credentials,'same-origin');
 assert.equal(options.cache,'no-store');
});
test('non-success HTTP responses reject without reading body',async()=>{
 let bodyRead=false;
 await assert.rejects(fetchVerifiedRuntimeGlb('https://example.test/a.glb',{sha256,cryptoImpl:webcrypto,fetchImpl:async()=>({ok:false,status:503,arrayBuffer:async()=>{bodyRead=true;return bytes.buffer;}})}),/APPROVED_MODEL_FETCH_FAILED/);
 assert.equal(bodyRead,false);
});

test('GLB version other than 2 is rejected despite matching SHA256',async()=>{
 const invalid=bytes.slice();new DataView(invalid.buffer).setUint32(4,1,true);
 const hash=createHash('sha256').update(invalid).digest('hex');
 await assert.rejects(fetchVerifiedRuntimeGlb('https://example.test/v1.glb',{sha256:hash,cryptoImpl:webcrypto,fetchImpl:async()=>({ok:true,arrayBuffer:async()=>invalid.buffer})}),/INVALID_GLB_HEADER/);
});
test('wrong first GLB chunk type is rejected despite matching SHA256',async()=>{
 const invalid=bytes.slice();new DataView(invalid.buffer).setUint32(16,0x004e4942,true);
 const hash=createHash('sha256').update(invalid).digest('hex');
 await assert.rejects(fetchVerifiedRuntimeGlb('https://example.test/chunk.glb',{sha256:hash,cryptoImpl:webcrypto,fetchImpl:async()=>({ok:true,arrayBuffer:async()=>invalid.buffer})}),/INVALID_GLB_HEADER/);
});

test('GLB with incorrect magic is rejected even when digest matches',async()=>{
 const invalid=bytes.slice();new DataView(invalid.buffer).setUint32(0,0,true);
 const hash=createHash('sha256').update(invalid).digest('hex');
 await assert.rejects(fetchVerifiedRuntimeGlb('https://example.test/magic.glb',{sha256:hash,cryptoImpl:webcrypto,fetchImpl:async()=>({ok:true,arrayBuffer:async()=>invalid.buffer})}),/INVALID_GLB_HEADER/);
});
test('GLB JSON chunk shorter than four bytes is rejected',async()=>{
 const invalid=bytes.slice();new DataView(invalid.buffer).setUint32(12,0,true);
 const hash=createHash('sha256').update(invalid).digest('hex');
 await assert.rejects(fetchVerifiedRuntimeGlb('https://example.test/empty-json.glb',{sha256:hash,cryptoImpl:webcrypto,fetchImpl:async()=>({ok:true,arrayBuffer:async()=>invalid.buffer})}),/INVALID_GLB_HEADER/);
});

test('cross-origin redirected approved GLB is rejected before reading body',async()=>{
 let read=false;
 await assert.rejects(fetchVerifiedRuntimeGlb('https://example.test/model.glb',{sha256,cryptoImpl:webcrypto,fetchImpl:async()=>({ok:true,url:'https://attacker.test/model.glb',arrayBuffer:async()=>{read=true;return bytes.buffer}})}),/APPROVED_MODEL_CROSS_ORIGIN_REDIRECT/);
 assert.equal(read,false);
});
test('same-origin redirect keeps GLB verification enabled',async()=>{
 const result=await fetchVerifiedRuntimeGlb('https://example.test/model.glb',{sha256,cryptoImpl:webcrypto,fetchImpl:async()=>({ok:true,url:'https://example.test/moved.glb',arrayBuffer:async()=>bytes.buffer.slice(0)})});
 assert.equal(result.byteLength,bytes.byteLength);
});

test('approved GLB fetch explicitly disables HTTP redirects',async()=>{
 let options;
 await fetchVerifiedRuntimeGlb('https://example.test/model.glb',{sha256,cryptoImpl:webcrypto,fetchImpl:async(_url,opts)=>{options=opts;return fetchImpl()}});
 assert.equal(options.redirect,'error');
 assert.equal(options.credentials,'same-origin');
});
