import {createMotionActionEngine} from './action-motion-adapter.mjs';
import {createActionPhysicsAdapter} from './action-physics-adapter.mjs';
export function createActionRuntime({physics,eventBus,eventContract,applyState,...options}){
 const executePhysical=createActionPhysicsAdapter(physics);
 const ids=new Set(eventContract.events.map(e=>e.id));
 if(typeof applyState!=='function'||typeof eventBus?.emit!=='function') throw new TypeError('runtime adapters required');
 return createMotionActionEngine({...options,executePhysical,async commitState({context,outcome}){
  const events=outcome.events;
  if(!Array.isArray(events)||events.some(e=>!e||!ids.has(e.eventId)||eventContract.required.some(k=>e[k]==null)||!Array.isArray(e.positionM)||e.positionM.length!==3||!e.positionM.every(Number.isFinite))) return {ok:false,reason:'invalidPhysicsEvents'};
  const result=await applyState(context,outcome.statePatch);
  if(result?.ok!==true)return {ok:false,reason:'stateRejected'};
  const eventErrors=[];
  for(const event of events){
   try{eventBus.emit(event);}catch(e){eventErrors.push(String(e));}
  }
  return {ok:true,eventErrors};
 }});
}
