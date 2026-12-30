// DEV2 800-sector road draft: explicit local preview, never a committed canonical 2D save.
export const ROAD_DRAFT_VERSION=1;
export function validateRoadDraft(draft){
 if(!draft||draft.version!==ROAD_DRAFT_VERSION||!Array.isArray(draft.roads)||draft.roads.length>1000)throw Error('invalid road draft');
 const ids=new Set();
 for(const road of draft.roads){
  if(!road||typeof road!=='object'||Array.isArray(road)||typeof road.id!=='string'||!road.id.trim()||ids.has(road.id))throw Error('invalid road ID');
  ids.add(road.id);
  if(!Array.isArray(road.centerline)||road.centerline.length<2)throw Error('invalid road centerline');
  if(!Number.isFinite(road.widthM)||road.widthM<=0||road.widthM>40)throw Error('invalid road width');
  if(road.centerline.length>800)throw Error('road centerline exceeds limit');
  let previous=null,segments=0;
  for(const p of road.centerline){
   if(!p||!Number.isFinite(p.x)||!Number.isFinite(p.z)||p.x<0||p.x>40||p.z<0||p.z>20)throw Error('road point outside 800-sector grid');
   if(previous){const distance=Math.hypot(p.x-previous.x,p.z-previous.z);if(distance===0)throw Error('duplicate adjacent road points');segments+=distance;}
   previous=p;
  }
  if(!Number.isFinite(segments)||segments<=0)throw Error('invalid road length');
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
 if(!world||world.columns!==40||world.rows!==20||!Number.isFinite(world.sectorSize)||world.sectorSize<=0)throw Error('invalid canonical world');
 return roadDraftToWorld(draft,world.sectorSize,world.sectorSize);
}
