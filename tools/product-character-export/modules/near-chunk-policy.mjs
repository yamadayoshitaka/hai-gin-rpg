import {createOptimizationChunkIndex} from './optimization-chunk-index.mjs';
import {selectChunkOptimizationLOD} from './optimization-lod.mjs';
import {createOptimizationRequestQueue} from './optimization-request-queue.mjs';
// Pure policy for DEV high-detail streaming. Coordinates are world metres.
export const NEAR_CHUNK_POLICY=Object.freeze({size:30,loadRadius:1,retainRadius:2,maxStartsPerTick:1,tickMs:100});
export function nearChunkPlan(x,z,loaded=[],direction=[0,0],policy=NEAR_CHUNK_POLICY){
 if(![x,z,...direction].every(Number.isFinite))throw Error('Invalid streaming coordinates');
 const {size,loadRadius,retainRadius,maxStartsPerTick}=policy;
 const cx=Math.floor(x/size),cz=Math.floor(z/size),key=(a,b)=>a+','+b;
 const existing=new Set(loaded),wanted=[];const magnitude=Math.hypot(...direction),ux=magnitude>0?direction[0]/magnitude:0,uz=magnitude>0?direction[1]/magnitude:0;
 for(let dz=-loadRadius;dz<=loadRadius;dz++)for(let dx=-loadRadius;dx<=loadRadius;dx++){
 const id=key(cx+dx,cz+dz);if(!existing.has(id))wanted.push({id,priority:Math.hypot(dx,dz)-.65*(dx*ux+dz*uz)});
 }
 // Prefetch the leading edge only, within the existing retention ring.
 if(magnitude>0&&retainRadius>loadRadius){const px=Math.floor((x+ux*size*.5)/size),pz=Math.floor((z+uz*size*.5)/size);for(let dz=-loadRadius;dz<=loadRadius;dz++)for(let dx=-loadRadius;dx<=loadRadius;dx++){const a=px+dx,b=pz+dz,id=key(a,b);if(Math.max(Math.abs(a-cx),Math.abs(b-cz))>retainRadius||existing.has(id)||wanted.some(q=>q.id===id))continue;wanted.push({id,priority:Math.hypot(a-cx,b-cz)+1});}}
 wanted.sort((a,b)=>a.priority-b.priority||a.id.localeCompare(b.id));
 const release=loaded.filter(id=>{const [a,b]=id.split(',').map(Number);return Math.max(Math.abs(a-cx),Math.abs(b-cz))>retainRadius});
 return {center:key(cx,cz),load:wanted.slice(0,maxStartsPerTick).map(p=>p.id),requests:wanted.map(p=>p.id),pending:wanted.length,release};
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

 // Large buildings are referenced by every intersected chunk, not duplicated.
export function indexNearBuildings(baked,policy=NEAR_CHUNK_POLICY){
 const chunks=new Map(),placements=new Map(),bounds=new Map(),spatial=createOptimizationChunkIndex(policy.size);
 for(const p of baked?.placements||[]){
 const def=baked.definitions[p.objectId];if(!def?.leaves?.length)throw Error('Missing building bounds: '+p.id);
 const c=Math.cos(p.yaw),s=Math.sin(p.yaw),k=p.scale;
 let minX=Infinity,minZ=Infinity,maxX=-Infinity,maxZ=-Infinity;
 for(const leaf of def.leaves)for(const [x,y,z] of leaf.corners){
 const X=p.position[0]+k*(c*x+s*z),Z=p.position[2]+k*(-s*x+c*z);
 minX=Math.min(minX,X);maxX=Math.max(maxX,X);minZ=Math.min(minZ,Z);maxZ=Math.max(maxZ,Z);
 }
 if(![minX,minZ,maxX,maxZ].every(Number.isFinite))throw Error('Invalid building bounds: '+p.id);
 placements.set(p.id,p);bounds.set(p.id,[minX,minZ,maxX,maxZ]);spatial.upsert({id:p.id,boundsM:bounds.get(p.id)});
 for(let z=Math.floor(minZ/policy.size);z<=Math.floor(maxZ/policy.size);z++)for(let x=Math.floor(minX/policy.size);x<=Math.floor(maxX/policy.size);x++){
 const id=x+','+z;if(!chunks.has(id))chunks.set(id,new Set());chunks.get(id).add(p.id);
 }
 }
 return {chunks,placements,bounds,spatial};
}
export function buildingsForChunks(index,keys){
 // Preserve caller chunk priority; a large building is admitted at its earliest requested chunk.
 if(index.spatial){const ordered=new Set();for(const key of keys)for(const id of index.chunks.get(key)||[])ordered.add(id);return [...ordered].map(id=>index.placements.get(id));}
 const ids=new Set();for(const key of keys)for(const id of index.chunks.get(key)||[])ids.add(id);
 return [...ids].map(id=>index.placements.get(id));
}

 // One asynchronous mesh allocation at a time; stale results are disposed.
export function createNearBuildingStream(index,create,dispose,attach=()=>{}){
 const active=new Map(),wanted=new Set(),queue=createOptimizationRequestQueue({agingPerSecond:1,maxAgeBoost:10});let busy=false,closed=false;
 function refresh(){queue.retainOnly(wanted);queue.enqueueAll([...wanted].filter(id=>!active.has(id)).map((id,i)=>({key:id,priority:-i})));}
 return {
 update(keys){if(closed)return;wanted.clear();for(const p of buildingsForChunks(index,keys))if(selectChunkOptimizationLOD({near:true,previousId:active.has(p.id)?'near':null})==='near')wanted.add(p.id);for(const [id,mesh] of active)if(!wanted.has(id)){active.delete(id);dispose(mesh)}refresh()},
 async tick(maxConcurrent=1,frameBudget=null){if(closed)return false;refresh();const limit=Math.max(1,Math.min(2,maxConcurrent));const state=queue.stats();if(frameBudget&&(state.pending===0||state.running>=limit||!frameBudget.reserve({estimatedMs:1})))return false;const q=queue.take(1,limit)[0];if(!q)return false;busy=true;try{const mesh=await create(index.placements.get(q.key));const valid=queue.complete(q.key,q.token);if(closed||!valid||!wanted.has(q.key))dispose(mesh);else{try{attach(mesh);active.set(q.key,mesh)}catch(e){dispose(mesh);throw e}}return true}finally{queue.complete(q.key,q.token);busy=queue.stats().running>0}},
 close(){closed=true;wanted.clear();queue.retainOnly([]);for(const mesh of active.values())dispose(mesh);active.clear()},
 stats(){return {active:active.size,wanted:wanted.size,busy,closed,...queue.stats()}}
 };
}
