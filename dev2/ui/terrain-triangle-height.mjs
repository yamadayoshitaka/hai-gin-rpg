// Exact height of the triangles emitted by THREE.PlaneGeometry after rotateX(-PI/2).
// The vertexHeight callback is the existing saved layer-1 terrain shape; this
// sampler changes only the collision/support query, never the base definition.
export function createTerrainTriangleHeight(vertexHeight, sectorSize, columns, rows, segments=8) {
 if(typeof vertexHeight!=='function'||![sectorSize,columns,rows,segments].every(Number.isFinite)||sectorSize<=0||columns<=0||rows<=0||!Number.isSafeInteger(columns)||!Number.isSafeInteger(rows)||!Number.isSafeInteger(segments)||segments<=0)throw Error('invalid terrain mesh parameters');
 const step=sectorSize/segments, maxX=columns*sectorSize,maxZ=rows*sectorSize;
 if(![step,maxX,maxZ,columns*segments,rows*segments].every(Number.isFinite)||!Number.isSafeInteger(columns*segments)||!Number.isSafeInteger(rows*segments))throw Error('invalid terrain mesh bounds');
 const cached=new Map();
 const at=(ix,iz)=>{
  const key=ix+','+iz;
  if(!cached.has(key)){
   const height=vertexHeight(ix*step,iz*step);
   if(!Number.isFinite(height))throw Error('invalid canonical terrain vertex height');
   cached.set(key,height);
  }
  return cached.get(key);
 };
 return (x,z)=>{
  if(!Number.isFinite(x)||!Number.isFinite(z)||x<0||z<0||x>maxX||z>maxZ)throw RangeError('terrain position outside map');
  const gx=x/step,gz=z/step;
  const ix=Math.min(Math.floor(gx),columns*segments-1),iz=Math.min(Math.floor(gz),rows*segments-1);
  const tx=gx-ix,tz=gz-iz;
  const nw=at(ix,iz),ne=at(ix+1,iz),sw=at(ix,iz+1),se=at(ix+1,iz+1);
  // PlaneGeometry triangles: NW-SW-NE and SW-SE-NE.
  return tx+tz<=1
   ? nw+(ne-nw)*tx+(sw-nw)*tz
   : se+(sw-se)*(1-tx)+(ne-se)*(1-tz);
 };
}
