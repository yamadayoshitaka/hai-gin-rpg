// DEV2 shared-vertex terrain sampler. Input comes from the authoritative 800-sector generated base.
// Coordinates are world metres (x east, z south); never mirror or transpose.
export function createTerrainHeightSampler(placements,world){
 const g=placements?.sharedVertexGrid;
 if(!world||!Number.isFinite(world.sectorSize)||world.sectorSize<=0||!Number.isInteger(world.columns)||!Number.isInteger(world.rows))throw Error('invalid world');
 if(g?.width!==world.columns+1||g?.height!==world.rows+1||!Array.isArray(g.heightsM)||g.heightsM.length!==g.height)throw Error('terrain vertex grid dimensions mismatch');
 if(g.heightsM.some(row=>!Array.isArray(row)||row.length!==g.width||row.some(h=>!Number.isFinite(h))))throw Error('invalid terrain heights');
 return (x,z)=>{
  if(!Number.isFinite(x)||!Number.isFinite(z)||x<0||z<0||x>world.columns*world.sectorSize||z>world.rows*world.sectorSize)throw new RangeError('terrain position outside world');
  const u=x/world.sectorSize,v=z/world.sectorSize;
  const i=Math.min(Math.floor(u),world.columns-1),j=Math.min(Math.floor(v),world.rows-1);
  const tx=u-i,tz=v-j,rows=g.heightsM;
  const a=rows[j][i],b=rows[j][i+1],c=rows[j+1][i],d=rows[j+1][i+1];
  // Bilinear shared-vertex interpolation: deterministic and continuous across sector edges.
  return a*(1-tx)*(1-tz)+b*tx*(1-tz)+c*(1-tx)*tz+d*tx*tz;
 };
}
