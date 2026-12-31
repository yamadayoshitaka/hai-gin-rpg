// DEV2 audio: resolve IDs from the canonical object/action registries; load bytes on demand.
// Caller supplies JSON URLs and fetch, so the module also works in CI without a browser.
export function createLazyAudioCatalog({objectRegistryUrl,actionRegistryUrl,audioMasterUrl,fetchImpl=fetch}) {
 const cache=new Map();
 async function json(url){if(!cache.has(url))cache.set(url,(async()=>{const r=await fetchImpl(url);if(!r.ok)throw Error('audio registry HTTP '+r.status);return r.json()})().catch(e=>{cache.delete(url);throw e}));return cache.get(url)}
 async function lookup({objectId,actionId,event}){
  if(!objectId||!actionId||!event)throw Error('object, action and event IDs required');
  const [objects,actions,audio]=await Promise.all([json(objectRegistryUrl),json(actionRegistryUrl),json(audioMasterUrl)]);
  const object=(objects.items||[]).find(x=>x.id===objectId);
  if(!object)throw Error('unregistered object '+objectId);
  const action=(actions.actions||[]).find(x=>x.id===actionId||x.actionId===actionId);
  if(!action)throw Error('unregistered action '+actionId);
  const id=action.soundEvents?.[event];
  if(!id)return null;
  const asset=audio[id]||(audio.tracks||[]).find(x=>x.id===id);
  if(!asset||asset.licenseVerified!==true||asset.commercialUse!==true||asset.redistributionAllowed!==true)throw Error('unapproved or missing audio '+id);
  return {objectId,actionId,event,audioId:id,asset};
 }
 return {lookup,clear:()=>cache.clear()};
}
// Runtime should call this only after user interaction or a real game event.
// It never preloads every registered sound merely because 3D became visible.
export async function playRegisteredEffect(catalog,request,{createAudio,resolveUrl}){
 const match=await catalog.lookup(request);
 if(!match)return null;
 const path=match.asset.url||match.asset.src;
 if(typeof path!=='string'||!path)throw Error('missing registered audio path');
 const player=createAudio(resolveUrl(path));
 await player.play();
 return {audioId:match.audioId,player};
}
