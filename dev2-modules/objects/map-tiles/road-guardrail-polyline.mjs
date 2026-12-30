// DEV2 map-only provisional road edge sampler. Does not write 2D placements or grant approval.
export function planPolylineGuardrails({centerline,roadWidthM,guardrail,edges=['left','right'],approvedOnly=false,terrainHeightAt=null,registry}){
 if(!Array.isArray(centerline)||centerline.length<2)throw new RangeError('road requires at least two points');
 if(!Number.isFinite(roadWidthM)||roadWidthM<=0)throw new RangeError('invalid road width');
 if(!guardrail||!Number.isFinite(guardrail.designPitchM)||guardrail.designPitchM<=0)throw new RangeError('invalid pitch');
 if(!Array.isArray(edges)||edges.some(e=>!['left','right'].includes(e))||new Set(edges).size!==edges.length)throw new Error('invalid edges');
 if(approvedOnly&&guardrail.approved!==true)throw new Error('unapproved guardrail');
 if(approvedOnly&&registry===undefined)throw new Error('production placement requires object registry');
 if(typeof guardrail.sourceAssetId!=='string'||!guardrail.sourceAssetId.trim())throw new Error('unregistered guardrail source');
 if(registry!==undefined){
  if(!Array.isArray(registry?.items))throw new Error('invalid object registry');
  const item=registry.items.find(x=>x.id===guardrail.sourceAssetId);
  if(!item||item.materialOnly||item.placementReady!==true||['deleted','disabled','retired','rejected'].includes(item.status))throw new Error('guardrail asset is not placement-ready in object registry');
  if(approvedOnly&&(item.temporaryApproval===true||item.approved!==true))throw new Error('provisional guardrail cannot enter production');
 }
 const registered=registry?.items?.find(x=>x.id===guardrail.sourceAssetId);
 const productionReady=guardrail.approved===true&&registered?.approved===true&&registered.temporaryApproval!==true&&registered.placementReady===true;
 if(approvedOnly&&!productionReady)throw new Error('guardrail is not production-ready in object registry');
 if(terrainHeightAt!==null&&typeof terrainHeightAt!=='function')throw new TypeError('invalid terrain sampler');
 const segments=[];let total=0;
 for(let i=1;i<centerline.length;i++){
  const a=centerline[i-1],b=centerline[i];
  if(![a?.x,a?.z,b?.x,b?.z].every(Number.isFinite))throw new RangeError('invalid road point');
  const length=Math.hypot(b.x-a.x,b.z-a.z);
  if(length<=1e-6)throw new RangeError('zero-length road segment');
  segments.push({a,b,start:total,length,dx:(b.x-a.x)/length,dz:(b.z-a.z)/length});
  total+=length;
 }
 const count=Math.floor(total/guardrail.designPitchM);
 if(!Number.isSafeInteger(count)||count*edges.length>10000)throw new RangeError('guardrail placement limit exceeded');
 const placements=[];
 let segmentIndex=0;
 for(let i=0;i<count;i++){
  const distance=(i+.5)*guardrail.designPitchM;
  while(segmentIndex<segments.length-1&&distance>=segments[segmentIndex].start+segments[segmentIndex].length)segmentIndex++;
  const segment=segments[segmentIndex];
  const t=(distance-segment.start)/segment.length;
  const x=segment.a.x+(segment.b.x-segment.a.x)*t,z=segment.a.z+(segment.b.z-segment.a.z)*t;
  const y=Number.isFinite(segment.a.y)&&Number.isFinite(segment.b.y)?segment.a.y+(segment.b.y-segment.a.y)*t:0;
  const headingRad=Math.atan2(segment.dx,segment.dz);
  for(const edge of edges){
   const side=edge==='left'?-1:1,offset=roadWidthM/2*side;
   const px=x+segment.dz*offset,pz=z-segment.dx*offset;
   const height=terrainHeightAt?terrainHeightAt(px,pz):y;
   if(!Number.isFinite(height))throw new RangeError('invalid terrain height');
   placements.push({assetId:guardrail.sourceAssetId,edge,distanceAlongRoadM:distance,x:px,y:height,z:pz,headingRad,tangentAligned:true,status:productionReady?'approved':'provisional_only'});
  }
 }
 return {placements,roadLengthM:total,productionReady,provisionalOnly:!productionReady};
}
