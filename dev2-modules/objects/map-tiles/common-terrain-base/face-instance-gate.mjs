// DEV2 read-only terrain instance gate. Formal approval and verified active GLB are mandatory.
const SAFE=/^(?:map-tiles\/(?:glb|photo-candidates|temporary-glb|common-terrain-base)|generated|unified\/engine\/candidates)\/[A-Za-z0-9_/-]+\.glb$/;
const cleanPath=value=>typeof value==='string'&&value.startsWith('dev2-modules/objects/')?value.slice('dev2-modules/objects/'.length):value;
export function resolveApprovedFaceInstances(instances,registry){
 if(!Array.isArray(instances)||!Array.isArray(registry?.items))throw Error('invalid instance/registry');
 const byId=new Map(registry.items.map(item=>[item.id,item]));
 return instances.map(instance=>{
  const asset=byId.get(instance.assetId);
  // The object registry's published/active model field is activeModel, not model.
  // Never fall back to candidateModel or candidateLodModels for placement.
  const path=cleanPath(asset?.activeModel??asset?.model??asset?.modelPath??asset?.glbPath??null);
  const approved=asset?.approved===true&&asset?.photorealApproved===true&&asset?.active===true&&asset?.placementReady===true&&asset?.temporaryApproval!==true&&asset?.status==='approved'&&asset?.modelAvailability==='verified';
  const safe=typeof path==='string'&&SAFE.test(path)&&!path.includes('..');
  return {...instance,renderable:Boolean(approved&&safe),modelPath:approved&&safe?path:null,reason:!asset?'asset not registered':!approved?'asset not formally approved':!safe?'approved asset lacks safe verified active GLB path':null};
 });
}
