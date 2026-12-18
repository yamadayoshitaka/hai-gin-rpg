import {buildFallbackBatch,restorePreparedBuildingGroups,indexFallbackBatch} from './map-studio-buildings.mjs';
import {BUILDING_PREPARED_VERSION,BUILDING_PREPARED_TIERS} from './optimization-building-prepared-format.mjs';

// Resolve prepared placement IDs once, outside the render loop.
export function createPreparedBuildingMeshBuilder(T,baked,manifest,sourceRevision){
 if(manifest?.version!==BUILDING_PREPARED_VERSION||manifest.sourceRevision!==sourceRevision)throw new Error('Stale building manifest');
 const placements=new Map(baked.placements.map(p=>[p.id,p]));
 if(placements.size!==baked.placements.length)throw new Error('Duplicate building placement');
 const chunks=new Map();
 for(const chunk of manifest.chunks){
  if(chunks.has(chunk.key)||!BUILDING_PREPARED_TIERS.includes(chunk.tier))throw new Error('Invalid prepared chunk');
  const members=chunk.placementIds.map(id=>{
   const p=placements.get(id);
   if(!p)throw new Error('Unknown prepared placement: '+id);
   return p;
  });
  const groups=manifest.instanceGroupsVersion===1?chunk.instanceGroups:null;
  if(manifest.instanceGroupsVersion===1&&(!Array.isArray(groups)||groups.some(g=>!Array.isArray(g)||!g.length||g.some(l=>!Array.isArray(l.matrix)||l.matrix.length!==16||!l.matrix.every(Number.isFinite)||typeof l.path!=='string'))))throw Error('Invalid prepared instance groups');
  chunks.set(chunk.key,{tier:chunk.tier,placements:members,groups});
 }
 return Object.freeze({
  keys:()=>[...chunks.keys()],
  build(key){
   const plan=chunks.get(key);
   if(!plan)throw new Error('Unknown prepared chunk: '+key);
   if(!plan.groups)return buildFallbackBatch(T,baked,plan);
   const mesh=restorePreparedBuildingGroups(T,baked,plan.groups);
   mesh.userData.fallbackBatch=true;
   mesh.userData.fallbackLOD=plan.tier;
   mesh.userData.placementIds=plan.placements.map(p=>p.id);
   mesh.userData.placementIndex=indexFallbackBatch(T,mesh);
   return mesh;
  }
 });
}
