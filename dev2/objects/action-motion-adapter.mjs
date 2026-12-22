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
