import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createInstanceAudioResolver} from '../dev2/ui/object-instance-audio-resolver.mjs';
const read=p=>JSON.parse(readFileSync(new URL('../dev2/objects/'+p,import.meta.url),'utf8'));
test('registered continent and three stages resolve approved BGM through instance hierarchy',()=>{
 const bindings=read('instance-audio-bindings.json'),master=read('bgm-master.json');
 const instances=[bindings.continent,...bindings.stages,...bindings.objectInstances];
 assert.equal(bindings.schema,'dev2-instance-audio-bindings-v1');
 assert.equal(bindings.stages.length,3);
 const resolver=createInstanceAudioResolver({tracks:master.tracks,instances,actions:bindings.actionBindings});
 assert.equal(resolver.bgm(bindings.continent.instanceId).audio.id,'BGM_FIELD');
 for(const stage of bindings.stages){
  assert.equal(stage.parentInstanceId,bindings.continent.instanceId);
  const result=resolver.bgm(stage.instanceId);
  assert.equal(result.audio.id,stage.bgmId);
  assert.equal(result.instanceId,stage.instanceId);
  assert.equal(result.audio.licenseVerified,true);
  assert.equal(result.audio.commercialUse,true);
  assert.equal(result.audio.redistributionAllowed,true);
 }
});
test('3D preview only loads BGM on user action and audio manager exposes instance registry',()=>{
 const viewer=readFileSync(new URL('../dev2/objects/base-3d.html',import.meta.url),'utf8');
 const manager=readFileSync(new URL('../dev2/objects/audio-management.html',import.meta.url),'utf8');
 assert.match(viewer,/audioPlay\.onclick=async/);
 assert.match(viewer,/audioMaster\('\.\/instance-audio-bindings\.json','dev2\/objects\/instance-audio-bindings\.json'\)/);
 assert.match(viewer,/const sound=new Audio\(source\.href\);activeAudio=sound/);
 assert.match(viewer,/window\.addEventListener\('pagehide'/);
 assert.match(manager,/renderInstanceBindings/);
 assert.match(manager,/objects\/instance-audio-bindings\.json/);
 assert.doesNotMatch(manager,/<\/section>\\n<section>/);
});
