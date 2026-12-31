import test from 'node:test';
import assert from 'node:assert/strict';
import {createInstanceAudioResolver} from '../dev2/ui/object-instance-audio-resolver.mjs';
const tracks=[{id:'continent',src:'continent.ogg'},{id:'stage',src:'stage.ogg'},{id:'object',src:'object.ogg'},{id:'hit',src:'hit.ogg'}];
const instances=[{instanceId:'continent-1',kind:'continent',bgmId:'continent'}, {instanceId:'stage-1',kind:'stage',parentInstanceId:'continent-1',bgmId:'stage'}, {instanceId:'rock-1',kind:'object',parentInstanceId:'stage-1',bgmId:'object'}];
test('stage instance BGM overrides continent and nested object BGM',()=>{
 const r=createInstanceAudioResolver({tracks,instances,actions:[{actionId:'break',soundEvents:{impact:'hit'}}]});
 assert.equal(r.bgm('continent-1').audio.id,'continent');
 assert.equal(r.bgm('stage-1').audio.id,'stage');
 assert.equal(r.bgm('rock-1').audio.id,'stage');
 assert.equal(r.effect('rock-1','break','impact').audio.id,'hit');
 assert.equal(r.bgm('rock-1').audio.id,'stage');
 assert.equal(r.effect('rock-1','break','missing'),null);
});
test('missing audio, parent and parent cycles fail closed',()=>{
 assert.throws(()=>createInstanceAudioResolver({tracks,instances:[{instanceId:'x',bgmId:'absent'}]}));
 assert.throws(()=>createInstanceAudioResolver({tracks,instances:[{instanceId:'x',parentInstanceId:'missing'}]}));
 assert.throws(()=>createInstanceAudioResolver({tracks,instances:[{instanceId:'a',parentInstanceId:'b'},{instanceId:'b',parentInstanceId:'a'}]}),/cycle/);
});

test('action effect cannot override BGM and rejects unknown registered sound',()=>{
 const r=createInstanceAudioResolver({tracks,instances,actions:[{actionId:'break',soundEvents:{impact:'hit'}}]});
 assert.equal(r.effect('rock-1','break','impact').audio.id,'hit');
 assert.equal(r.bgm('rock-1').audio.id,'stage');
 assert.equal(r.effect('rock-1','missing','impact'),null);
 assert.throws(()=>r.effect('unregistered','break','impact'),/unknown instance/);
 assert.throws(()=>createInstanceAudioResolver({tracks,instances,actions:[{actionId:'break',soundEvents:{impact:'unknown'}}]}),/unregistered action audio/);
});
test('duplicate audio, action and instance identifiers fail before playback',()=>{
 assert.throws(()=>createInstanceAudioResolver({tracks:[...tracks,tracks[0]],instances}),/invalid track/);
 assert.throws(()=>createInstanceAudioResolver({tracks,instances:[...instances,instances[0]]}),/invalid instance/);
 assert.throws(()=>createInstanceAudioResolver({tracks,instances,actions:[{actionId:'break'},{actionId:'break'}]}),/invalid action/);
});

test('malformed action sound-event registries fail before runtime playback',()=>{
 for(const soundEvents of [null,[],{impact:''},{impact:null},{impact:42},{impact:'missing'}]){
  assert.throws(()=>createInstanceAudioResolver({tracks,instances,actions:[{actionId:'break',soundEvents}]}),/invalid action sound events|unregistered action audio/);
 }
 const r=createInstanceAudioResolver({tracks,instances,actions:[{actionId:'break',soundEvents:{impact:'hit'}}]});
 assert.equal(r.effect('rock-1','break','impact').audio.id,'hit');
});
