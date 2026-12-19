import {createOptimizationChunkIndex} from './optimization-chunk-index.mjs';

// DEV encounter placement; world coordinates (metres) are stable across overlapping regions.
export const ENEMY_PREVIEW=Object.freeze({modelRef:'commander-female',fieldSpacingM:16,dungeonSpacingM:12,visibleRadiusM:48,maxVisible:18,detailEnterM:6.5,detailRetainM:8,updateMs:200});
const hash=(a,b)=>((Math.imul(a+101,73856093)^Math.imul(b+103,19349663))>>>0)/4294967296;
export function planPreviewEnemies(map,p,{heightAt,canPlace=()=>true}={}){
 if(!map||!p||(!map.continentOrigin&&!map.interior)||typeof heightAt!=='function')return [];
 const t=p.tileSize,origin=map.continentOrigin||[0,0],step=map.interior?ENEMY_PREVIEW.dungeonSpacingM:ENEMY_PREVIEW.fieldSpacingM;
 const prefix=map.interior?'dungeon:'+map.interior.id+':'+map.interior.level:'eryndor';
 const result=[],radius=.5;
 const walk=(x,z)=>{const i=Math.floor(x/t),j=Math.floor(z/t);return i>=0&&j>=0&&i<p.width&&j<p.height&&!!p.collision[j*p.width+i]&&(!map.interior||map.interior.walkableTiles.includes(map.tiles[j*p.width+i]));};
 for(let j=Math.floor(origin[1]/step);j<=Math.floor((origin[1]+p.height*t)/step);j++)for(let i=Math.floor(origin[0]/step);i<=Math.floor((origin[0]+p.width*t)/step);i++){
  const seed=hash(i,j),wx=(i+.5)*step+(seed-.5)*step*.25,wz=(j+.5)*step+(hash(j,i)-.5)*step*.25,x=wx-origin[0],z=wz-origin[1];
  if(![[0,0],[-radius,-radius],[radius,-radius],[-radius,radius],[radius,radius]].every(([a,b])=>walk(x+a,z+b)))continue;
  const y=heightAt(p,x/t,z/t);if(!Number.isFinite(y)||![[radius,0],[-radius,0],[0,radius],[0,-radius]].every(([a,b])=>Math.abs(heightAt(p,(x+a)/t,(z+b)/t)-y)<=radius*.7))continue;
  if(map.interior&&[map.spawn,map.interior.exit,map.interior.stairsUp,map.interior.stairsDown].filter(Boolean).some(s=>Math.hypot(x-s.x*t,z-s.z*t)<4))continue;
  if(!canPlace(x,y,z,radius))continue;
  result.push({id:prefix+':'+i+':'+j,partyId:prefix+':party:'+i+':'+j,modelRef:ENEMY_PREVIEW.modelRef,position:[x,y,z],worldPosition:[wx,wz],yaw:seed*Math.PI*2,state:'preview'});
 }
 return result;
}
export function selectPreviewEnemies(placements,x,z,{previousDetail=null,quality=0,enabled=true}={}){
 if(!enabled)return {visible:[],detail:null};
 const visible=placements.map(enemy=>({enemy,d:Math.hypot(enemy.position[0]-x,enemy.position[2]-z)})).filter(a=>a.d<=ENEMY_PREVIEW.visibleRadiusM).sort((a,b)=>a.d-b.d||a.enemy.id.localeCompare(b.enemy.id)).slice(0,ENEMY_PREVIEW.maxVisible);
 const keep=visible.find(a=>a.enemy.id===previousDetail&&a.d<=ENEMY_PREVIEW.detailRetainM);
 const candidate=keep||visible.find(a=>a.d<=ENEMY_PREVIEW.detailEnterM);
 return {visible:visible.map(a=>a.enemy),detail:quality>=3?null:candidate?.enemy??null};
}
export function worldCameraTarget({interior=false,nearBuilding=false,nearEnemy=false,moving=false}={}){
 if(interior)return {distance:3.2,height:.8};
 if(nearEnemy)return {distance:5.5,height:2.6};
 if(nearBuilding)return {distance:6,height:3.1};
 return moving?{distance:9,height:5.3}:{distance:8,height:4.7};
}
export function smoothWorldCamera(previous,target,dt){const k=1-Math.exp(-Math.max(0,Math.min(.1,dt))*5);return previous?{distance:previous.distance+(target.distance-previous.distance)*k,height:previous.height+(target.height-previous.height)*k}:{...target};}

// Shared spatial index, built once per collision array. Never alter collision geometry.
const partIndexes=new WeakMap();
export function localBuildingParts(parts,x,z,radius=0){
 if(!parts?.length)return [];
 let index=partIndexes.get(parts);if(!index){index=createOptimizationChunkIndex(12);for(let i=0;i<parts.length;i++){const part=parts[i];index.upsert({id:String(i),boundsM:[part.min[0],part.min[2],part.max[0],part.max[2]],part});}partIndexes.set(parts,index);}
 return index.query([x-radius,z-radius,x+radius,z+radius]).map(q=>q.part);
}
export function pointBlocked(parts,x,y,z,radius=.2){return parts.some(p=>y+radius>=p.min[1]&&y-radius<=p.max[1]&&x+radius>=p.min[0]&&x-radius<=p.max[0]&&z+radius>=p.min[2]&&z-radius<=p.max[2]);}
