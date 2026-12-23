// Y-up metres. Tile surface geometry; no GLB replacement.
export function terrainMesh(tile,height=0,size=2){
 if(!Number.isFinite(height)||!Number.isFinite(size)||size<=0)throw Error('invalid terrain dimensions');
 const h=size/2,vertices=[],indices=[];
 const quad=(a,b,c,d)=>{const i=vertices.length/3;vertices.push(...a,...b,...c,...d);indices.push(i,i+1,i+2,i,i+2,i+3)};
 const surface=(z0,z1,y0,y1)=>quad([-h,y0,z0],[-h,y1,z1],[h,y1,z1],[h,y0,z0]);
 if(tile.shape==='slope')surface(-h,h,height,height+1);
 else if(tile.shape==='steps'){for(let i=0;i<4;i++){const z=-h+i*size/4,y=height+i*.25;surface(z,z+size/4,y,y);if(i)quad([-h,y-.25,z],[-h,y,z],[h,y,z],[h,y-.25,z]);}}
 else if(tile.shape==='cliff'){surface(-h,h,height+2,height+2);quad([-h,height,-h],[-h,height+2,-h],[h,height+2,-h],[h,height,-h]);}
 else surface(-h,h,height,height);
 return {vertices,indices,walkable:tile.walkable};
}
export function placementTransform(p,map,tiles){const c=map.cells[p.z*map.width+p.x],shape=tiles.get(c.tile)?.shape;const elevation=shape==='slope'?.5:shape==='steps'?.375:shape==='cliff'?2:0;return {position:[(p.x+.5)*map.cellSizeM,c.height+elevation,(p.z+.5)*map.cellSizeM],rotationY:-p.rotation*Math.PI/180};}

export function boundaryMesh(map,tiles){
 const vertices=[],indices=[],s=map.cellSizeM;
 const hard=(x,z)=>['cliff','steps','water'].includes(tiles.get(map.cells[z*map.width+x].tile)?.shape);
 const edge=(x,z,u)=>{const c=map.cells[z*map.width+x],shape=tiles.get(c.tile).shape;return c.height+(shape==='slope'?u:shape==='steps'?Math.min(3,Math.floor(u*4))*.25:shape==='cliff'?2:0)};
 const wall=(a,b,c,d)=>{if(Math.abs(a[1]-d[1])<1e-8&&Math.abs(b[1]-c[1])<1e-8)return;const i=vertices.length/3;vertices.push(...a,...b,...c,...d);indices.push(i,i+1,i+2,i,i+2,i+3)};
 for(let z=0;z<map.height;z++)for(let x=0;x<map.width;x++){
 if(x+1<map.width&&(hard(x,z)||hard(x+1,z)))for(let k=0;k<4;k++){const u=k/4,v=(k+1)/4,X=(x+1)*s;wall([X,edge(x,z,u+1e-7),(z+u)*s],[X,edge(x,z,v-1e-7),(z+v)*s],[X,edge(x+1,z,v-1e-7),(z+v)*s],[X,edge(x+1,z,u+1e-7),(z+u)*s]);}
 if(z+1<map.height&&(hard(x,z)||hard(x,z+1))){const Z=(z+1)*s,a=edge(x,z,1),b=edge(x,z+1,0);wall([x*s,a,Z],[(x+1)*s,a,Z],[(x+1)*s,b,Z],[x*s,b,Z]);}
 }return {vertices,indices};
}

