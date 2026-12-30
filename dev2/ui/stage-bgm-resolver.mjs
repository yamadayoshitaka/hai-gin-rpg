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
