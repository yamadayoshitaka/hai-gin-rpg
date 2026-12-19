import {createWorldAreaRegistry} from './world-area-registry.mjs';
const types=Object.freeze({capital:'settlement',town:'settlement',castle:'castle',tower:'tower',cave:'dungeon',dungeon:'dungeon'});
// Preserve authoritative world coordinates; actual entry height/spawn is resolved by the existing area loader.
export function createEryndorAreaRegistry(terrain,{revision,resolveEntrySpawn,resolveAssetRefs,worldSpawn}){
 if(typeof resolveEntrySpawn!=='function'||typeof resolveAssetRefs!=='function')throw new TypeError('Existing area loader adapters required');
 const worldAreaId='eryndor:world';
 const definitions=[{areaId:worldAreaId,type:'world',revision,worldPosition:worldSpawn,entrySpawn:[worldSpawn[0],0,worldSpawn[1]],returnSpawn:worldSpawn,assetRefs:[]}];
 for(const loc of terrain.locations){
  const type=types[loc.type];if(!type)continue;
  definitions.push({areaId:'eryndor:'+loc.id,worldAreaId,type,revision,name:loc.name??loc.id,locationId:loc.id,sourceType:loc.type,worldPosition:loc.position,returnSpawn:loc.position,entrySpawn:resolveEntrySpawn(loc),assetRefs:resolveAssetRefs(loc)});
 }
 return createWorldAreaRegistry(definitions);
}
