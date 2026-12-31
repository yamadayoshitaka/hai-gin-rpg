// DEV2 road corridor is the canonical 2D network; vegetation visuals and trunk
// collisions must share this exclusion result. Pure, GPU-free and deterministic.
export const ROAD_TREE_CANOPY_BUFFER_M=4.5;
export const ROAD_RAIL_OFFSET_FACTOR=1.22;

export function createRoadVegetationClearance(network,{cellSizeM=64,canopyBufferM=ROAD_TREE_CANOPY_BUFFER_M}={}){
 if(network?.coordinateSystem!=='WORLD_XZ_METERS'||!Array.isArray(network.roads)||!network.roads.length)
  throw Error('INVALID_CANONICAL_ROAD_NETWORK');
 if(!(Number.isFinite(cellSizeM)&&cellSizeM>0&&Number.isFinite(canopyBufferM)&&canopyBufferM>=4.5))
  throw Error('INVALID_ROAD_CLEARANCE_BUDGET');
 const cells=new Map(), segments=[];
 const cellKey=(x,z)=>x+':'+z;
 for(const road of network.roads){
  if(typeof road?.id!=='string'||!Array.isArray(road.centerline)||road.centerline.length<2||!Number.isFinite(road.widthM)||road.widthM<=0||!Number.isFinite(road.guardrailPitchM)||road.guardrailPitchM<=0)
   throw Error('INVALID_REGISTERED_ROAD: '+(road?.id??'unknown'));
  const radius=road.widthM*.5*ROAD_RAIL_OFFSET_FACTOR+canopyBufferM;
  for(let i=1;i<road.centerline.length;i++){
   const a=road.centerline[i-1],b=road.centerline[i];
   if(!a||!b||![a.x,a.z,b.x,b.z].every(Number.isFinite))throw Error('INVALID_ROAD_COORDINATE: '+road.id);
   const dx=b.x-a.x,dz=b.z-a.z,len2=dx*dx+dz*dz;
   if(!Number.isFinite(len2)||!Number.isFinite(radius))throw Error('INVALID_ROAD_SEGMENT_EXTENT: '+road.id);
   if(len2<.0001)continue;
   const index=segments.length;
   segments.push({ax:a.x,az:a.z,dx,dz,len2,radius,roadId:road.id});
   const minX=Math.floor((Math.min(a.x,b.x)-radius)/cellSizeM);
   const maxX=Math.floor((Math.max(a.x,b.x)+radius)/cellSizeM);
   const minZ=Math.floor((Math.min(a.z,b.z)-radius)/cellSizeM);
   const maxZ=Math.floor((Math.max(a.z,b.z)+radius)/cellSizeM);
   const spanX=maxX-minX+1,spanZ=maxZ-minZ+1;
   if(![minX,maxX,minZ,maxZ].every(Number.isSafeInteger)||!Number.isSafeInteger(spanX)||!Number.isSafeInteger(spanZ)||spanX*spanZ>1000000)throw Error('ROAD_SPATIAL_INDEX_BUDGET_EXCEEDED: '+road.id);
   for(let cx=minX;cx<=maxX;cx++)for(let cz=minZ;cz<=maxZ;cz++){
    const key=cellKey(cx,cz);if(!cells.has(key))cells.set(key,[]);
    cells.get(key).push(index);
   }
  }
 }
 if(!segments.length)throw Error('EMPTY_REGISTERED_ROADS');
 return Object.freeze({
  roadCount:network.roads.length,
  segmentCount:segments.length,
  isExcluded(x,z,extraRadiusM=0){
   if(!Number.isFinite(x)||!Number.isFinite(z)||!Number.isFinite(extraRadiusM)||extraRadiusM<0)
    throw Error('INVALID_TREE_CLEARANCE_POINT');
   const radiusCells=Math.ceil(extraRadiusM/cellSizeM);
   if(!Number.isSafeInteger(radiusCells)||radiusCells>500)throw Error('TREE_CLEARANCE_QUERY_BUDGET_EXCEEDED');
   const cx=Math.floor(x/cellSizeM),cz=Math.floor(z/cellSizeM),indices=new Set();
   if(!Number.isSafeInteger(cx)||!Number.isSafeInteger(cz))throw Error('INVALID_TREE_CLEARANCE_GRID');
   for(let ix=cx-radiusCells;ix<=cx+radiusCells;ix++)for(let iz=cz-radiusCells;iz<=cz+radiusCells;iz++)
    for(const index of cells.get(cellKey(ix,iz))||[])indices.add(index);
   for(const index of indices){
    const s=segments[index],t=Math.max(0,Math.min(1,((x-s.ax)*s.dx+(z-s.az)*s.dz)/s.len2));
    const ddx=x-(s.ax+s.dx*t),ddz=z-(s.az+s.dz*t);
    const distance2=ddx*ddx+ddz*ddz,limit2=(s.radius+extraRadiusM)**2;
    if(!Number.isFinite(distance2)||!Number.isFinite(limit2))throw Error('INVALID_TREE_CLEARANCE_DISTANCE');
    if(distance2<limit2)return true;
   }
   return false;
  }
 });
}
