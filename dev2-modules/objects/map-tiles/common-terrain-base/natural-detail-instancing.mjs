// DEV2 natural ASSY layer 3: deterministic instancing plan; does not approve assets.
const TYPES=new Set(['grass','flower','tree','rock','foam','spray','shrub']);
export function planNaturalDetailInstances({sectorId,areaM2,assets,seed=1,quality='near'}){
 if(typeof sectorId!=='string'||!/^ERD-L-\d{4}$/.test(sectorId))throw Error('invalid sectorId');
 if(!Number.isFinite(areaM2)||areaM2<0||!Number.isInteger(seed))throw Error('invalid area or seed');
 if(!['near','mid','far'].includes(quality)||!Array.isArray(assets))throw Error('invalid detail configuration');
 let state=seed>>>0;const random=()=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return state/4294967296};
 const lodFactor={near:1,mid:.3,far:.08}[quality],out=[];
 for(const a of assets){
  if(!a||!TYPES.has(a.type)||typeof a.assetId!=='string'||!a.assetId||!Number.isFinite(a.densityPerM2)||a.densityPerM2<0||!a.lodGlbs?.[quality])throw Error('invalid detail asset');
  if(a.type==='grass'&&quality==='near'&&a.billboardOnly===true)throw Error('near grass must use 3D mesh');
  const count=Math.floor(areaM2*a.densityPerM2*lodFactor);
  if(count>200000)throw Error('instance budget exceeded');
  const instances=[];
  for(let i=0;i<count;i++)instances.push({u:random(),v:random(),rotationY:random()*Math.PI*2,scale:.85+random()*.3});
  out.push({assetId:a.assetId,type:a.type,lod:quality,glb:a.lodGlbs[quality],instances,provisional:a.approved!==true});
 }
 return {sectorId,quality,assets:out,productionReady:out.every(x=>!x.provisional),status:'placement_plan_only_not_rendered'};
}
