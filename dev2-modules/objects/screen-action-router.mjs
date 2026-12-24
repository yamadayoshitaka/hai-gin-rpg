// Generic UI root: screens never dispatch an object-specific behavior directly.
export function createScreenActionRouter({screenMaster,actionMaster,objectMaster,dispatch}){
 if(typeof dispatch!=='function')throw new TypeError('action dispatcher required');
 const screens=new Map((screenMaster?.screens||[]).map(x=>[x.id,x]));
 const components=new Map((screenMaster?.components||[]).map(x=>[x.id,x]));
 const actions=new Map((actionMaster?.actions||[]).map(x=>[x.id,x]));
 // Reject dangling UI event bindings instead of silently leaving broken controls.
 for(const component of components.values())for(const [eventId,actionId] of Object.entries(component.events||{})){
  if(!actions.has(actionId))throw Error('unregistered action binding '+component.id+'.'+eventId+' -> '+actionId);
 }
 const liveObjects=()=>new Map((objectMaster?.items||[]).filter(x=>!['retired','deleted','disabled'].includes(x.status)&&x.active!==false).map(x=>[x.id,x]));
 return Object.freeze({
  visibleObjects:()=>[...liveObjects().values()],
  resolveObject:id=>liveObjects().get(id)||null,
  hasScreen:id=>screens.has(id),
  async invoke({screenId,componentId,eventId,objectId,payload={}}){
   const screen=screens.get(screenId);
   if(!screen)return {ok:false,reason:'unregisteredScreen'};
   const placed=screen.components?.find(c=>(c.ref||c.id)===componentId);
   const component=components.get(componentId);
   if(!placed||!component)return {ok:false,reason:'unregisteredComponent'};
   const actionId=component.events?.[eventId];
   if(!actionId||!actions.has(actionId))return {ok:false,reason:'unregisteredAction'};
   if(objectId!=null&&!liveObjects().has(objectId)){
    const action=actions.get(actionId);
    const candidate=(objectMaster?.items||[]).find(x=>x.id===objectId&&x.status==='candidate'&&x.active===false&&x.approved===false&&x.viewerEnabled===true&&x.generationRecipeKey&&x.candidateRevision);
    if(action.access!=='candidate-review'||!candidate)return {ok:false,reason:'deletedOrUnknownObject'};
   }
   if(component.kind==='analog'&&eventId==='move'){
    const axes=Number(component.axes)||2;
    const values=axes===2?[payload?.x,payload?.z]:null;
    if(!values||values.some(value=>typeof value!=='number'||!Number.isFinite(value))||Math.hypot(...values)>1.001)return {ok:false,reason:'invalidStickAxes'};
   }
   return dispatch({actionId,objectId:objectId??null,payload,screenId,componentId,eventId});
  }
 });
}

// Compose the existing layout and component registries into the screen root.
// Unknown UI components fail closed, including components introduced by future screens.
export function composeScreenMaster(layouts,uiComponents,eventBindings={}){
 const components=(uiComponents?.components||[]).map(c=>({...c,events:eventBindings[c.id]||c.events||{}}));
 const known=new Set(components.map(c=>c.id));
 const screens=(layouts?.screens||[]).map(screen=>{
  for(const slot of screen.components||[])if(!known.has(slot.ref||slot.id))throw Error('unregistered screen component '+(slot.ref||slot.id));
  return {...screen};
 });
 return {screens,components};
}
