// Pure migration; semantic IDs are never runtime asset references.
export function createTerrainMigration(requirements,registry){
 const items=new Map(registry.items.map(x=>[x.id,x]));
 const resolve=id=>{const a=items.get(id);return a?.placementReady===true&&(a.temporaryApproval===true||a.approved===true)?id:null};
 const baseId=resolve('COMMON_TERRAIN_LAYERED_V1');
 return function migrate(cell){
  const req=requirements.requirements[cell.tileId];
  if(!req)throw Error('Unknown terrain semantic: '+cell.tileId);
  const assetId=resolve(req.plannedAssetId);
  const surface=req.kind==='pbr_surface';
  return {...cell,semanticId:cell.tileId,tileId:baseId,plannedAssetId:req.plannedAssetId,
   faces:{top:surface?assetId:null,bottom:null,north:null,south:null,east:null,west:null},
   assemblies:!surface&&assetId?[{kind:req.kind,assetId}]:[],
   missing:[...(!baseId?['COMMON_TERRAIN_LAYERED_V1']:[]),...(!assetId?[req.plannedAssetId]:[])],
   complete:false};
 };
}
