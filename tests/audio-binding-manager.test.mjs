import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {mergeAudioProfiles} from '../src/shared-audio-profiles.mjs';
import {buildBgmProfiles} from '../src/bgm-context-router.mjs';
import {createAudioBindingManager} from '../src/audio-binding-manager.mjs';
const load=name=>JSON.parse(readFileSync(new URL('../data/'+name,import.meta.url),'utf8'));
test('all shared profiles merge without collisions and reference 214 unique assets',()=>{
 const registry=mergeAudioProfiles(load('rpg-effect-profiles.json'),load('procedural-ambience-profiles.json'),buildBgmProfiles(load('bgm-context-master.json')));
 const ids=new Set();
 for(const scope of Object.values(registry))for(const layer of Object.values(scope))for(const e of Object.values(layer.events??{})){
  if(typeof e==='string')ids.add(e);
  else if(e){if(e.assetId)ids.add(e.assetId);for(const id of e.assetIds??[])ids.add(id);}
 }
 assert.equal(ids.size,214);
});
test('conflicting shared events are rejected',()=>{
 assert.throws(()=>mergeAudioProfiles({classes:{door:{events:{open:'a'}}}},{classes:{door:{events:{open:'b'}}}}),/Conflicting profile/);
});
test('binding overrides, mute, inheritance and atomic rollback',async()=>{
 const saved=[];
 const manager=createAudioBindingManager({registry:{classes:{door:{events:{open:'a'}}}},assets:{a:{category:'effect'},b:{category:'effect'},music:{category:'bgm'}},persist:async x=>saved.push(x)});
 const context={classId:'door',instanceId:'one'};
 const op=(type,entry,event='open')=>({type,scope:'instances',id:'one',event,entry});
 assert.equal(manager.resolve(context).events.open,'a');
 await manager.apply([op('set',{assetId:'b'})]);
 assert.deepEqual(manager.resolve(context).events.open,{assetId:'b'});
 await manager.apply([op('set',null)]);
 assert.equal(manager.resolve(context).events.open,null);
 await manager.apply([op('remove')]);
 assert.equal(manager.resolve(context).events.open,'a');
 const before=manager.exportJson();
 await assert.rejects(manager.apply([op('set','b'),op('set','missing')]),/Unknown/);
 assert.equal(manager.exportJson(),before);
 await assert.rejects(manager.apply([op('set','a','bgm')]),/BGM/);
 assert.equal(saved.length,3);
});
test('failed persistence leaves binding state unchanged',async()=>{
 const manager=createAudioBindingManager({assets:{a:{category:'effect'}},persist:async()=>{throw Error('storage failed');}});
 await assert.rejects(manager.apply([{type:'set',scope:'classes',id:'door',event:'open',entry:'a'}]),/storage failed/);
 assert.deepEqual(manager.list(),{});
});
