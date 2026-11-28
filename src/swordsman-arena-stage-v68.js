import * as T from 'three';
import {STAGE_PRESETS,applyStageTerrain,stageIdentity,insideStage} from './stage-library.js?v=world60-20261117';
import {tileCanvas,makeTreeAsset,makeFenceAsset} from './shared-stage-assets.js?v=4';
export const ARENA_STAGES=STAGE_PRESETS.filter(s=>['central-plains','deep-forest','border-town','fallen-ruins','white-pass','royal-castle'].includes(s.id));
function gameTerrain(selectedStage){
const WORLD_SIZE=232;let stageData=null;if(!stageData||stageData.width!==232){const tiles=Array(232*232).fill('grass'),objects=[];for(let z=0;z<232;z++)for(let x=0;x<232;x++){const d=Math.abs(z-29-Math.sin(x*.18)*5);if(d<2)tiles[z*232+x]='stone';else if(d<4)tiles[z*232+x]='cobble';if(d>5&&x<231&&z<231&&(x*17+z*31)%71===0&&!(x<13&&z<13))objects.push({id:(x+z)%3?'tree_deciduous_001':'flower_tree_001',x,z});if(d>=3&&d<=4&&x%2===0)objects.push({id:'wood_fence',x,z})}for(let z=0;z<232;z++){const cx=116+Math.round(5*Math.sin(z*.055));for(let dx=-2;dx<=2;dx++){const x=cx+dx;if(x>=0&&x<232)tiles[z*232+x]='river'}}stageData={width:232,height:232,season:'summer',tiles,objects}}if(!Array.isArray(stageData.heights)||stageData.heights.length!==232*232)stageData.heights=Array.from({length:232*232},(_,i)=>{const x=i%232,z=Math.floor(i/232);return Math.max(0,Math.min(7,Math.round(1.8+Math.max(0,5-Math.abs(z-12-Math.sin(x*.17)*5))*.55+2.3*Math.sin(x*.19)*Math.cos(z*.14)+1.5*Math.cos((x+z)*.11))))});
// Default river follows a recessed channel with graded banks. Saved editor maps remain authoritative.
{for(let z=0;z<232;z++){const center=116+Math.round(5*Math.sin(z*.055));const banks=[];for(const dx of [-7,-6,6,7]){const x=center+dx;if(x>=0&&x<232)banks.push(stageData.heights[z*232+x])}const base=banks.length?Math.round(banks.reduce((a,b)=>a+b,0)/banks.length):4,bottom=Math.max(0,base-3);
for(let dx=-6;dx<=6;dx++){const x=center+dx;if(x<0||x>=232)continue;const i=z*232+x,d=Math.abs(dx);if(d<=2){stageData.tiles[i]='river';stageData.heights[i]=bottom}else if(d<=4){stageData.tiles[i]=d===3?'gravel':'dirt';stageData.heights[i]=Math.min(7,bottom+d-2)}else{stageData.heights[i]=Math.max(bottom,Math.min(7,Math.round(bottom+2+(base-bottom-2)*(d-4)/2)))}}}}

// Flat, buildable 24x24 pads with a gradual perimeter transition.
for(const [cx,cz] of [[75.5,195.5],[158.5,133.5],[34,44],[44,177],[189,65],[192,188]]){
 const level=4;
 for(let z=Math.floor(cz-16);z<=Math.ceil(cz+16);z++)for(let x=Math.floor(cx-16);x<=Math.ceil(cx+16);x++){
  const d=Math.max(Math.abs(x-cx),Math.abs(z-cz));
  if(x<0||z<0||x>=WORLD_SIZE||z>=WORLD_SIZE)continue;
  const i=z*WORLD_SIZE+x,weight=d<=12?1:d>=16?0:(16-d)/4;
  stageData.heights[i]=Math.round(stageData.heights[i]*(1-weight)+level*weight);
  if(d<=12)stageData.tiles[i]='grass';
 }
}
for(let z=6;z<107;z++)for(let x=6;x<107;x++){const k=z*WORLD_SIZE+x;stageData.heights[k]=3;if(stageData.tiles[k]!=='river')stageData.tiles[k]='cobble'}
// Settlement terrain: keep the entire town level, while hills remain outside.
// River and water cells are untouched. A six-cell transition avoids hard cliffs.
const settlementPlateaus=[
 {x0:16,x1:103,z0:108,z1:224,height:4},
 {x0:136,x1:223,z0:70,z1:224,height:4}
];
const prePlateauHeights=stageData.heights.slice();
for(let z=0;z<WORLD_SIZE;z++)for(let x=0;x<WORLD_SIZE;x++){
 const k=z*WORLD_SIZE+x;
 if(stageData.tiles[k]==='river'||stageData.tiles[k]==='water')continue;
 let weight=0,level=4;
 for(const p of settlementPlateaus){
  const outside=Math.max(p.x0-x,x-p.x1,p.z0-z,z-p.z1,0);
  const w=outside<=0?1:outside>=6?0:1-outside/6;
  if(w>weight){weight=w;level=p.height}
 }
 if(weight>0)stageData.heights[k]=Math.round(prePlateauHeights[k]*(1-weight)+level*weight);
}
// Level object footprints before constructing the terrain meshes.
const flatSites=[
 [42,145,11,13],[88,148,10,10],[170,92,12,11],[184,155,11,10],
 [48,184,10,10],[188,183,10,10],
 ...[[158,35],[183,32],[208,38],[155,59],[211,60],
 [30,121],[58,123],[28,163],[63,166],[29,210],[52,215],
 [151,81],[192,78],[206,113],[148,178],[177,203],[207,207],[204,138],[146,207]].map(([x,z])=>[x,z,10,10]),
 ...[[143,18],[164,18],[190,18],[216,18],[143,76],[164,76],[190,76],[216,76],[29,225],[46,225],[191,219],[208,219]].map(([x,z])=>[x,z,8,8]),
 ...[[88,131,17,15],[38,205,19,17],[204,131,16,14],
 [152,159,17,15],[210,209,16,14],[150,206,19,17],[199,200,17,15],
 [144,34,10,10],[171,35,10,10],[196,35,10,10],[220,35,10,10],
 [143,57,10,10],[171,59,10,10],[185,59,10,10],[198,59,10,10],[222,59,10,10],
 [149,89,10,10],[180,89,10,10]].map(([x,z,w,d])=>[x,z,w,d]),
 [72,119,7,7],[164,109,7,7]
];
for(const [cx,cz,w,d] of flatSites){
 const h=stageData.heights[Math.round(cz)*WORLD_SIZE+Math.round(cx)];
 for(let z=Math.max(0,Math.floor(cz-d/2));z<=Math.min(231,Math.ceil(cz+d/2));z++)
 for(let x=Math.max(0,Math.floor(cx-w/2));x<=Math.min(231,Math.ceil(cx+w/2));x++){
  const k=z*WORLD_SIZE+x;
  if(stageData.tiles[k]!=='river'&&stageData.tiles[k]!=='water')stageData.heights[k]=h;
 }
}

applyStageTerrain(stageData,selectedStage);return stageData;
}
export function makeArenaStage(id){
 const selected=ARENA_STAGES.find(s=>s.id===id)||ARENA_STAGES[0],data=gameTerrain(selected),group=new T.Group(),radius=18,at=(x,z)=>z*232+x;
 let best=null;for(let z=24;z<208;z+=2)for(let x=24;x<208;x+=2){if(!insideStage(selected,x,z,24))continue;const y=data.heights[at(x,z)];let valid=true;for(let dz=-7;dz<=7&&valid;dz++)for(let dx=-7;dx<=7;dx++){const i=at(x+dx,z+dz);if(data.heights[i]!==y||['water','river','cliff','ice','lava'].includes(data.tiles[i])){valid=false;break}}if(!valid)continue;const score=Math.hypot(x-75,z-155);if(!best||score<best.score)best={x,z,y,score}}
 if(!best)throw Error('本編の平坦な対戦区画が見つかりません');
 const {x:cx,z:cz,y:base}=best,geo=new T.BufferGeometry(),positions=[],uv=[],indices=[],canvas=document.createElement('canvas'),n=radius*2+1,tileSize=64;canvas.width=canvas.height=n*tileSize;const ctx=canvas.getContext('2d'),cache=new Map();
 for(let z=0;z<n;z++)for(let x=0;x<n;x++){const id=data.tiles[at(cx+x-radius,cz+z-radius)]||'grass';if(!cache.has(id))cache.set(id,tileCanvas(id,data.season));ctx.drawImage(cache.get(id),x*tileSize,z*tileSize,tileSize,tileSize)}
 const tex=new T.CanvasTexture(canvas);tex.colorSpace=T.SRGBColorSpace;tex.anisotropy=4;
 function elev(x,z){return ((data.heights[at(x,z)]+data.heights[at(x-1,z)]+data.heights[at(x,z-1)]+data.heights[at(x-1,z-1)])/4-base)*.75}
 for(let z=0;z<=n;z++)for(let x=0;x<=n;x++){positions.push(x-radius-.5,elev(cx+x-radius,cz+z-radius)-.012,z-radius-.5);uv.push(x/n,1-z/n);if(x<n&&z<n){const i=z*(n+1)+x;indices.push(i,i+n+1,i+1,i+1,i+n+1,i+n+2)}}geo.setAttribute('position',new T.Float32BufferAttribute(positions,3));geo.setAttribute('uv',new T.Float32BufferAttribute(uv,2));geo.setIndex(indices);geo.computeVertexNormals();const terrain=new T.Mesh(geo,new T.MeshStandardMaterial({map:tex,roughness:.95}));terrain.receiveShadow=true;group.add(terrain);
 let objects=0;for(const o of data.objects){const x=o.x-cx,z=o.z-cz;if(Math.abs(x)>radius-1||Math.abs(z)>radius-1||Math.hypot(x,z)<8.5||objects>=24)continue;if(o.id!=='wood_fence'&&!o.id.includes('tree'))continue;const asset=o.id==='wood_fence'?makeFenceAsset():makeTreeAsset(o.id,data.season);asset.position.set(x,(data.heights[at(o.x,o.z)]-base)*.75,z);group.add(asset);objects++}
 return {group,id:selected.id,name:selected.name,sky:stageIdentity(selected).sky,origin:[cx,cz],objects,dispose(){const gs=new Set(),ms=new Set(),ts=new Set();group.traverse(o=>{if(o.geometry)gs.add(o.geometry);for(const m of [].concat(o.material||[])){ms.add(m);for(const v of Object.values(m))if(v?.isTexture)ts.add(v)}});gs.forEach(g=>g.dispose());ms.forEach(m=>m.dispose());ts.forEach(t=>t.dispose());group.removeFromParent()}};
}
