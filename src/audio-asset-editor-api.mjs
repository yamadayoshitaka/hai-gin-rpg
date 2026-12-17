import {createAudioAssetManager} from './audio-asset-manager.mjs';
export function createAudioAssetEditorApi({assets={},registry={},persist=async()=>{}}={}){
 let current=structuredClone(assets),queue=Promise.resolve();
 const manager=()=>createAudioAssetManager({assets:current,registry});
 function apply(operations){
  const job=queue.then(async()=>{
   if(!Array.isArray(operations))throw new Error('Operations must be an array');
   const draft=manager();
   for(const op of operations){
    if(op.type==='register')draft.register(op.id,op.asset);
    else if(op.type==='replace')draft.replace(op.id,op.asset);
    else if(op.type==='remove')draft.remove(op.id);
    else throw new Error('Unknown operation: '+op.type);
   }
   const audit=draft.audit();
   if(!audit.valid)throw new Error('Missing audio references: '+JSON.stringify(audit.missing));
   const next=draft.snapshot();
   await persist(structuredClone(next));
   current=next;
   return {assets:structuredClone(current),audit};
  });
  queue=job.catch(()=>{});
  return job;
 }
 return {apply,register:(id,asset)=>apply([{type:'register',id,asset}]),replace:(id,asset)=>apply([{type:'replace',id,asset}]),remove:id=>apply([{type:'remove',id}]),importJson:json=>apply(JSON.parse(json)),exportJson:()=>JSON.stringify(current,null,2),list:()=>structuredClone(current),audit:()=>manager().audit(),references:()=>manager().references()};
}
