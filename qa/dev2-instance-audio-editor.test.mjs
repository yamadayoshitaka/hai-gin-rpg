import test from 'node:test';
import assert from 'node:assert/strict';
import {assignInstanceBgm,saveInstanceAudioBindings} from '../dev2/ui/instance-audio-editor.mjs';
const sha='a'.repeat(40),nextSha='b'.repeat(40),commit='c'.repeat(40);
const master={tracks:[{id:'field',licenseVerified:true,commercialUse:true,redistributionAllowed:true},{id:'bad',licenseVerified:false,commercialUse:true,redistributionAllowed:true}]};
const bindings={continent:{instanceId:'continent',kind:'continent',bgmId:'field'},stages:[{instanceId:'stage',kind:'stage',parentInstanceId:'continent',bgmId:'field'}],objectInstances:[]};
test('only registered instance and approved audio can be assigned',()=>{
 const next=assignInstanceBgm(bindings,'stage','field',master);
 assert.equal(next.stages[0].bgmId,'field');assert.notEqual(next,bindings);
 assert.throws(()=>assignInstanceBgm(bindings,'missing','field',master),/未登録/);
 assert.throws(()=>assignInstanceBgm(bindings,'stage','bad',master),/未承認/);
});
test('GitHub save checks blob SHA and encodes parseable JSON with newline',async()=>{
 const calls=[];
 const fetchImpl=async(url,options)=>{calls.push({url,options});if(options.method==='PUT')return {ok:true,json:async()=>({commit:{sha:commit},content:{sha:nextSha}})};return {ok:true,json:async()=>({sha})}};
 const result=await saveInstanceAudioBindings({token:'temporary',expectedSha:sha,bindings,fetchImpl});
 assert.equal(result.revision,commit);assert.equal(result.sha,nextSha);
 const body=JSON.parse(calls[1].options.body);
 assert.equal(body.branch,'dev2-base-editor-20261231');
 assert.equal(body.sha,sha);
 const decoded=Buffer.from(body.content,'base64').toString('utf8');
 assert.ok(decoded.endsWith('\\n')===false);
 assert.ok(decoded.endsWith(String.fromCharCode(10)));
 assert.deepEqual(JSON.parse(decoded),bindings);
 assert.equal(calls[1].options.credentials,'omit');
});
test('conflicting blob SHA refuses to write',async()=>{
 let count=0;const fetchImpl=async()=>{count++;return {ok:true,json:async()=>({sha:'d'.repeat(40)})}};
 await assert.rejects(saveInstanceAudioBindings({token:'temporary',expectedSha:sha,bindings,fetchImpl}),/競合/);
 assert.equal(count,1);
});
