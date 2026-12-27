/** DEV2 object-centric reference graph: candidate-safe inventory and diagnostics. */
export function buildObjectGraph(registry, transfers, structures = {}) {
  const items = registry?.items ?? [];
  const files = transfers?.files ?? [];
  if (!Array.isArray(items) || !Array.isArray(files)) throw new TypeError('invalid registry/transfer schema');
  const nodes = new Map(), diagnostics = [];
  const add = (id, type, data) => {
    if (typeof id !== 'string' || !id) { diagnostics.push({code:'INVALID_ID',type,id}); return; }
    if (nodes.has(id)) diagnostics.push({code:'DUPLICATE_ID',id,type});
    else nodes.set(id,{id,type,data,refs:[]});
  };
  for (const item of items) add(item.id,'object',item);
  const fileIds = new Set();
  for (const file of files) {
    if (fileIds.has(file.id)) diagnostics.push({code:'DUPLICATE_FILE_ID',id:file.id});
    fileIds.add(file.id);
    if (!nodes.has(file.assetId)) diagnostics.push({code:'ORPHAN_ASSET_TRANSFER',id:file.id,assetId:file.assetId});
    else nodes.get(file.assetId).refs.push({role:file.role,id:file.id,path:file.path});
  }
  for (const [objectId,structure] of Object.entries(structures)) {
    const node=nodes.get(objectId);
    if (!node) {diagnostics.push({code:'ORPHAN_STRUCTURE',objectId});continue;}
    node.structure=structure;
    if (structure.objectId && structure.objectId!==objectId) diagnostics.push({code:'STRUCTURE_ID_MISMATCH',objectId,actual:structure.objectId});
    const parts=new Set((structure.parts??[]).map(x=>x.id));
    const assemblies=new Map((structure.assemblies??[]).map(x=>[x.id,x]));
    const visiting=new Set(), visited=new Set();
    const walk=id=>{
      if(visiting.has(id)){diagnostics.push({code:'ASSY_CYCLE',objectId,id});return;}
      if(visited.has(id))return;
      const a=assemblies.get(id);
      if(!a){diagnostics.push({code:'MISSING_ASSY',objectId,id});return;}
      visiting.add(id);
      for(const c of a.children??[]){
        if(c.kind==='ASSY')walk(c.refId);
        else if(c.kind==='PART'){if(!parts.has(c.refId))diagnostics.push({code:'MISSING_PART',objectId,id:c.refId});}
        else diagnostics.push({code:'UNKNOWN_CHILD_KIND',objectId,id:c.instanceId});
      }
      visiting.delete(id);visited.add(id);
    };
    if(structure.rootAssemblyId)walk(structure.rootAssemblyId);
  }
  for(const node of nodes.values()) {
    const d=node.data;
    node.bindings={
      model:{candidate:d.candidateModel??null,activeRevision:d.activeRevision??null,candidateRevision:d.candidateRevision??null},
      material:{viewerMaterialId:d.viewerMaterialId??null},
      physics:d.physics??null,collision:d.collision??null,
      profiles:d.profileRefs??{},
      animation:{profile:d.profileRefs?.animation??null},
      audio:{profile:d.profileRefs?.audio??null},
      environment:{profile:d.profileRefs?.environment??null},
      optimization:{profile:d.profileRefs?.optimization??null},
      placement:{dimensions:d.dimensions??null},
      action:{bindings:d.actionBindings??null}
    };
    if(node.structure)node.bindings.structure={rootAssemblyId:node.structure.rootAssemblyId??null,parts:node.structure.parts?.length??0,assemblies:node.structure.assemblies?.length??0};
  }
  return {nodes,diagnostics,resolve(id,{allowCandidate=false}={}){
    const node=nodes.get(id);
    if(!node)return {ok:false,diagnostics:[{code:'OBJECT_NOT_FOUND',id}]};
    const approved=!['deleted','retired','disabled'].includes(node.data.status)&&node.data.active!==false;
    const errors=diagnostics.filter(d=>d.objectId===id||d.assetId===id||d.id===id);
    // Inactive candidates may be inspected in the individual GLB viewer only.
    // This never grants placement approval: mapPreviewObjects checks active and qualityReview.
    const candidatePreview=allowCandidate&&node.data.status==='candidate'&&node.data.viewerEnabled===true&&!['deleted','retired','disabled'].includes(node.data.status);
    if(!approved&&!candidatePreview)errors.push({code:'INACTIVE_OR_REMOVED',id});
    return {ok:errors.length===0,object:node,diagnostics:errors,previewOnly:!approved};
  }};
}

/** Map editor/preview resolution, separate from approved gameplay runtime.
 * Active/inactive/deleted state is resolved from the live central registry.
 */
export function isPhotorealisticApproved(row) {
 const q=row?.qualityReview;
 return q?.photorealistic===true && q?.geometry===true && q?.pbrMaterials===true && q?.seams===true && q?.mobilePerformance===true && typeof q?.evidence==='string' && q.evidence.trim().length>0;
}

export function mapPreviewObjects(registry) {
 const graph=buildObjectGraph(registry,{files:[]});
 const blocked=new Set(['retired','deleted','disabled']);
 const clean=(path,extensions)=> {
  if(typeof path!=='string')return null;
  path=path.replace(/^dev2-modules\/objects\//,'');
  return /^[A-Za-z0-9_./-]+$/.test(path)&&!path.startsWith('/')&&!path.split('/').includes('..')&&extensions.some(ext=>path.endsWith(ext))?path:null;
 };
 return new Map((registry.items||[]).flatMap(row=>{
  const temporary=row.temporaryApproval===true && row.status==='candidate';
  if(!row?.id||blocked.has(row.status)||(!temporary&&(row.active===false||row.status==='candidate'||((row.categoryId==='map_tile'||row.categoryId==='map_assembly')&&row.approved!==true)||row.approved===false))||(!temporary&&!graph.resolve(row.id,{allowCandidate:false}).ok))return [];
  // Fail closed: only individually reviewed photorealistic map tiles may enter 2D or 3D placement.
  // Registry entries remain visible in the object list and standalone GLB viewer for review.
  if(row.categoryId==='map_tile'&&!temporary&&!isPhotorealisticApproved(row))return [];
  if(row.categoryId==='map_assembly'&&!temporary&&!(row.mapAssembly?.parts||[]).every(p=>registry.items.some(child=>child.id===p.assetId&&isPhotorealisticApproved(child))))return [];
  const model=clean(row.categoryId==='map_tile'?(row.surface?.repoPath||row.candidateModel):(row.surface?.repoPath||row.activeModel||row.candidateModel),['.glb']);
  if(!model){
   if(row.categoryId!=='map_assembly'||!Array.isArray(row.mapAssembly?.parts)||!row.mapAssembly.parts.length)return [];
   const valid=row.mapAssembly.parts.every(p=>registry.items.some(child=>child.id===p.assetId&&child.categoryId==='map_tile'&&child.active!==false&&!blocked.has(child.status)&&clean(child.surface?.repoPath||child.candidateModel,['.glb'])));
   return valid?[[row.id,{...row,model:null,previewTexture:null}]]:[];
  }
  if(row.categoryId==='map_tile'&&!model)return [];
  return [[row.id,{...row,temporaryApproval:temporary,model,previewTexture:clean(row.texture?.repoPath,['.webp','.png','.jpg','.jpeg'])}]];
 }));
}
