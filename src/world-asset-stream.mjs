// Resource lifecycle for visual-only placement templates; host owns collision, damage and control UI.
import {createOptimizationCache} from './optimization-cache.mjs';
import {createOptimizationFrameBudget} from './optimization-frame-budget.mjs';
import {PIXEL8A} from './world-asset-budget.mjs';
// Use existing variant metadata; unknown sizes remain explicitly unmeasured.
function defaultEstimateBytes(value,descriptor){return Number.isFinite(descriptor.bytes)&&descriptor.bytes>=0?descriptor.bytes:null;}
export function createVisualStream({load,instantiate,remove,dispose,maxConcurrent=2,onError=console.warn,estimateBytes=defaultEstimateBytes,maxBytes=PIXEL8A.bytes,frameBudget=null,estimateWork=()=>({})}){
 const cache=createOptimizationCache({maxEntries:0,maxBytes,dispose});
 const unknown=new Set();
 const ready=new Map(),pending=new Set(),active=new Map(),retry=new Map();let wanted=new Map(),closed=false,inflight=0,frame=null;
 const scheduler=frameBudget===true?createOptimizationFrameBudget({maxResidentBytes:maxBytes}):frameBudget;
 const pendingBytes=new Map();
 function knownBytes(d){return Number.isSafeInteger(d.bytes)&&d.bytes>=0?d.bytes:0;}
 function reserve(kind,d){if(!scheduler)return true;if(!frame)return false;const estimate=estimateWork(kind,d);return frame.reserve({...estimate,residentIncreaseBytes:estimate.residentIncreaseBytes??(kind==='load'?knownBytes(d):0)});}
 function pruneUnknown(url){if(!ready.has(url)&&!pending.has(url)&&![...active.values()].some(a=>a.url===url))unknown.delete(url);}
 function detach(key){const a=active.get(key);if(!a)return;active.delete(key);try{remove(a.node)}finally{a.lease.release();pruneUnknown(a.url)}}
 function sweep(){const keep=new Set([...wanted.values()].map(x=>x.url));for(const [url,lease] of ready)if(!keep.has(url)){ready.delete(url);lease.release();pruneUnknown(url)}}
 function pump(){
  if(closed)return;
  for(const [key,d] of wanted){const old=active.get(key);if(old?.url===d.url)continue;
   if(ready.has(d.url)){
    if(!reserve('instantiate',d))continue;
    let lease;
    try{lease=cache.acquireSync(d.url,()=>{throw Error('Missing retained template')});const node=instantiate(lease.value,d.p,d);detach(key);active.set(key,{node,url:d.url,lease});}
    catch(e){lease?.release();onError(e)}continue;
   }
   if(pending.has(d.url)||inflight>=maxConcurrent||Date.now()<(retry.get(d.url)??0))continue;
   if(!reserve('load',d))continue;
   pending.add(d.url);pendingBytes.set(d.url,knownBytes(d));inflight++;
   cache.acquire(d.url,async()=>{const value=await load(d);let bytes;try{bytes=estimateBytes(value,d);if(bytes==null){unknown.add(d.url);bytes=0}else{unknown.delete(d.url)}}catch(e){dispose(value);throw e}return {value,bytes}}).then(lease=>{if(closed){lease.release();unknown.delete(d.url);return}ready.set(d.url,lease);retry.delete(d.url)}).catch(e=>{if(!closed){retry.set(d.url,Date.now()+15000);onError(e)}}).finally(()=>{pending.delete(d.url);pendingBytes.delete(d.url);pruneUnknown(d.url);inflight--;if(!closed){if(!scheduler)pump();sweep()}});
  }sweep();
 }
 return {tick(measurement){if(closed)return;if(scheduler)frame=scheduler.beginFrame({...measurement,residentBytes:measurement.residentBytes??(cache.stats().bytes+[...pendingBytes.values()].reduce((a,b)=>a+b,0))});try{pump()}finally{frame=null}},update(next){if(closed)return;wanted=next;for(const key of active.keys())if(!wanted.has(key))detach(key);if(!scheduler)pump();else sweep()},stats(){return {active:active.size,templates:cache.stats().entries,inflight,bytes:cache.stats().bytes,maxBytes,overBudget:cache.stats().bytes>maxBytes,unknownSizes:[...new Set([...ready.keys(),...Array.from(active.values(),a=>a.url)])].filter(url=>unknown.has(url)).length}},close(){if(closed)return;closed=true;for(const k of active.keys())detach(k);for(const lease of ready.values())lease.release();ready.clear();unknown.clear();retry.clear();pendingBytes.clear();cache.dispose();wanted=new Map()}};
}
