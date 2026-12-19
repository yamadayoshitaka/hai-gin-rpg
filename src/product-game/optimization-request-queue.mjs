// Pure request scheduling; no renderer or GPU dependencies.
export function createOptimizationRequestQueue({now=Date.now,agingPerSecond=0,maxAgeBoost=100}={}){
 if(!Number.isFinite(agingPerSecond)||agingPerSecond<0||!Number.isFinite(maxAgeBoost)||maxAgeBoost<0)throw new RangeError('Invalid request aging policy');
 const pending=new Map(),running=new Map();let sequence=0;
 function validate(q){if(!q||typeof q.key!=='string'||!q.key||!Number.isFinite(q.priority))throw new TypeError('Invalid optimization request');}
 return Object.freeze({
 enqueueAll(requests){
  const batch=Array.from(requests);batch.forEach(validate);
  for(const q of batch){if(running.has(q.key))continue;const old=pending.get(q.key);pending.set(q.key,{...q,sequence:old?.sequence??sequence++,queuedAt:old?.queuedAt??now()});}
 },
 retainOnly(keys){const wanted=new Set(keys);for(const key of pending.keys())if(!wanted.has(key))pending.delete(key);for(const [key,r] of running)if(!wanted.has(key))r.cancelled=true;},
 take(maxStarts,maxConcurrent){
  if(!Number.isInteger(maxStarts)||maxStarts<0||!Number.isInteger(maxConcurrent)||maxConcurrent<0)throw new RangeError('Invalid dispatch budget');
  const count=Math.max(0,Math.min(maxStarts,maxConcurrent-running.size));
  const at=now();const score=q=>q.priority+Math.min(maxAgeBoost,Math.max(0,at-q.queuedAt)*agingPerSecond/1000);
  const next=[...pending.values()].sort((a,b)=>score(b)-score(a)||a.sequence-b.sequence).slice(0,count);
  return next.map(q=>{pending.delete(q.key);const token=++sequence;running.set(q.key,{token,cancelled:false});return {...q,token};});
 },
 complete(key,token){const r=running.get(key);if(!r||r.token!==token)return false;running.delete(key);return !r.cancelled;},
 stats(){return {pending:pending.size,running:running.size};}
 });
}
