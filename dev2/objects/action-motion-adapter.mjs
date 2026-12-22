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

// Preview-only adapter. It does not resolve attack hits, alter HP, or bypass physics.
export function createActionMotionAdapter(playClip){
 return async ({action,rule,binding,context})=>{
  if(rule.motionCommand!=='playClip'||context.previewMode!==true||context.target?.domain!=='person')return {ok:false,reason:'motionPreviewOnly'};
  if(!action.clipBinding||binding.clip!==action.clipBinding||context.requestedClip!==action.clipBinding||!context.registeredClips?.includes(action.clipBinding))return {ok:false,reason:'clipUnavailable'};
  if(typeof playClip!=='function')return {ok:false,reason:'motionNotConnected'};
  const ok=await playClip(action.clipBinding);
  if(ok!==true)return {ok:false,reason:'motionRejected'};
  return {ok:true,statePatch:{motion:action.clipBinding},events:[{eventId:'preview_motion_start',actionId:action.id,clip:action.clipBinding,hitResolved:false}]};
 };
}
