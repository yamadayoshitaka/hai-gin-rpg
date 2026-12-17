export function createAudioAssetManager({assets={},registry={}}={}){
 const entries=new Map(Object.entries(assets));
 function validate(id,asset){
  if(typeof id!=='string'||!id.trim())throw new Error('Asset ID required');
  if(!asset||typeof asset!=='object')throw new Error('Asset metadata required');
  for(const key of ['url','license','sourceUrl'])if(typeof asset[key]!=='string'||!asset[key].trim())throw new Error(key+' required');
  if(!['bgm','effect','voice','ambience'].includes(asset.category))throw new Error('Invalid audio category');
  if(asset.commercialUse!==true)throw new Error('Commercial use permission required');
  if(asset.loopStart!==undefined&&asset.loopEnd!==undefined&&asset.loopEnd<=asset.loopStart)throw new Error('Invalid loop range');
 }
 function references(){
  const refs=[];
  for(const group of ['categoriesDefaults','classes','masters','instances'])for(const [id,p] of Object.entries(registry[group]??{})){
   for(const [event,v] of Object.entries(p.events??{})){
    if(v==null||v===false||v.disabled)continue;
    const assetId=typeof v==='string'?v:v.assetId;
    if(assetId)refs.push({assetId,path:group+'.'+id+'.events.'+event});
   }
   for(const [i,v] of (p.timeline??[]).entries())if(!v.disabled&&v.assetId)refs.push({assetId:v.assetId,path:group+'.'+id+'.timeline.'+i});
  }
  return refs;
 }
 function register(id,asset){if(entries.has(id))throw new Error('Asset already exists');validate(id,asset);entries.set(id,{...asset});}
 function replace(id,asset){if(!entries.has(id))throw new Error('Asset not found');validate(id,asset);entries.set(id,{...asset});}
 function remove(id){if(references().some(r=>r.assetId===id))throw new Error('Asset is referenced');return entries.delete(id);}
 function audit(){const missing=references().filter(r=>!entries.has(r.assetId));const unverified=[...entries].filter(([,v])=>v.licenseVerified!==true).map(([id])=>id);return {valid:missing.length===0,missing,unverified};}
 return {register,replace,remove,audit,references,snapshot:()=>Object.fromEntries([...entries].map(([id,v])=>[id,{...v}]))};
}
