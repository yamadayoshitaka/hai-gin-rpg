import {createActionEngine} from './action-engine.mjs';
import {actionGuards} from './action-guards.mjs';
export function createMotionActionEngine({master,rules,resolveTarget,resolveMotion,playMotion,executePhysical,commitState}){
 for(const f of [resolveTarget,resolveMotion,playMotion,executePhysical,commitState]) if(typeof f!=='function') throw new TypeError('adapter required');
 return createActionEngine({master,rules,guards:actionGuards,resolveTarget,async execute(request){
  const {action,rule,binding,context}=request;
  const motion=await resolveMotion(action.id,binding,context);
  if(!motion||!['clip','none'].includes(motion.kind)) return {ok:false,reason:'motionUndefined'};
  if(motion.kind==='clip'){
   if(!motion.clipId) return {ok:false,reason:'clipMissing'};
   const played=await playMotion(motion,context);
   if(played?.ok!==true) return {ok:false,reason:'motionFailed'};
  }
  const target=resolveTarget(binding.target,context);
  if(!target) return {ok:false,reason:'targetUnavailableAfterMotion'};
  const fresh={...context,target};
  for(const id of rule.guards) if(!Object.hasOwn(actionGuards,id)||actionGuards[id](fresh)!==true) return {ok:false,reason:id};
  const outcome=await executePhysical({...request,context:fresh});
  if(outcome?.ok!==true) return {ok:false,reason:outcome?.reason??'physicsFailed'};
  const committed=await commitState({context:fresh,transition:rule.transition,outcome});
  if(committed?.ok!==true) return {ok:false,reason:'stateCommitFailed',reconciliationRequired:true};
  return {ok:true,physicalOutcome:outcome};
 }});
}
