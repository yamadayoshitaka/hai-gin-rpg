export function createActionStateStore(){
 const states=new Map();
 const copy=v=>structuredClone(v);
 return {
  register(id,initial){
   if(!id||states.has(id))throw Error('Invalid or duplicate instance');
   states.set(id,{revision:0,state:copy(initial)});
  },
  read(id){const v=states.get(id);return v?copy(v):null;},
  commit(id,expectedRevision,outcome){
   const v=states.get(id);
   if(!v||v.revision!==expectedRevision||outcome?.ok!==true)return {ok:false,reason:'staleOrFailed'};
   if(!outcome.statePatch||typeof outcome.statePatch!=='object'||Array.isArray(outcome.statePatch))return {ok:false,reason:'missingAuthoritativeState'};
   const next={revision:v.revision+1,state:{...v.state,...copy(outcome.statePatch)}};
   states.set(id,next);return {ok:true,...copy(next)};
  },
  snapshot(){return [...states].map(([instanceId,v])=>({instanceId,...copy(v)}));},
  remove(id){return states.delete(id);}
 };
}
