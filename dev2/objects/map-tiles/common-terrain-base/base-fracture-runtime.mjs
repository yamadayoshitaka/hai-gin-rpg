import {createMaterialDamageRuntime} from './material-damage-runtime.mjs';
// Shared base owns both damage state and contact removal.
export function createBaseFractureRuntime({resolveMaterial,validateEffects,contact}){
 if(typeof contact?.removeComponent!=='function')throw Error('Base contact required');
 const damage=createMaterialDamageRuntime({resolveMaterial,validateEffects});
 function impact(identity,energyJ){
  const result=damage.impact(identity,energyJ);
  if(result.status!=='fractured')return {...result,removedColliders:0};
  return {...result,removedColliders:contact.removeComponent(identity)};
 }
 return {impact,get:damage.get};
}
