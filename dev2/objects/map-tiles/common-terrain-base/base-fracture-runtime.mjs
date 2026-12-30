import {createMaterialDamageRuntime} from './material-damage-runtime.mjs';
// Shared base owns both damage state and contact removal.
export function createBaseFractureRuntime({resolveMaterial,validateEffects,contact}){
 if(typeof contact?.removeComponent!=='function')throw Error('Base contact required');
 const damage=createMaterialDamageRuntime({resolveMaterial,validateEffects});
 function removeIfFractured(identity,result){
  if(result.status!=='fractured')return {...result,removedColliders:0};
  return {...result,removedColliders:contact.removeComponent(identity)};
 }
 function impact(identity,energyJ){
  return removeIfFractured(identity,damage.impact(identity,energyJ));
 }
 // Only action IDs explicitly verified by the action master may cause fracture.
 // The same material damage state and collision-removal path are used for impacts.
 function attack(identity,{energyJ,actionId,verifiedActionIds=[]}={}){
  return removeIfFractured(identity,damage.attack(identity,{energyJ,actionId,verifiedActionIds}));
 }
 return {impact,attack,get:damage.get};
}
