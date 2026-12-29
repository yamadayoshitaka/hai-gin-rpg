// DEV2 survival state machine. Pure simulation; avatar/GLB integration is a separate gate.
export const SURVIVAL_RULES=Object.freeze({maxStamina:100,drainPerSecond:4,recoverPerSecond:12,drownDamagePerSecond:10,swimDepthM:1.05});
export function survivalTick(state,{depthM,dt,rules=SURVIVAL_RULES}){
 if(!Number.isFinite(dt)||dt<0||!Number.isFinite(depthM))throw new RangeError('finite nonnegative dt and finite depthM required');
 if(!Number.isFinite(state.hp)||!Number.isFinite(state.stamina))throw new RangeError('finite hp and stamina required');
 for(const k of ['maxStamina','drainPerSecond','recoverPerSecond','drownDamagePerSecond','swimDepthM'])if(!Number.isFinite(rules[k])||rules[k]<0)throw new RangeError('invalid survival rule: '+k);
 const s={...state,hp:Math.max(0,state.hp),stamina:Math.max(0,Math.min(rules.maxStamina,state.stamina))};
 if(s.hp===0)return {...s,alive:false,swimming:false,drowning:false,motion:'death'};
 const swimming=depthM>=rules.swimDepthM;
 if(swimming){
  const drain=rules.drainPerSecond;
  const timeToExhaust=drain>0?s.stamina/drain:Infinity;
  s.stamina=Math.max(0,s.stamina-drain*dt);
  const drowningTime=Math.max(0,dt-timeToExhaust);
  s.hp=Math.max(0,s.hp-rules.drownDamagePerSecond*drowningTime);
 }else s.stamina=Math.min(rules.maxStamina,s.stamina+rules.recoverPerSecond*dt);
 s.alive=s.hp>0;s.swimming=swimming&&s.alive;s.drowning=swimming&&s.stamina===0&&s.alive;
 s.motion=s.alive?(swimming?'swim':'locomotion'):'death';
 return s;
}
