// DEV2 800-sector road draft: explicit local preview, never a committed canonical 2D save.
export const ROAD_DRAFT_VERSION=1;
export function validateRoadDraft(draft){
 if(!draft||draft.version!==ROAD_DRAFT_VERSION||!Array.isArray(draft.roads)||draft.roads.length>1000)throw Error('invalid road draft');
 const ids=new Set();
 for(const road of draft.roads){
  if(!road||typeof road!=='object'||Array.isArray(road)||typeof road.id!=='string'||!road.id.trim()||ids.has(road.id))throw Error('invalid road ID');
  ids.add(road.id);
  if(!Array.isArray(road.centerline)||road.centerline.length<2)throw Error('invalid road centerline');
  if(road.centerline.length>800)throw Error('road centerline exceeds limit');
  if(!Number.isFinite(road.widthM)||road.widthM<=0||road.widthM>40)throw Error('invalid road width');
  let previous=null,segments=0;
  for(const p of road.centerline){
   if(!p||typeof p!=='object'||Array.isArray(p)||!Number.isFinite(p.x)||!Number.isFinite(p.z)||p.x<0||p.x>40||p.z<0||p.z>20)throw Error('road point outside 800-sector grid');
   if(previous){const distance=Math.hypot(p.x-previous.x,p.z-previous.z);if(distance===0)throw Error('duplicate adjacent road points');segments+=distance;}
   previous=p;
  }
  if(!Number.isFinite(segments)||segments<=0)throw Error('invalid road length');
  if(segments>1000)throw Error('road draft exceeds safe world-length limit');
  if(road.status==='formal'||road.status==='approved'||road.status==='production')throw Error('draft cannot claim production status');
  if(road.approved===true||road.productionReady===true)throw Error('draft cannot approve assets');
 }
 return draft;
}
export function addRoadDraft(draft,road){
 const next={version:ROAD_DRAFT_VERSION,roads:[...draft.roads,road]};
 return validateRoadDraft(next);
}
export function roadDraftToWorld(draft,sectorWidthM,sectorHeightM){
 validateRoadDraft(draft);
 if(!Number.isFinite(sectorWidthM)||sectorWidthM<=0||!Number.isFinite(sectorHeightM)||sectorHeightM<=0)throw Error('invalid sector dimensions');
 const roads=draft.roads.map(r=>({...r,centerline:r.centerline.map(p=>({x:p.x*sectorWidthM,z:p.z*sectorHeightM})),status:'provisional_only'}));
 if(roads.some(r=>r.centerline.some(p=>!Number.isFinite(p.x)||!Number.isFinite(p.z))))throw Error('road world coordinate overflow');
 return roads;
}

export function roadDraftToCanonicalWorld(draft,world){
 validateRoadDraft(draft);
 if(!world||world.columns!==40||world.rows!==20||!Number.isFinite(world.sectorSize)||world.sectorSize!==256)throw Error('invalid canonical world: expected 256m sectors');
 return roadDraftToWorld(draft,world.sectorSize,world.sectorSize);
}

/**
 * Build an inspection-only 2D placement manifest from the existing road draft.
 * It is derived data, not a canonical save or an approval transaction.
 */
export function roadDraftToGuardrailInspectionManifest(draft,world,registry,assetId='FIELD_GUARDRAIL_HEWN_MODULAR_V2'){
 const roads=roadDraftToCanonicalWorld(draft,world);
 if(!roads.length)throw Error('guardrail inspection requires at least one road');
 if(!Array.isArray(registry?.items))throw Error('invalid object registry');
 if(typeof assetId!=='string'||!assetId.trim())throw Error('invalid guardrail asset ID');
 const matches=registry.items.filter(item=>item?.id===assetId);
 if(matches.length===0)throw Error('guardrail is not registered for provisional inspection');
 if(matches.length!==1)throw Error('guardrail must have exactly one registry entry');
 const asset=matches[0];
 if(!asset||asset.materialOnly||asset.placementReady!==true||asset.temporaryApproval!==true||asset.approved===true||['deleted','disabled','retired','rejected'].includes(asset.status))
  throw Error('guardrail is not registered for provisional inspection');
 if(!Number.isFinite(asset.designPitchM)||asset.designPitchM<=0)throw Error('invalid registered guardrail pitch');
 if(asset.designPitchM<0.1)throw Error('guardrail pitch is below safe inspection minimum');
 // Preflight the same bounded 3D diagnostic budget before any GLB allocation.
 let totalInstances=0;
 for(const road of roads){
  let length=0;
  for(let i=1;i<road.centerline.length;i++)length+=Math.hypot(road.centerline[i].x-road.centerline[i-1].x,road.centerline[i].z-road.centerline[i-1].z);
  const instances=Math.floor(length/asset.designPitchM)*2;
  if(!Number.isSafeInteger(instances)||instances>2400-totalInstances)throw Error('guardrail inspection exceeds 2400 GLB instances');
  totalInstances+=instances;
 }
 return {schema:'dev2-road-guardrail-inspection-v1',canonical:false,approved:false,world:{columns:world.columns,rows:world.rows,sectorSize:world.sectorSize},
  assetId,designPitchM:asset.designPitchM,estimatedGuardrailInstances:totalInstances,roads:roads.map(r=>({id:r.id,widthM:r.widthM,centerline:r.centerline,guardrailEdges:['left','right'],status:'provisional_only'}))};
}
