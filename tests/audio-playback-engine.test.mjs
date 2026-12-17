import test from 'node:test';
import assert from 'node:assert/strict';
import {createAudioPlaybackEngine} from '../src/audio-playback-engine.mjs';
function setup(){
 const created=[],spoken=[];
 const engine=createAudioPlaybackEngine({registry:{masters:{castle:{events:{bgm:'castle',hit:'hit',off:null},voice:{pitch:2}},town:{events:{bgm:'town'}}}},assets:{castle:'castle.ogg',town:'town.ogg',hit:'hit.ogg'},createAudio(url){const a={url,paused:true,addEventListener(){},async play(){this.paused=false;},pause(){this.paused=true;}};created.push(a);return a;},speak(line){spoken.push(line);}});
 return {engine,created,spoken};
}
test('BGM deduplication and transition',async()=>{
 const {engine,created}=setup();
 await engine.setBgm({masterId:'castle'});
 await engine.setBgm({masterId:'castle'});
 assert.equal(created.length,1);
 assert.equal(created[0].loop,true);
 await engine.setBgm({masterId:'town'});
 assert.equal(created.length,2);
 assert.equal(created[0].paused,true);
 assert.equal(created[1].paused,false);
 engine.stopAll();
 assert.equal(created[1].paused,true);
});
test('effects and disabled events',async()=>{
 const {engine,created}=setup();
 assert.equal(await engine.playEvent({masterId:'castle'},'hit'),true);
 assert.equal(await engine.playEvent({masterId:'castle'},'off'),false);
 assert.equal(await engine.playEvent({masterId:'castle'},'missing'),false);
 assert.equal(created.length,1);
 engine.stopAll();
 assert.equal(created[0].paused,true);
});
test('dialogue reading and voice overrides',async()=>{
 const {engine,spoken}=setup();
 await engine.playDialogue({masterId:'castle'},{text:'王城',reading:'おうじょう',voice:{rate:1.2}});
 assert.deepEqual(spoken[0],{text:'王城',reading:'おうじょう',voice:{pitch:2,rate:1.2}});
});
