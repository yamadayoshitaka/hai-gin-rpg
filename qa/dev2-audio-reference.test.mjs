import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile,stat} from 'node:fs/promises';
import {createLocationBgmResolver} from '../dev2/ui/stage-bgm-resolver.mjs';

const root=new URL('../dev2/',import.meta.url),repo=new URL('../',import.meta.url);
const json=async path=>JSON.parse(await readFile(new URL(path,root),'utf8'));
const approved=v=>v.licenseVerified===true&&v.commercialUse===true&&v.redistributionAllowed===true;
function headerOk(buffer){
 return buffer.subarray(0,4).toString()==='OggS'||buffer.subarray(0,3).toString()==='ID3'||(buffer[0]===0xff&&(buffer[1]&0xe0)===0xe0);
}
test('all stage BGM references resolve inside DEV2 and use unchanged licensed repository recordings',async()=>{
 const [master,stages,buildings]=await Promise.all([json('objects/bgm-master.json'),json('objects/stage-bgm-bindings.json'),json('objects/building-bgm-bindings.json')]);
 const resolve=createLocationBgmResolver(master,stages,buildings);
 assert.equal(master.tracks.length,3);
 assert.equal(stages.stages.length,3);
 assert.equal(master.status,'provisional');
 for(const track of master.tracks){
  assert.ok(approved(track),track.id);
  assert.equal(track.license,'CC0-1.0');
  const url=new URL(track.src,root);assert.ok(url.href.startsWith(root.href));
  const bytes=await readFile(url);
  assert.ok(bytes.length>1024,track.id);
  assert.ok(headerOk(bytes),track.id+' format');
  const source=await readFile(new URL(track.repositorySource,repo));
  assert.deepEqual(bytes,source,track.id+' repository byte-identical');
  assert.ok((await readFile(new URL(track.licenseEvidence,repo),'utf8')).includes(track.author));
 }
 for(const stage of stages.stages){
  assert.equal(resolve({stageId:stage.id}),master.tracks.find(t=>t.id===stage.bgmId).src);
  assert.equal(resolve({stageId:stage.id,buildingId:'UNKNOWN_BLDG'}),resolve({stageId:stage.id}));
 }
 assert.throws(()=>resolve({stageId:'UNKNOWN'}),/unregistered stage/);
});
test('all registered DEV2 effects reference actual licensed Ogg files; fixture/environment approval is not promoted',async()=>{
 const effects=await json('audio/assets/audio-assets.json');
 assert.ok(Object.keys(effects).length>=181);
 for(const [id,v] of Object.entries(effects)){
  assert.ok(approved(v),id);assert.equal(v.category,'effect');
  const url=new URL('audio/'+v.url,root);assert.ok(url.href.startsWith(root.href+'audio/'));
  assert.ok((await stat(url)).size>4,id);
  assert.ok(headerOk(await readFile(url)),id);
 }
 const env=await json('objects/environment-action-audio-master.json');
 assert.equal(env.approved,false);
 assert.equal(env.fixtureOnly,true);
 assert.ok(env.objectBindings.every(x=>!x.runtimeEnabled));
});
