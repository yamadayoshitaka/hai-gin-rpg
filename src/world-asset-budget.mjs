// Shared visual-only budget. Never remove or change collision / interaction nodes.
export const PIXEL8A=Object.freeze({targetMs:16.67,triangles:180000,bytes:96*1024*1024,draws:350,concurrent:2,cell:64,near:24,retain:32});
export function pressureSample(previous,ms){
 const avg=previous.avg*.85+Math.max(1,Math.min(250,ms))*.15;
 let high=avg>28?previous.high+1:0,low=avg<18?previous.low+1:0,level=previous.level;
 if(high>=12){level=Math.min(2,level+1);high=0}if(low>=120){level=Math.max(0,level-1);low=0}
 return {avg,level,high,low};
}
export function indexPlacements(placements,cell=64){
 const cells=new Map();for(const p of placements){if(!Number.isFinite(p.x)||!Number.isFinite(p.z))throw Error('Invalid placement');const k=Math.floor(p.x/cell)+','+Math.floor(p.z/cell);if(!cells.has(k))cells.set(k,[]);cells.get(k).push(p)}return cells;
}
export function planVisuals(cells,assets,position,{previous=new Map(),pressure=0,velocity={x:0,z:0},visible=()=>true,occluded=()=>false,profile=PIXEL8A,range=550}={}){
 const scale=[1,.75,.5][pressure]??.5,limit=profile.triangles*scale,drawLimit=profile.draws*scale;
 const x=position.x,z=position.z,px=x+Math.max(-64,Math.min(64,velocity.x||0)),pz=z+Math.max(-64,Math.min(64,velocity.z||0));
 const candidates=[];const radius=Math.ceil((range+profile.retain+64)/profile.cell);
 for(let i=Math.floor(x/profile.cell)-radius;i<=Math.floor(x/profile.cell)+radius;i++)for(let j=Math.floor(z/profile.cell)-radius;j<=Math.floor(z/profile.cell)+radius;j++)for(const p of cells.get(i+','+j)??[]){
  const a=assets[p.id];if(!a)continue;const d=Math.max(0,Math.hypot(x-p.x,z-p.z)-(a.radius??0)),old=previous.get(p.key);
  if(d>range+(old?profile.retain:0))continue;const near=d<=profile.near;
  if(!near&&(!visible(p,a)||occluded(p,a)))continue;
  const forward=Math.hypot(px-p.x,pz-p.z);candidates.push({p,a,d,near,score:d+forward*.25});
 }
 candidates.sort((a,b)=>Number(b.near)-Number(a.near)||a.score-b.score||String(a.p.key).localeCompare(String(b.p.key)));
 let triangles=0,draws=0,bytes=0;const wanted=new Map(),resources=new Set();
 for(const {p,a,d,near} of candidates){
  const old=previous.get(p.key),v=a.variants??[];let desired=near?0:d<(old?.level===1?100:88)?1:d<(old?.level===2?225:200)?2:3;
  if(!near&&pressure===2)desired=Math.max(desired,2);
  const options=v.filter(t=>t.level>=desired).sort((a,b)=>a.level-b.level);
  if(!options.length)options.push(...v.slice().sort((a,b)=>b.level-a.level));
  for(const t of options){const key=t.url,additional=resources.has(key)?0:t.bytes;
   if(!near&&(triangles+t.triangles>limit||draws+t.draws>drawLimit||bytes+additional>profile.bytes))continue;
   // Near gameplay/inspection quality is protected; oversubscription is reported, not hidden.
   if(near&&t.level!==0&&v.some(i=>i.level===0))continue;
   wanted.set(p.key,{...t,p});resources.add(key);triangles+=t.triangles;draws+=t.draws;bytes+=additional;break;
  }
 }
 return {wanted,triangles,draws,bytes,overBudget:triangles>limit||draws>drawLimit||bytes>profile.bytes};
}
