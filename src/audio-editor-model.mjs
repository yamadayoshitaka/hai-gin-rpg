import {resolveAudioProfile} from './audio-profile-resolver.mjs';
import {validateAudioRegistry} from './audio-registry-validation.mjs';
function mergeFields(base,patch){const out=base&&typeof base==='object'&&!Array.isArray(base)?structuredClone(base):{};for(const [k,v] of Object.entries(patch)){if(['__proto__','constructor','prototype'].includes(k))throw new Error('Invalid patch key');out[k]=v&&typeof v==='object'&&!Array.isArray(v)?mergeFields(out[k],v):structuredClone(v);}return out;}
const groups=new Set(['categoriesDefaults','classes','masters','instances','voiceProfiles']);
export function createAudioEditorModel(initial){
 let draft=structuredClone(initial);
 function check(group,id){if(!groups.has(group)||typeof id!=='string'||!id.trim()||['__proto__','constructor','prototype'].includes(id))throw new Error('Invalid audio editor target');}
 return {
  importJson:raw=>{const next=JSON.parse(raw);if(!next||next.schemaVersion!==2||!Array.isArray(next.assets))throw new Error('Invalid audio registry schema');const result=validateAudioRegistry(next);if(!result.valid)throw new Error(JSON.stringify(result.errors));draft=structuredClone(next);},
  mergeJson:raw=>{const patch=JSON.parse(raw);if(!patch||typeof patch!=='object'||Array.isArray(patch))throw new Error('Invalid patch');const next=structuredClone(draft);for(const group of groups){for(const [id,value] of Object.entries(patch[group]??{})){check(group,id);if(!value||typeof value!=='object'||Array.isArray(value))throw new Error('Invalid profile');(next[group]??={})[id]=mergeFields(next[group][id],value);}}if(patch.assets){if(!Array.isArray(patch.assets))throw new Error('Invalid assets');const assets=new Map(next.assets.map(a=>[a.audioId,a]));for(const a of patch.assets)assets.set(a.audioId,structuredClone(a));next.assets=[...assets.values()];}const result=validateAudioRegistry(next);if(!result.valid)throw new Error(JSON.stringify(result.errors));draft=next;},
  snapshot:()=>structuredClone(draft),
  list:group=>{if(!groups.has(group))throw new Error('Invalid group');return Object.keys(draft[group]??{});},
  get:(group,id)=>{check(group,id);return structuredClone(draft[group]?.[id]??null);},
  set:(group,id,value)=>{check(group,id);if(!value||typeof value!=='object'||Array.isArray(value))throw new Error('Profile object required');(draft[group]??={})[id]=structuredClone(value);},
  remove:(group,id)=>{check(group,id);delete draft[group]?.[id];},
  preview:identity=>structuredClone(resolveAudioProfile(draft,identity)),
  validate:()=>validateAudioRegistry(draft),
  exportJson:()=>{const result=validateAudioRegistry(draft);if(!result.valid)throw new Error(JSON.stringify(result.errors));return JSON.stringify(draft,null,2);},
  reset:()=>{draft=structuredClone(initial);}
 };
}
