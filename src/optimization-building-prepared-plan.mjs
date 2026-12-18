import {createBuildingPreparedManifest,BUILDING_PREPARED_TIERS} from './optimization-building-prepared-format.mjs';

// Pure offline planning: no renderer, GPU resources, or frame-loop work.
export function prepareBuildingChunkPlan(baked,{chunkSize,sourceRevision}={}){
 if(!Number.isFinite(chunkSize)||chunkSize<=0)throw new Error('Invalid chunk size');
 if(!Array.isArray(baked?.placements))throw new Error('Missing building placements');
 const groups=new Map(),ids=new Set();
 for(const p of baked.placements){
  if(typeof p.id!=='string'||!p.id||ids.has(p.id))throw new Error('Invalid or duplicate placement ID');
  ids.add(p.id);
  if(!Array.isArray(p.position)||!Number.isFinite(p.position[0])||!Number.isFinite(p.position[2]))throw new Error('Invalid placement position');
  if(!Object.hasOwn(baked.definitions??{},p.objectId))throw new Error('Missing building definition');
  const x=Math.floor(p.position[0]/chunkSize),z=Math.floor(p.position[2]/chunkSize);
  for(const tier of BUILDING_PREPARED_TIERS){
   const key=[x,z,tier].join(',');
   if(!groups.has(key))groups.set(key,{x,z,tier,placementIds:[]});
   groups.get(key).placementIds.push(p.id);
  }
 }
 return createBuildingPreparedManifest({chunkSize,sourceRevision,chunks:[...groups.values()]});
}
