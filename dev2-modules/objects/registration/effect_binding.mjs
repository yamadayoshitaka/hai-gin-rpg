import {resolveEffects} from '../resolve-effects.mjs';
export function planEffectBindings({objectId,materials,contract,registry,overrides={},contactMaterials=[]}){
 const records=[],missing=[];
 for(const materialId of new Set(materials)){
  for(const event of contract.events){
   for(const contactMaterialId of [null,...new Set(contactMaterials)]){
    const input={eventId:event.id,materialId,contactMaterialId,positionM:[0,0,0]};
    const binding=resolveEffects(input,registry,overrides);
    const key={eventId:event.id,materialId,contactMaterialId};
    if(!binding){missing.push(key);continue;}
    records.push({...key,sourceBinding:binding,mode:event.mode});
   }
  }
 }
 return {status:'candidate',objectId,records,missing,coverageReady:missing.length===0,review_required:true,previewOnly:true};
}
