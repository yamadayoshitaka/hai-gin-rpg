export const GRAVITY=9.80665;
export function impact({effectiveMassKg,relativeSpeedMps,transfer=1}){
 if(![effectiveMassKg,relativeSpeedMps,transfer].every(Number.isFinite)||effectiveMassKg<0||relativeSpeedMps<0||transfer<0||transfer>1)throw RangeError('impact');
 return {energyJ:0.5*effectiveMassKg*relativeSpeedMps**2,momentum:effectiveMassKg*relativeSpeedMps,transferredEnergyJ:0.5*effectiveMassKg*relativeSpeedMps**2*transfer};
}
export function objectState(def,saved){
 if(typeof def.id!=='string'||!def.id||!Number.isFinite(def.maxDurability)||def.maxDurability<=0)throw TypeError('object definition');
 const hp=saved?.durability??def.maxDurability;
 if(!Number.isFinite(hp)||hp<0||hp>def.maxDurability)throw RangeError('durability');
 return {id:def.id,durability:hp,destroyed:hp===0};
}
export function damageObject(def,state,damage){
 if(!Number.isFinite(damage)||damage<0||state.id!==def.id)throw RangeError('damage');
 const current=objectState(def,state);
 if(def.storyProtected||def.destructible===false)return current;
 return objectState(def,{durability:Math.max(0,current.durability-damage)});
}
export function repairObject(def,state,amount){
 if(!Number.isFinite(amount)||amount<0||state.id!==def.id)throw RangeError('repair');
 const current=objectState(def,state);
 if(def.repairable===false)return current;
 return objectState(def,{durability:Math.min(def.maxDurability,current.durability+amount)});
}
