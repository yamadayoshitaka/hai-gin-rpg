import {buildObjectGraph} from './object-graph.mjs';

// Game/runtime only: candidate previews must never enter this loader.
export function resolveRuntimeModel(registry,transfers,objectId){
  const graph=buildObjectGraph(registry,transfers);
  const result=graph.resolve(objectId);
  if(!result.ok)return {ok:false,objectId,diagnostics:result.diagnostics};
  const row=result.object.data;
  const path=row.activeModel;
  if(typeof path!=='string'||!/^generated\/[A-Za-z0-9_/-]+\.glb$/.test(path)||path.includes('..'))
    return {ok:false,objectId,diagnostics:[{code:'APPROVED_MODEL_PATH_MISSING_OR_INVALID',objectId}]};
  if(path===row.candidateModel)
    return {ok:false,objectId,diagnostics:[{code:'CANDIDATE_MODEL_NOT_ALLOWED_IN_RUNTIME',objectId}]};
  if(typeof row.activeModelSha256!=='string'||!/^[0-9a-f]{64}$/.test(row.activeModelSha256))
    return {ok:false,objectId,diagnostics:[{code:'APPROVED_MODEL_DIGEST_MISSING_OR_INVALID',objectId}]};
  return {ok:true,objectId,revision:row.activeRevision,path,sha256:row.activeModelSha256,bindings:result.object.bindings};
}
