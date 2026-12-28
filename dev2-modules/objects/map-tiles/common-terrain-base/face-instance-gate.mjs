// Read-only DEV2 terrain instance gate. Candidates and temporary approvals never pass.
const PATH=/^(?:map-tiles\/(?:glb|photo-candidates|temporary-glb|common-terrain-base)|generated|unified\/engine\/candidates)\/[A-Za-z0-9_/-]+\.glb$/;
export function resolveApprovedFaceInstances(instances,registry){
 if(!Array.isArray(instances)||!Array.isArray(registry?.items))throw Error('invalid instance/registry');
 const byId=new Map(registry.items.map(item=>[item.id,item]));
 return instances.map(instance=>{
  const asset=byId.get(instance.assetId);
  const path=asset?.model||asset?.modelPath||asset?.glbPath||null;
  const approved=asset?.approved===true&&asset?.photorealApproved===true&&asset?.active===true&&asset?.placementReady===true&&asset?.status!=='candidate'&&asset?.modelAvailability==='verified';
  const safe=typeof path==='string'&&PATH.test(path)&&!path.includes('..');
  return {...instance,renderable:Boolean(approved&&safe),modelPath:approved&&safe?path:null,reason:!asset?'asset not registered':!approved?'asset not formally approved':!safe?'approved asset lacks safe verified GLB path':null};
 });
}
