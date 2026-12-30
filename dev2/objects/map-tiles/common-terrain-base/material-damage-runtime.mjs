// Component-local damage; unverified material thresholds never trigger fracture.
export function createMaterialDamageRuntime({resolveMaterial,validateEffects=()=>false}){
 if(typeof resolveMaterial!=='function')throw Error('Material resolver required');
 const states=new Map();
 const keyOf=id=>{
  const values=['baseId','placementId','componentId','materialId'].map(k=>id?.[k]);
  if(values.some(v=>typeof v!=='string'||!v.length))throw Error('Invalid component identity');
  return JSON.stringify(values);
 };
 function impact(identity,energyJ){
  const key=keyOf(identity);
  if(!Number.isFinite(energyJ)||energyJ<0)throw Error('Invalid impact energy');
  const material=resolveMaterial(identity.materialId);
  const fracture=material?.physics?.fracture;
  const threshold=fracture?.damageThresholdJ;
  if(!Number.isFinite(threshold)||threshold<=0)return {status:'unconfigured',damageJ:0,fractured:false};
  if(fracture.status!=='verified'||!validateEffects(fracture))return {status:'unverified',damageJ:0,fractured:false};
  const previous=states.get(key)||{damageJ:0,fractured:false};
  if(previous.fractured)return {...previous,status:'already_fractured'};
  // Saturate without overflowing finite Joule inputs into Infinity.
  const remaining=Math.max(0,threshold-previous.damageJ);
  const damageJ=energyJ>=remaining?threshold:previous.damageJ+energyJ;
  const fractured=damageJ>=threshold;
  const state={damageJ,fractured};
  states.set(key,state);
  return {...state,status:fractured?'fractured':'damaged'};
 }
 function attack(identity,{energyJ,actionId,verifiedActionIds=[]}={}){
  if(typeof actionId!=='string'||!verifiedActionIds.includes(actionId))return {status:'action_unverified',damageJ:0,fractured:false};
  return impact(identity,energyJ);
 }
 return {impact,attack,get:identity=>({...states.get(keyOf(identity))||{damageJ:0,fractured:false}})};
}
