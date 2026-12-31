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
  advance:(state,options)=>support.advance(state,options),
  // Movement remains a pure, fail-closed calculation; no unregistered-sector teleport.
  move:(state,{dt,axisX,axisZ,speed=3,damagePerSecond=12})=>{
   if(!state||![state.x,state.z,dt,axisX,axisZ,speed,damagePerSecond].every(n=>typeof n==='number'&&Number.isFinite(n))||dt<0||dt>0.1||speed<0||speed>100||Math.hypot(axisX,axisZ)>1+1e-9)throw Error('invalid avatar movement');
   // Drowned/dead avatars cannot be moved by joystick input. Keep the caller state immutable.
   if(state.dead===true||state.hp===0)return {...state,dead:true};
   const worldX=state.x+axisX*speed*dt,worldZ=state.z+axisZ*speed*dt;
   const next=support.advance(state,{dt,worldX,worldZ,damagePerSecond});
   return {...next,x:worldX,z:worldZ};
  }
 });
}