// Lightweight deterministic rock formations: one indexed low-poly mesh per cell.
// Seeded by grid coordinates so the 2D map is the only authoritative source.
export function rockFormationMesh(x,z,height=0,size=2){
 if(![x,z,height,size].every(Number.isFinite)||size<=0)throw Error('invalid rock dimensions');
 const seed=(Math.imul(x+1031,73856093)^Math.imul(z+2053,19349663))>>>0;
 const jitter=(i)=>(((seed^(Math.imul(i+1,2654435761)))>>>0)%1000)/1000;
 const radius=size*(.32+jitter(0)*.14),top=height+size*(.25+jitter(1)*.19),sides=9;
 const vertices=[(jitter(30)-.5)*radius*.65,top,(jitter(31)-.5)*radius*.65],indices=[];
 for(let ring=0;ring<2;ring++)for(let i=0;i<sides;i++){const a=i*2*Math.PI/sides,r=radius*(.55+jitter(i+ring*13+2)*.85)*(ring===0?.43:1);vertices.push(Math.cos(a)*r,height+(ring===0?size*(.08+jitter(i+22)*.14):size*jitter(i+39)*.025),Math.sin(a)*r);}
 for(let i=0;i<sides;i++){const a=1+i,b=1+(i+1)%sides;indices.push(0,a,b);const lo=1+sides+i,ln=1+sides+(i+1)%sides;indices.push(a,lo,ln,a,ln,b);}
 return {vertices,indices};
}

// Waterfall sheet is generated only at a water-to-lower-ground boundary.
// Single vertical quad per edge: no particles, transparency sorting, or GLB.
export function waterfallMesh(map,tiles){
 const vertices=[],indices=[],s=map.cellSizeM;
 const add=(a,b,c,d)=>{const n=vertices.length/3;vertices.push(...a,...b,...c,...d);indices.push(n,n+1,n+2,n,n+2,n+3);};
 for(let z=0;z<map.height;z++)for(let x=0;x<map.width;x++){
  const cell=map.cells[z*map.width+x];if(tiles.get(cell.tile)?.id!=='water')continue;
  for(const [dx,dz] of [[1,0],[-1,0],[0,1],[0,-1]]){
   const nx=x+dx,nz=z+dz;if(nx<0||nz<0||nx>=map.width||nz>=map.height)continue;
   const next=map.cells[nz*map.width+nx];if(tiles.get(next.tile)?.id==='water'||cell.height-next.height<.75)continue;
   const top=cell.height-.02,bottom=next.height+.03;
   if(dx){const X=(dx>0?x+1:x)*s,za=z*s+.12*s,zb=(z+1)*s-.12*s;add([X,top,za],[X,bottom,za],[X,bottom,zb],[X,top,zb]);}
   else{const Z=(dz>0?z+1:z)*s,xa=x*s+.12*s,xb=(x+1)*s-.12*s;add([xa,top,Z],[xa,bottom,Z],[xb,bottom,Z],[xb,top,Z]);}
  }
 }
 return {vertices,indices};
}

// Deterministic CPU-side environmental surface state; the 2D cells remain authoritative.
// Pure data output can be consumed by renderers without requiring new GLB assets.
export function terrainEnvironmentState(cell,tile,{temperatureC=20,wetness=0,fireSeconds=0,elapsedSeconds=0}={}){
 if(!cell||!tile||![temperatureC,wetness,fireSeconds,elapsedSeconds].every(Number.isFinite))throw Error('invalid terrain environment state');
 const water=tile.id==='water',snow=tile.id==='snow',rock=tile.id==='rock'||tile.id==='cliff';
 const frozen=(water&&temperatureC<=0)||(snow&&temperatureC<2);
 const flammable=!water&&!rock&&!snow&&['grass','soil'].includes(tile.id);
 const burning=flammable&&fireSeconds>0&&temperatureC>-5;
 const burnProgress=burning?Math.min(1,Math.max(0,fireSeconds/30)):0;
 const moisture=Math.min(1,Math.max(0,wetness));
 const erosion=rock?0:Math.min(1,Math.max(0,elapsedSeconds/86400))*moisture*.05;
 return {frozen,burning,burnProgress,moisture,erosion,walkable:tile.walkable||frozen&&water,materialState:burning?'burning':frozen?'frozen':moisture>.6?'wet':'normal'};
}

