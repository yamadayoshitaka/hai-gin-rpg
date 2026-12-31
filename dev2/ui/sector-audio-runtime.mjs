// Resolve a sector's BGM strictly from the registered continent/stage instance tree.
import {createInstanceAudioResolver} from './object-instance-audio-resolver.mjs';
export function resolveSectorBgm({bindings,master,sectorId,knownSectorIds}){
 if(!bindings||!master||!Array.isArray(knownSectorIds)||!knownSectorIds.includes(sectorId))throw Error('unregistered sector');
 if(!bindings.continent?.instanceId||bindings.continent.kind!=='continent'||bindings.continent.parentInstanceId)throw Error('invalid continent instance');
 if(!Array.isArray(bindings.stages||[])||!Array.isArray(bindings.objectInstances||[])||!Array.isArray(master.tracks))throw Error('invalid audio master arrays');
 const stages=bindings.stages||[],objects=bindings.objectInstances||[];
 const ids=new Set([bindings.continent.instanceId]);
 for(const item of [...stages,...objects]){
  if(!item?.instanceId||ids.has(item.instanceId))throw Error('duplicate or invalid instance');
  ids.add(item.instanceId);
 }
 for(const stage of stages)if(stage.kind!=='stage'||stage.parentInstanceId!==bindings.continent.instanceId)throw Error('invalid stage hierarchy');
 for(const object of objects)if(object.kind==='continent'||object.kind==='stage')throw Error('invalid object instance kind');
 if(bindings.sectorStages!=null&&(typeof bindings.sectorStages!=='object'||Array.isArray(bindings.sectorStages)))throw Error('invalid sector stage bindings');
 if(new Set(knownSectorIds).size!==knownSectorIds.length)throw Error('duplicate canonical sector');
 const knownSectorSet=new Set(knownSectorIds);
 const stageIdSet=new Set(stages.map(stage=>stage.instanceId));
 for(const [sector,stageId] of Object.entries(bindings.sectorStages||{})){
  if(!knownSectorSet.has(sector))throw Error('unregistered sector binding '+sector);
  if(!stageIdSet.has(stageId))throw Error('unregistered stage binding '+stageId);
 }
 const stageId=Object.hasOwn(bindings.sectorStages||{},sectorId)?bindings.sectorStages[sectorId]:undefined;
 // BGM master contains music only. Action SFX are validated against their own audio catalog.
 const resolver=createInstanceAudioResolver({tracks:master.tracks,instances:[bindings.continent,...stages,...objects],actions:[]});
 const result=resolver.bgm(stageId||bindings.continent.instanceId);
 if(result?.audio&&!(result.audio.licenseVerified===true&&result.audio.commercialUse===true&&result.audio.redistributionAllowed===true))throw Error('unapproved BGM');
 return result;
}
