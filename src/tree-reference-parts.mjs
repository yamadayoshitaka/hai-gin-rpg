// Assemble observed branch segments without inventing hidden branches.
export function assembleTreeParts(data){
 const parts=[],ids=new Map(),pending=[];
 const validPoint=p=>Array.isArray(p)&&p.length===3&&p.every(Number.isFinite);
 for(const b of data.branches||[]){
 if(!b.id||ids.has(b.id))throw Error('Duplicate or missing branch ID');
 if(!validPoint(b.start)||!validPoint(b.end)||!Number.isFinite(b.radius)||b.radius<=0||Math.hypot(...b.end.map((v,i)=>v-b.start[i]))===0)throw Error('Invalid branch geometry: '+b.id);
 const part={...b,type:b.parentId?'branch':'trunk',status:b.evidence&&b.kind==='measured'?'observed':'inferred'};ids.set(b.id,part);parts.push(part);
 }
 for(const p of parts){const seen=new Set([p.id]);let q=p;while(q.parentId){q=ids.get(q.parentId);if(!q)throw Error('Missing parent: '+p.id);if(seen.has(q.id))throw Error('Branch cycle');seen.add(q.id);}}
 for(const f of data.foliage||[]){if(!ids.has(f.parentId)||!validPoint(f.center)||!validPoint(f.size)||f.size.some(v=>v<=0))throw Error('Invalid foliage cluster');parts.push({...f,type:'foliage',status:f.evidence&&f.kind==='measured'?'observed':'inferred'});}
 if(!parts.some(p=>p.type==='trunk'))pending.push('trunk');
 if(!parts.some(p=>p.type==='branch'))pending.push('branches');
 if(!parts.some(p=>p.type==='foliage'))pending.push('foliage');
 return {parts,pending,status:'candidate'};
}
