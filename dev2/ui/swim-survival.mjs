// Gravity/world-water driven underwater breath and drowning state.
export const SWIM_RULES=Object.freeze({maxStamina:100,drainPerSecond:4,recoverPerSecond:12,swimDepthM:1.05,damageStartSeconds:25,deathSeconds:30});
export function swimTick(state,{depthM,dt,faceSubmerged=depthM>=SWIM_RULES.swimDepthM,rules=SWIM_RULES}){
 const s={...state};const step=Math.max(0,Math.min(Number.isFinite(dt)?dt:0,.25));
 const alive=s.hp>0;const swimming=depthM>=rules.swimDepthM&&alive;
 s.swimming=swimming;
 s.submerged=Boolean(faceSubmerged)&&alive;
 const previous=Number.isFinite(s.underwaterSeconds)?s.underwaterSeconds:0;
 s.underwaterSeconds=s.submerged?previous+step:0;
 if(swimming)s.stamina=Math.max(0,s.stamina-rules.drainPerSecond*step);
 else s.stamina=Math.min(rules.maxStamina,s.stamina+rules.recoverPerSecond*step);
 // Damage is tied to face submersion, not stamina depletion or horizontal movement.
 if(s.submerged&&s.underwaterSeconds>rules.damageStartSeconds){
  const from=Math.max(previous,rules.damageStartSeconds);
  const to=Math.min(s.underwaterSeconds,rules.deathSeconds);
  if(to>from)s.hp=Math.max(0,s.hp-100*(to-from)/(rules.deathSeconds-rules.damageStartSeconds));
 }
 if(s.submerged&&s.underwaterSeconds>=rules.deathSeconds)s.hp=0;
 s.alive=s.hp>0;s.drowning=s.submerged&&s.underwaterSeconds>=rules.damageStartSeconds;
 return s;
}
