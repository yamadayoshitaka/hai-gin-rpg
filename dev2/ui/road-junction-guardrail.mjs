// Canonical road-centerline junctions: keep the road surface, remove only
// guardrail instances close to an intersection so vehicles/players can pass.
// Build once on road load; per-frame physics uses the filtered registered list.
export function roadJunctions(roads){
 const segments=[];
 for(const road of roads){
  if(typeof road?.id!=='string'||!Array.isArray(road.centerline)||road.centerline.length<2||road.centerline.some(p=>!p||![p.x,p.z].every(Number.isFinite)))throw Error('INVALID_JUNCTION_ROAD');
  for(let i=1;i<road.centerline.length;i++){
   const a=road.centerline[i-1],b=road.centerline[i];
   const length=Math.hypot(b.x-a.x,b.z-a.z);
   if(!Number.isFinite(length))throw Error('INVALID_JUNCTION_SEGMENT');
   if(length<.001)continue;
   segments.push({roadId:road.id,a,b});
  }
 }
 const points=[],epsilon=1e-8;
 const add=(x,z)=>{if(!points.some(p=>Math.hypot(p.x-x,p.z-z)<.5))points.push({x,z});};
 for(let i=0;i<segments.length;i++)for(let j=i+1;j<segments.length;j++){
  const p=segments[i],q=segments[j];
  // Adjacent segments within the same road are not junctions.
  if(p.roadId===q.roadId)continue;
  const rx=p.b.x-p.a.x,rz=p.b.z-p.a.z,sx=q.b.x-q.a.x,sz=q.b.z-q.a.z;
  const cross=rx*sz-rz*sx,dx=q.a.x-p.a.x,dz=q.a.z-p.a.z;
  if(Math.abs(cross)<epsilon){
   // Collinear connected road sections share an endpoint.
   for(const a of [p.a,p.b])for(const b of [q.a,q.b])
    if(Math.hypot(a.x-b.x,a.z-b.z)<.5)add((a.x+b.x)/2,(a.z+b.z)/2);
   continue;
  }
  const t=(dx*sz-dz*sx)/cross,u=(dx*rz-dz*rx)/cross;
  if(t>=-epsilon&&t<=1+epsilon&&u>=-epsilon&&u<=1+epsilon)
   add(p.a.x+Math.max(0,Math.min(1,t))*rx,p.a.z+Math.max(0,Math.min(1,t))*rz);
 }
 return points;
}
export function guardrailClearsJunction(candidate,junctions,clearanceM=5){
 if(!Number.isFinite(candidate?.x)||!Number.isFinite(candidate?.z)||!Number.isFinite(clearanceM)||clearanceM<0||!Array.isArray(junctions)||junctions.some(p=>!p||![p.x,p.z].every(Number.isFinite)))throw Error('INVALID_GUARDRAIL_POSITION');
 return !junctions.some(p=>Math.hypot(candidate.x-p.x,candidate.z-p.z)<clearanceM);
}

/**
 * An intersection is an AREA, not just a centerline crossing point.
 * Suppress rails (and their collision shapes) wherever another registered
 * road's actual paved corridor reaches the rail's 2.4m footprint.
 * Also catches overlapping/parallel centerlines and T junctions with a
 * slight gap that the exact line-intersection test cannot see.
 */
export function guardrailClearsOtherRoadCorridors(candidate,ownerRoadId,roads,halfRailM=1.2){
 if(!Number.isFinite(candidate?.x)||!Number.isFinite(candidate?.z)||!Number.isFinite(halfRailM)||halfRailM<=0||!Array.isArray(roads))
  throw Error('INVALID_GUARDRAIL_CORRIDOR');
 for(const road of roads){
  if(!road||!Number.isFinite(road.widthM)||road.widthM<=0||!Array.isArray(road.centerline)||road.centerline.length<2||road.centerline.some(p=>!p||![p.x,p.z].every(Number.isFinite)))throw Error('INVALID_REGISTERED_ROAD_CORRIDOR');
  if(road.id===ownerRoadId)continue;
  if(!Number.isFinite(road?.widthM)||road.widthM<=0||!Array.isArray(road.centerline))throw Error('INVALID_REGISTERED_ROAD_CORRIDOR');
  const radius=road.widthM/2+halfRailM+.6;
  const radiusSq=radius*radius;
  for(let i=1;i<road.centerline.length;i++){
   const a=road.centerline[i-1],b=road.centerline[i];
   const dx=b.x-a.x,dz=b.z-a.z,lenSq=dx*dx+dz*dz;
   if(!Number.isFinite(lenSq)||!Number.isFinite(radiusSq))throw Error('INVALID_REGISTERED_ROAD_CORRIDOR_EXTENT');
   if(lenSq<1e-8)continue;
   const t=Math.max(0,Math.min(1,((candidate.x-a.x)*dx+(candidate.z-a.z)*dz)/lenSq));
   const ex=candidate.x-a.x-t*dx,ez=candidate.z-a.z-t*dz;
   if(ex*ex+ez*ez<radiusSq)return false;
  }
 }
 return true;
}
