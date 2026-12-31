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
