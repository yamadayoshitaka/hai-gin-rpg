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
