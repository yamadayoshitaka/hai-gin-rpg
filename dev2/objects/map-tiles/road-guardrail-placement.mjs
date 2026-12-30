// DEV2 road assembly reference gate: prevent unapproved guardrails from silently entering production.
export function planRoadGuardrails({roadLengthM,roadWidthM,guardrail,edges=['left','right'],approvedOnly=false,registry}){
 if(!Number.isFinite(roadLengthM)||roadLengthM<0||!Number.isFinite(roadWidthM)||roadWidthM<=0)throw RangeError('invalid road dimensions');
 if(!guardrail||!Number.isFinite(guardrail.designPitchM)||guardrail.designPitchM<=0)throw RangeError('invalid guardrail pitch');
 if(!Array.isArray(edges)||edges.some(e=>!['left','right'].includes(e))||new Set(edges).size!==edges.length)throw Error('invalid road edges');
 if(approvedOnly&&guardrail.approved!==true)throw Error('guardrail not formally approved');
 if(typeof guardrail.sourceAssetId!=='string'||!guardrail.sourceAssetId.trim())throw Error('unregistered guardrail source');
 if(registry!==undefined){
  if(!Array.isArray(registry?.items))throw Error('invalid object registry');
  const item=registry.items.find(x=>x.id===guardrail.sourceAssetId);
  if(!item||item.materialOnly||item.placementReady!==true||['deleted','disabled','retired','rejected'].includes(item.status))throw Error('guardrail asset is not placement-ready in object registry');
  if(approvedOnly&&item.temporaryApproval===true)throw Error('provisional guardrail cannot enter production');
 }
 const count=Math.floor(roadLengthM/guardrail.designPitchM);
 if(!Number.isSafeInteger(count)||count*edges.length>10000)throw RangeError('guardrail placement limit exceeded');
 const placements=[];
 for(const edge of edges)for(let i=0;i<count;i++)placements.push({
  assetId:guardrail.sourceAssetId,
  // Stable per-component identity for material damage and collision removal.
  // The owning common base supplies baseId and the material master supplies materialId.
  placementId:`${guardrail.id||guardrail.sourceAssetId}:${edge}:${i}`,
  componentId:`${guardrail.sourceAssetId}:${edge}:${i}`,
  edge,
  distanceAlongRoadM:(i+.5)*guardrail.designPitchM,
  offsetFromCenterM:(edge==='left'?-1:1)*roadWidthM/2,
  tangentAligned:true,
  status:guardrail.approved===true?'approved':'provisional_only'
 });
 return {placements,productionReady:guardrail.approved===true,roadLengthM,roadWidthM};
}
