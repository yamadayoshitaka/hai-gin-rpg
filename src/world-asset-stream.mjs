// Resource lifecycle for visual-only placement templates; host owns collision, damage and control UI.
import {createOptimizationCache} from './optimization-cache.mjs';
export function createVisualStream({load,instantiate,remove,dispose,maxConcurrent=2,onError=console.warn,estimateBytes=()=>0}){
 const cache=createOptimizationCache({maxEntries:0,dispose});
 const ready=new Map(),pending=new Set(),active=new Map(),retry=new Map();let wanted=new Map(),closed=false,inflight=0;
 function detach(key){const a=active.get(key);if(!a)return;active.delete(key);try{remove(a.node)}finally{a.lease.release()}}
 function sweep(){const keep=new Set([...wanted.values()].map(x=>x.url));for(const [url,lease] of ready)if(!keep.has(url)){ready.delete(url);lease.release()}}
 function pump(){
  if(closed)return;
  for(const [key,d] of wanted){const old=active.get(key);if(old?.url===d.url)continue;
   if(ready.has(d.url)){
    let lease;
    try{lease=cache.acquireSync(d.url,()=>{throw Error('Missing retained template')});const node=instantiate(lease.value,d.p,d);detach(key);active.set(key,{node,url:d.url,lease});}
    catch(e){lease?.release();onError(e)}continue;
   }
   if(pending.has(d.url)||inflight>=maxConcurrent||Date.now()<(retry.get(d.url)??0))continue;
   pending.add(d.url);inflight++;
   cache.acquire(d.url,async()=>{const value=await load(d);let bytes;try{bytes=estimateBytes(value)}catch(e){dispose(value);throw e}return {value,bytes}}).then(lease=>{if(closed){lease.release();return}ready.set(d.url,lease);retry.delete(d.url)}).catch(e=>{if(!closed){retry.set(d.url,Date.now()+15000);onError(e)}}).finally(()=>{pending.delete(d.url);inflight--;if(!closed){pump();sweep()}});
  }sweep();
 }
 return {update(next){if(closed)return;wanted=next;for(const key of active.keys())if(!wanted.has(key))detach(key);pump()},stats(){return {active:active.size,templates:cache.stats().entries,inflight}},close(){if(closed)return;closed=true;for(const k of active.keys())detach(k);for(const lease of ready.values())lease.release();ready.clear();cache.dispose();wanted=new Map()}};
}
