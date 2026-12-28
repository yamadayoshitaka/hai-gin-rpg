import {prepareSectorRender} from './sector-render-resources.mjs';
import {readTransfer} from './map-transfer.mjs';
import {prepareSectorCollision} from './sector-collision.mjs';
import {compilePlacements} from './compile.mjs';
// Only saved 2D data may become authoritative collision data.
export function createSavedSectorLoader(layout,assets,{loadRegistered,buildGroup,createResources}={}){
 if(!/^[\w-]+\.json$/.test(layout))throw Error('invalid layout');
 return async function load(sector,{signal}={}){
  signal?.throwIfAborted();
  const source=await readTransfer('dev2-erindor-908-v1-viewer:'+layout+':'+sector.id);
  signal?.throwIfAborted();
  if(!source)throw Error('saved sector unavailable: '+sector.id);
  const placements=source.sourcePlacements??source.placements;
  if(source.width!==120||source.height!==90||source.cellSizeM!==4||!Array.isArray(placements))throw Error('invalid saved sector');
  const compiled=compilePlacements(placements,assets,{width:120,height:90,cellSizeM:4,world:source.world});
  if(compiled.diagnostics?.length)throw Error('saved sector registry mismatch: '+sector.id);
  const map={width:120,height:90,cellSizeM:4,cells:compiled.walkCells.map(c=>({...c,tile:c.tile||c.shape+':'+c.walkable}))};
  const tiles=new Map(compiled.walkCells.flatMap(c=>[[c.shape+':'+c.walkable,c],...(c.tile?[[c.tile,c]]:[])]));
  signal?.throwIfAborted();
  const data={compiled,map,tiles,source,obstacles:null,collisionReady:false};
  const resources=createResources?.();
  try{
   const ready=loadRegistered?await prepareSectorCollision(data,(id,c)=>loadRegistered(id,c,resources,signal),{signal}):data;
   return buildGroup?await prepareSectorRender(ready,{buildGroup,signal,resources}):{...ready,renderResources:resources};
  }catch(error){resources?.dispose();throw error;}
 };
}

