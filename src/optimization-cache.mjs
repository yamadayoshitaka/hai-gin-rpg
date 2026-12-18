// Cache shared immutable assets, not mutable scene instances.
export function createOptimizationCache({maxEntries,maxBytes=Infinity,dispose}){
 if(!Number.isInteger(maxEntries)||maxEntries<0||!(maxBytes>=0)||typeof dispose!=='function')throw new TypeError('Invalid cache configuration');
 const entries=new Map();let bytes=0,closed=false,hits=0,misses=0;
 function evict(){for(const [key,e] of entries){if(!closed&&entries.size<=maxEntries&&bytes<=maxBytes)break;if(e.refs||!e.ready)continue;entries.delete(key);bytes-=e.bytes;dispose(e.value);}}
 function createRelease(e){let released=false;return ()=>{if(released)return;released=true;e.refs--;evict();};}
 async function acquire(key,load){
  if(closed)throw new Error('Cache closed');
  let e=entries.get(key);
  if(e){hits++;entries.delete(key);entries.set(key,e);}
  else{misses++;e={refs:0,ready:false,bytes:0};entries.set(key,e);e.promise=Promise.resolve().then(load).then(result=>{if(!result||!Number.isFinite(result.bytes)||result.bytes<0){if(result&&'value' in result)dispose(result.value);throw new TypeError('Invalid asset size');}e.value=result.value;e.bytes=result.bytes;e.ready=true;bytes+=e.bytes;return e.value;}).catch(error=>{if(entries.get(key)===e)entries.delete(key);throw error;});}
  e.refs++;
  let value;try{value=await e.promise;}catch(error){e.refs--;throw error;}
  const release=createRelease(e);
  if(closed){release();throw new Error('Cache closed');}
  evict();return Object.freeze({value,release});
 }
 return Object.freeze({acquire,stats(){return {entries:entries.size,bytes,hits,misses,references:[...entries.values()].reduce((n,e)=>n+e.refs,0)};},dispose(){closed=true;evict();}});
}

export function createAssetCacheKey({assetId,revision,lod,assetType,variant='default'}){
 for(const [name,value] of Object.entries({assetId,revision,lod,assetType,variant})){
  if(typeof value!=='string'||!value.trim())throw new TypeError('Invalid asset cache key field: '+name);
 }
 return JSON.stringify([assetId,revision,lod,assetType,variant]);
}
