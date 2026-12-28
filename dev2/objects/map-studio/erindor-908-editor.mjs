import {buildSceneryPackage} from './sector-scenery-package.mjs';
import {createField} from './erindor-field-908.mjs';
const read=async name=>{const r=await fetch(new URL(name,import.meta.url));if(!r.ok)throw Error(name+' HTTP '+r.status);return r.json()};
const [mainland,islands,network]=await Promise.all(['erindor-mainland-800.json','erindor-islands-108.json','erindor-network-908.json'].map(read));
const field=createField(mainland,islands,network);
const by=new Map(field.sectors.map(s=>[s.id,s]));
export const sectorIds=Object.freeze([...by.keys()]);
function key(layout,id){if(!/^[\w-]+\.json$/.test(layout)||!by.has(id))throw Error('invalid sector');return layout+':'+id}
export const sectorDraftKey=(layout,id)=>'dev2-erindor-908-v1-draft:'+key(layout,id);
export const sectorTransferKey=(layout,id)=>'dev2-erindor-908-v1-viewer:'+key(layout,id);
export function createLandSector(id,assets){
 const s=by.get(id);if(!s)throw Error('unknown sector '+id);
 const placements=[];
 for(let z=0;z<90;z++)for(let x=0;x<120;x++){
  const c=field.cell(s,x,z);
  if(!assets.has(c.tileId))throw Error('unregistered asset '+c.tileId);
  const height=c.cornerHeightsM.reduce((a,b)=>a+b,0)/4;const h=c.cornerHeightsM;
  placements.push({...c,assetId:c.tileId,height,cornerOffsetsM:[h[0]-height,h[1]-height,h[3]-height,h[2]-height],rotation:0,layer:0,scale:[1,1,1]});
 }
 for(let z=3;z<90;z+=7)for(let x=3;x<120;x+=7){
  const c=field.cell(s,x,z);if(s.stageId||c.road||c.river||c.slopeAngleDeg>30)continue;
  const h=c.cornerHeightsM.reduce((a,b)=>a+b,0)/4;
  const hash=((Math.imul(s.x*120+x,73856093)^Math.imul(s.z*90+z,19349663))>>>0);
  const assetId=h>1800?'P1_SMALL_STONE_V1':c.tileId==='P1_FOREST_GRASS_V1'?(hash%2?'NATURE_TREE_VOLUMETRIC_CONIFER_CANDIDATE':'NATURE_TREE_VOLUMETRIC_BROADLEAF_CANDIDATE'):hash%3===0?'P1_SMALL_STONE_V1':'P1_FERN_V1';
  if(assets.has(assetId))placements.push({assetId,x,z,height:h,rotation:hash%360,layer:1,scale:[1,1,1]});
 }
 return placements;
}
export function assertLand30(p,assets){
 if(!Array.isArray(p)||p.filter(q=>q.layer===0).length!==10800||p.some(q=>!assets.has(q.assetId)))throw Error('invalid 908 sector');
 return true;
}

// Edited 2D placements override the canonical field's corner elevations for the
// selected sector. The 3D near surface and its saved scenery must share vertices.
export function createSectorScenery(id,placements=null){
 if(!by.has(id))throw Error('unknown sector '+id);
 const corners=new Map();
 if(Array.isArray(placements))for(const p of placements){
  if(p?.layer!==0||!Number.isInteger(p.x)||!Number.isInteger(p.z)||p.x<0||p.x>=120||p.z<0||p.z>=90||!Number.isFinite(p.height)||!Array.isArray(p.cornerOffsetsM)||p.cornerOffsetsM.length!==4)continue;
  for(const [dx,dz,k] of [[0,0,0],[1,0,1],[0,1,2],[1,1,3]]){
   const v=p.height+Number(p.cornerOffsetsM[k]);if(!Number.isFinite(v))continue;
   const key=(p.z+dz)*121+p.x+dx;const prev=corners.get(key)||[0,0];corners.set(key,[prev[0]+v,prev[1]+1]);
  }
 }
 const vertexHeight=(sector,x,z)=>{
  if(sector.id!==id)return null;
  const sample=corners.get(Math.round(z)*121+Math.round(x));
  return sample&&Number.isInteger(x)&&Number.isInteger(z)?sample[0]/sample[1]:null;
 };
 return buildSceneryPackage(field,id,undefined,vertexHeight);
}
export const sectorSceneryKey=(layout,id)=>'dev2-erindor-908-v1-scenery:'+key(layout,id);
