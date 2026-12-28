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

export function createSectorScenery(id){return buildSceneryPackage(field,id)}
export const sectorSceneryKey=(layout,id)=>'dev2-erindor-908-v1-scenery:'+key(layout,id);
