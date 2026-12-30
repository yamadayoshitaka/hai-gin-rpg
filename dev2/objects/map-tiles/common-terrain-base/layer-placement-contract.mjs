// Shared placement validation for 2D persistence and 3D consumption.
export function validateBasePlacements(bases,registry){
 const index=new Map(registry.items.map(item=>[item.id,item]));
 const baseIds=new Set();
 let count=0;
 for(const base of bases.basePlacements){
  if(!base.basePlacementId||baseIds.has(base.basePlacementId))throw Error('Invalid or duplicate base ID');
  baseIds.add(base.basePlacementId);
  const ids=new Set();
  for(const site of base.surfaceObjectPlacements||[]){
   if(!site.placementId||ids.has(site.placementId))throw Error('Invalid or duplicate placement ID');
   ids.add(site.placementId);
   const item=index.get(site.assetId);
   if(!item?.placementReady||item.materialOnly)throw Error('Unregistered or non-object layer3 asset: '+site.assetId);
   count++;
  }
 }
 return {bases:baseIds.size,layer3Placements:count};
}
