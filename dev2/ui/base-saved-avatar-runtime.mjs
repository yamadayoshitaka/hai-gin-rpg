// Read-only runtime adapter: saved 2D bases -> actual triangle terrain -> avatar physics.
// This module does not create an avatar, render it, or mutate canonical placements.
import {compileTerrainLayer} from './terrain-layer-runtime.mjs';
import {createSavedBaseWorldSupport} from './base-canonical-world-support.mjs';
export function createSavedAvatarRuntime({savedBases,world,segments=8}){
 if(!savedBases||!world||!Number.isSafeInteger(segments)||segments<1||segments>64)throw Error('invalid saved avatar runtime inputs');
 const terrain=compileTerrainLayer(savedBases,world,segments);
 const support=createSavedBaseWorldSupport({savedBases,terrain,world});
 return Object.freeze({
  seaLevel:terrain.seaLevel,
  supportAt:(worldX,worldZ)=>support.supportAt(worldX,worldZ),
  advance:(state,options)=>support.advance(state,options)
 });
}
