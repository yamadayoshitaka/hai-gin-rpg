import {compileBuilding} from './building-compiler.mjs';
import {registeredBuildingDefinition} from './object-registration-optimization.mjs';
import {buildingPlacementBounds} from './map-studio-buildings.mjs';
// Read the authored 2D stage; this module only selects an overlapping view.
const TILE=5,CENTER=280,CASTLE=75,OUTER=Math.sqrt(11)*75;
export const CAPITAL_STAGE_IDS=Object.freeze(['castle','north','east','south','west','field']);
export function capitalStageAt(x,z,plan=CAPITAL_STAGE_PLAN){
 const center=plan.size/2,dx=x-center,dz=z-center;
 if(Math.max(Math.abs(dx),Math.abs(dz))<=plan.castleWidth/2)return 'castle';
 if(Math.max(Math.abs(dx),Math.abs(dz))>plan.outerHalfExtent)return 'field';
 return Math.abs(dx)>Math.abs(dz)?dx>0?'east':'west':dz>0?'south':'north';
}
export const CAPITAL_STAGE_PLAN=Object.freeze({id:'celestia-capital',units:'m',size:560,castleWidth:150,townAreaRatio:10,outerHalfExtent:OUTER,stages:CAPITAL_STAGE_IDS});
export function capitalRegion(data,cx=data?.spawn?.[0],cz=data?.spawn?.[1],extent=24){
 if(data?.stageId!=='celestia-capital'||data.tileSize!==TILE||!Array.isArray(data.sections)||!Number.isFinite(cx)||!Number.isFinite(cz))throw Error('王都2Dマップが不正です');
 const {width,height,rows,heightRows,palette}=data;
 const w=Math.min(width,Math.max(24,Math.floor(extent))),h=Math.min(height,w),x0=Math.max(0,Math.min(width-w,Math.floor(cx)-Math.floor(w/2))),z0=Math.max(0,Math.min(height-h,Math.floor(cz)-Math.floor(h/2))),wx=x0*TILE,wz=z0*TILE;
 const grid=(a,b,n,m)=>({tiles:Array.from({length:m},(_,j)=>Array.from(rows[b+j].slice(a,a+n),v=>palette[v])).flat(),heights:heightRows.slice(b,b+m+1).flatMap(r=>r.slice(a,a+n+1))});
 const {tiles,heights}=grid(x0,z0,w,h);
 if(tiles.length!==w*h||heights.length!==(w+1)*(h+1)||tiles.some(v=>!v))throw Error('王都タイル配置が不正です');
 const list=key=>data.sections.flatMap(s=>(s[key]||[]).map(p=>({...p,stageId:data.stageId,sectionId:s.id})));
 const local=p=>({...p,position:[p.position[0]-wx,p.position[1],p.position[2]-wz]});
 const inside=(p,pad=0,footprint=false)=>{const [x,,z]=p.position,[a,b]=footprint?(p.halfExtent||[0,0]):[0,0];return x+a+pad>=wx&&x-a-pad<wx+w*TILE&&z+b+pad>=wz&&z-b-pad<wz+h*TILE;};
 const buildings=list('buildings'),vegetation=list('vegetation'),props=list('props'),near=buildings.filter(p=>inside(p,0,true)),nearIds=new Set(near.map(p=>p.id));
 const farW=width,farH=height,fx=0,fz=0;
 return {version:1,width:w,height:h,region:[x0,z0],continentOrigin:[wx,wz],capitalStagePlan:data.plan,stageId:data.stageId,layoutRevision:data.revision,tiles,heights,buildings:near.map(local),vegetation:vegetation.filter(p=>inside(p)).map(local),guardrails:[],enemies:list('enemies').filter(p=>inside(p)).map(local),props:props.filter(p=>inside(p)).map(local),entrances:[],scenery:{buildings:buildings.filter(p=>!nearIds.has(p.id)&&(Math.max(...(p.halfExtent||[0,0]))>=3&&!p.objectId.startsWith('arch-assembly-guardrail-')||inside(p,60,true))).map(local),vegetation:vegetation.filter(p=>!inside(p)&&inside(p,160)).map(local),props:props.filter(p=>!inside(p)&&inside(p,160)).map(local),ground:{width:farW,height:farH,...grid(fx,fz,farW,farH),offset:[fx*TILE-wx,fz*TILE-wz]}},spawn:{characterId:'test-person',x:Math.max(.5,Math.min(w-.5,cx-x0+.5)),z:Math.max(.5,Math.min(h-.5,cz-z0+.5))}};
}
export function capitalWorldPosition(map,x,z){return [map.region[0]*TILE+x*TILE,map.region[1]*TILE+z*TILE];}

