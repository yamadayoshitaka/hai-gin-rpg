import {terrainMesh,boundaryMesh,placementTransform,waterfallMesh,smoothTerrainCorners,smoothTerrainCellMesh,riverLayerMeshes,riverFlowAt} from './terrain.mjs';
import {normalizeWorld} from './environment.mjs';
export function compileMap(map,tiles,assets){
 const groups=new Map(),s=map.cellSizeM,corners=smoothTerrainCorners(map,tiles);
 // Precompute a 2-cell rock neighborhood once; avoid a full-map scan for each tile.
 const rockNearby=new Uint8Array(map.cells.length),rockNearby3=new Uint8Array(map.cells.length);
 map.cells.forEach((cell,i)=>{if(cell.tile!=='rock')return;const rx=i%map.width,rz=Math.floor(i/map.width);for(let z=Math.max(0,rz-2);z<=Math.min(map.height-1,rz+2);z++)for(let x=Math.max(0,rx-2);x<=Math.min(map.width-1,rx+2);x++)rockNearby[z*map.width+x]=1;for(let z=Math.max(0,rz-3);z<=Math.min(map.height-1,rz+3);z++)for(let x=Math.max(0,rx-3);x<=Math.min(map.width-1,rx+3);x++)rockNearby3[z*map.width+x]=1;});
 // Terrain transitions are classified per triangle using a deterministic warped
 // world-space boundary, avoiding straight rectangular grass/rock tile seams.
 const addTriangle=(tile,positions)=>{let g=groups.get(tile.id);if(!g){g={id:tile.id,color:tile.color,materialId:tile.materialId,vertices:[],indices:[],uvs:[]};groups.set(tile.id,g)}
  const offset=g.vertices.length/3;for(const [vx,vy,vz] of positions){g.vertices.push(vx,vy,vz);g.uvs.push(vx/2,vz/2)}g.indices.push(offset,offset+1,offset+2);
 };
 const transitionTile=(x,z,origin)=>{
  const wx=x/s,wz=z/s;
  const warpX=Math.sin(wz*5.71+wx*1.31)*.22+Math.sin(wx*11.3+wz*3.7)*.07;
  const warpZ=Math.cos(wx*5.13-wz*1.27)*.22+Math.cos(wz*10.7-wx*2.9)*.07;
  const cx=Math.max(0,Math.min(map.width-1,Math.floor(wx+warpX)));
  const cz=Math.max(0,Math.min(map.height-1,Math.floor(wz+warpZ)));
  const other=tiles.get(map.cells[cz*map.width+cx].tile);
  return other&&['rock','grass','soil'].includes(other.id)&&['rock','grass','soil'].includes(origin.id)?other:origin;
 };
 map.cells.forEach((cell,i)=>{
  const tx=i%map.width,tz=Math.floor(i/map.width),tile=tiles.get(cell.tile);
  if(tile.id==='water'){
   const layers=riverLayerMeshes(map,tx,tz),cx=(tx+.5)*s,cz=(tz+.5)*s;
   const bedTile=tiles.get('soil')||tile;
   for(const [mesh,material] of [[layers.bed,bedTile],[layers.water,tile]]){
    let g=groups.get(material.id);
    if(!g){g={id:material.id,color:material.color,materialId:material.materialId,vertices:[],indices:[],uvs:[]};groups.set(material.id,g);}
    const offset=g.vertices.length/3;
    for(let k=0;k<mesh.vertices.length;k+=3){
     const wx=mesh.vertices[k]+cx,wz=mesh.vertices[k+2]+cz;
     g.vertices.push(wx,mesh.vertices[k+1],wz);
     g.uvs.push(wx/2,wz/2);
    }
    for(const index of mesh.indices)g.indices.push(offset+index);
   }
   // Lightweight shared foam ribbons along exposed river banks (one batched mesh).
   const foam=groups.get('water-foam')||{id:'water-foam',color:'#d9f5f1',materialId:'TERRAIN_WATER',vertices:[],indices:[],uvs:[]};
   groups.set('water-foam',foam);
   const n=6,water=layers.water.vertices;
   const addFoam=(a,b)=>{
    const ax=water[a*3]+cx,az=water[a*3+2]+cz,bx=water[b*3]+cx,bz=water[b*3+2]+cz;
    const dx=bx-ax,dz=bz-az,len=Math.hypot(dx,dz);
    if(len<.001)return;
    const nx=-dz/len*.035,nz=dx/len*.035,ay=water[a*3+1]+.026,by=water[b*3+1]+.026;
    const k=foam.vertices.length/3;
    foam.vertices.push(ax-nx,ay,az-nz,ax+nx,ay,az+nz,bx-nx,by,bz-nz,bx+nx,by,bz+nz);
    foam.uvs.push(0,0,1,0,0,1,1,1);
    foam.indices.push(k,k+2,k+1,k+1,k+2,k+3);
   };
   const wet=(x,z)=>x>=0&&z>=0&&x<map.width&&z<map.height&&map.cells[z*map.width+x].tile==='water';
   if(!wet(tx-1,tz))for(let k=0;k<n;k++)addFoam(k*(n+1),(k+1)*(n+1));
   if(!wet(tx+1,tz))for(let k=0;k<n;k++)addFoam(k*(n+1)+n,(k+1)*(n+1)+n);
   if(!wet(tx,tz-1))for(let k=0;k<n;k++)addFoam(k,k+1);
   if(!wet(tx,tz+1))for(let k=0;k<n;k++)addFoam(n*(n+1)+k,n*(n+1)+k+1);
   // Sparse deterministic bank stones: one shared indexed rock mesh, no draw call per stone.
   const stones=groups.get('water-bank-rock')||{id:'water-bank-rock',color:'#817e73',materialId:'STONE',vertices:[],indices:[],uvs:[]};
   groups.set('water-bank-rock',stones);
   const addStone=(u,v,seed)=>{
    const k=(Math.round(v*6)*7+Math.round(u*6))*3;
    const x=water[k]+cx,z=water[k+2]+cz;
    const scale=s*(.07+.025*Math.sin(seed*2.7)**2);
    const y=water[k+1]-.035;
    const start=stones.vertices.length/3;
    const pts=[[0,scale*.8,0],[-scale,0,-scale*.55],[scale*.85,-scale*.15,-scale*.4],[scale*.55,-scale*.08,scale],[-scale*.75,-scale*.12,scale*.65]];
    for(const [px,py,pz] of pts){stones.vertices.push(x+px,y+py,z+pz);stones.uvs.push((x+px)/2,(z+pz)/2);}
    for(const [a,b,c] of [[0,1,2],[0,2,3],[0,3,4],[0,4,1],[1,4,3],[1,3,2]])stones.indices.push(start+a,start+b,start+c);
   };
   const hash=(tx*73856093^tz*19349663)>>>0;
   if(hash%3===0){
    if(!wet(tx-1,tz))addStone(0,.5,hash);
    else if(!wet(tx+1,tz))addStone(1,.5,hash);
    else if(!wet(tx,tz-1))addStone(.5,0,hash);
    else if(!wet(tx,tz+1))addStone(.5,1,hash);
   }
   return;
  }
  const mesh=smoothTerrainCellMesh(map,tiles,tx,tz,corners,rockNearby3),cx=(tx+.5)*s,cz=(tz+.5)*s;
  const vertices=mesh.vertices;
  const mixed=tile.id==='rock'||(['grass','soil'].includes(tile.id)&&rockNearby[i]===1);
  if(!mixed){let g=groups.get(tile.id);if(!g){g={id:tile.id,color:tile.color,materialId:tile.materialId,vertices:[],indices:[],uvs:[]};groups.set(tile.id,g)}
   const offset=g.vertices.length/3;for(let k=0;k<vertices.length;k+=3){const wx=vertices[k]+cx,wz=vertices[k+2]+cz;g.vertices.push(wx,vertices[k+1],wz);g.uvs.push(wx/2,wz/2)}g.indices.push(...mesh.indices.map(id=>id+offset));return;
  }
  for(let k=0;k<mesh.indices.length;k+=3){
   const ids=mesh.indices.slice(k,k+3),points=ids.map(id=>[vertices[id*3]+cx,vertices[id*3+1],vertices[id*3+2]+cz]);
   const midX=(points[0][0]+points[1][0]+points[2][0])/3,midZ=(points[0][2]+points[1][2]+points[2][2])/3;
   addTriangle(mixed?transitionTile(midX,midZ,tile):tile,points);
  }
 });
 // Rock chips now contribute to the continuous graded terrain mesh; no repeated cone overlays.
 const falls=waterfallMesh(map,tiles);if(falls.indices.length)groups.set('waterfall',{id:'waterfall',color:'#a5d8e8',materialId:'TERRAIN_WATER',...falls});
 const edges=boundaryMesh(map,tiles);if(edges.indices.length)groups.set('boundary',{id:'boundary',color:'#796a55',materialId:'STONE',...edges});
 // One dominant flow vector per compiled region, preserving one shared animated water texture.
 let flowX=0,flowZ=0,flowCount=0;
 for(let z=0;z<map.height;z++)for(let x=0;x<map.width;x++){
  const flow=riverFlowAt(map,x,z);
  if(flow.speed>0){flowX+=flow.dx*flow.speed;flowZ+=flow.dz*flow.speed;flowCount++;}
 }
 const presetSpeeds={stream:0.7,river:1.3,wideRiver:1.8,stillWater:0};
 const selectedPreset=Object.hasOwn(presetSpeeds,map.waterPreset)?map.waterPreset:'river';
 const flowMultiplier=presetSpeeds[selectedPreset]/1.3;
 const waterFlow=flowCount?{dx:flowX/flowCount*flowMultiplier,dz:flowZ/flowCount*flowMultiplier}:{dx:0,dz:0};
 const models={},instances=map.instances.map(p=>{const row=assets.get(p.assetId);if(!row?.candidateModel)throw Error('missing asset '+p.assetId);models[p.assetId]=row.candidateModel;return {assetId:p.assetId,widthCells:p.widthCells??null,depthCells:p.depthCells??null,placementType:p.placementType||'free',...placementTransform(p,map,tiles),assemblyParts:(p.placementType==='assembly'&&Array.isArray(row.assemblyParts))?row.assemblyParts.filter(part=>part&&typeof part.model==='string'&&Array.isArray(part.position)&&part.position.length===3).map(part=>({assetId:part.assetId,model:part.model,position:part.position,rotation:part.rotation||[0,0,0],scale:part.scale||[1,1,1]})):[]}});
 return {format:'silver-reign-map',version:1,world:normalizeWorld(map.world),width:map.width,height:map.height,cellSizeM:s,terrain:[...groups.values()],waterAssembly:{id:'ASSY_WATER_FLOW_001',preset:selectedPreset,approved:false},waterFlow,models,instances,walkCells:map.cells.map(c=>({tile:c.tile,height:c.height,effect:c.effect||'normal',shape:tiles.get(c.tile).shape,walkable:tiles.get(c.tile).walkable}))};
}
