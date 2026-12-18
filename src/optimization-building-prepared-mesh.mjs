import {buildFallbackBatch} from './map-studio-buildings.mjs';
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
  chunks.set(chunk.key,{tier:chunk.tier,placements:members});
 }
 return Object.freeze({
  keys:()=>[...chunks.keys()],
  build(key){
   const plan=chunks.get(key);
   if(!plan)throw new Error('Unknown prepared chunk: '+key);
   return buildFallbackBatch(T,baked,plan);
  }
 });
}