// Damage-to-terrain proposal. No map mutation: callers explicitly accept/reject edits.
export function terrainImpactProposal(map,x,z,{force=0,radius=0.75,depth=0.5}={}){
 if(!map||!Number.isInteger(map.width)||!Number.isInteger(map.height)||!Number.isFinite(map.cellSizeM)||map.cellSizeM<=0||!Array.isArray(map.cells)||map.cells.length!==map.width*map.height||!Number.isInteger(x)||!Number.isInteger(z)||x<0||z<0||x>=map.width||z>=map.height||![force,radius,depth].every(Number.isFinite)||force<0||radius<=0||depth<0)throw Error('invalid terrain impact');
 const edits=[];
 if(force<1)return {edits,affected:0};
 const cellRadius=Math.ceil(radius/map.cellSizeM);
 for(let dz=-cellRadius;dz<=cellRadius;dz++)for(let dx=-cellRadius;dx<=cellRadius;dx++){
  const px=x+dx,pz=z+dz;
  if(px<0||pz<0||px>=map.width||pz>=map.height)continue;
  const distance=Math.hypot(dx*map.cellSizeM,dz*map.cellSizeM);
  if(distance>radius)continue;
  const index=pz*map.width+px,cell=map.cells[index];
  const delta=Math.min(depth,force*.15)*(1-distance/radius);
  if(delta>0&&Number.isFinite(cell.height))edits.push({index,x:px,z:pz,oldHeight:cell.height,newHeight:Math.max(-20,Math.round((cell.height-delta)*100)/100)});
 }
 return {edits,affected:edits.length};
}

// Continuous shared-vertex elevation for natural ground; preserve explicit cliffs and stairs.
// Shared corner heights ensure adjacent map chips have identical boundary vertices.
export function smoothTerrainCorners(map,tiles){
 const {width,height,cells}=map,at=(x,z)=>cells[z*width+x];
 const corners=new Float32Array((width+1)*(height+1));
 for(let z=0;z<=height;z++)for(let x=0;x<=width;x++){
  const neighbors=[],nearby=[];
  for(let dz=-1;dz<=0;dz++)for(let dx=-1;dx<=0;dx++){
   const cx=x+dx,cz=z+dz;if(cx<0||cz<0||cx>=width||cz>=height)continue;
   const cell=at(cx,cz),shape=tiles.get(cell.tile)?.shape;
   if(Number.isFinite(cell.height))nearby.push(cell.height);
   if(shape!=='cliff'&&shape!=='steps'&&shape!=='water')neighbors.push(cell.height+(shape==='slope'?.5:0));
  }
  const heights=neighbors.length?neighbors:nearby;
  corners[z*(width+1)+x]=heights.length?heights.reduce((a,b)=>a+b,0)/heights.length:0;
 }
 return corners;
}
// Smooth raised rock terrain from adjacent rock chips, rather than repeating cones.
// The same world-coordinate height function is sampled at every shared tile edge.
export function rockTerrainRise(map,x,z){
 const cellX=Math.floor(x),cellZ=Math.floor(z),radius=2.2;
 let sum=0,weight=0;
 for(let cz=Math.max(0,cellZ-3);cz<=Math.min(map.height-1,cellZ+3);cz++)
 for(let cx=Math.max(0,cellX-3);cx<=Math.min(map.width-1,cellX+3);cx++){
  const cell=map.cells[cz*map.width+cx];if(cell.tile!=='rock')continue;
  const dx=x-cx-.5,dz=z-cz-.5,d=Math.hypot(dx,dz);
  const w=Math.max(0,1-d/radius);if(!w)continue;
  const smooth=w*w*(3-2*w);
  const seed=Math.sin((cx+7)*12.9898+(cz+11)*78.233)*43758.5453;
  const variation=.8+(seed-Math.floor(seed))*.5;
  sum+=smooth*variation;weight+=smooth;
 }
 if(!weight)return 0;
 const ripple=Math.sin(x*2.3+z*.7)*Math.cos(z*1.9-x*.4)*.11;
 return Math.min(1.5,sum*.43)*(1+ripple);
}
export function smoothTerrainCellMesh(map,tiles,x,z,corners,rockNearby3=null){
 const c=map.cells[z*map.width+x],tile=tiles.get(c.tile);
 if(['cliff','steps','water'].includes(tile.shape))return terrainMesh(tile,c.height,map.cellSizeM);
 const h=map.cellSizeM/2,w=map.width+1;
 const a=corners[z*w+x],b=corners[z*w+x+1],d=corners[(z+1)*w+x],e=corners[(z+1)*w+x+1];
 if(c.tile!=='rock'&&!(rockNearby3?rockNearby3[z*map.width+x]:map.cells.some((v,i)=>v.tile==='rock'&&Math.abs(i%map.width-x)<=3&&Math.abs(Math.floor(i/map.width)-z)<=3)))return {vertices:[-h,a,-h,h,b,-h,h,e,h,-h,d,h],indices:[0,3,2,0,2,1],walkable:tile.walkable};
 const n=4,vertices=[],indices=[];
 for(let iz=0;iz<=n;iz++)for(let ix=0;ix<=n;ix++){
  const u=ix/n,v=iz/n,wx=x+u,wz=z+v;
  const base=a*(1-u)*(1-v)+b*u*(1-v)+d*(1-u)*v+e*u*v;
  const rock=rockTerrainRise(map,wx,wz);
  vertices.push(-h+u*map.cellSizeM,base+rock,-h+v*map.cellSizeM);
 }
 for(let iz=0;iz<n;iz++)for(let ix=0;ix<n;ix++){
  const k=iz*(n+1)+ix;indices.push(k,k+n+1,k+n+2,k,k+n+2,k+1);
 }
 return {vertices,indices,walkable:tile.walkable};
}

