// Semantic labels are never runtime IDs. Surface-only assets need no standalone GLB.
import {resolveProvisionalFaceInstances} from '../map-tiles/common-terrain-base/provisional-face-placement.mjs';
import {FACES} from '../map-tiles/common-terrain-base/face-layer-runtime.mjs';
const SAFE=/^map-tiles\/terrain-pbr\/[A-Za-z0-9_/-]+\.(?:png|webp)$/;
export function resolveProvisionalSurface(id,registry){
 const row=registry.items.find(a=>a.id===id);
 if(!row||row.categoryId!=='map_tile'||row.assetType!=='pbr_surface'||row.placementReady!==true)return null;
 const approved=row.status==='approved'&&row.approved===true&&row.photorealApproved===true&&row.active===true;
 const provisional=row.status==='candidate'&&row.temporaryApproval===true;
 if(!approved&&!provisional)return null;
 const maps=row.pbrMaps;if(!maps||!['baseColor','normal','roughness'].every(k=>typeof maps[k]==='string'&&SAFE.test(maps[k])&&!maps[k].includes('..')))return null;
 return {assetId:id,maps,approval:approved?'formal':'provisional'};
}
export function createTerrainMigration(requirements,registry){
 const base=resolveProvisionalFaceInstances([{assetId:'COMMON_TERRAIN_LAYERED_V1'}],registry)[0];
 const baseId=base.placeable2D&&base.modelPath?base.assetId:null;
 const cliffId=requirements.requirements.P1_CLIFF_SLOPE_V1?.plannedAssetId;
 const soilId=requirements.requirements.P1_GRASS_SOIL_V1?.plannedAssetId;
 return function migrate(cell){
  const req=requirements.requirements[cell.tileId],ground=requirements.requirements[cell.baseTileId??cell.tileId];
  if(!req||!ground)throw Error('Unknown terrain semantic: '+cell.tileId);
  const surfaceId=req.kind==='pbr_surface'?req.plannedAssetId:req.kind==='water'?req.bedAssetId:ground.plannedAssetId;
  const top=resolveProvisionalSurface(surfaceId,registry),cliff=resolveProvisionalSurface(cliffId,registry),bottom=resolveProvisionalSurface(soilId,registry);
  const overlay=req.kind!=='pbr_surface'?resolveProvisionalFaceInstances([{assetId:req.plannedAssetId}],registry)[0]:null;
  const overlayReady=overlay?.placeable2D&&overlay?.modelPath;
  const missing=[...(!baseId?['COMMON_TERRAIN_LAYERED_V1']:[]),...(!top?[surfaceId??req.plannedAssetId]:[]),...(!cliff&&cliffId?[cliffId]:[]),...(!bottom&&soilId?[soilId]:[]),...(overlay&&!overlayReady?[req.plannedAssetId]:[])];
  const faces=Object.fromEntries(FACES.map(f=>[f,(f==='top'?top:f==='bottom'?bottom:cliff)?.assetId??null]));
  return {semanticId:cell.tileId,baseSemanticId:cell.baseTileId??cell.tileId,tileId:baseId,faces,topSurface:top,assemblies:overlayReady?[{kind:req.kind,assetId:overlay.assetId}]:[],missing:[...new Set(missing)],complete:missing.length===0};
 };
}
