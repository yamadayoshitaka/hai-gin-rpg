/** DEV2 map-tile migration: central registry is the only authority. Never place candidates. */
export const legacyToRebuild=Object.freeze({
 MAP_TILE_SEAMLESS_GRASS:'NATURE_REBUILD_GRASSLAND',
 MAP_TILE_SEAMLESS_SOIL:'NATURE_REBUILD_ROAD',
 MAP_TILE_SEAMLESS_COBBLESTONE:'NATURE_REBUILD_COBBLESTONE',
 MAP_TILE_SEAMLESS_ROCK:'NATURE_REBUILD_ROCK',
 MAP_TILE_SEAMLESS_SAND:'NATURE_REBUILD_SAND',
 MAP_TILE_SEAMLESS_SNOW:'NATURE_REBUILD_SNOW',
 MAP_TILE_SEAMLESS_ICE:'NATURE_REBUILD_ICE',
 MAP_TILE_SEAMLESS_MUD:'NATURE_REBUILD_MUD',
 MAP_TILE_SEAMLESS_RIVER:'NATURE_REBUILD_RIVER',
 MAP_TILE_SEAMLESS_WATERFALL:'NATURE_REBUILD_WATERFALL',
 MAP_TILE_SEAMLESS_SHALLOWS:'NATURE_REBUILD_SHALLOWS',
 MAP_TILE_SEAMLESS_FOREST_FLOOR:'NATURE_REBUILD_FORESTFLOOR',
 MAP_TILE_SEAMLESS_FLOWER_MEADOW:'NATURE_REBUILD_FLOWERMEADOW',
 MAP_TILE_SEAMLESS_WASTELAND:'NATURE_REBUILD_WASTELAND',
 MAP_TILE_SEAMLESS_LAVA:'NATURE_REBUILD_LAVA',
 MAP_TILE_SEAMLESS_CLIFF:'NATURE_REBUILD_CLIFF'
});
/** Atomic migration: return no converted layout if any old tile lacks approved GLB. */
export function migrateApprovedTiles(layout, registry){
 const items=new Map((registry?.items||[]).map(x=>[x.id,x]));
 const blocked=new Map();const replacements=new Map();
 for(const p of layout?.placements||[]){
  const target=legacyToRebuild[p.assetId];if(!target)continue;
  const row=items.get(target);
  if(!row||row.status!=='approved'||row.approved!==true||row.active!==true||!row.surface?.repoPath||!row.lodModels?.near?.repoPath){blocked.set(p.assetId,{target,count:(blocked.get(p.assetId)?.count||0)+1});continue;}
  replacements.set(p.assetId,target);
 }
 if(blocked.size)return {ok:false,blocked:[...blocked].map(([source,v])=>({source,...v})),layout:null};
 return {ok:true,blocked:[],layout:{...layout,placements:(layout.placements||[]).map(p=>({...p,assetId:replacements.get(p.assetId)||p.assetId}))}};
}
