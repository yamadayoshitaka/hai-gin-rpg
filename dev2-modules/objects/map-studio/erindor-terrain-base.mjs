// Shared terrain geometry, local coordinates in metres. Input corners NW NE SE SW.
export function terrainBase(cell,{bottomM,exposedEdges=[false,false,false,false]}={}){
 const h=cell.cornerHeightsM;
 if(!Array.isArray(h)||h.length!==4||h.some(v=>!Number.isFinite(v)))throw TypeError('corner heights');
 const bottom=bottomM??Math.min(...h)-4;
 if(!Number.isFinite(bottom)||bottom>Math.min(...h))throw RangeError('bottom');
 const origin=bottom,positions=[],indices=[];
 const top=[[0,h[0]-origin,0],[4,h[1]-origin,0],[4,h[2]-origin,4],[0,h[3]-origin,4]];
 const quad=(a,b,c,d)=>{const n=positions.length/3;positions.push(...a,...b,...c,...d);indices.push(n,n+1,n+2,n,n+2,n+3)};
 quad(top[0],top[3],top[2],top[1]);
 // A closed shared base needs a horizontal underside; internal side faces remain culled.
 quad([0,0,0],[4,0,0],[4,0,4],[0,0,4]);
 for(let e=0;e<4;e++)if(exposedEdges[e]){const a=top[e],b=top[(e+1)%4];quad(a,b,[b[0],0,b[2]],[a[0],0,a[2]])}
 return {originHeightM:origin,positions,indices,collision:{positions:[...positions],indices:[...indices]}};
}
export function cliffWall(a,b,upper,lower){
 if(upper.some((h,i)=>h<lower[i]))throw RangeError('cliff heights');
 return {angleDeg:90,positions:[a[0],upper[0],a[1],b[0],upper[1],b[1],b[0],lower[1],b[1],a[0],lower[0],a[1]],indices:[0,1,2,0,2,3],walkable:false};
}


/**
 * Build a watertight 4m-cell terrain patch from a single shared vertex grid.
 * heights[z][x] is the absolute elevation (metres) at each grid intersection.
 * The output uses local Y coordinates relative to originHeightM.
 * Surface material is intentionally NOT included: layer 2 is assigned separately.
 * Tree/rock/grass meshes are intentionally NOT included: layer 3 is separate.
 */
export function terrainPatchBase(heights,{cellSizeM=4,bottomM,includeBottom=true}={}){
 if(!Array.isArray(heights)||heights.length<2||!heights.every(row=>Array.isArray(row)&&row.length===heights[0].length&&row.length>=2))
  throw new TypeError('rectangular vertex height grid required');
 const rows=heights.length-1,cols=heights[0].length-1;
 if(!Number.isFinite(cellSizeM)||cellSizeM<=0)throw new RangeError('cell size');
 const flat=heights.flat();
 if(flat.some(h=>!Number.isFinite(h)))throw new TypeError('nonfinite height');
 const min=Math.min(...flat),bottom=bottomM??min-4;
 if(!Number.isFinite(bottom)||bottom>min)throw new RangeError('bottom');
 const positions=[],indices=[],surfaceIndices=[],boundaryIndices=[],bottomIndices=[];
 const vertex=(x,z)=>z*(cols+1)+x;
 for(let z=0;z<=rows;z++)for(let x=0;x<=cols;x++)
  positions.push(x*cellSizeM,heights[z][x]-bottom,z*cellSizeM);
 // Two triangles per cell, using the same vertex indices at every shared edge.
 for(let z=0;z<rows;z++)for(let x=0;x<cols;x++){
  const nw=vertex(x,z),ne=vertex(x+1,z),sw=vertex(x,z+1),se=vertex(x+1,z+1);
  surfaceIndices.push(nw,sw,se,nw,se,ne);
 }
 const boundary=[];
 for(let x=0;x<=cols;x++)boundary.push(vertex(x,0));
 for(let z=1;z<=rows;z++)boundary.push(vertex(cols,z));
 for(let x=cols-1;x>=0;x--)boundary.push(vertex(x,rows));
 for(let z=rows-1;z>=1;z--)boundary.push(vertex(0,z));
 if(includeBottom){
  const baseStart=positions.length/3;
  for(const v of boundary){
   const p=v*3;positions.push(positions[p],0,positions[p+2]);
  }
  for(let i=0;i<boundary.length;i++){
   const next=(i+1)%boundary.length,a=boundary[i],b=boundary[next];
   const c=baseStart+next,d=baseStart+i;
   boundaryIndices.push(a,b,c,a,c,d);
  }
  // The underside is a single polygon triangulated as a fan around its centre.
  const center=positions.length/3;
  positions.push(cols*cellSizeM/2,0,rows*cellSizeM/2);
  for(let i=0;i<boundary.length;i++)
   bottomIndices.push(center,baseStart+i,baseStart+(i+1)%boundary.length);
 }
 indices.push(...surfaceIndices,...boundaryIndices,...bottomIndices);
 return {
  originHeightM:bottom,cellSizeM,columns:cols,rows,
  positions,indices,surfaceIndices,boundaryIndices,bottomIndices,
  // Reuse the same geometry for collision; no duplicate surface mesh.
  collision:{positions:[...positions],indices:[...indices]},
  materialSlots:{surface:'terrain-pbr',boundary:'terrain-cliff',bottom:'terrain-bottom'},
  vertexHeightM:(x,z)=>heights[z][x]
 };
}
