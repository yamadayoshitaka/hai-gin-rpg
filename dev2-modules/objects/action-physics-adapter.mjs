const commands=Object.freeze({sit:'attachOccupant',stand:'detachOccupant',lift:'attachHeldObject',place:'placeHeldObject',drag:'beginDrag',push:'applyForce',throw:'applyImpulse',strike:'resolveContact',inspect:'inspect',open:'openJoint',close:'closeJoint',select_floor:'requestElevatorTravel'});
export function createActionPhysicsAdapter(physics){
 return async function execute({action,rule,binding,context}){
  const command=rule.physicsCommand??commands[action.id];
  if(!command||!Object.hasOwn(commands,action.id)||command!==commands[action.id])return {ok:false,reason:'unsupportedCommand'};
  if(typeof physics?.[command]!=='function')return {ok:false,reason:'physicsNotConnected'};
  const outcome=await physics[command]({instanceId:context.instanceId,target:context.target,actor:context.actor,binding,context});
  if(outcome?.ok!==true)return {ok:false,reason:outcome?.reason??'physicsRejected'};
  if(!outcome.statePatch||typeof outcome.statePatch!=='object'||Array.isArray(outcome.statePatch))return {ok:false,reason:'missingAuthoritativeState'};
  return {ok:true,statePatch:structuredClone(outcome.statePatch),events:structuredClone(outcome.events??[])};
 };
}
