// Offline building batch manifest. Source assets remain authoritative.
export const BUILDING_PREPARED_VERSION = 1;
export const BUILDING_PREPARED_TIERS = Object.freeze(['middle','far']);
export function createBuildingPreparedManifest({chunkSize,sourceRevision,chunks=[]}={}){
 if(!Number.isFinite(chunkSize)||chunkSize<=0)throw new Error('Invalid chunk size');
 if(typeof sourceRevision!=='string'||!sourceRevision.trim())throw new Error('Missing source revision');
 if(!Array.isArray(chunks))throw new Error('Invalid chunks');
 const keys=new Set();
 const normalized=chunks.map(chunk=>{
  if(!Number.isSafeInteger(chunk.x)||!Number.isSafeInteger(chunk.z)||!BUILDING_PREPARED_TIERS.includes(chunk.tier))throw new Error('Invalid chunk coordinates or tier');
  const key=[chunk.x,chunk.z,chunk.tier].join(',');
  if(keys.has(key))throw new Error('Duplicate chunk');keys.add(key);
  if(!Array.isArray(chunk.placementIds)||!chunk.placementIds.every(id=>typeof id==='string'&&id.length>0)||new Set(chunk.placementIds).size!==chunk.placementIds.length)throw new Error('Invalid placement IDs');
  return {key,x:chunk.x,z:chunk.z,tier:chunk.tier,placementIds:[...chunk.placementIds].sort()};
 });
 return {version:BUILDING_PREPARED_VERSION,chunkSize,sourceRevision,chunks:normalized.sort((a,b)=>a.key.localeCompare(b.key))};
}
