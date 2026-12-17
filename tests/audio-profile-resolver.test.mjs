import test from 'node:test';
import assert from 'node:assert/strict';
import {resolveAudioProfile} from '../src/audio-profile-resolver.mjs';
test('category, class, master and instance precedence',()=>{
 const registry={categoriesDefaults:{human:{events:{walk:'step',hit:'base'},voice:{pitch:1},timeline:[{eventId:'a',time:3},{eventId:'b',time:1}]}},classes:{soldier:{events:{hit:'sword'}}},masters:{hero:{voice:{pitch:2},timeline:[{eventId:'a',time:0,text:'王城',reading:'おうじょう'}]}},instances:{one:{events:{hit:null},timeline:[{eventId:'b',disabled:true},{eventId:'c',time:2}]}}};
 const before=JSON.stringify(registry);
 const result=resolveAudioProfile(registry,{category:'human',classId:'soldier',masterId:'hero',instanceId:'one'});
 assert.deepEqual(result.events,{walk:'step',hit:null});
 assert.equal(result.voice.pitch,2);
 assert.deepEqual(result.timeline,[{eventId:'a',time:0,text:'王城',reading:'おうじょう'},{eventId:'c',time:2}]);
 assert.equal(JSON.stringify(registry),before);
});
test('empty registry and timeline reset',()=>{
 assert.deepEqual(resolveAudioProfile({}),{events:{},voice:{},settings:{},timeline:[]});
 assert.deepEqual(resolveAudioProfile({categoriesDefaults:{area:{timeline:[{eventId:'bgm'}]}},instances:{room:{timeline:null}}},{category:'area',instanceId:'room'}).timeline,[]);
});
test('missing timeline identifier is rejected',()=>{
 assert.throws(()=>resolveAudioProfile({masters:{x:{timeline:[{time:1}]}}},{masterId:'x'}),/eventId/);
});
