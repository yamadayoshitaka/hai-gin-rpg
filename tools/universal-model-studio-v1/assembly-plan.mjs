import {matchParts,fitAnchor} from './part-match.mjs';
// Produces a candidate assembly plan, never modifies source masters.
export function planAssembly(targets,masters){
 const ids=new Set(targets.map(t=>t.id));if(ids.size!==targets.length)throw Error('duplicate target ID');
 const plans=[],unresolved=[];
 for(const t of targets){
 if(t.parentId!=null&&!ids.has(t.parentId))throw Error('missing parent '+t.id);
 const best=matchParts(t,masters,{limit:1})[0];
 if(!best){unresolved.push({id:t.id,reason:'no approved dimension match'});continue;}
 const master=masters.find(m=>m.id===best.masterId);
 const anchor=master.anchors?.find(a=>a.id===t.anchorId);
 if(!anchor||!t.targetAnchor){unresolved.push({id:t.id,reason:'missing corresponding anchor'});continue;}
 if(t.rotation?.some(v=>v!==0)){unresolved.push({id:t.id,reason:'rotation fitting not implemented'});continue;}
 plans.push({id:t.id,parentId:t.parentId??null,masterId:master.id,scale:best.scale,translation:fitAnchor(anchor.position,t.targetAnchor,best.scale),rotation:[0,0,0],unobserved:best.unobserved,status:'candidate'});
 }
 return {status:'candidate',plans,unresolved,reviewRequired:true,complete:unresolved.length===0};
}
