import {terrainMesh,boundaryMesh,placementTransform} from './terrain.mjs';
export function compileMap(map,tiles,assets){
 const groups=new Map(),s=map.cellSizeM;
 map.cells.forEach((c,i)=>{const tile=tiles.get(c.tile),m=terrainMesh(tile,c.height,s),x=(i%map.width+.5)*s,z=(Math.floor(i/map.width)+.5)*s;let g=groups.get(tile.id);if(!g){g={id:tile.id,color:tile.color,vertices:[],indices:[]};groups.set(tile.id,g)}const offset=g.vertices.length/3;for(let k=0;k<m.vertices.length;k+=3)g.vertices.push(m.vertices[k]+x,m.vertices[k+1],m.vertices[k+2]+z);g.indices.push(...m.indices.map(n=>n+offset));});
 const edges=boundaryMesh(map,tiles);if(edges.indices.length)groups.set('boundary',{id:'boundary',color:'#796a55',...edges});
 const models={},instances=map.instances.map(p=>{const row=assets.get(p.assetId);if(!row?.candidateModel)throw Error('missing asset '+p.assetId);models[p.assetId]=row.candidateModel;return {assetId:p.assetId,...placementTransform(p,map,tiles)}});
 return {format:'silver-reign-map',version:1,width:map.width,height:map.height,cellSizeM:s,terrain:[...groups.values()],models,instances,walkCells:map.cells.map(c=>({height:c.height,shape:tiles.get(c.tile).shape,walkable:tiles.get(c.tile).walkable}))};
}
