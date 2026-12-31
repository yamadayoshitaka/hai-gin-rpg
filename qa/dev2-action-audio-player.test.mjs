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
 adapter.dispose();assert.equal(players[0].paused,true);assert.equal(players[0].src,'');
});
