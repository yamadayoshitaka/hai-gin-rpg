// Cache shared immutable assets, not mutable scene instances.
export function createOptimizationCache({maxEntries,maxBytes=Infinity,dispose}){
 if(!Number.isInteger(maxEntries)||maxEntries<0||!(maxBytes>=0)||typeof dispose!=='function')throw new TypeError('Invalid cache configuration');
 const entries=new Map();let bytes=0,closed=false,hits=0,misses=0;
 function evict(){for(const [key,e] of entries){if(!closed&&entries.size<=maxEntries&&bytes<=maxBytes)break;if(e.refs||!e.ready)continue;entries.delete(key);bytes-=e.bytes;dispose(e.value);}}
 function createRelease(e){let released=false;return ()=>{if(released)return;released=true;e.refs--;evict();};}
 function touch(key,e){hits++;entries.delete(key);entries.set(key,e);}
 function complete(e,result){
  if(!result||!Number.isFinite(result.bytes)||result.bytes<0){if(result&&typeof result==='object'&&'value' in result)dispose(result.value);throw new TypeError('Invalid asset size');}
  e.value=result.value;e.bytes=result.bytes;e.ready=true;bytes+=e.bytes;return e.value;
 }
 function lease(e){const release=createRelease(e);if(closed){release();throw new Error('Cache closed');}evict();return Object.freeze({value:e.value,release});}
 function acquireSync(key,load){
  if(closed)throw new Error('Cache closed');
  let e=entries.get(key);
  if(e){if(!e.ready)throw new Error('Asset load pending');touch(key,e);e.refs++;return lease(e);}
  misses++;e={refs:1,ready:false,bytes:0};entries.set(key,e);
  try{const result=load();if(result&&typeof result.then==='function')throw new TypeError('Synchronous loader required');complete(e,result);e.promise=Promise.resolve(e.value);}
  catch(error){if(entries.get(key)===e)entries.delete(key);throw error;}
  return lease(e);
 }
 async function acquire(key,load){
  if(closed)throw new Error('Cache closed');
  let e=entries.get(key);
  if(e){touch(key,e);}
  else{misses++;e={refs:0,ready:false,bytes:0};entries.set(key,e);e.promise=Promise.resolve().then(load).then(result=>complete(e,result)).catch(error=>{if(entries.get(key)===e)entries.delete(key);throw error;});}
  e.refs++;
  try{await e.promise;}catch(error){e.refs--;throw error;}
  return lease(e);
 }
 return Object.freeze({acquire,acquireSync,stats(){return {entries:entries.size,bytes,hits,misses,references:[...entries.values()].reduce((n,e)=>n+e.refs,0)};},dispose(){closed=true;evict();}});
}

export function createAssetCacheKey({assetId,revision,lod,assetType,variant='default'}){
 for(const [name,value] of Object.entries({assetId,revision,lod,assetType,variant})){
  if(typeof value!=='string'||!value.trim())throw new TypeError('Invalid asset cache key field: '+name);
 }
 return JSON.stringify([assetId,revision,lod,assetType,variant]);
}
