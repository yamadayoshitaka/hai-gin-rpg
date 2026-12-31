import assert from 'node:assert/strict';
import {test} from 'node:test';
import {webcrypto} from 'node:crypto';
import {GithubJobs,readMeta,digest,REPO,COMMON_SHA,SCHEMA} from '../../../../model-creator-api.mjs';
if(!globalThis.crypto)globalThis.crypto=webcrypto;
const id='abc123abc123abc123abc123abc123ab';
const glb=new Uint8Array([103,108,84,70,2,0,0,0,12,0,0,0]);
const sha='a'.repeat(40);
const response=(x,status=200)=>({ok:status>=200&&status<300,status,json:async()=>x});
function fixture({isPrivate=true,dispatchStatus=204}={}){
 const calls=[];let r=null;
 const api=new GithubJobs('test-secret',async(url,opts)=>{
  assert.equal(new URL(url).hostname,'api.github.com');assert.equal(opts.redirect,'error');
  assert.equal(opts.headers.Authorization,'Bearer test-secret');
  const path=url.split('/repos/'+REPO)[1],body=opts.body&&JSON.parse(opts.body);calls.push({path,method:opts.method,body});
  if(path==='')return response({full_name:REPO,private:isPrivate,visibility:isPrivate?'private':'public',default_branch:'main'});
  if(path==='/actions/workflows/model-create.yml')return response({state:'active'});
  if(path==='/releases/tags/sr-common-v10')return response({assets:[{name:'SILVER_REIGN_V10_editable_common.glb',state:'uploaded',size:170223864,digest:'sha256:'+COMMON_SHA}]});
  if(path==='/releases'&&opts.method==='POST'){r={...body,id:1};return response(r,201)}
  if(path==='/git/blobs'&&opts.method==='POST')return response({sha},201);
  if(path==='/releases/1'&&opts.method==='PATCH'){r={...r,...body};return response(r)}
  if(path==='/releases/1'&&opts.method==='GET')return response(r);
  if(path==='/releases/1'&&opts.method==='DELETE'){r=null;return response(null,204)}
  if(path.startsWith('/git/refs/')&&opts.method==='DELETE')return response(null,204);
  if(path.includes('/dispatches'))return response(null,dispatchStatus);
  if(path.startsWith('/releases?'))return response(r?[r]:[]);
  if(path==='/git/blobs/'+sha)return response({sha,encoding:'base64',content:Buffer.from(glb).toString('base64')});
  throw Error('Unexpected '+path);
 });
 return {api,calls,get:()=>r,set:x=>r=x};
}
const file={name:'synthetic.png',type:'image/png',size:3,arrayBuffer:async()=>new Uint8Array([1,2,3]).buffer};
test('reject public repo before any writes',async()=>{const f=fixture({isPrivate:false});await assert.rejects(f.api.connect());assert.equal(f.calls.length,1)});
test('one import one dispatch; queued and scoped',async()=>{const f=fixture();await f.api.connect();const r=await f.api.create(file);assert.equal(readMeta(r).state,'queued');assert.equal(f.calls.filter(c=>c.path.includes('/dispatches')).length,1);assert.equal(readMeta(r).rounds_cap,5);assert.equal((await f.api.list()).length,1);await assert.rejects(f.api.remove(1))});
test('definite dispatch rejection -> deletable failure, no retry',async()=>{const f=fixture({dispatchStatus:403});await f.api.connect();await assert.rejects(f.api.create(file));assert.equal(readMeta(f.get()).state,'failed');assert.equal(f.calls.filter(c=>c.path.includes('/dispatches')).length,1);await f.api.remove(1);assert.equal(f.get(),null)});
test('uncertain dispatch not retried',async()=>{const f=fixture({dispatchStatus:503});await f.api.connect();await assert.rejects(f.api.create(file),/起動結果未確認/);assert.equal(readMeta(f.get()).state,'queued');assert.equal(f.calls.filter(c=>c.path.includes('/dispatches')).length,1)});
test('GLB hash checked and registration/deletion use only job ID',async()=>{const f=fixture();await f.api.connect();let m={schema:SCHEMA,job_id:id,state:'completed',registered:false,review:{size:glb.length,sha256:await digest(glb),chunks:[{sha,size:glb.length}]}};
 const r={id:1,tag_name:'sr-model-'+id,body:JSON.stringify(m),draft:true,assets:[{name:'review.glb',state:'uploaded'}]};f.set(r);assert.deepEqual(new Uint8Array(await f.api.model(r)),glb);
 await assert.rejects(f.api.model({...r,body:JSON.stringify({...m,review:{...m.review,sha256:'0'.repeat(64)}})}),/SHA/);
 await f.api.register(1);assert.equal(readMeta(f.get()).registered,true);assert.equal(f.get().draft,false);
 await f.api.remove(1);assert.equal(f.get(),null);assert(f.calls.some(c=>c.path==='/git/refs/heads/model-data/'+id));assert(!f.calls.some(c=>c.path.includes('sr-common-v10')&&c.method==='DELETE'));
});
