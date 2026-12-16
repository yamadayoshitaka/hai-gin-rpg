import {ROYAL_TOWN_PLAN as plan,royalTownDimensions} from './royal-town-expansion.mjs';
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
const smooth=t=>{t=clamp(t,0,1);return t*t*(3-2*t)};
export function royalTownTerrain(width,depth){
 const size=royalTownDimensions(width,depth);
 function height(x,z){
  const u=2*x/size.width,v=2*z/size.depth;
  const hill=smooth((.78-v)/1.4)*smooth((1.12-Math.abs(u))/.65);
  const plateau=smooth((.38-Math.abs(u))/.12)*smooth((.34-Math.abs(v+.76))/.13);
  return 40*Math.max(hill,plateau);
 }
 const points=new Map([...plan.districts,...plan.gates].map(d=>[d.id,{x:d.x*size.width/2,z:d.z*size.depth/2}]));
 const roads=plan.roads.map(ids=>ids.map(id=>{const p=points.get(id);return {...p,y:height(p.x,p.z),id}}));
 return {size,height,roads,castle:{...points.get('castle'),y:40}};
}
export function sampleRoyalTown(width,depth,resolution=129){
 const t=royalTownTerrain(width,depth),vertices=[];
 for(let j=0;j<resolution;j++)for(let i=0;i<resolution;i++){
  const x=(i/(resolution-1)-.5)*t.size.width,z=(j/(resolution-1)-.5)*t.size.depth;
  vertices.push(t.height(x,z));
 }
 return {size:t.size,resolution,heights:vertices,roads:t.roads,castle:t.castle};
}
