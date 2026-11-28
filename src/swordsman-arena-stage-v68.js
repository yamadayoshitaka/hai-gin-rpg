import * as T from 'three';
import {STAGE_PRESETS,applyStageTerrain,stageIdentity,insideStage,selectStageBuildings,selectStageObjects,stageWaterway,stageBridgeRows,stageLandmarks} from './stage-library.js?v=world60-20261117';
import {OBJECT_CATALOG,createCatalogObject} from './object-catalog.js?v=world60-physical-20261117';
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
// Derived from tactics-wireframe.html's authored town layout; coordinates are not randomized.
function gameBuildings(selectedStage,stageData){const WORLD_SIZE=232,stageHasRiver=stageWaterway(selectedStage)==='river',stageCrossingRows=stageBridgeRows(selectedStage);
const townBuildings=[{kind:'castle',x:56,z:56,w:100,d:100},{kind:'church',x:42,z:145,w:11,d:13},{kind:'weapon',x:88,z:148,w:10,d:10},{kind:'inn',x:170,z:92,w:12,d:11},{kind:'tavern',x:170,z:151,w:12,d:11},{kind:'shop',x:184,z:155,w:11,d:10},{kind:'house',x:48,z:184,w:10,d:10},{kind:'house',x:188,z:183,w:10,d:10}];
// Separate rural settlement north-east of the walled castle. Dirt tracks and fields
// are reserved before trees and decorative objects are generated.
const ruralVillage={minX:140,maxX:221,minZ:15,maxZ:68};
const ruralFieldSites=[
 // Aligned field strips at the north and south edges of the village.
 ['rice_paddy_001',143,18],['rice_paddy_001',164,18],
 ['rice_paddy_001',190,18],['rice_paddy_001',216,18],
 ['vegetable_field_001',143,76],['vegetable_field_001',164,76],
 ['vegetable_field_001',190,76],['vegetable_field_001',216,76]
];
// Each stage independently chooses its own river and bridge layout.
if(!selectedStage.farmland)ruralFieldSites.length=0;
const ruralHomes=[
 [158,35],[183,32],[208,38],[155,59],[211,60],
 [144,34],[171,35],[196,35],[220,35],
 [143,57],[171,59],[185,59],[198,59],[222,59],
 [149,89],[180,89]
];
for(const [x,z] of ruralHomes){
 const overlaps=townBuildings.some(b=>Math.abs(x-b.x)<(10+b.w)/2+2&&Math.abs(z-b.z)<(10+b.d)/2+2);
 const field=ruralFieldSites.some(([,fx,fz])=>Math.abs(x-fx)<10&&Math.abs(z-fz)<10);
 if(!overlaps&&!field)townBuildings.push({kind:'house',x,z,w:10,d:10,rural:true});
}
const ruralRoad=(x,z)=>(
 (z>=46&&z<=49&&x>=145&&x<=217)||
 (x>=155&&x<=158&&z>=35&&z<=60)||
 (x>=181&&x<=184&&z>=32&&z<=48)||
 (x>=207&&x<=210&&z>=38&&z<=60)
);

// Prominent manor district: reserve large plots before ordinary houses.
const manorPlots=[
 {kind:'manor_noble',x:88,z:131,w:17,d:15},
 {kind:'manor_garden',x:38,z:205,w:19,d:17},
 {kind:'manor_merchant',x:204,z:131,w:16,d:14},
 {kind:'manor_noble',x:152,z:159,w:17,d:15},
 {kind:'manor_merchant',x:210,z:209,w:16,d:14},
 {kind:'manor_garden',x:150,z:206,w:19,d:17},
 {kind:'manor_noble',x:199,z:200,w:17,d:15}
];
for(const plot of manorPlots){
 const collides=townBuildings.some(b=>Math.abs(plot.x-b.x)<(plot.w+b.w)/2+3&&Math.abs(plot.z-b.z)<(plot.d+b.d)/2+3);
 const river=stageHasRiver&&Math.abs(plot.x-(116+Math.round(5*Math.sin(plot.z*.055))))<plot.w/2+11;
 const hut=[[75.5,195.5],[158.5,133.5]].some(([x,z])=>Math.abs(plot.x-x)<plot.w/2+16&&Math.abs(plot.z-z)<plot.d/2+16);
 const bridge=stageCrossingRows.some(row=>Math.abs(plot.z-row)<11&&Math.abs(plot.x-116)<28);
 const road=(Math.abs(plot.x-68)<plot.w/2+3)||(Math.abs(plot.x-164)<plot.w/2+3)||
  [119,173,184,110].some(z=>Math.abs(plot.z-z)<plot.d/2+2);
 if(!collides&&!river&&!hut&&!bridge&&!road)townBuildings.push(plot);
}
// Residential blocks: catalog houses placed clear of river, roads, castle and huts.
const residentialPlots=[
 [30,121],[58,123],[28,163],[63,166],[29,210],[52,215],
 [151,81],[192,78],[206,113],[148,178],[177,203],[207,207],
 [204,138],[146,207]
];
// Additional small homes on available residential plots. Validate each plot
// against existing houses, roads, water, farms and the bridge approaches.
for(const [x,z] of [[23,137],[82,137],[37,201],[83,207],[24,187],[91,190],
 [143,92],[196,94],[145,151],[207,160],[151,195],[215,195],
 [170,27],[198,52],[174,73],[218,82],
 [42,132],[87,155],[38,176],[81,214],[151,164],[193,142],[218,185],[153,217],[197,218]])residentialPlots.push([x,z]);
for(const [x,z] of residentialPlots){
 const candidate={kind:'house',x,z,w:10,d:10};
 const collides=townBuildings.some(b=>Math.abs(x-b.x)<(candidate.w+b.w)/2+3&&Math.abs(z-b.z)<(candidate.d+b.d)/2+3);
 const hut=[[75.5,195.5],[158.5,133.5]].some(([a,b])=>Math.abs(x-a)<23&&Math.abs(z-b)<23);
 const river=stageHasRiver&&Math.abs(x-(116+Math.round(5*Math.sin(z*.055))))<17;
 const bridge=stageCrossingRows.some(row=>Math.abs(z-row)<9&&Math.abs(x-116)<27);
 const field=ruralFieldSites.some(([,fx,fz])=>Math.abs(x-fx)<11&&Math.abs(z-fz)<11);
 const onRoad=(Math.abs(x-68)<7&&z>=105)||(Math.abs(x-164)<7&&z>=70)||
  ([119,173,184,110].some(row=>Math.abs(z-row)<7))||ruralRoad(x,z);
 if(!collides&&!hut&&!river&&!bridge&&!field&&!onRoad)townBuildings.push(candidate);
}
// Fill the town's vacant residential blocks with smaller houses. Keep the
// market squares, bridges, roads, existing homes and entrances unobstructed.
const townInfillDistricts=[
 [20,99,112,222],[140,220,80,220]
];
const reservedSquares=[[72,119,17],[164,109,20]];
const infillCandidates=[];
for(const [xmin,xmax,zmin,zmax] of townInfillDistricts)
 for(let z=zmin+8;z<=zmax-8;z+=13)
 for(let x=xmin+8;x<=xmax-8;x+=13)
  infillCandidates.push([x,z]);
let addedTownHomes=0;
for(const [x,z] of infillCandidates){
 const w=8,d=8;
 if(reservedSquares.some(([cx,cz,rad])=>Math.hypot(x-cx,z-cz)<rad+6))continue;
 if(stageHasRiver&&Math.abs(x-(116+Math.round(5*Math.sin(z*.055))))<19)continue;
 if([[75.5,195.5],[158.5,133.5]].some(([hx,hz])=>Math.abs(x-hx)<25&&Math.abs(z-hz)<25))continue;
 if(stageCrossingRows.some(row=>Math.abs(z-row)<11&&Math.abs(x-116)<29))continue;
 if(ruralFieldSites.some(([,fx,fz])=>Math.abs(x-fx)<12&&Math.abs(z-fz)<12))continue;
 if((Math.abs(x-68)<9&&z>=105)||(Math.abs(x-164)<9&&z>=70)||
  [119,173,184,110].some(row=>Math.abs(z-row)<8))continue;
 if(townBuildings.some(b=>Math.abs(x-b.x)<(w+b.w)/2+3&&Math.abs(z-b.z)<(d+b.d)/2+3))continue;
 townBuildings.push({kind:'house',x,z,w,d,infill:true});
 addedTownHomes++;
}

// Castle precinct zoning: remove ordinary dwellings from the inner noble quarter.
// Keep them in the outer residential district and the farming village.
const castlePrecinct=b=>b.x<105&&b.z>=106&&b.z<=174;
const removedCastleHomes=townBuildings.filter(b=>b.kind==='house'&&castlePrecinct(b));
for(const b of removedCastleHomes)townBuildings.splice(townBuildings.indexOf(b),1);
// Add catalogued noble estates only where their actual footprints fit.
const nobleCandidates=[
 [23,140],[23,160],[35,131],[87,130],[37,153],[88,164],[37,170],[90,181],
 [48,142],[90,147],[51,167]
];
let addedNobleEstates=0;
for(const [x,z] of nobleCandidates){
 const plot={kind:'manor_noble',x,z,w:17,d:15,precinct:true};
 if(stageHasRiver&&Math.abs(x-(116+Math.round(5*Math.sin(z*.055))))<plot.w/2+11)continue;
 if(stageCrossingRows.some(row=>Math.abs(z-row)<11&&Math.abs(x-116)<28))continue;
 if([[75.5,195.5],[158.5,133.5]].some(([hx,hz])=>Math.abs(x-hx)<plot.w/2+16&&Math.abs(z-hz)<plot.d/2+16))continue;
 if(Math.abs(x-68)<plot.w/2+3||[119,173,184,110].some(row=>Math.abs(z-row)<plot.d/2+2))continue;
 if(townBuildings.some(b=>Math.abs(x-b.x)<(plot.w+b.w)/2+3&&Math.abs(z-b.z)<(plot.d+b.d)/2+3))continue;
 townBuildings.push(plot);addedNobleEstates++;
}

if(selectedStage.buildingMode!=='capital'){
 const stageBuildings=selectStageBuildings(townBuildings,selectedStage).filter(b=>
  !['water','river','cliff'].includes(stageData.tiles[Math.round(b.z)*WORLD_SIZE+Math.round(b.x)]));
 townBuildings.splice(0,townBuildings.length,...stageBuildings);
 
}


return townBuildings;}
const BUILDING_IDS={castle:'castle_001',church:'church_001',weapon:'weapon_shop_001',inn:'inn_001',tavern:'inn_001',shop:'item_shop_001',house:'town_house_001',manor_noble:'manor_noble_001',manor_merchant:'manor_merchant_001',manor_garden:'manor_garden_001'};
export function makeArenaStage(id){
 const selected=ARENA_STAGES.find(s=>s.id===id)||ARENA_STAGES[0],data=gameTerrain(selected),group=new T.Group(),radius=24,at=(x,z)=>z*232+x,buildings=gameBuildings(selected,data);const nearBuilding=(x,z,pad)=>buildings.some(b=>Math.abs(x-b.x)<b.w/2+pad&&Math.abs(z-b.z)<b.d/2+pad);const nearHut=(x,z,pad)=>selected.huts&&[[75.5,195.5],[158.5,133.5]].some(([a,b])=>Math.abs(x-a)<12+pad&&Math.abs(z-b)<12+pad);
 let best=null;for(let z=24;z<208;z+=2)for(let x=24;x<208;x+=2){if(!insideStage(selected,x,z,28)||nearBuilding(x,z,7.8)||nearHut(x,z,7.8))continue;const y=data.heights[at(x,z)];let valid=true;for(let dz=-7;dz<=7&&valid;dz++)for(let dx=-7;dx<=7;dx++){const i=at(x+dx,z+dz);if(data.heights[i]!==y||['water','river','cliff','ice','lava'].includes(data.tiles[i])){valid=false;break}}if(!valid)continue;const anchor=selected.buildingMode==='capital'?[72,119]:selected.buildingMode==='town'?[164,109]:[75,155];const score=Math.hypot(x-anchor[0],z-anchor[1]);if(!best||score<best.score)best={x,z,y,score}}
 if(!best)throw Error('本編の平坦な対戦区画が見つかりません');
 const {x:cx,z:cz,y:base}=best,geo=new T.BufferGeometry(),positions=[],uv=[],indices=[],canvas=document.createElement('canvas'),n=radius*2+1,tileSize=40;canvas.width=canvas.height=n*tileSize;const ctx=canvas.getContext('2d'),cache=new Map();
 for(let z=0;z<n;z++)for(let x=0;x<n;x++){const id=data.tiles[at(cx+x-radius,cz+z-radius)]||'grass';if(!cache.has(id))cache.set(id,tileCanvas(id,data.season));ctx.drawImage(cache.get(id),x*tileSize,z*tileSize,tileSize,tileSize)}
 const tex=new T.CanvasTexture(canvas);tex.colorSpace=T.SRGBColorSpace;tex.anisotropy=4;
 function elev(x,z){return ((data.heights[at(x,z)]+data.heights[at(x-1,z)]+data.heights[at(x,z-1)]+data.heights[at(x-1,z-1)])/4-base)*.75}
 for(let z=0;z<=n;z++)for(let x=0;x<=n;x++){positions.push(x-radius-.5,elev(cx+x-radius,cz+z-radius)-.012,z-radius-.5);uv.push(x/n,1-z/n);if(x<n&&z<n){const i=z*(n+1)+x;indices.push(i,i+n+1,i+1,i+1,i+n+1,i+n+2)}}geo.setAttribute('position',new T.Float32BufferAttribute(positions,3));geo.setAttribute('uv',new T.Float32BufferAttribute(uv,2));geo.setIndex(indices);geo.computeVertexNormals();const terrain=new T.Mesh(geo,new T.MeshStandardMaterial({map:tex,roughness:.95}));terrain.receiveShadow=true;group.add(terrain);
 let objects=0,buildingCount=0,landmarkCount=0;const visibleBuildings=buildings.filter(b=>Math.abs(b.x-cx)<radius+b.w/2&&Math.abs(b.z-cz)<radius+b.d/2).sort((a,b)=>Math.hypot(a.x-cx,a.z-cz)-Math.hypot(b.x-cx,b.z-cz)).slice(0,4);for(const b of visibleBuildings){const id=BUILDING_IDS[b.kind];if(!id)continue;const asset=createCatalogObject(id,{cellSize:1});asset.position.set(b.x-cx,(data.heights[at(Math.round(b.x),Math.round(b.z))]-base)*.75-.08,b.z-cz);asset.name='game_'+b.kind;group.add(asset);buildingCount++}for(const [id,x,z] of stageLandmarks(selected)){if(Math.abs(x-cx)>radius||Math.abs(z-cz)>radius||Math.hypot(x-cx,z-cz)<9||!OBJECT_CATALOG[id]||nearBuilding(x,z,1))continue;const asset=createCatalogObject(id,{cellSize:1});asset.position.set(x-cx,(data.heights[at(x,z)]-base)*.75,z-cz);group.add(asset);landmarkCount++}for(const o of selectStageObjects(data.objects,selected,data)){const x=o.x-cx,z=o.z-cz;if(Math.abs(x)>radius-1||Math.abs(z)>radius-1||Math.hypot(x,z)<8.5||objects>=24||nearBuilding(o.x,o.z,2)||nearHut(o.x,o.z,1))continue;if(o.id!=='wood_fence'&&!o.id.includes('tree'))continue;const asset=o.id==='wood_fence'?makeFenceAsset():makeTreeAsset(o.id,data.season);asset.position.set(x,(data.heights[at(o.x,o.z)]-base)*.75,z);group.add(asset);objects++}
 return {group,id:selected.id,name:selected.name,sky:stageIdentity(selected).sky,origin:[cx,cz],objects,buildingCount,landmarkCount,dispose(){const gs=new Set(),ms=new Set(),ts=new Set();group.traverse(o=>{if(o.geometry)gs.add(o.geometry);for(const m of [].concat(o.material||[])){ms.add(m);for(const v of Object.values(m))if(v?.isTexture)ts.add(v)}});gs.forEach(g=>g.dispose());ms.forEach(m=>m.dispose());ts.forEach(t=>t.dispose());group.removeFromParent()}};
}
