// Generic UI root: screens never dispatch an object-specific behavior directly.
export function createScreenActionRouter({screenMaster,actionMaster,objectMaster,dispatch}){
 if(typeof dispatch!=='function')throw new TypeError('action dispatcher required');
 const screens=new Map((screenMaster?.screens||[]).map(x=>[x.id,x]));
 const components=new Map((screenMaster?.components||[]).map(x=>[x.id,x]));
 const actions=new Map((actionMaster?.actions||[]).map(x=>[x.id,x]));
 const objects=new Map((objectMaster?.items||[]).filter(x=>x.status!=='retired'&&x.status!=='deleted').map(x=>[x.id,x]));
 return Object.freeze({
  visibleObjects:()=>[...objects.values()],
  resolveObject:id=>objects.get(id)||null,
  hasScreen:id=>screens.has(id),
  async invoke({screenId,componentId,eventId,objectId,payload={}}){
   const screen=screens.get(screenId);
   if(!screen)return {ok:false,reason:'unregisteredScreen'};
   const placed=screen.components?.find(c=>(c.ref||c.id)===componentId);
   const component=components.get(componentId);
   if(!placed||!component)return {ok:false,reason:'unregisteredComponent'};
   const actionId=component.events?.[eventId];
   if(!actionId||!actions.has(actionId))return {ok:false,reason:'unregisteredAction'};
   if(objectId!=null&&!objects.has(objectId))return {ok:false,reason:'deletedOrUnknownObject'};
   return dispatch({actionId,objectId:objectId??null,payload,screenId,componentId,eventId});
  }
 });
}
