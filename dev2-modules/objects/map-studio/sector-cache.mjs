// Bounded asynchronous cache for the current sector and its eight neighbours.
export function createSectorCache(sectors,load,{dispose=()=>{}}={}){
 const ids=new Map(sectors.map(s=>[s.id,s]));
 const coords=new Map(sectors.map(s=>[s.x+','+s.z,s]));
 const entries=new Map();
 let wanted=new Set(),closed=false;
 function neighbors(id){
  const s=ids.get(id);if(!s)throw Error('unknown sector');
  const result=[s];
  for(let dz=-1;dz<=1;dz++)for(let dx=-1;dx<=1;dx++){
   if(!dx&&!dz)continue;
   const n=coords.get((s.x+dx)+','+(s.z+dz));if(n)result.push(n);
  }
  return result;
 }
 function evict(id,e){
  entries.delete(id);e.controller.abort();
  if(e.ready)dispose(e.value);
 }
 function ensure(s){
  if(entries.has(s.id))return entries.get(s.id).promise;
  const e={controller:new AbortController(),ready:false};
  entries.set(s.id,e);
  e.promise=Promise.resolve().then(()=>load(s,{signal:e.controller.signal})).then(value=>{
   if(entries.get(s.id)!==e){dispose(value);throw Error('sector load superseded');}
   e.value=value;e.ready=true;return value;
  }).catch(error=>{if(entries.get(s.id)===e)entries.delete(s.id);throw error;});
  return e.promise;
 }
 function focus(id){
  if(closed)throw Error('cache closed');
  const list=neighbors(id);wanted=new Set(list.map(s=>s.id));
  for(const [key,e] of entries)if(!wanted.has(key))evict(key,e);
  const pending=list.map(ensure);
  const settled=Promise.allSettled(pending);
  return {current:pending[0],settled};
 }
 return {neighbors,focus,get:id=>entries.get(id)?.value,has:id=>entries.get(id)?.ready===true,
  size:()=>entries.size,close(){closed=true;wanted.clear();for(const [id,e] of entries)evict(id,e);}};
}
