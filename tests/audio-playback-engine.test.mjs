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

import {readFileSync} from 'node:fs';
import {resolveAudioProfile} from '../src/audio-profile-resolver.mjs';
const load=name=>JSON.parse(readFileSync(new URL('../data/'+name,import.meta.url),'utf8'));
test('all 181 classified effects are referenced by shared profiles',()=>{
 const registry=load('rpg-effect-profiles.json');
 const members=[...load('kenney-rpg-audio-members.json').members,...load('kenney-impact-audio-members.json').members];
 const ids=new Set(members.map(x=>x.id));
 assert.equal(ids.size,181);
 const used=new Set();
 for(const layer of [...Object.values(registry.categoriesDefaults),...Object.values(registry.classes)])
  for(const entry of Object.values(layer.events)){
   assert.ok(entry.assetIds.length);
   for(const id of entry.assetIds){assert.ok(ids.has(id),id);used.add(id);}
  }
 assert.deepEqual(used,ids);
});
test('variant playback avoids repeats, ignores missing assets and isolates instances',async()=>{
 const registry={categoriesDefaults:{human:{events:{step:{assetIds:['a','missing','b','a']}}}},instances:{silent:{events:{step:null}}}};
 const created=[];
 const engine=createAudioPlaybackEngine({registry,assets:{a:'a.ogg',b:'b.ogg'},random:()=>0,createAudio(url){created.push(url);return {addEventListener(){},async play(){},pause(){}};}});
 for(const instanceId of ['one','one','two','one','two'])assert.equal(await engine.playEvent({category:'human',instanceId},'step'),true);
 assert.deepEqual(created,['a.ogg','b.ogg','a.ogg','a.ogg','b.ogg']);
 assert.equal(await engine.playEvent({category:'human',instanceId:'silent'},'step'),false);
 engine.stopAll();
 await engine.playEvent({category:'human',instanceId:'two'},'step');
 assert.equal(created.at(-1),'a.ogg');
});
test('shared effect classes inherit and allow individual overrides',()=>{
 const registry=load('rpg-effect-profiles.json');
 registry.masters.custom={events:{open:{assetIds:['custom']}}};
 registry.instances.silent={events:{close:null}};
 const p=resolveAudioProfile(registry,{category:'object',classId:'door',masterId:'custom',instanceId:'silent'});
 assert.deepEqual(p.events.open,{assetIds:['custom']});
 assert.equal(p.events.close,null);
});

import {createMaterialAudioRouter} from '../src/material-audio-router.mjs';
test('material and strength routing with fallback and disabled override',async()=>{
 const registry=load('rpg-effect-profiles.json');
 const calls=[];
 const engine={async playEvent(context,event){calls.push([context.classId,event]);return true;}};
 const router=createMaterialAudioRouter({registry,engine});
 assert.equal(await router.footstep({},'grass'),true);
 assert.equal(await router.footstep({},'stone'),true);
 assert.equal(await router.impact({},'steel','strong'),true);
 assert.equal(await router.impact({},'human','weak'),true);
 assert.equal(await router.impact({},'unknown','special'),true);
 assert.deepEqual(calls,[['surface:grass','footstep'],['surface:concrete','footstep'],['material:metal','impactHeavy'],['material:punch','impactMedium'],['material:generic','impactLight']]);
 registry.instances.silent={events:{impactHeavy:null}};
 assert.equal(await router.impact({instanceId:'silent'},'metal','strong'),false);
 assert.equal(calls.length,5);
});
