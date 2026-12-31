import test from 'node:test';
import assert from 'node:assert/strict';
import {createLazyAudioCatalog,playRegisteredEffect} from '../dev2/ui/lazy-object-audio.mjs';
test('registered object action loads metadata once, audio only when event plays',async()=>{
 const data={objects:{items:[{id:'rock'}]},actions:{actions:[{id:'break',soundEvents:{impact:'hit'}}]},audio:{hit:{url:'hit.ogg',licenseVerified:true,commercialUse:true,redistributionAllowed:true}}};
 const calls=[];const catalog=createLazyAudioCatalog({objectRegistryUrl:'objects',actionRegistryUrl:'actions',audioMasterUrl:'audio',fetchImpl:async url=>{calls.push(url);return {ok:true,json:async()=>data[url]}}});
 let created=0;const result=await playRegisteredEffect(catalog,{objectId:'rock',actionId:'break',event:'impact'},{createAudio:url=>{created++;assert.equal(url,'/audio/hit.ogg');return {play:async()=>{}}},resolveUrl:path=>'/audio/'+path});
 assert.equal(result.audioId,'hit');assert.equal(created,1);assert.equal(calls.length,3);
 assert.equal(await catalog.lookup({objectId:'rock',actionId:'break',event:'missing'}),null);assert.equal(calls.length,3);
 await assert.rejects(catalog.lookup({objectId:'missing',actionId:'break',event:'impact'}),/unregistered object/);
});