// Layered river tile: low riverbed plus an inset, irregular water sheet.
// Neighboring water cells share full edges; shore cells retract the water edge.
export function riverLayerMeshes(map,x,z){
 const i=z*map.width+x,cell=map.cells[i];if(cell?.tile!=='water')throw Error('river cell required');
 const s=map.cellSizeM,h=s/2,n=6; // Higher-resolution continuous channel mesh for replacement water tile
 const water={vertices:[],indices:[]},bed={vertices:[],indices:[]};
 const isWater=(dx,dz)=>{const xx=x+dx,zz=z+dz;return xx>=0&&zz>=0&&xx<map.width&&zz<map.height&&map.cells[zz*map.width+xx].tile==='water';};
 const west=isWater(-1,0),east=isWater(1,0),north=isWater(0,-1),south=isWater(0,1);
 const shore=(dx,dz)=>{const xx=x+dx,zz=z+dz;return xx>=0&&zz>=0&&xx<map.width&&zz<map.height&&map.cells[zz*map.width+xx].tile!=='water'?map.cells[zz*map.width+xx].height:null;};
 const westBank=!west?shore(-1,0):null,eastBank=!east?shore(1,0):null;
 const northBank=!north?shore(0,-1):null,southBank=!south?shore(0,1):null;
 // Canonical river corner elevations are computed once per cell.
  const corner=(gx,gz)=>{
   let total=0,count=0;
   for(let zz=gz-1;zz<=gz;zz++)for(let xx=gx-1;xx<=gx;xx++){
    if(xx<0||zz<0||xx>=map.width||zz>=map.height)continue;
    const neighbor=map.cells[zz*map.width+xx];
    if(neighbor.tile==='water'){total+=neighbor.height;count++;}
   }
   return count?total/count:cell.height;
  };
  const c00=corner(x,z),c10=corner(x+1,z),c01=corner(x,z+1),c11=corner(x+1,z+1);
 for(let iz=0;iz<=n;iz++)for(let ix=0;ix<=n;ix++){
  const u=ix/n,v=iz/n;
  // Shared edge between water cells stays exact; shore edges bend inward.
  const bendX=.035*Math.sin((z+v)*9.17+(x+u)*4.1),bendZ=.035*Math.sin((x+u)*8.73-(z+v)*3.4);
  const preset=map.waterPreset||'river';
  const shoreInset={stream:.27,river:.14,wideRiver:.045,stillWater:.08}[preset]??.14;
  const left=west?0:shoreInset+bendX,right=east?0:shoreInset-bendX;
  const top=north?0:shoreInset+bendZ,bottom=south?0:shoreInset-bendZ;
  let wx=-h+s*(left+(1-left-right)*u),wz=-h+s*(top+(1-top-bottom)*v);
  // Shared vertical water edges use a canonical shoreline profile computed
  // from global grid coordinates, independent of the owning cell.
  if((ix===0&&west)||(ix===n&&east)){
   const gx=x+(ix===n?1:0);
   const topOpen=isWater(gx-x-1,-1)||isWater(gx-x,-1);
   const bottomOpen=isWater(gx-x-1,1)||isWater(gx-x,1);
   const bend=.035*Math.sin(gx*8.73-(z+v)*3.4);
   const t=topOpen?0:shoreInset+bend,b=bottomOpen?0:shoreInset-bend;
   wz=-h+s*(t+(1-t-b)*v);
  }
  // Apply the same canonical rule to shared horizontal water edges.
  if((iz===0&&north)||(iz===n&&south)){
   const gz=z+(iz===n?1:0);
   const leftOpen=isWater(-1,gz-z-1)||isWater(-1,gz-z);
   const rightOpen=isWater(1,gz-z-1)||isWater(1,gz-z);
   const bend=.035*Math.sin(gz*9.17+(x+u)*4.1);
   const l=leftOpen?0:shoreInset+bend,r=rightOpen?0:shoreInset-bend;
   wx=-h+s*(l+(1-l-r)*u);
  }
  const level=c00*(1-u)*(1-v)+c10*u*(1-v)+c01*(1-u)*v+c11*u*v;
  water.vertices.push(wx,level+.015,wz);
  // Lift the exposed riverbed towards the adjacent bank elevation; keep the
  // center submerged and avoid hard vertical cuts at water-to-land borders.
  const depth=.12+Math.max(0,Math.min(.22,(1-Math.abs(2*u-1))*(1-Math.abs(2*v-1))*.22));
  let bank=level-depth;
  if(westBank!==null)bank=Math.max(bank,level-depth+(westBank-level+depth)*Math.pow(1-u,4));
  if(eastBank!==null)bank=Math.max(bank,level-depth+(eastBank-level+depth)*Math.pow(u,4));
  if(northBank!==null)bank=Math.max(bank,level-depth+(northBank-level+depth)*Math.pow(1-v,4));
  if(southBank!==null)bank=Math.max(bank,level-depth+(southBank-level+depth)*Math.pow(v,4));
  // Keep the riverbed submerged: raised bank triangles must never pierce the water surface.
  // The visible shoreline is handled by the neighboring land mesh, not an exposed bed cap.
  bed.vertices.push(wx,Math.min(bank,level-.045),wz);
 }
 for(let iz=0;iz<n;iz++)for(let ix=0;ix<n;ix++){
  const k=iz*(n+1)+ix;
  for(const mesh of [water,bed])mesh.indices.push(k,k+n+1,k+n+2,k,k+n+2,k+1);
 }
 return {water,bed};
}

// River flow follows the lowest adjacent water cell; isolated pools remain still.
// Direction is metadata only, so no additional per-cell geometry or draw calls.
export function riverFlowAt(map,x,z){
 const index=z*map.width+x,cell=map.cells[index];
 if(!cell||cell.tile!=='water')return {dx:0,dz:0,speed:0};
 let target=null,drop=0;
 for(const [dx,dz] of [[0,1],[1,0],[0,-1],[-1,0]]){
  const nx=x+dx,nz=z+dz;
  if(nx<0||nz<0||nx>=map.width||nz>=map.height)continue;
  const neighbor=map.cells[nz*map.width+nx];
  if(neighbor.tile!=='water')continue;
  const delta=cell.height-neighbor.height;
  if(delta>drop+1e-6){drop=delta;target={dx,dz};}
 }
 return target?{...target,speed:Math.min(2.5,.12+Math.sqrt(drop)*.65)}:{dx:0,dz:0,speed:0};
}
