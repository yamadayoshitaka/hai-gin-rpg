// Action effects are distinct from BGM and must resolve through registered object/action IDs.
export function resolveActionEffect({objectId,actionId,event,registry,bindings,assets}){
 if(!registry?.items?.some(o=>o.id===objectId&&o.active!==false&&o.status!=='deleted'))throw Error('unregistered or inactive object');
 const action=(bindings?.actionBindings||[]).find(a=>a.actionId===actionId&&a.objectId===objectId);
 if(!action)return null;
 const audioId=action.soundEvents?.[event];
 if(!audioId)return null;
 const asset=assets?.[audioId];
 if(!asset||asset.category!=='effect'||asset.licenseVerified!==true||asset.commercialUse!==true||asset.redistributionAllowed!==true||!/^assets\/[\w.-]+\.ogg$/.test(asset.url||''))throw Error('unregistered or unapproved action effect');
 return {objectId,actionId,event,audioId,src:'../audio/'+asset.url};
}
export function assignActionEffect({bindings,objectId,actionId,event,audioId,registry,assets,registeredActionIds}){
 if(!Array.isArray(registeredActionIds)||!registeredActionIds.includes(actionId))throw Error('unregistered action');
 if(typeof objectId!=='string'||!objectId||typeof actionId!=='string'||!actionId)throw Error('invalid action target');
 if(!/^[A-Za-z0-9_.:-]+$/.test(event||''))throw Error('invalid action event');
 const result=resolveActionEffect({objectId,actionId,event,registry,bindings:{actionBindings:[{objectId,actionId,soundEvents:{[event]:audioId}}]},assets});
 if(!result)throw Error('missing action effect');
 if(!bindings||!Array.isArray(bindings.actionBindings))throw Error('invalid action bindings');
 const next=structuredClone(bindings),entries=next.actionBindings;
 let action=entries.find(x=>x.objectId===objectId&&x.actionId===actionId);
 if(!action){action={objectId,actionId,soundEvents:{}};entries.push(action)}
 action.soundEvents[event]=audioId;
 return next;
}
