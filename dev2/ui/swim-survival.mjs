// Compatibility entry point. The canonical T05 implementation is water-vitals.mjs.
import {SWIM_RULES,stepWaterVitals} from './water-vitals.mjs';
export {SWIM_RULES};
export function swimTick(state,{depthM,dt,faceSubmerged,rules=SWIM_RULES}){
 const swimming=depthM>=rules.swimDepthM&&state.hp>0,submerged=Boolean(faceSubmerged??(depthM>=rules.swimDepthM))&&state.hp>0;
 const v=stepWaterVitals(state,{dt,swimming,submerged,rules});
 return {...state,...v,swimming,submerged,alive:v.hp>0,drowning:submerged&&v.underwaterSeconds>rules.damageStartSeconds};
}
