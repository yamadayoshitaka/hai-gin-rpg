/** Convert older flat parts schemas to a non-destructive candidate PART/ASSY view. */
export function normalizeObjectStructure(source, expectedObjectId) {
  if(!source || typeof source!=='object') throw new TypeError('structure required');
  const objectId=source.objectId??source.assetId;
  if(objectId!==expectedObjectId) throw new Error('structure identity mismatch');
  if(Array.isArray(source.assemblies)&&source.rootAssemblyId)
    return {structure:source,sourceSchema:'part-assy',converted:false};
  if(!Array.isArray(source.parts)||!source.assemblyId)
    return {structure:null,sourceSchema:'unsupported',converted:false,diagnostics:[{code:'UNSUPPORTED_STRUCTURE_SCHEMA',objectId}]};
  const parts=source.parts.map(p=>({
    id:p.id,materialId:p.materialId,size:p.size??p.sizeM,
    provenance:'legacy',source:'legacy-flat-parts',machining:{shape:p.shape??null}
  }));
  const children=source.parts.map((p,i)=>({
    instanceId:'legacy_'+i,kind:'PART',refId:p.id,
    position:p.centerM??[0,0,0],rotation:p.rotationDeg??[0,0,0],
    scale:[1,1,1],transformProvenance:'legacy'
  }));
  return {structure:{
    schemaVersion:1,objectId,status:'candidate',review_required:true,
    rootAssemblyId:source.assemblyId,parts,
    assemblies:[{id:source.assemblyId,children}],
    sourceSchema:'legacy-flat-parts',reviewRequired:true
  },sourceSchema:'legacy-flat-parts',converted:true};
}