// Sparse edits persist by stable stage coordinates rather than replacing the
// entire overlapping window. Reload and neighboring windows see the same edits.
export function createCapitalEditor(source,master,initial={}){
 const clone=()=>structuredClone(source),edits={tiles:{},heights:{},buildings:{},enemies:{},props:{},...initial};
 const objects=new Map(master.objects.map(o=>[o.id,o]));
 const definitions=new Map(),extents=new Map();
 const footprint=p=>{
  const o=objects.get(p.objectId);if(!o)return [0,0];
  const yaw=p.yaw??0,scale=p.scale??1,key=JSON.stringify([p.objectId,yaw,scale]);
  if(extents.has(key))return extents.get(key);
  if(!definitions.has(p.objectId))definitions.set(p.objectId,registeredBuildingDefinition(master,p.objectId)||compileBuilding(master,p.objectId));
  const {min,max}=buildingPlacementBounds(definitions.get(p.objectId),{position:[0,0,0],yaw,scale});
  const extent=[Math.max(Math.abs(min[0]),Math.abs(max[0])),Math.max(Math.abs(min[2]),Math.abs(max[2]))];
  extents.set(key,extent);return extent;
 };
 const data=()=>{const s=clone();for(const [k,v] of Object.entries(edits.tiles)){const [x,z]=k.split(',').map(Number);const i=s.palette.indexOf(v);if(i<0){s.palette.push(v)}if(s.rows[z]&&x>=0&&x<s.width)s.rows[z][x]=i<0?s.palette.length-1:i}
  for(const [k,v] of Object.entries(edits.heights)){const [x,z]=k.split(',').map(Number);if(s.heightRows[z]&&x>=0&&x<=s.width&&Number.isFinite(v))s.heightRows[z][x]=v;}
  for(const key of ['buildings','enemies','props']){const changes=edits[key];for(const section of s.sections)section[key]=(section[key]||[]).filter(p=>!Object.hasOwn(changes,p.id));for(const p of Object.values(changes)){if(!p)continue;const section=s.sections.find(a=>a.id===capitalStageAt(p.position[0],p.position[2],s.plan));if(section)section[key].push({...p,...(key==='buildings'?{halfExtent:footprint(p)}:{})})}}
  for(const section of s.sections)for(const p of section.buildings||[])p.halfExtent=footprint(p);
  return s;};
 function region(cx,cz){return capitalRegion(data(),cx,cz)}
 function capture(map){const [u,v]=map.region,[wx,wz]=map.continentOrigin,base=capitalRegion(source,u+map.width/2,v+map.height/2,map.width);
  for(let j=0;j<map.height;j++)for(let i=0;i<map.width;i++){const k=(u+i)+','+(v+j),n=j*map.width+i;if(map.tiles[n]!==base.tiles[n])edits.tiles[k]=map.tiles[n];else delete edits.tiles[k]}
  for(let j=0;j<=map.height;j++)for(let i=0;i<=map.width;i++){const k=(u+i)+','+(v+j),n=j*(map.width+1)+i;if(map.heights[n]!==base.heights[n])edits.heights[k]=map.heights[n];else delete edits.heights[k]}
  // Compare against the currently edited region; a removed object is a tombstone.
  const prev=region(u+map.width/2,v+map.height/2);
  for(const key of ['buildings','enemies','props']){const current=new Map((map[key]||[]).map(p=>[p.id,p]));for(const p of prev[key]||[])if(!current.has(p.id))edits[key][p.id]=null;
   for(const p of current.values()){const old=(prev[key]||[]).find(q=>q.id===p.id);if(old&&JSON.stringify(old)===JSON.stringify(p))continue;const {sectionId,...q}=p;edits[key][p.id]={...q,position:[p.position[0]+wx,p.position[1],p.position[2]+wz]};}}
  return edits;
 }
 return {region,capture,edits,exportData:data};
}
