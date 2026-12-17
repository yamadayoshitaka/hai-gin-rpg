// Shared binding editor: category -> class -> master -> instance.
import {resolveAudioProfile} from './audio-profile-resolver.mjs';
const scopes=new Set(['categoriesDefaults','classes','masters','instances']);
const categories=new Set(['bgm','effect','voice','ambience']);
const safeKey=k=>typeof k==='string'&&k.length>0&&!['__proto__','prototype','constructor'].includes(k);
export function createAudioBindingManager({registry={},assets={},persist=async()=>{}}={}){
 let state=structuredClone(registry),queue=Promise.resolve();
 function validate(entry){
  if(entry===null||entry===false||entry?.disabled===true)return;
  const ids=typeof entry==='string'?[entry]:[...(entry?.assetId?[entry.assetId]:[]),...(entry?.assetIds??[])];
  if(!ids.length||ids.some(id=>!safeKey(id)||!Object.hasOwn(assets,id)))throw new Error('Unknown or missing audio asset');
  for(const id of ids)if(!categories.has(assets[id].category))throw new Error('Invalid asset category: '+id);
 }
 function apply(operations){
  const run=async()=>{
   if(!Array.isArray(operations))throw new Error('Operations array required');
   const next=structuredClone(state);
   for(const op of operations){
    if(!scopes.has(op.scope)||!safeKey(op.id)||!safeKey(op.event))throw new Error('Invalid binding address');
    if(!['set','remove'].includes(op.type))throw new Error('Invalid binding operation');
    next[op.scope]??={};
    const layer=next[op.scope][op.id]??={};
    layer.events??={};
    if(op.type==='remove')delete layer.events[op.event];
    else{
     validate(op.entry);
     if(op.event==='bgm'&&op.entry!==null&&op.entry!==false&&!op.entry?.disabled){
      const ids=typeof op.entry==='string'?[op.entry]:[...(op.entry.assetId?[op.entry.assetId]:[]),...(op.entry.assetIds??[])];
      if(ids.some(id=>assets[id].category!=='bgm'))throw new Error('BGM binding requires BGM asset');
     }
     layer.events[op.event]=structuredClone(op.entry);
    }
   }
   await persist(structuredClone(next));state=next;return structuredClone(state);
  };
  const result=queue.then(run,run);queue=result.catch(()=>{});return result;
 }
 return {apply,importJson:text=>apply(JSON.parse(text)),exportJson:()=>JSON.stringify(state,null,2),list:()=>structuredClone(state),resolve:context=>resolveAudioProfile(state,context)};
}
