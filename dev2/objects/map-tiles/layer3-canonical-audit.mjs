// Read-only audit of the authoritative 800-sector layer-3 placements.
export function auditCanonicalLayer3(world,registry){
 if(!Array.isArray(world?.basePlacements)||!Array.isArray(registry?.items))throw Error('canonical world and object registry required');
 const byId=new Map(registry.items.map(x=>[x.id,x]));
 const counts={sectors:world.basePlacements.length,placements:0,registered:0,missing:0,approved:0,provisional:0,needsMotion:0,withoutActionBinding:0};
 const unresolved=[];const kinds=new Map();
 for(const sector of world.basePlacements){
  const layer=sector.layerStack?.find(x=>x.layer===3);
  if(!layer||layer.source!=='surfaceObjectPlacements')throw Error('sector missing canonical layer3 source: '+sector.sectorId);
  if(!Array.isArray(sector.surfaceObjectPlacements))throw Error('invalid layer3 list: '+sector.sectorId);
  for(const p of sector.surfaceObjectPlacements){
   counts.placements++;
   const id=p.assetId??p.objectId;
   kinds.set(id,(kinds.get(id)||0)+1);
   const obj=byId.get(id);
   if(!obj){counts.missing++;unresolved.push({sectorId:sector.sectorId,objectId:id,reason:'unregistered'});continue;}
   counts.registered++;
   if(obj.approved===true&&obj.active===true)counts.approved++;else counts.provisional++;
   if(obj.requiresMotion===true){counts.needsMotion++;if(!(p.actionIds?.length||obj.actionIds?.length)){counts.withoutActionBinding++;unresolved.push({sectorId:sector.sectorId,objectId:id,reason:'motion unassigned'});}}
  }
 }
 return {counts,objectKinds:[...kinds].map(([id,count])=>({id,count})).sort((a,b)=>b.count-a.count),unresolved};
}
