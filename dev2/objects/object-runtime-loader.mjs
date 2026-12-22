import {resolveRuntimeModel} from './object-runtime-gate.mjs';

/** Game-only entry point. Never fall back to candidate/legacy model assets. */
export async function loadApprovedRuntimeObject({registry,transfers,objectId,baseUrl,loadModel}){
 if(typeof loadModel!=='function')throw new TypeError('loadModel callback required');
 const resolved=resolveRuntimeModel(registry,transfers,objectId);
 if(!resolved.ok)return {...resolved,loaded:false};
 const base=new URL(baseUrl);
 if(!['https:','http:'].includes(base.protocol))throw new TypeError('HTTP(S) base URL required');
 const url=new URL(resolved.path,base);
 if(url.origin!==base.origin||!url.pathname.startsWith(base.pathname.endsWith('/')?base.pathname:base.pathname+'/'))
  return {ok:false,loaded:false,objectId,diagnostics:[{code:'RUNTIME_MODEL_URL_OUTSIDE_BASE',objectId}]};
 const model=await loadModel(url.href,{objectId,revision:resolved.revision,sha256:resolved.sha256,bindings:resolved.bindings});
 return {...resolved,loaded:true,url:url.href,model};
}
