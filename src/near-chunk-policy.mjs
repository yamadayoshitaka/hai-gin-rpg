// Pure policy for DEV high-detail streaming. Coordinates are world metres.
export const NEAR_CHUNK_POLICY=Object.freeze({size:30,loadRadius:1,retainRadius:2,maxStartsPerTick:1,tickMs:100});
export function nearChunkPlan(x,z,loaded=[],direction=[0,0],policy=NEAR_CHUNK_POLICY){
 if(![x,z,...direction].every(Number.isFinite))throw Error('Invalid streaming coordinates');
 const {size,loadRadius,retainRadius,maxStartsPerTick}=policy;
 const cx=Math.floor(x/size),cz=Math.floor(z/size),key=(a,b)=>a+','+b;
 const existing=new Set(loaded),wanted=[];
 for(let dz=-loadRadius;dz<=loadRadius;dz++)for(let dx=-loadRadius;dx<=loadRadius;dx++){
 const id=key(cx+dx,cz+dz);if(!existing.has(id))wanted.push({id,priority:Math.hypot(dx,dz)-.35*(dx*direction[0]+dz*direction[1])});
 }
 wanted.sort((a,b)=>a.priority-b.priority||a.id.localeCompare(b.id));
 const release=loaded.filter(id=>{const [a,b]=id.split(',').map(Number);return Math.max(Math.abs(a-cx),Math.abs(b-cz))>retainRadius});
 return {center:key(cx,cz),load:wanted.slice(0,maxStartsPerTick).map(p=>p.id),pending:wanted.length,release};
}

 // Continent quadrants are metadata only; never load a whole quadrant.
export function continentChunkAddress(x,z,bounds,policy=NEAR_CHUNK_POLICY){
 const {minX,minZ,maxX,maxZ}=bounds;
 if(![x,z,minX,minZ,maxX,maxZ].every(Number.isFinite)||maxX<=minX||maxZ<=minZ)throw Error('Invalid continent bounds');
 const cx=Math.floor(x/policy.size),cz=Math.floor(z/policy.size);
 const east=(cx+.5)*policy.size>=(minX+maxX)/2,south=(cz+.5)*policy.size>=(minZ+maxZ)/2;
 return {quadrant:(south?'S':'N')+(east?'E':'W'),region:Math.floor(cx/8)+','+Math.floor(cz/8),chunk:cx+','+cz};
}
export function continentNearPlan(x,z,bounds,loaded=[],direction=[0,0],policy=NEAR_CHUNK_POLICY){
 const plan=nearChunkPlan(x,z,loaded,direction,policy);
 const address=id=>{const [a,b]=id.split(',').map(Number);return continentChunkAddress((a+.5)*policy.size,(b+.5)*policy.size,bounds,policy)};
 return {...plan,centerAddress:address(plan.center),loadAddresses:plan.load.map(address)};
}

 // Index placement references once per package, without allocating render meshes.
export function indexNearPlacements(groups,policy=NEAR_CHUNK_POLICY){
 const chunks=new Map(),unindexed=[];
 for(const [kind,items] of Object.entries(groups)){
 if(!Array.isArray(items))throw Error('Invalid placement group: '+kind);
 for(const item of items){
 const p=item.position;
 if(!Array.isArray(p)||p.length!==3||!p.every(Number.isFinite)){unindexed.push({kind,item});continue;}
 const id=Math.floor(p[0]/policy.size)+','+Math.floor(p[2]/policy.size);
 if(!chunks.has(id))chunks.set(id,{});
 const group=chunks.get(id);(group[kind]??=[]).push(item);
 }
 }
 return {chunks,unindexed};
}
