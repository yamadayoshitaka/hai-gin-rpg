// Identity-only bridge. The existing 2D bases and road network stay authoritative.
// This module does not create map placements, model assets or derived geography.
export const ERINDOR_CONTINENT_ID='ERINDOR_CONTINENT';
export const ERINDOR_SECTOR_COUNT=800;
export function validateErindorIdentity(world,sectors,bindings){
 if(world?.continentBaseShape?.type!=='irregular_rounded_continent'||
    world?.layerStackDefinition?.sourceOfTruth!=='basePlacements'||
    world.basePlacements?.length!==ERINDOR_SECTOR_COUNT||
    sectors?.sectors?.length!==ERINDOR_SECTOR_COUNT)
  throw Error('INVALID_ERINDOR_CANONICAL_CONTINENT');
 if(bindings?.continent?.instanceId!==ERINDOR_CONTINENT_ID||
    bindings.continent.kind!=='continent'||bindings.continent.parentInstanceId)
  throw Error('INVALID_ERINDOR_CONTINENT_ID');
 const ids=new Set(sectors.sectors.map(s=>s.id));
 if(ids.size!==ERINDOR_SECTOR_COUNT||world.basePlacements.some(b=>!ids.has(b.sectorId)))
  throw Error('INVALID_ERINDOR_SECTOR_ID');
 return Object.freeze({continentId:ERINDOR_CONTINENT_ID,sectorCount:ERINDOR_SECTOR_COUNT,
  worldSource:'dev2/erindor-natural-base-placements.json',regionCount:new Set(sectors.sectors.map(s=>s.region)).size});
}
