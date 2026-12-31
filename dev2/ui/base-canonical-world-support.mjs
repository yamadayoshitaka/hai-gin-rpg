// Cross-sector adapter: choose only registered canonical layer-1 sectors, never rendered objects.
import {createCanonicalSupportSampler,advanceAvatarOnCanonicalTerrain} from './base-canonical-support-sampler.mjs';
const finite=n=>typeof n==='number'&&Number.isFinite(n);
export function createCanonicalWorldSupport({terrain,world,sectors}){
 if(!terrain||!world||!Array.isArray(sectors)||!sectors.length)throw Error('canonical world sectors required');
 const size=world.sectorSize;
 if(!finite(size)||size<=0||!Number.isSafeInteger(world.columns)||!Number.isSafeInteger(world.rows)||world.columns<=0||world.rows<=0)throw Error('invalid canonical world');
 const worldWidth=world.columns*size,worldDepth=world.rows*size;
 if(!finite(worldWidth)||!finite(worldDepth))throw Error('invalid canonical world bounds');
 if(!terrain||typeof terrain.height!=='function'||!finite(terrain.seaLevel))throw Error('invalid canonical terrain');
 const samplers=new Map();
 for(const sector of sectors){
  const grid=sector?.geometry?.gridIndex;
  if(!Array.isArray(grid)||grid.length!==2)throw Error('invalid canonical sector geometry');
  const key=grid.join(',');
  if(samplers.has(key))throw Error('duplicate canonical sector');
  samplers.set(key,createCanonicalSupportSampler({terrain,world,sector}));
 }
 function locate(worldX,worldZ){
  if(!finite(worldX)||!finite(worldZ)||worldX<0||worldZ<0||worldX>=worldWidth||worldZ>=worldDepth)throw Error('avatar outside canonical world');
  const col=Math.floor(worldX/size),row=Math.floor(worldZ/size);
  const sampler=samplers.get(col+','+row);
  if(!sampler)throw Error('unregistered canonical sector');
  return {sampler,localX:worldX-col*size,localZ:worldZ-row*size};
 }
 return Object.freeze({
  supportAt(worldX,worldZ){const {sampler,localX,localZ}=locate(worldX,worldZ);return sampler.supportAt(localX,localZ);},
  advance(state,{dt,worldX,worldZ,damagePerSecond=12}){
   const {sampler,localX,localZ}=locate(worldX,worldZ);
   return advanceAvatarOnCanonicalTerrain(state,{dt,localX,localZ,sampler,damagePerSecond});
  }
 });
}

// Explicit read-only bridge from the canonical 2D saved map into the runtime support adapter.
// The caller must supply the terrain compiled from the SAME saved map; no implicit fallback.
export function createSavedBaseWorldSupport({savedBases,terrain,world}){
 if(!savedBases||!Array.isArray(savedBases.basePlacements)||!savedBases.basePlacements.length)throw Error('saved canonical base placements required');
 if(!terrain||typeof terrain.height!=='function'||!finite(terrain.seaLevel))throw Error('compiled canonical terrain required');
 const sectors=savedBases.basePlacements;
 const expected=world?.columns*world?.rows;
 if(!Number.isSafeInteger(expected)||expected<=0||sectors.length!==expected)throw Error('saved canonical base sector count mismatch');
 return createCanonicalWorldSupport({terrain,world,sectors});
}
