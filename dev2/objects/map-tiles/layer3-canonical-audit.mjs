export function auditCanonicalLayer3(world,registry){
 const items=new Map((registry?.items||[]).map(item=>[item.id,item]));
 const objectKinds=new Map();const counts={sectors:(world?.basePlacements||[]).length,placements:0,registered:0,missing:0,withoutActionBinding:0};
 for(const base of world?.basePlacements||[])for(const site of base.surfaceObjectPlacements||[]){
  counts.placements++;const id=site.assetId||'UNKNOWN';objectKinds.set(id,(objectKinds.get(id)||0)+1);
  const item=items.get(id);if(item){counts.registered++;if(item.requiresMotion&&!(site.actionIds?.length||item.actionIds?.length))counts.withoutActionBinding++;}else counts.missing++;
 }
 return {counts,objectKinds:[...objectKinds].map(([id,count])=>({id,count}))};
}
