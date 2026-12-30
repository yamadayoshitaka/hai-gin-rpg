// D2-04/T05: continuous face submersion, not stamina, sets the breath clock.
// One shared implementation used by field and legacy swimTick adapter.
export const SWIM_RULES=Object.freeze({maxStamina:100,drainPerSecond:4,recoverPerSecond:12,swimDepthM:1.05,damageStartSeconds:25,deathSeconds:30});
export function stepWaterVitals(state,{dt,swimming,submerged,rules=SWIM_RULES}){
 if(!Number.isFinite(dt)||dt<0||dt>1)throw Error('invalid dt');
 if(![state.stamina,state.hp].every(v=>Number.isFinite(v)&&v>=0))throw Error('invalid water vitals');
 const prev=state.underwaterSeconds??Math.max(0,rules.deathSeconds-(state.air??rules.deathSeconds));
 if(!Number.isFinite(prev)||prev<0)throw Error('invalid underwater clock');
 const clamp=(v,max)=>Math.max(0,Math.min(max,v));
 let stamina=clamp(state.stamina,rules.maxStamina),hp=clamp(state.hp,100),underwaterSeconds=prev;
 if(hp>0){
  stamina=clamp(stamina+(swimming?-rules.drainPerSecond:rules.recoverPerSecond)*dt,rules.maxStamina);
  const breathDepleting=submerged||(swimming&&stamina===0);
  underwaterSeconds=breathDepleting?Math.min(rules.deathSeconds,prev+dt):0;
  if(rules.deathSeconds-underwaterSeconds<1e-8)underwaterSeconds=rules.deathSeconds;
  if(breathDepleting){
   const from=Math.max(prev,rules.damageStartSeconds),to=Math.min(underwaterSeconds,rules.deathSeconds);
   if(to>from)hp=Math.max(0,hp-100*(to-from)/(rules.deathSeconds-rules.damageStartSeconds));
   if(underwaterSeconds>=rules.deathSeconds)hp=0;
  }
 }
 return {stamina,underwaterSeconds,air:Math.max(0,rules.deathSeconds-underwaterSeconds),hp,drowned:hp===0&&Boolean(submerged||(swimming&&stamina===0)),exhausted:stamina===0};
}
