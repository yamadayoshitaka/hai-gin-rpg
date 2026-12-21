import {actionGuards} from './action-guards.mjs';
export function actionAvailability(binding, rules, context, selectedPath){
 const targets=binding?.resolvedTargets;
 const matches=Array.isArray(targets)&&Array.isArray(selectedPath)?targets.filter(t=>JSON.stringify(t.path)===JSON.stringify(selectedPath)):[];
 const rule=rules?.rules?.[binding?.actionId];
 const reasons=[];
 if(matches.length!==1||!context?.target||JSON.stringify(context.target.path)!==JSON.stringify(selectedPath)) reasons.push('targetUnresolved');
 if(!rule||!Array.isArray(rule.guards)) reasons.push('ruleMissing');
 if(!reasons.length){
  for(const id of rule.guards){
   try{if(!Object.hasOwn(actionGuards,id)||actionGuards[id](context)!==true) reasons.push(id);}
   catch{reasons.push(id);}
  }
 }
 return {actionId:binding?.actionId??null,enabled:reasons.length===0,reasons};
}
