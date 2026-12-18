// Renderer-independent optimization profile contract. All distances in metres.
const categories=new Set(['terrain','building','tree','grass','prop','actor']);
function number(v,name,integer=false){if(!Number.isFinite(v)||v<0||(integer&&!Number.isInteger(v)))throw new TypeError('Invalid '+name);return v;}
function id(v,name){if(typeof v!=='string'||!v.trim())throw new TypeError('Invalid '+name);return v;}
export function validateOptimizationProfile(p){
 if(!p||typeof p!=='object')throw new TypeError('Missing profile');
 id(p.id,'id');if(!categories.has(p.category))throw new TypeError('Invalid category');
 if(number(p.chunkSizeM,'chunkSizeM')===0)throw new RangeError('Zero chunk size');
 number(p.loadRadiusM,'loadRadiusM');number(p.retainRadiusM,'retainRadiusM');
 if(p.retainRadiusM<p.loadRadiusM)throw new RangeError('Retention below load radius');
 number(p.maxInstances,'maxInstances',true);number(p.cacheEntries,'cacheEntries',true);number(p.priority,'priority');
 id(p.collisionPolicy,'collisionPolicy');
 if(!Array.isArray(p.lod)||!p.lod.length)throw new TypeError('Missing LOD');
 const seen=new Set();let previous=-1;
 const lod=p.lod.map(q=>{id(q.id,'LOD id');if(seen.has(q.id))throw new TypeError('Duplicate LOD');seen.add(q.id);number(q.enterM,'enterM');number(q.exitM,'exitM');if(q.enterM<previous||q.exitM<q.enterM)throw new RangeError('Invalid LOD distances');previous=q.enterM;id(q.assetRef,'assetRef');return Object.freeze({id:q.id,enterM:q.enterM,exitM:q.exitM,assetRef:q.assetRef});});
 return Object.freeze({id:p.id,category:p.category,chunkSizeM:p.chunkSizeM,loadRadiusM:p.loadRadiusM,retainRadiusM:p.retainRadiusM,maxInstances:p.maxInstances,cacheEntries:p.cacheEntries,priority:p.priority,collisionPolicy:p.collisionPolicy,lod:Object.freeze(lod)});
}
export function createOptimizationProfileRegistry(){
 const profiles=new Map();
 return Object.freeze({registerProfile(input){const p=validateOptimizationProfile(input);if(profiles.has(p.id))throw new Error('Duplicate profile '+p.id);profiles.set(p.id,p);return p;},get(id){return profiles.get(id);},has(id){return profiles.has(id);}});
}
