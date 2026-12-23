import {terrainMesh,boundaryMesh,placementTransform,rockFormationMesh,waterfallMesh,smoothTerrainCorners,smoothTerrainCellMesh} from './terrain.mjs';
import {normalizeWorld} from './environment.mjs';
export function compileMap(map,tiles,assets){
 const groups=new Map(),s=map.cellSizeM,corners=smoothTerrainCorners(map,tiles);
 map.cells.forEach((c,i)=>{const tile=tiles.get(c.tile),m=smoothTerrainCellMesh(map,tiles,i%map.width,Math.floor(i/map.width),corners),x=(i%map.width+.5)*s,z=(Math.floor(i/map.width)+.5)*s;let g=groups.get(tile.id);if(!g){g={id:tile.id,color:tile.color,materialId:tile.materialId,vertices:[],indices:[],uvs:[]};groups.set(tile.id,g)}const offset=g.vertices.length/3;for(let k=0;k<m.vertices.length;k+=3){const worldX=m.vertices[k]+x,worldZ=m.vertices[k+2]+z;g.vertices.push(worldX,m.vertices[k+1],worldZ);g.uvs.push(worldX/2,worldZ/2)}g.indices.push(...m.indices.map(n=>n+offset));});
 // Rock detail is grouped into one draw call; collision remains on the source terrain.
 const rocks={id:'rock-detail',color:'#747b79',materialId:'STONE',vertices:[],indices:[],uvs:[]};
 map.cells.forEach((cell,i)=>{if(cell.tile!=='rock')return;const x=i%map.width,z=Math.floor(i/map.width),mesh=rockFormationMesh(x,z,cell.height,s),offset=rocks.vertices.length/3;for(let j=0;j<mesh.vertices.length;j+=3){const worldX=mesh.vertices[j]+(x+.5)*s,worldZ=mesh.vertices[j+2]+(z+.5)*s;rocks.vertices.push(worldX,mesh.vertices[j+1],worldZ);rocks.uvs.push(worldX/2,worldZ/2)}for(const index of mesh.indices)rocks.indices.push(index+offset);});
 if(rocks.indices.length)groups.set('rock-detail',rocks);
 const falls=waterfallMesh(map,tiles);if(falls.indices.length)groups.set('waterfall',{id:'waterfall',color:'#a5d8e8',materialId:'TERRAIN_WATER',...falls});
 const edges=boundaryMesh(map,tiles);if(edges.indices.length)groups.set('boundary',{id:'boundary',color:'#796a55',materialId:'STONE',...edges});
 const models={},instances=map.instances.map(p=>{const row=assets.get(p.assetId);if(!row?.candidateModel)throw Error('missing asset '+p.assetId);models[p.assetId]=row.candidateModel;return {assetId:p.assetId,widthCells:p.widthCells??null,depthCells:p.depthCells??null,placementType:p.placementType||'free',...placementTransform(p,map,tiles)}});
 return {format:'silver-reign-map',version:1,world:normalizeWorld(map.world),width:map.width,height:map.height,cellSizeM:s,terrain:[...groups.values()],models,instances,walkCells:map.cells.map(c=>({height:c.height,effect:c.effect||'normal',shape:tiles.get(c.tile).shape,walkable:tiles.get(c.tile).walkable}))};
}
