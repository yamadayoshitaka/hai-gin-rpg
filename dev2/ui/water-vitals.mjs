// T05 deterministic, frame-rate independent stamina/HP state.
// No implicit drowning on surface swimming: only submerged breathing consumes air.
export function stepWaterVitals(state,{dt,swimming,submerged,exerting=false}){
 if(!Number.isFinite(dt)||dt<0||dt>1)throw Error('invalid dt');
 const maxStamina=100,maxAir=30,maxHP=100;
 const clamp=(v,max)=>Math.max(0,Math.min(max,v));
 const valid=v=>Number.isFinite(v)&&v>=0;
 if(![state.stamina,state.air,state.hp].every(valid))throw Error('invalid water vitals');
 let stamina=clamp(state.stamina,maxStamina),air=clamp(state.air,maxAir),hp=clamp(state.hp,maxHP);
 if(hp===0)return {stamina,air,hp,drowned:true,exhausted:stamina===0};
 if(swimming){
  stamina=clamp(stamina-(exerting?8:3)*dt,maxStamina);
 }else stamina=clamp(stamina+12*dt,maxStamina);
 if(submerged){
  const noAirSeconds=Math.max(0,dt-air);
  air=clamp(air-dt,maxAir);
  if(noAirSeconds>0)hp=clamp(hp-15*noAirSeconds,maxHP);
 }else air=clamp(air+10*dt,maxAir);
 return {stamina,air,hp,drowned:hp===0,exhausted:stamina===0};
}
