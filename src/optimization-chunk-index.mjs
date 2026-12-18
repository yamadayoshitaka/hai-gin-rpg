// World-space XZ index. Bounds are absolute metres, not local model coordinates.
export function createOptimizationChunkIndex(chunkSizeM){
 if(!Number.isFinite(chunkSizeM)||chunkSizeM<=0)throw new RangeError('Invalid chunk size');
 const chunks=new Map(),placements=new Map();
 const cell=v=>Math.floor(v/chunkSizeM),key=(x,z)=>x+','+z;
 function keysFor(b){
  if(!Array.isArray(b)||b.length!==4||!b.every(Number.isFinite)||b[0]>b[2]||b[1]>b[3])throw new TypeError('Invalid XZ bounds');
  const keys=[];for(let z=cell(b[1]);z<=cell(b[3]);z++)for(let x=cell(b[0]);x<=cell(b[2]);x++)keys.push(key(x,z));return keys;
 }
 function remove(id){const old=placements.get(id);if(!old)return false;for(const k of old.keys){const set=chunks.get(k);set.delete(id);if(!set.size)chunks.delete(k);}placements.delete(id);return true;}
 return Object.freeze({
  upsert(p){if(!p||typeof p.id!=='string'||!p.id)throw new TypeError('Missing placement id');const keys=keysFor(p.boundsM);const value=Object.freeze({...p,boundsM:Object.freeze([...p.boundsM])});remove(p.id);placements.set(p.id,{value,keys});for(const k of keys){if(!chunks.has(k))chunks.set(k,new Set());chunks.get(k).add(p.id);}return value;},
  remove,
  query(boundsM){const ids=new Set();for(const k of keysFor(boundsM))for(const id of chunks.get(k)||[])ids.add(id);return [...ids].map(id=>placements.get(id).value).filter(p=>p.boundsM[0]<=boundsM[2]&&p.boundsM[2]>=boundsM[0]&&p.boundsM[1]<=boundsM[3]&&p.boundsM[3]>=boundsM[1]);},
  queryChunks(keys){const ids=new Set();for(const k of keys)for(const id of chunks.get(k)||[])ids.add(id);return [...ids].map(id=>placements.get(id).value);},
  get(id){return placements.get(id)?.value;},
  clear(){chunks.clear();placements.clear();},
  stats(){return {chunks:chunks.size,placements:placements.size};}
 });
}
