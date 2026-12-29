// DEV2 provisional placement ONLY. Formal quality gate is intentionally unchanged.
import {resolveApprovedFaceInstances} from './face-instance-gate.mjs';
const BLOCKED=new Set(['deleted','disabled','retired','rejected']);
const SAFE=/^(?:map-tiles\/(?:glb|photo-candidates|temporary-glb|common-terrain-base|common-terrain-candidates)|generated|unified\/engine\/candidates)\/[A-Za-z0-9_/-]+\.glb$/;
function safePath(value){
 if(typeof value!=='string')return null;
 const path=value.replace(/^dev2-modules\/objects\//,'');
 return SAFE.test(path)&&!path.includes('..')&&!path.includes('//')?path:null;
}
export function resolveProvisionalFaceInstances(instances,registry){
 if(!Array.isArray(instances)||!Array.isArray(registry?.items))throw Error('invalid instance/registry');
 const byId=new Map();
 for(const row of registry.items){if(!row?.id||byId.has(row.id))throw Error('invalid or duplicate registry ID');byId.set(row.id,row);}
 return instances.map(instance=>{
  const row=byId.get(instance.assetId);
  const denied=reason=>({...instance,placeable2D:false,renderable:false,modelPath:null,approval:'none',reason});
  if(!row||BLOCKED.has(row.status))return denied('unregistered or withdrawn');
  const formal=resolveApprovedFaceInstances([instance],registry)[0];
  if(formal.renderable)return {...formal,placeable2D:true,approval:'formal'};
  if(row.status!=='candidate'||row.temporaryApproval!==true||row.placementReady!==true)return denied('not explicitly provisionally approved');
  // Candidate path is a load request, NOT proof of a real or successfully loaded GLB.
  const modelPath=safePath(row.candidateModel??row.activeModel??row.surface?.repoPath??row.lodModels?.near?.repoPath);
  return {...instance,placeable2D:true,renderable:false,modelPath,approval:'provisional',reason:modelPath?'GLB load required':'2D placeholder only: no safe GLB path'};
 });
}
export const PROVISIONAL_SAVE_KEY='dev2.erindor.face-placement.v1';
