// Shared DEV2 stage-to-BGM resolver. Reject missing/duplicate registry IDs.
export function createStageBgmResolver(bgmMaster,stageBindings){
 if(!Array.isArray(bgmMaster?.tracks)||!Array.isArray(stageBindings?.stages))throw Error('invalid stage/BGM registry');
 const tracks=new Map(),stages=new Map();
 for(const t of bgmMaster.tracks){
  if(typeof t?.id!=='string'||!t.id||typeof t.src!=='string'||!t.src||tracks.has(t.id))throw Error('invalid or duplicate BGM ID');
  tracks.set(t.id,t.src);
 }
 for(const s of stageBindings.stages){
  if(typeof s?.id!=='string'||!s.id||typeof s.bgmId!=='string'||stages.has(s.id))throw Error('invalid or duplicate stage ID');
  if(!tracks.has(s.bgmId))throw Error('unregistered BGM '+s.bgmId+' for '+s.id);
  stages.set(s.id,s.bgmId);
 }
 return stageId=>{
  const bgmId=stages.get(stageId);
  if(!bgmId)throw Error('unregistered stage '+stageId);
  return tracks.get(bgmId);
 };
}

// Building-specific BGM is optional; an unknown building falls back to its registered stage.
// Only IDs explicitly registered in the supplied building bindings can override stage audio.
export function createLocationBgmResolver(bgmMaster,stageBindings,buildingBindings={buildings:[]}){
 const stageSource=createStageBgmResolver(bgmMaster,stageBindings);
 if(!Array.isArray(buildingBindings?.buildings))throw Error('invalid building BGM registry');
 const tracks=new Map(bgmMaster.tracks.map(t=>[t.id,t.src])),buildings=new Map();
 for(const entry of buildingBindings.buildings){
  if(typeof entry?.id!=='string'||!entry.id||typeof entry.bgmId!=='string'||buildings.has(entry.id))
   throw Error('invalid or duplicate building ID');
  if(!tracks.has(entry.bgmId))throw Error('unregistered building BGM '+entry.bgmId+' for '+entry.id);
  buildings.set(entry.id,entry.bgmId);
 }
 return ({stageId,buildingId=null}={})=>{
  const stageAudio=stageSource(stageId);
  return buildingId&&buildings.has(buildingId)?tracks.get(buildings.get(buildingId)):stageAudio;
 };
}
