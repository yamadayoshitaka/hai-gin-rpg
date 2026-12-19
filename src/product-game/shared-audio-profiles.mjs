import {buildBgmProfiles} from './bgm-context-router.mjs';
const scopes=['categoriesDefaults','classes','masters','instances'];
export function mergeAudioProfiles(...registries){
 const result=Object.fromEntries(scopes.map(s=>[s,{}]));
 for(const registry of registries){
  for(const scope of scopes){
   for(const [id,layer] of Object.entries(registry?.[scope]??{})){
    if(['__proto__','constructor','prototype'].includes(id))throw new Error('Invalid profile ID');
    const previous=result[scope][id]??{};
    const merged={...previous};
    for(const key of ['events','voice','settings']){
     if(!layer[key])continue;
     merged[key]={...previous[key]};
     for(const [name,value] of Object.entries(layer[key])){
      if(['__proto__','constructor','prototype'].includes(name))throw new Error('Invalid profile key');
      if(Object.hasOwn(merged[key],name)&&JSON.stringify(merged[key][name])!==JSON.stringify(value))throw new Error('Conflicting profile: '+scope+'/'+id+'/'+key+'/'+name);
      merged[key][name]=structuredClone(value);
     }
    }
    if(Object.hasOwn(layer,'timeline')){
     if(Object.hasOwn(previous,'timeline')&&JSON.stringify(previous.timeline)!==JSON.stringify(layer.timeline))throw new Error('Conflicting timeline: '+id);
     merged.timeline=structuredClone(layer.timeline);
    }
    result[scope][id]=merged;
   }
  }
 }
 return result;
}
export async function loadSharedAudioProfiles({baseUrl=new URL('../../data/',import.meta.url),fetcher=globalThis.fetch}={}){
 const names=['rpg-effect-profiles.json','procedural-ambience-profiles.json','bgm-context-master.json'];
 const [effects,ambience,bgm]=await Promise.all(names.map(async name=>{
  const response=await fetcher(new URL(name,baseUrl));
  if(!response.ok)throw new Error('Audio profile load failed: '+name+' '+response.status);
  return response.json();
 }));
 return mergeAudioProfiles(effects,ambience,buildBgmProfiles(bgm));
}
