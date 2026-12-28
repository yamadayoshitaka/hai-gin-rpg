// Conservative DEV2 map tile cleanup audit. No deletion is performed.
import {readFileSync} from 'node:fs';
const read=p=>JSON.parse(readFileSync(new URL(p,import.meta.url),'utf8'));
const registry=read('../registry.json').items;
const mainland=read('erindor-mainland-800.json');
const islands=read('erindor-islands-108.json');
const world=read('../map-tiles/world-tile-catalog.json');
const layout=read('erindor-field.json');
const used=new Set([...mainland.sectors,...islands.islands.flatMap(i=>i.sectors)].map(s=>s.tileId));
for(const p of layout.placements??[])if(p.assetId)used.add(p.assetId);
const planned=new Set(world.items.map(i=>i.id));
const vegetation=/tree|grass|flower|shrub|fern|plant|bush|leaf|foliage|vegetation|forest|sapling|conifer|broadleaf|草|花|木|葉|低木|植生|森林/i;
const sectorUsage=new Map();for(const sector of [...mainland.sectors,...islands.islands.flatMap(i=>i.sectors)]){sectorUsage.set(sector.tileId,(sectorUsage.get(sector.tileId)||0)+1)}
const rows=registry.filter(i=>i.categoryId==='map_tile'||i.domain==='map_tile').map(i=>{
 const protectedVegetation=vegetation.test([i.id,i.name,i.assetType,i.placementRole].join(' '));
 const reasons=[];
 const unresolved=[];
 if(protectedVegetation)reasons.push('vegetation-exempt');
 if(used.has(i.id))reasons.push('sector-or-layout-reference');
 if(planned.has(i.id))reasons.push('world-catalog-plan');
 if(i.approved||i.photorealApproved||i.temporaryApproval)reasons.push('approval-or-provisional');
 // The 800 saved 2D layouts and external stage references are not all available here.
 unresolved.push('external-2d-and-stage-references-not-exhaustively-verified');
 return {id:i.id,sectorReferenceCount:sectorUsage.get(i.id)||0,protected:reasons.length>0,reasons,unresolved,cleanupCandidate:reasons.length===0};
});
const report={status:'audit-only-no-deletion',mainlandSectors:mainland.sectors.length,registryMapTiles:rows.length,referencedSectorTileIds:[...used].sort(),vegetationExempt:rows.filter(x=>x.reasons.includes('vegetation-exempt')).length,automaticDeletionEligible:0,manualReviewCandidates:rows.filter(x=>x.cleanupCandidate).map(x=>x.id),items:rows};
console.log(JSON.stringify(report,null,2));
