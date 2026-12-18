import {planOptimization} from './optimization-planner.mjs';
import {createOptimizationRequestQueue} from './optimization-request-queue.mjs';
export function createOptimizationEngine(adapter){
 const active=new Map(),queue=createOptimizationRequestQueue();
 let desired=new Map(),closed=false;
 function requestKey(q){return JSON.stringify([q.key,q.lodId,q.placement.revision??null]);}
 function update(frame){
  if(closed)throw new Error('Engine closed');
  const plan=planOptimization({...frame,active});
  desired=new Map(plan.requests.map(q=>[q.key,requestKey(q)]));
  queue.retainOnly(desired.values());
  queue.enqueueAll(plan.requests.map(q=>({...q,placementKey:q.key,key:requestKey(q)})));
  for(const key of plan.release){const old=active.get(key);adapter.detach(old.resource);active.delete(key);adapter.release(old.resource);}
  return plan.requests.length;
 }
 async function tick({maxStarts,maxConcurrent}){
  if(closed)return [];
  return Promise.allSettled(queue.take(maxStarts,maxConcurrent).map(async q=>{
   let resource;
   try{resource=await adapter.prepare(q);}
   catch(e){queue.complete(q.key,q.token);throw e;}
   const valid=queue.complete(q.key,q.token);
   if(!valid||closed||desired.get(q.placementKey)!==q.key){adapter.release(resource);return;}
   const old=active.get(q.placementKey);
   try{adapter.attach(resource);}catch(e){adapter.release(resource);throw e;}
   active.set(q.placementKey,{resource,lodId:q.lodId,revision:q.placement.revision});
   if(old){adapter.detach(old.resource);adapter.release(old.resource);}
  }));
 }
 return Object.freeze({update,tick,stats(){return {...queue.stats(),active:active.size};},dispose(){closed=true;desired.clear();queue.retainOnly([]);for(const old of active.values()){adapter.detach(old.resource);adapter.release(old.resource);}active.clear();}});
}
