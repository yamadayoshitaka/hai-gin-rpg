import test from 'node:test';
import assert from 'node:assert/strict';
import {createAudioPlaybackEngine} from '../src/audio-playback-engine.mjs';
function setup(){
 const created=[],spoken=[];
 const engine=createAudioPlaybackEngine({bgmFadeMs:0,registry:{masters:{castle:{events:{bgm:'castle',hit:'hit',off:null},voice:{pitch:2}},town:{events:{bgm:'town'}}}},assets:{castle:'castle.ogg',town:'town.ogg',hit:'hit.ogg'},createAudio(url){const a={url,paused:true,addEventListener(){},async play(){this.paused=false;},pause(){this.paused=true;}};created.push(a);return a;},speak(line){spoken.push(line);}});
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

import {createAmbienceEngine} from '../src/audio-ambience-engine.mjs';
test('ambience budgets, distance, stereo and duplicate loop prevention',async()=>{
 const created=[];
 const engine=createAmbienceEngine({assets:{a:'a.ogg'},maxObjectLoops:1,maxGlobalLoops:1,crossfadeSeconds:0,createAudio(url){const a={url,volume:1,paused:true,setPan(v){this.pan=v;},async play(){this.paused=false;},pause(){this.paused=true;},dispose(){this.disposed=true;}};created.push(a);return a;}});
 const listener={x:0,y:0,z:0};
 const sources=[{scope:'object',instanceId:'near',assetId:'a',position:{x:5,y:0,z:0},minDistance:0,maxDistance:10},{scope:'object',instanceId:'far',assetId:'a',position:{x:8,y:0,z:0},minDistance:0,maxDistance:10},{scope:'weather',instanceId:'rain',assetId:'a'},{scope:'area',instanceId:'quiet',assetId:'a',volume:0.2}];
 await engine.update({listener,sources});
 assert.equal(engine.getActiveCount(),2);
 assert.equal(created[0].volume,0.5);
 assert.equal(created[0].pan,1);
 await engine.update({listener,listenerRight:{x:-1,y:0,z:0},sources});
 assert.equal(created.length,2);
 assert.equal(created[0].pan,-1);
 await engine.update({listener:{x:100,y:0,z:0},sources});
 assert.equal(engine.getActiveCount(),1);
 assert.equal(created[0].disposed,true);
 engine.stopAll();
 assert.equal(engine.getActiveCount(),0);
 assert.ok(created.every(a=>a.disposed));
});
test('ambience crossfade retires old loops and stopAll releases both generations',async()=>{
 const created=[];
 const engine=createAmbienceEngine({assets:{a:'a.ogg',b:'b.ogg'},crossfadeSeconds:2,createAudio(url){const a={url,fades:[],fadeTo(v,t){this.fades.push([v,t]);},async play(){},pause(){},dispose(){this.disposed=true;}};created.push(a);return a;}});
 const source=assetId=>({scope:'weather',instanceId:'weather',assetId});
 try{
  await engine.update({sources:[source('a')]});
  await engine.update({sources:[source('b')]});
  assert.deepEqual(created[0].fades,[[1,2],[0,2]]);
  assert.deepEqual(created[1].fades,[[1,2]]);
  assert.equal(engine.getActiveCount(),1);
 }finally{engine.stopAll();}
 assert.ok(created.every(a=>a.disposed));
});

import {createBgmContextRouter,buildBgmProfiles} from '../src/bgm-context-router.mjs';
test('BGM priority and return to current building after combat',async()=>{
 const master=load('bgm-context-master.json');
 const assets=Object.fromEntries(master.profiles.map(p=>[p.id,p.id+'.ogg']));
 const calls=[];
 const router=createBgmContextRouter({master,assets,engine:{async setBgm(c){calls.push(c.classId);return true;}}});
 const base={area:'bgm_town',building:'bgm_tavern'};
 await router.update(base);
 await router.update({...base,battle:'bgm_battle'});
 await router.update({...base,battle:'bgm_battle',boss:'bgm_boss'});
 await router.update(base);
 await router.update(base);
 assert.deepEqual(calls,['bgm_tavern','bgm_battle','bgm_boss','bgm_tavern']);
 assert.equal(buildBgmProfiles(master).classes.bgm_tavern.events.bgm.assetId,'bgm_tavern');
});
test('BGM crossfade completes and rapid switching retires stale audio',async()=>{
 let clock=0,seq=0;
 const timers=new Map(),created=[];
 const engine=createAudioPlaybackEngine({registry:{masters:Object.fromEntries(['a','b','c'].map(id=>[id,{events:{bgm:id}}]))},assets:{a:'a',b:'b',c:'c'},now:()=>clock,schedule(fn){timers.set(++seq,fn);return seq;},cancel(id){timers.delete(id);},createAudio(url){const a={url,paused:true,async play(){this.paused=false;},pause(){this.paused=true;}};created.push(a);return a;}});
 function advance(ms){clock+=ms;const pending=[...timers.values()];timers.clear();pending.forEach(fn=>fn());}
 await engine.setBgm({masterId:'a'});
 await engine.setBgm({masterId:'b'});
 advance(1000);
 assert.equal(created[0].volume,0.5);
 assert.equal(created[1].volume,0.5);
 await engine.setBgm({masterId:'c'});
 assert.equal(created[0].paused,true);
 advance(2000);
 assert.equal(created[1].paused,true);
 assert.equal(created[2].volume,1);
 engine.stopAll();
 assert.ok(created.every(a=>a.paused));
 assert.equal(timers.size,0);
});
