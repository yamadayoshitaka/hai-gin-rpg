// Ordered near-to-far tiers. Each farther tier's enterM is its inward
// boundary; exitM is the outward boundary for entering that tier.
export function selectOptimizationLOD(profile,distanceM,currentId=null){
 if(!Number.isFinite(distanceM)||distanceM<0)throw new RangeError('Invalid LOD distance');
 const tiers=profile?.lod;
 if(!Array.isArray(tiers)||!tiers.length)throw new TypeError('Missing LOD tiers');
 let i=tiers.findIndex(t=>t.id===currentId);
 if(i<0){i=0;while(i+1<tiers.length&&distanceM>=tiers[i+1].enterM)i++;return tiers[i];}
 while(i+1<tiers.length&&distanceM>tiers[i+1].exitM)i++;
 while(i>0&&distanceM<tiers[i].enterM)i--;
 return tiers[i];
}
// Distance to the closest point of an absolute XZ bounding rectangle.
export function distanceToOptimizationBounds(x,z,b){
 if(!Number.isFinite(x)||!Number.isFinite(z)||!Array.isArray(b)||b.length!==4||!b.every(Number.isFinite)||b[0]>b[2]||b[1]>b[3])throw new TypeError('Invalid position or bounds');
 return Math.hypot(Math.max(b[0]-x,0,x-b[2]),Math.max(b[1]-z,0,z-b[3]));
}

// Preserve existing square-chunk selection while exposing common LOD semantics.
export function selectChunkOptimizationLOD({near,retained=false,previousId=null,withinRegion=true}){
 if(!withinRegion)return 'far';
 if(near||(retained&&previousId==='near'))return 'near';
 return 'middle';
}

// Pure transition weights; retain the previous representation until the target is ready.
export function optimizationLODTransition({fromId,toId,ready=false,elapsedMs=0,durationMs=250}){
 if(!Number.isFinite(elapsedMs)||!Number.isFinite(durationMs)||durationMs<0)throw new RangeError('Invalid LOD transition time');
 if(fromId===toId)return {fromWeight:0,toWeight:1,complete:true};
 if(!ready)return {fromWeight:1,toWeight:0,complete:false};
 const t=durationMs===0?1:Math.max(0,Math.min(1,elapsedMs/durationMs));
 const weight=t*t*(3-2*t);
 return {fromWeight:1-weight,toWeight:weight,complete:t===1};
}

// Shared admission limit for overlapping LOD representations.
export function createOptimizationLODAdmission({maxActive=4}={}){
 if(!Number.isInteger(maxActive)||maxActive<1)throw new RangeError('Invalid LOD concurrency');
 const active=new Set();
 return {tryStart(key,frameBudget){if(active.has(key))return true;if(active.size>=maxActive||!frameBudget?.reserve({estimatedMs:.25}))return false;active.add(key);return true;},finish(key){active.delete(key);},clear(){active.clear();},stats(){return {active:active.size,maxActive};}};
}

// Track desired quality independently of the currently visible representation.
// A stale asynchronous completion must never replace the visible tier.
export function createOptimizationLODState(profile,initialId){
 const tiers=profile?.lod;
 if(!Array.isArray(tiers)||!tiers.some(t=>t.id===initialId))throw new TypeError('Invalid initial LOD');
 let displayed=initialId,desired=initialId,revision=0,pendingId=null,pendingSince=0;
 return {
  update(distanceM,now=performance.now()){
   const next=selectOptimizationLOD(profile,distanceM,desired).id;
   if(next===desired){pendingId=null;}else if(tiers.findIndex(t=>t.id===next)<tiers.findIndex(t=>t.id===desired)){desired=next;revision++;pendingId=null;}else if(pendingId!==next){pendingId=next;pendingSince=now;}else if(now-pendingSince>=300){desired=next;revision++;pendingId=null;}
   return {displayed,desired,revision};
  },
  commit(id,token){
   if(token!==revision||id!==desired)return false;
   displayed=id;return true;
  },
  stats(){return {displayed,desired,revision,pending:displayed!==desired};}
 };
}

// Shared world-metre profiles for the new world renderer. Near/middle/far
// boundaries are provisional; callers retain their displayed tier until ready.
export const ERYNDOR_WORLD_LOD=Object.freeze({
 terrain:Object.freeze({lod:Object.freeze([Object.freeze({id:'near'}),Object.freeze({id:'middle',enterM:100,exitM:120}),Object.freeze({id:'far',enterM:180,exitM:220})])}),
 objects:Object.freeze({lod:Object.freeze([Object.freeze({id:'near'}),Object.freeze({id:'middle',enterM:30,exitM:45}),Object.freeze({id:'far',enterM:90,exitM:120})])})
});
export function selectWorldBoundsLOD(category,x,z,bounds,currentId=null){
 const profile=ERYNDOR_WORLD_LOD[category];
 if(!profile)throw new RangeError('Unknown world LOD category');
 return selectOptimizationLOD(profile,distanceToOptimizationBounds(x,z,bounds),currentId);
}
