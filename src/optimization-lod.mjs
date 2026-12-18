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
