import {placementTransform} from './terrain.mjs';
import {normalizeWorld} from './environment.mjs';

// Legacy 3D map geometry has been removed, not merely hidden.
// Keep 2D source, walking/collision metadata and independent placed objects.
export function compileMap(map,tiles,assets){
 const s=map.cellSizeM;
 const models={},instances=map.instances.map(p=>{
  const row=assets.get(p.assetId);
  const model=row?.surface?.repoPath?.replace(/^dev2-modules\/objects\//,'')||row?.candidateModel||row?.activeModel;
  if(!model)throw Error('missing asset '+p.assetId);
  models[p.assetId]=model;
  return {assetId:p.assetId,widthCells:p.widthCells??null,depthCells:p.depthCells??null,placementType:p.placementType||'free',...placementTransform(p,map,tiles),assemblyParts:(p.placementType==='assembly'&&Array.isArray(row.assemblyParts))?row.assemblyParts.filter(part=>part&&typeof part.model==='string'&&Array.isArray(part.position)&&part.position.length===3).map(part=>({assetId:part.assetId,model:part.model,position:part.position,rotation:part.rotation||[0,0,0],scale:part.scale||[1,1,1]})):[]};
 });
 const terrain=map.cells.map((c,i)=>{const tile=tiles.get(c.tile);if(!tile)throw Error('unregistered map tile '+c.tile);return {x:i%map.width,z:Math.floor(i/map.width),tileId:c.tile,objectId:tile.registeredObjectId||tile.materialId||null,height:Number(c.height)||0,shape:tile.shape||'flat',walkable:tile.walkable!==false,model:tile.glbPath||null,texture:tile.texturePath||null};});
 return {format:'silver-reign-map',version:1,world:normalizeWorld(map.world),width:map.width,height:map.height,cellSizeM:s,terrain,models,instances,walkCells:map.cells.map(c=>({tile:c.tile,height:c.height,effect:c.effect||'normal',shape:tiles.get(c.tile)?.shape||'flat',walkable:tiles.get(c.tile)?.walkable!==false}))};
}
