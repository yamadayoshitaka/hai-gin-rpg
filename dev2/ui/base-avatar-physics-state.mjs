// Pure avatar physics state adapter. Only a canonical layer-1 terrain sampler can provide support.
import {stepVertical,underwaterVitality} from './base-physics-contract.mjs';
const valid=(v)=>typeof v==='number'&&Number.isFinite(v);
export function advanceAvatarPhysics(state,{dt,supportHeight,seaLevel,damagePerSecond=12}){
 if(!state||![state.y,state.vy,state.hp,state.maxHp,state.submergedSeconds,state.diveStartHp,dt,supportHeight,seaLevel,damagePerSecond].every(valid))throw Error('invalid avatar physics state');
 if(state.maxHp<=0||state.hp<0||state.hp>state.maxHp||state.diveStartHp<0||state.diveStartHp>state.maxHp||state.submergedSeconds<0)throw Error('invalid avatar vitality');
 const vertical=stepVertical({height:state.y,velocity:state.vy,groundHeight:supportHeight,dt});
 const submerged=vertical.height<seaLevel;
 const entering=submerged&&state.submergedSeconds===0;
 // Millisecond quantization prevents 600 * 0.05 from falling below 30 s due to IEEE-754 drift.
 const submergedSeconds=submerged?Math.round((state.submergedSeconds+dt)*1000)/1000:0;
 const diveStartHp=entering?state.hp:submerged?state.diveStartHp:state.hp;
 const vitality=submerged?underwaterVitality({submergedSeconds,hp:diveStartHp,maxHp:state.maxHp,damagePerSecond}):{hp:state.hp,dead:state.hp===0,drowning:false,oxygenRemainingSeconds:25};
 return {...state,y:vertical.height,vy:vertical.velocity,hp:vitality.hp,diveStartHp:submerged?diveStartHp:vitality.hp,submergedSeconds,submerged,landed:vertical.landed,fallSpeedAtImpact:vertical.fallSpeedAtImpact,drowning:vitality.drowning,dead:vitality.dead};
}
