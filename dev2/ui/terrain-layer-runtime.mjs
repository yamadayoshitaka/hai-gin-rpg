// D2-02/T01/T02: immutable shared layer-1 geometry, single triangle contract.
import {createTerrainTriangleHeight} from './terrain-triangle-height.mjs';
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
const smooth=(a,b,v)=>{const t=clamp((v-a)/(b-a),0,1);return t*t*(3-2*t)};
const cubic=(a,b,c,d,t)=>b+.5*t*(c-a+t*(2*a-5*b+4*c-d+t*(3*(b-c)+d-a)));
export function compileTerrainLayer(bases,world,segments=8){
 const {columns:cols,rows,sectorSize:size}=world, g=bases.sharedVertexGrid, c=bases.continentBaseShape;
 if(bases.schemaVersion!=='terrain-layer-stack-v3'||g.width!==cols+1||g.height!==rows+1||g.heightsM.length!==rows+1||g.heightsM.some(r=>r.length!==cols+1||r.some(v=>!Number.isFinite(v))))throw Error('第1層共有格子が不正');
 if(!c||c.appliesTo!=='shared_terrain_geometry'||!Number.isFinite(c.seaLevelM)||c.oceanFloorHeightM>=c.seaLevelM)throw Error('第1層海岸定義が不正');
 const seen=new Set();
 for(const p of bases.basePlacements){
  const a=p.geometry,[x,z]=a.gridIndex,key=x+','+z;
  if(seen.has(key)||x<0||z<0||x>=cols||z>=rows||a.sizeM[0]!==size||a.sizeM[1]!==size||a.sharedVertexGridId!==g.id||a.cornerOrder!=='NW_NE_SE_SW')throw Error('第1層配置版/座標が不正: '+p.sectorId);
  seen.add(key);
  const expected=[g.heightsM[z][x],g.heightsM[z][x+1],g.heightsM[z+1][x+1],g.heightsM[z+1][x]];
  if(expected.some((h,i)=>h!==a.cornerHeightsM[i]))throw Error('共有頂点差異: '+p.sectorId);
  if(p.layerStack?.map(s=>s.type).join(',')!=='shared_terrain_geometry,base_surface_texture,base_surface_objects')throw Error('三層不一致: '+p.sectorId);
 }
 if(seen.size!==cols*rows)throw Error('共通ベース区画不足');
 const seaLevel=c.seaLevelM,oceanFloor=c.oceanFloorHeightM;
 function coastalHeight(x,z,inland){
  const u=x/(cols*size),v=z/(rows*size),dx=(u-c.centerUV[0])/c.radiusUV[0],dz=(v-c.centerUV[1])/c.radiusUV[1],theta=Math.atan2(dz,dx);
  const ripple=c.harmonics.reduce((n,h)=>n+h.amplitude*Math[h.kind](h.frequency*theta+h.phase),0);
  const d=Math.hypot(dx,dz)/(1+ripple), land=smooth(c.coastFadeEnd,c.coastFadeStart,d);
  const shoreline=smooth(.76,.98,d), beach=seaLevel-1.2+3.6*(1-shoreline), inlandBlend=1-smooth(.55,.78,d);
  let h=oceanFloor+(beach-oceanFloor)*land+Math.max(0,inland-beach)*inlandBlend;
  for(const island of c.islands){
   const r=Math.hypot((u-island.centerUV[0])/island.radiusUV[0],(v-island.centerUV[1])/island.radiusUV[1]);
   h=Math.max(h,oceanFloor+(island.peakHeightM-oceanFloor)*(1-smooth(.45,1.15,r)));
  }
  return h;
 }
 // Existing coast modifier is applied once to a derived grid, never the saved data.
 const grid=g.heightsM.map((r,z)=>r.map((h,x)=>coastalHeight(x*size,z*size,h)));
 const stride=size/segments;
 const vertexHeight=(x,z)=>{
  const gx=clamp(x/size,0,cols),gz=clamp(z/size,0,rows),ix=Math.min(cols-1,Math.floor(gx)),iz=Math.min(rows-1,Math.floor(gz)),tx=gx-ix,tz=gz-iz;
  const r0=grid[Math.max(0,iz-1)],r1=grid[iz],r2=grid[iz+1],r3=grid[Math.min(rows,iz+2)],i0=Math.max(0,ix-1),i1=ix,i2=ix+1,i3=Math.min(cols,ix+2);
  const h=cubic(cubic(r0[i0],r0[i1],r0[i2],r0[i3],tx),cubic(r1[i0],r1[i1],r1[i2],r1[i3],tx),cubic(r2[i0],r2[i1],r2[i2],r2[i3],tx),cubic(r3[i0],r3[i1],r3[i2],r3[i3],tx),tz);
  return clamp(h,Math.min(r1[i1],r1[i2],r2[i1],r2[i2]),Math.max(r1[i1],r1[i2],r2[i1],r2[i2]));
 };
 const height=createTerrainTriangleHeight(vertexHeight,size,cols,rows,segments);
 // Identical boundary normals on both chunks; height derivatives use shared world samples.
 function normalAt(x,z){
  const a=Math.max(0,x-stride),b=Math.min(cols*size,x+stride),c0=Math.max(0,z-stride),d=Math.min(rows*size,z+stride);
  const dx=(vertexHeight(b,z)-vertexHeight(a,z))/(b-a||1),dz=(vertexHeight(x,d)-vertexHeight(x,c0))/(d-c0||1),n=Math.hypot(dx,1,dz);
  return [-dx/n,1/n,-dz/n];
 }
 return {vertexHeight,height,normalAt,seaLevel,oceanFloor,stride,grid};
}
// D2-03: reorder index only, same triangles and UVs, one draw group per material.
export function groupTerrainIndices(index,nx,nz,materialAt,materialCount){
 if(index.length!==nx*nz*6)throw Error('terrain index size mismatch');
 const groups=Array.from({length:materialCount},()=>[]);
 for(let z=0;z<nz;z++)for(let x=0;x<nx;x++){
  const g=groups[materialAt(x,z)];if(!g)throw Error('terrain material index missing');
  const off=(z*nx+x)*6;for(let k=0;k<6;k++)g.push(index[off+k]);
 }
 const output=new index.constructor(index.length),ranges=[];let offset=0;
 groups.forEach((g,materialIndex)=>{if(g.length){output.set(g,offset);ranges.push({start:offset,count:g.length,materialIndex});offset+=g.length;}});
 return {index:output,ranges};
}
export function registeredSurfaceMaps(items,ids){
 const byId=new Map(items.map(i=>[i.id,i]));
 return ids.map(id=>{
  const a=byId.get(id);
  if(!a||a.assetType!=='pbr_surface'||!a.placementReady||!(a.temporaryApproval||a.approved))throw Error('登録PBR面素材が配置不可: '+id);
  const maps=a.pbrMaps;
  if(!maps||['baseColor','normal','roughness'].some(k=>!/^map-tiles\/terrain-pbr\/[\w./-]+\.(webp|png)$/i.test(maps[k]||'')||maps[k].includes('..')))throw Error('登録PBRファイル不足: '+id);
  return maps;
 });
}
