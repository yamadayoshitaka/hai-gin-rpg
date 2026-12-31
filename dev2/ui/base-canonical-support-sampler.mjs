// Canonical layer-1 support sampler for avatar physics. No decorative/road/ASSY collision.
import {advanceAvatarPhysics} from './base-avatar-physics-state.mjs';
const finite=n=>typeof n==='number'&&Number.isFinite(n);
export function createCanonicalSupportSampler({terrain,world,sector}){
 if(!terrain||typeof terrain.height!=='function'||!world||!sector?.geometry?.gridIndex)throw Error('canonical terrain/sector required');
 if(!Array.isArray(sector.geometry.gridIndex)||sector.geometry.gridIndex.length!==2)throw Error('invalid canonical sector geometry');
 const [col,row]=sector.geometry.gridIndex;
 const size=world.sectorSize;
 if(![col,row,size,world.columns,world.rows,terrain.seaLevel].every(finite)||!Number.isInteger(col)||!Number.isInteger(row)||!Number.isSafeInteger(world.columns)||!Number.isSafeInteger(world.rows)||world.columns<=0||world.rows<=0||col<0||row<0||col>=world.columns||row>=world.rows||size<=0)throw Error('invalid canonical sector geometry');
 const x0=col*size,z0=row*size;
 if(![x0,z0,(col+1)*size,(row+1)*size].every(finite))throw Error('invalid canonical sector geometry');
 return Object.freeze({
  seaLevel:terrain.seaLevel,
  supportAt(localX,localZ){
   if(!finite(localX)||!finite(localZ)||localX<0||localZ<0||localX>=size||localZ>=size)throw Error('avatar outside canonical sector');
   const worldX=x0+localX,worldZ=z0+localZ;
   if(!finite(worldX)||!finite(worldZ))throw Error('canonical world coordinates invalid');
   const height=terrain.height(worldX,worldZ);
   if(!finite(height))throw Error('canonical support height invalid');
   return height;
  }
 });
}
export function advanceAvatarOnCanonicalTerrain(state,{dt,localX,localZ,sampler,damagePerSecond=12}){
 if(!sampler||typeof sampler.supportAt!=='function'||!finite(sampler.seaLevel))throw Error('canonical sampler required');
 return advanceAvatarPhysics(state,{dt,supportHeight:sampler.supportAt(localX,localZ),seaLevel:sampler.seaLevel,damagePerSecond});
}
