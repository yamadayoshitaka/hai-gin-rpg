// Pure, non-destructive road-grade audit over saved 2D sector heights.
// Do not mutate the shared terrain vertices or conceal unresolved steep roads.
export function auditRoadGrades(source,{maxDegrees=15}={}){
 if(!Number.isFinite(maxDegrees)||maxDegrees<=0||maxDegrees>=90)throw RangeError('maxDegrees');
 const {width,height,cellSizeM,heightsM,roadCells}=source??{};
 if(!Number.isInteger(width)||!Number.isInteger(height)||width<1||height<1||!Number.isFinite(cellSizeM)||cellSizeM<=0||!Array.isArray(heightsM)||heightsM.length!==height+1||heightsM.some(row=>!Array.isArray(row)||row.length!==width+1)||!Array.isArray(roadCells))throw TypeError('invalid sector source');
 const seen=new Set(),steep=[];
 for(const i of roadCells){
  if(!Number.isInteger(i)||i<0||i>=width*height||seen.has(i))throw RangeError('road cell index');
  seen.add(i);
  const x=i%width,z=Math.floor(i/width),a=heightsM[z][x],b=heightsM[z][x+1],c=heightsM[z+1][x+1],d=heightsM[z+1][x];
  if(![a,b,c,d].every(Number.isFinite))throw TypeError('nonfinite road height');
  const dx=(b+c-a-d)/(2*cellSizeM),dz=(c+d-a-b)/(2*cellSizeM);
  const angle=Math.atan(Math.hypot(dx,dz))*180/Math.PI;
  if(angle>maxDegrees)steep.push({cellIndex:i,x,z,angleDeg:Math.round(angle*1000)/1000});
 }
 return {sectorId:source.sectorId,roadCellCount:roadCells.length,steepCount:steep.length,maxDegrees,steep};
}
