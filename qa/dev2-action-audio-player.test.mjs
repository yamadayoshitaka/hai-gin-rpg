import test from 'node:test';
import assert from 'node:assert/strict';
import {createActionAudioPlayer} from '../dev2/ui/action-audio-player.mjs';
const registry={items:[{id:'rock',active:true}]},bindings={actionBindings:[{objectId:'rock',actionId:'break',soundEvents:{impact:'hit'}}]},assets={hit:{category:'effect',url:'assets/hit.ogg',licenseVerified:true,commercialUse:true,redistributionAllowed:true}};
test('action audio plays only on explicit event and releases resources',async()=>{
 const calls=[],players=[];
 const adapter=createActionAudioPlayer({registry,bindings,assets,baseUrl:'https://example.test/dev2/objects/base-3d.html',createAudio:url=>{
  calls.push(url);const player={src:url,play:async()=>{},pause:()=>{player.paused=true},addEventListener:()=>{}};players.push(player);return player;
 }});
 assert.equal(calls.length,0);
 assert.equal(await adapter.emit({objectId:'rock',actionId:'break',event:'unknown'}),null);
 assert.equal(calls.length,0);
 assert.equal((await adapter.emit({objectId:'rock',actionId:'break',event:'impact'})).audioId,'hit');
 assert.equal(calls[0],'https://example.test/dev2/audio/assets/hit.ogg');
 assert.equal(players[0].volume,0.65);
 adapter.dispose();assert.equal(players[0].paused,true);assert.equal(players[0].src,'');
});

test('action audio rejects invalid gain before allocating playback',()=>{
 for(const effectVolume of [-0.1,1.1,Number.NaN,Number.POSITIVE_INFINITY]){
  assert.throws(()=>createActionAudioPlayer({registry,bindings,assets,baseUrl:'https://example.test/dev2/objects/base-3d.html',createAudio:()=>({}),effectVolume}),/invalid effect volume/);
 }
});

test('effect voices are bounded and no playback occurs after disposal',async()=>{
 let created=0;
 const adapter=createActionAudioPlayer({registry,bindings,assets,baseUrl:'https://example.test/dev2/objects/base-3d.html',maxConcurrent:1,createAudio:url=>{created++;return {src:url,play:async()=>{},pause:()=>{},addEventListener:()=>{}}}});
 assert.ok(await adapter.emit({objectId:'rock',actionId:'break',event:'impact'}));
 assert.equal(await adapter.emit({objectId:'rock',actionId:'break',event:'impact'}),null);
 assert.equal(created,1);
 adapter.dispose();
 assert.equal(await adapter.emit({objectId:'rock',actionId:'break',event:'impact'}),null);
 assert.equal(created,1);
 assert.throws(()=>createActionAudioPlayer({registry,bindings,assets,baseUrl:'https://example.test/dev2/objects/base-3d.html',maxConcurrent:0,createAudio:()=>({})}),/concurrent voice/);
});

test('effect end releases voice capacity for the next event',async()=>{
 const players=[];
 const adapter=createActionAudioPlayer({registry,bindings,assets,baseUrl:'https://example.test/dev2/objects/base-3d.html',maxConcurrent:1,createAudio:url=>{const listeners={};const player={src:url,play:async()=>{},pause:()=>{},addEventListener:(type,cb)=>{listeners[type]=cb},end:()=>listeners.ended()};players.push(player);return player;}});
 assert.ok(await adapter.emit({objectId:'rock',actionId:'break',event:'impact'}));
 assert.equal(await adapter.emit({objectId:'rock',actionId:'break',event:'impact'}),null);
 players[0].end();assert.equal(players[0].src,'');
 assert.ok(await adapter.emit({objectId:'rock',actionId:'break',event:'impact'}));
 assert.equal(players.length,2);adapter.dispose();
});
test('pending playback cannot survive disposal',async()=>{
 let resume;
 const player={src:'',pause(){this.paused=true},addEventListener(){},play(){return new Promise(resolve=>{resume=resolve})}};
 const adapter=createActionAudioPlayer({registry,bindings,assets,baseUrl:'https://example.test/dev2/objects/base-3d.html',createAudio:url=>{player.src=url;return player}});
 const pending=adapter.emit({objectId:'rock',actionId:'break',event:'impact'});
 adapter.dispose();resume();
 assert.equal(await pending,null);
 assert.equal(player.paused,true);assert.equal(player.src,'');
});

test('failed effect playback pauses and frees its voice',async()=>{
 const players=[];
 const adapter=createActionAudioPlayer({registry,bindings,assets,baseUrl:'https://example.test/dev2/objects/base-3d.html',maxConcurrent:1,createAudio:url=>{const p={src:url,paused:false,play:async()=>{if(players.length===1)throw Error('blocked')},pause(){this.paused=true},addEventListener(){}};players.push(p);return p}});
 await assert.rejects(adapter.emit({objectId:'rock',actionId:'break',event:'impact'}),/blocked/);
 assert.equal(players[0].paused,true);assert.equal(players[0].src,'');
 assert.ok(await adapter.emit({objectId:'rock',actionId:'break',event:'impact'}));
 adapter.dispose();
});

test('stopAll silences active voices, permits later actions, and invalidates pending plays',async()=>{
 const created=[];let resume;
 const adapter=createActionAudioPlayer({registry,bindings,assets,baseUrl:'https://example.test/dev2/objects/base-3d.html',createAudio:url=>{
  const player={src:url,paused:false,pause(){this.paused=true},addEventListener(){},play(){return created.length===1?new Promise(resolve=>{resume=resolve}):Promise.resolve()}};
  created.push(player);return player;
 }});
 const pending=adapter.emit({objectId:'rock',actionId:'break',event:'impact'});
 adapter.stopAll();assert.equal(created[0].src,'');assert.equal(created[0].paused,true);
 resume();assert.equal(await pending,null);
 assert.ok(await adapter.emit({objectId:'rock',actionId:'break',event:'impact'}));
 adapter.dispose();assert.equal(created[1].src,'');
});
