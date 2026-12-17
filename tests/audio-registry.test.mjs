import test from 'node:test';
import assert from 'node:assert/strict';
import {resolveAudioProfile} from '../src/audio-profile-resolver.mjs';
import {validateAudioRegistry} from '../src/audio-registry-validation.mjs';
const registry={assets:[{audioId:'step'},{audioId:'hit'}],voiceProfiles:{v:{}},categoriesDefaults:{human:{events:{step:'step'},timeline:[{eventId:'a',time:2,audioId:'step'}]}},classes:{fighter:{events:{hit:'hit'},timeline:[{eventId:'b',time:1,audioId:'hit'}]}},masters:{hero:{voice:{profileId:'v'}}},instances:{one:{events:{step:null},timeline:[{eventId:'a',disabled:true}]}}};
test('inherit, add, disable and preserve source',()=>{
 const before=JSON.stringify(registry);
 const p=resolveAudioProfile(registry,{category:'human',classId:'fighter',masterId:'hero',instanceId:'one'});
 assert.deepEqual(p.events,{step:null,hit:'hit'});
 assert.equal(p.voice.profileId,'v');
 assert.deepEqual(p.timeline.map(e=>e.eventId),['b']);
 assert.equal(JSON.stringify(registry),before);
});
test('timeline ordering',()=>assert.deepEqual(resolveAudioProfile(registry,{category:'human',classId:'fighter'}).timeline.map(e=>e.eventId),['b','a']));
test('valid references',()=>assert.equal(validateAudioRegistry(registry).valid,true));
test('invalid references and timing',()=>{
 const bad=structuredClone(registry);
 bad.instances.one.events.step='missing';
 bad.classes.fighter.timeline[0].time=-1;
 bad.masters.hero.voice.profileId='missing';
 assert.equal(validateAudioRegistry(bad).errors.length,3);
});
