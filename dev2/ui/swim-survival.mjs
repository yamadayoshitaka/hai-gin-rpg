// DEV2 swimming survival contract: time-based stamina and drowning damage.
export const SWIM_RULES=Object.freeze({maxStamina:100,drainPerSecond:4,recoverPerSecond:12,drownDamagePerSecond:10,swimDepthM:1.05});
export function swimTick(state,{depthM,dt,rules=SWIM_RULES}){
 const s={...state};const step=Math.max(0,Math.min(Number.isFinite(dt)?dt:0,.25));
 const swimming=depthM>=rules.swimDepthM&&s.hp>0;
 s.swimming=swimming;
 if(swimming){
  const remaining=s.stamina/rules.drainPerSecond;
  s.stamina=Math.max(0,s.stamina-rules.drainPerSecond*step);
  const drownSeconds=Math.max(0,step-Math.max(0,remaining));
  s.hp=Math.max(0,s.hp-rules.drownDamagePerSecond*drownSeconds);
 }else s.stamina=Math.min(rules.maxStamina,s.stamina+rules.recoverPerSecond*step);
 s.alive=s.hp>0;
 s.drowning=swimming&&s.stamina<=0;
 return s;
}
