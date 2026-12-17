// Resource lifecycle for visual-only placement templates; host owns collision, damage and control UI.
export function createVisualStream({load,instantiate,remove,dispose,maxConcurrent=2,onError=console.warn}){
 const cache=new Map(),active=new Map(),retry=new Map();let wanted=new Map(),closed=false,inflight=0;
 function detach(key){const a=active.get(key);if(!a)return;active.delete(key);remove(a.node);a.resource.refs--}
 function sweep(){const keep=new Set([...wanted.values()].map(x=>x.url));for(const [url,r] of cache)if(!r.pending&&!r.refs&&!keep.has(url)){cache.delete(url);dispose(r.template)}}
 function pump(){
  if(closed)return;
  for(const [key,d] of wanted){const old=active.get(key);if(old?.url===d.url)continue;let r=cache.get(d.url);
   if(r?.template){try{const node=instantiate(r.template,d.p,d);detach(key);active.set(key,{node,url:d.url,resource:r});r.refs++}catch(e){onError(e)}continue}
   if(r||inflight>=maxConcurrent||Date.now()<(retry.get(d.url)??0))continue;
   r={pending:true,refs:0};cache.set(d.url,r);inflight++;
   Promise.resolve().then(()=>load(d)).then(template=>{if(closed){dispose(template);return}r.template=template;r.pending=false;retry.delete(d.url)}).catch(e=>{cache.delete(d.url);retry.set(d.url,Date.now()+15000);onError(e)}).finally(()=>{inflight--;if(!closed){pump();sweep()}});
  }sweep();
 }
 return {update(next){if(closed)return;wanted=next;for(const key of active.keys())if(!wanted.has(key))detach(key);pump()},stats(){return {active:active.size,templates:cache.size,inflight}},close(){if(closed)return;closed=true;for(const k of active.keys())detach(k);for(const r of cache.values())if(r.template)dispose(r.template);cache.clear();wanted.clear()}};
}
