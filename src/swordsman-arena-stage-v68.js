import * as T from 'three';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';
import {createGroundDetail} from './arena-ground-detail.js?v=7.8.2-prebuilt';
import {createArenaInteractions,addArenaChairs} from './arena-world-interactions.js?v=7.10.12';
import {makeTerrainAtlas,terrainTint} from './arena-terrain-material.js?v=7.5.4';
import {createCatalogBuildingStructure,createInteriorCollisionIndex} from './building-structure.js?v=7.7.3';
import {buildFloorTravelRoute,buildRoofTravelRoute,roofAccessPlan} from './building-floor-navigation.js?v=7.7.3';
import {STAGE_PRESETS,applyStageTerrain,stageIdentity,insideStage,selectStageBuildings,selectStageObjects,stageWaterway,stageBridgeRows,stageLandmarks} from './stage-library.js?v=world60-20261117';
import {OBJECT_CATALOG,createCatalogObject} from './object-catalog.js?v=7.9.8';
import {tileCanvas,makeTreeAsset,makeFenceAsset} from './shared-stage-assets.js?v=arena755';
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

applyStageTerrain(stageData,selectedStage);stageData.season=selectedStage.season;return stageData;
}
// Derived from tactics-wireframe.html's authored town layout; coordinates are not randomized.
function gameBuildings(selectedStage,stageData,roam=false){const WORLD_SIZE=232,stageHasRiver=stageWaterway(selectedStage)==='river',stageCrossingRows=stageBridgeRows(selectedStage);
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


if(roam){const townSquares=[[72,119,14],[164,109,18]];
const nearBuilding=(x,z,pad=3)=>townBuildings.some(b=>Math.abs(x-b.x)<b.w/2+pad&&Math.abs(z-b.z)<b.d/2+pad);
const nearHut=(x,z)=>selectedStage.huts&&[[75.5,195.5],[158.5,133.5]].some(([a,b])=>Math.abs(x-a)<17&&Math.abs(z-b)<17);
const nearBridge=(x,z)=>stageCrossingRows.some(row=>Math.abs(z-row)<8&&Math.abs(x-116)<24);
const riverAt=z=>116+Math.round(5*Math.sin(z*.055));
const roadAt=(x,z)=>townSquares.some(([a,b,r])=>Math.hypot(x-a,z-b)<r)
 || (Math.abs(x-68)<2&&z>48&&z<108)
 || (Math.abs(z-66)<2&&x>45&&x<108)
 || (Math.abs(x-164)<2&&z>92&&z<174)
 || (Math.abs(z-109)<2&&x>136&&x<192)
 || (stageCrossingRows.some(row=>Math.abs(z-row)<2&&Math.abs(x-116)<35));
for(let z=0;z<WORLD_SIZE;z++)for(let x=0;x<WORLD_SIZE;x++){
 const k=z*WORLD_SIZE+x;
 if(!insideStage(selectedStage,x,z))continue;
 if(stageData.tiles[k]==='river'||stageData.tiles[k]==='water')continue;
 if(['capital','town','village','ruins'].includes(selectedStage.buildingMode)&&selectedStage.biome!=='desert'&&roadAt(x,z)&&!nearBuilding(x,z,2)&&!nearHut(x,z))stageData.tiles[k]=townSquares.some(([a,b,r])=>Math.hypot(x-a,z-b)<r)?'cobble':'dirt';
 if(['capital','town','village'].includes(selectedStage.buildingMode)&&ruralRoad(x,z)&&!nearBuilding(x,z,2))stageData.tiles[k]='dirt';
}
stageData.objects=stageData.objects.filter(o=>!nearBuilding(o.x,o.z,5)&&!nearHut(o.x,o.z)&&!nearBridge(o.x,o.z)&&!roadAt(o.x,o.z)&&!ruralRoad(o.x,o.z)&&!ruralFieldSites.some(([,x,z])=>Math.abs(o.x-x)<7&&Math.abs(o.z-z)<7)&&(!stageHasRiver||Math.abs(o.x-riverAt(o.z))>8));
for(let z=5;z<WORLD_SIZE-5;z+=3)for(let x=5;x<WORLD_SIZE-5;x+=3){
 const seed=Math.abs(Math.sin(x*127.1+z*311.7)*43758.5453)%1;
 const jx=x+Math.floor(seed*5)-2,jz=z+Math.floor((seed*17%1)*5)-2;
 if(seed>.38||nearBuilding(jx,jz,7)||nearHut(jx,jz)||nearBridge(jx,jz)||roadAt(jx,jz)||ruralRoad(jx,jz)||ruralFieldSites.some(([,x,z])=>Math.abs(jx-x)<8&&Math.abs(jz-z)<8)||(stageHasRiver&&Math.abs(jx-riverAt(jz))<9))continue;
 const id=seed<.12?'flower_tree_001':'tree_deciduous_001';
 stageData.objects.push({id,x:jx,z:jz});
}
// Residential town core is landscaped with catalog props instead of dense forest.
const insideTown=(x,z)=>(x>=17&&x<=101&&z>=108&&z<=224)||(x>=137&&x<=220&&z>=69&&z<=224);
stageData.objects=stageData.objects.filter(o=>{
 if(o.id!=='tree_deciduous_001'&&o.id!=='flower_tree_001')return true;
 if(selectedStage.buildingMode==='wild')return true;
 if(!insideTown(o.x,o.z))return true;
 // Keep a few specimen trees in gardens, away from roads and entrances.
 const n=Math.abs(Math.sin(o.x*19.19+o.z*31.71)*43758.5453)%1;
 return n>.975&&!nearBuilding(o.x,o.z,9)&&!roadAt(o.x,o.z);
});
// Keep the agricultural settlement visibly open rather than a dense forest.
if(selectedStage.buildingMode!=='wild')stageData.objects=stageData.objects.filter(o=>!(o.id==='tree_deciduous_001'||o.id==='flower_tree_001')||!(o.x>=ruralVillage.minX&&o.x<=ruralVillage.maxX&&o.z>=ruralVillage.minZ&&o.z<=ruralVillage.maxZ)||Math.abs(Math.sin(o.x*13.7+o.z*9.1))>.97);
stageData.objects=selectStageObjects(stageData.objects,selectedStage,stageData);
const farmPlots=selectedStage.farmland?[
 ...ruralFieldSites,
 ['rice_paddy_001',29,225],['rice_paddy_001',46,225],
 ['vegetable_field_001',191,219],['vegetable_field_001',208,219]
]:[];
stageData.objects=stageData.objects.filter(o=>!farmPlots.some(([,x,z])=>Math.abs(o.x-x)<7&&Math.abs(o.z-z)<7));
const farmsteadDetails=[
 ...[[145,52],[152,53],[161,54],[173,54],[187,55],[201,54],[214,53]].map(([x,z])=>['town_crate_001',x,z]),
 ...[[164,24],[186,24],[199,53],[216,67]].map(([x,z])=>['town_planter_001',x,z]),
 ...[[163,63],[184,64],[205,65]].map(([x,z])=>['town_fence_001',x,z])
].filter(([,x,z])=>!nearBuilding(x,z,2)&&!ruralFieldSites.some(([,a,b])=>Math.abs(x-a)<6&&Math.abs(z-b)<6));
const ruralDressing=[
 ...[[148,48],[168,48],[190,48],[216,48],[166,35],[201,35]].map(([x,z])=>['street_lamp_001',x,z]),
 ...[[165,53],[192,53],[218,54]].map(([x,z])=>['town_bench_001',x,z]),
 ...[[147,57],[174,55],[196,55],[219,27]].map(([x,z])=>['town_crate_001',x,z]),
 ...[[151,20],[162,20],[181,20],[207,20],[145,64],[219,64]].map(([x,z])=>['town_fence_001',x,z]),
 ...[['town_well_001',172,39],['town_notice_001',197,46],['town_planter_001',184,55]]
].filter(([,x,z])=>!nearBuilding(x,z,3)&&!ruralFieldSites.some(([,a,b])=>Math.abs(x-a)<7&&Math.abs(z-b)<7)&&!nearBridge(x,z)&&(!stageHasRiver||Math.abs(x-riverAt(z))>10));
if(!selectedStage.farmland){farmsteadDetails.length=0;ruralDressing.length=0;}
const civicDressing=[
 ...[[24,132],[35,151],[58,148],[79,158],[43,192],[65,208],[151,88],[188,96],[195,129],[150,164],[174,183],[199,201]].map(([x,z])=>['town_planter_001',x,z]),
 ...[[35,136],[55,143],[74,172],[168,124],[183,145],[198,207]].map(([x,z])=>['town_bench_001',x,z]),
 ...[[29,185],[60,186],[157,187],[191,190]].map(([x,z])=>['town_fence_001',x,z]),
 ...[[42,173],[84,169],[155,152],[206,154]].map(([x,z])=>['town_crate_001',x,z])
].filter(([,x,z])=>!nearBuilding(x,z,4)&&!nearHut(x,z)&&!nearBridge(x,z)&&(!stageHasRiver||Math.abs(x-riverAt(z))>11)&&!roadAt(x,z));
const stoneFenceSites=[
 ...[[24,143],[30,145],[54,144],[61,145],[78,147],[96,145],[146,115],[154,115],[175,115],[195,116],[143,180],[156,180],[175,180],[198,180]].map(([x,z])=>['stone_fence_001',x,z])
].filter(([,x,z])=>!nearBuilding(x,z,3)&&!nearHut(x,z)&&!nearBridge(x,z)&&(!stageHasRiver||Math.abs(x-riverAt(z))>11));
// Perimeter stone fencing for both town districts. Leave broad openings at
// road connections and bridge approaches, with no fence on the river banks.
const perimeterStoneFence=[];
for(const [x0,x1,z0,z1] of [[17,103,108,224],[137,223,70,224]]){
 for(let x=x0+2;x<=x1-2;x+=3){
  for(const z of [z0,z1]){
   if([68,164].some(g=>Math.abs(x-g)<9))continue;
   perimeterStoneFence.push(['stone_fence_001',x,z,0]);
  }
 }
 for(let z=z0+3;z<=z1-3;z+=3){
  for(const x of [x0,x1]){
   if([119,173,184,110].some(g=>Math.abs(z-g)<8))continue;
   perimeterStoneFence.push(['stone_fence_001',x,z,Math.PI/2]);
  }
 }
}
if(!['capital','fort','town','village'].includes(selectedStage.buildingMode))perimeterStoneFence.length=0;
const townFootpath=(x,z)=>(
 // Cobblestone central spines and connections to both market squares.
 (x>=67&&x<=70&&z>=106&&z<=222)||
 (x>=162&&x<=165&&z>=75&&z<=217)||
 (z>=118&&z<=121&&x>=23&&x<=99)||
 (z>=109&&z<=112&&x>=140&&x<=216)||
 (z>=172&&z<=175&&x>=23&&x<=99)||
 (z>=183&&z<=186&&x>=140&&x<=216)
);
// Additional medieval streetscape from the shared object catalog.
const streetFurniture=[
 ...[[57,115],[82,115],[147,108],[176,108],[64,174],[88,174],[150,183],[194,183],[159,48],[197,48]].map(([x,z])=>['town_trash_bin_001',x,z]),
 ...[[80,135],[171,136],[45,196],[186,200],[175,57]].map(([x,z])=>['town_handcart_001',x,z]),
 ...[[51,114],[86,118],[151,121],[181,119],[54,170],[191,176],[169,52]].map(([x,z])=>['town_bench_001',x,z]),
 ...[[82,143],[171,144],[52,199],[184,199],[164,54]].map(([x,z])=>['cottage_barrel_001',x,z])
].filter(([,x,z])=>!nearBuilding(x,z,4)&&!nearHut(x,z)&&!nearBridge(x,z)&&!roadAt(x,z)&&!ruralRoad(x,z)&&(!stageHasRiver||Math.abs(x-riverAt(z))>10));
// Architectural dressing is placed by the same collision/road validator as
// the older street furniture; there are no direct scene-only decorations.
const architecturalDressing=[
 ...[[28,126],[80,151],[150,122],[196,174]].map(([x,z])=>['stone_archway_001',x,z]),
 ...[[39,148],[83,189],[157,134],[192,188]].map(([x,z])=>['stone_steps_001',x,z]),
 ...[[23,153],[95,214],[143,93],[214,207]].map(([x,z])=>['wooden_watchtower_001',x,z]),
 ...[[49,138],[76,155],[155,173],[203,195]].map(([x,z])=>['stone_column_001',x,z]),
 ...[[32,142],[67,198],[153,117],[205,153]].map(([x,z])=>['wall_torch_001',x,z]),
 ...[[155,34],[180,42],[210,55]].map(([x,z])=>['haystack_001',x,z]),
 ...[[58,158],[90,197],[151,136],[205,186]].map(([x,z])=>['inn_sign_001',x,z])
];
const proposedTownProps=[
 ['fountain_001',72,119],['fountain_001',164,109],
 ...farmPlots,...civicDressing,...ruralDressing,...farmsteadDetails,...stoneFenceSites,...perimeterStoneFence,...streetFurniture,...architecturalDressing,
 ['market_stall_001',79,125],['market_stall_001',87,124],
 ['market_stall_001',174,103],['market_stall_001',180,111],
 ...[[61,113],[78,113],[156,119],[175,119],[92,117],[177,152],[42,145],[88,151],[31,138],[62,155],[146,94],[191,119],[191,169],[53,199]].map(([x,z])=>['street_lamp_001',x,z]),
 ...[['town_bench_001',68,126],['town_bench_001',163,120],['town_well_001',52,157],
 ['town_well_001',196,195],['town_notice_001',82,139],['town_notice_001',178,142],
 ['town_planter_001',63,135],['town_planter_001',77,135],['town_planter_001',157,127],
 ['town_planter_001',174,126],['town_crate_001',93,157],['town_crate_001',185,164],
 ['town_fence_001',28,178],['town_fence_001',57,178],['town_fence_001',200,177]]
];
if(selectedStage.buildingMode==='wild')proposedTownProps.length=0;
else if(selectedStage.id!=='royal-castle'){
 const allowed=id=>{
  if(selectedStage.biome==='desert'||selectedStage.biome==='ruins')return /^(stone_|town_well|town_fence|town_planter)/.test(id);
  if(selectedStage.biome==='snow'||selectedStage.biome==='highland')return /^(stone_|wooden_watchtower|town_fence|town_planter)/.test(id);
  if(selectedStage.biome==='village')return /^(rice_paddy|vegetable_field|haystack|cottage_barrel|town_|street_lamp)/.test(id)&&!id.includes('fountain');
  if(selectedStage.biome==='coast')return !id.includes('fountain')&&!id.includes('stone_column');
  return true;
 };
 proposedTownProps.splice(0,proposedTownProps.length,...proposedTownProps.filter(([id])=>allowed(id)));
}
proposedTownProps.push(...stageLandmarks(selectedStage));
// Validate the complete catalogue placement against roads, structures, water and
// other props. Earlier code checked only a few generated subsets, leaving the
// manually placed bins and benches in the middle of the street.
// The same authoritative catalog drives model geometry, placement and collision.
const propFootprint=id=>{
 const meta=OBJECT_CATALOG[id];
 return meta?[meta.widthCells,meta.depthCells]:[1,1];
};
const townProps=[],rejectedProps=[];
const isRoadCell=(x,z)=>townFootpath(x,z)||ruralRoad(x,z)||
 (z>=47&&z<=49&&x>=140&&x<=220);
function propPlacementValid(id,x,z){
 const [w,d]=propFootprint(id);
 const structural=id==='fountain_001'||id==='rice_paddy_001'||id==='vegetable_field_001';
 const margin=structural?0:1;
 if(townProps.some(([other,ox,oz])=>{
  const [ow,od]=propFootprint(other);
  return Math.abs(x-ox)<(w+ow)/2+.6&&Math.abs(z-oz)<(d+od)/2+.6;
 }))return false;
 for(let zz=Math.floor(z-d/2-margin);zz<=Math.ceil(z+d/2+margin);zz++)
 for(let xx=Math.floor(x-w/2-margin);xx<=Math.ceil(x+w/2+margin);xx++){
  if(xx<0||zz<0||xx>=WORLD_SIZE||zz>=WORLD_SIZE||
   (selectedStage.id!=='royal-castle'&&['water','river','cliff'].includes(stageData.tiles[zz*WORLD_SIZE+xx]))||
   (stageHasRiver&&Math.abs(xx-riverAt(zz))<8)||nearBuilding(xx,zz,.5)||nearHut(xx,zz))return false;
  if(!structural&&isRoadCell(xx,zz))return false;
 }
 return true;
}
const movedProps=[];
for(const candidate of proposedTownProps){
 const [id,x,z,rotation=0]=candidate;
 if(!insideStage(selectedStage,x,z,6))continue;
 if(propPlacementValid(id,x,z)){townProps.push(candidate);continue}
 const structural=id==='fountain_001'||id.includes('paddy')||id.includes('field');
 let placed=false;
 if(!structural)for(let radius=2;radius<=14&&!placed;radius+=2){
  for(let dz=-radius;dz<=radius&&!placed;dz+=2)
  for(let dx=-radius;dx<=radius;dx+=2){
   if(Math.max(Math.abs(dx),Math.abs(dz))!==radius)continue;
   if(propPlacementValid(id,x+dx,z+dz)){
    townProps.push([id,x+dx,z+dz,rotation]);movedProps.push([id,x,z,x+dx,z+dz]);
    placed=true;break;
   }
  }
 }
 if(!placed)rejectedProps.push(candidate);
}

stageData.arenaTownProps=townProps;
}return townBuildings;}
const BUILDING_IDS={castle:'castle_001',church:'church_001',weapon:'weapon_shop_001',inn:'inn_001',tavern:'inn_001',shop:'item_shop_001',house:'town_house_001',manor_noble:'manor_noble_001',manor_merchant:'manor_merchant_001',manor_garden:'manor_garden_001'};
export function makeArenaStage(id,roam=false){if(roam)return makeRoamingStage(id);
 const selected=ARENA_STAGES.find(s=>s.id===id)||ARENA_STAGES[0],data=gameTerrain(selected),group=new T.Group(),radius=24,at=(x,z)=>z*232+x,buildings=gameBuildings(selected,data);const nearBuilding=(x,z,pad)=>buildings.some(b=>Math.abs(x-b.x)<b.w/2+pad&&Math.abs(z-b.z)<b.d/2+pad);const nearHut=(x,z,pad)=>selected.huts&&[[75.5,195.5],[158.5,133.5]].some(([a,b])=>Math.abs(x-a)<12+pad&&Math.abs(z-b)<12+pad);
 let best=null;for(let z=24;z<208;z+=2)for(let x=24;x<208;x+=2){if(!insideStage(selected,x,z,28)||nearBuilding(x,z,7.8)||nearHut(x,z,7.8))continue;const y=data.heights[at(x,z)];let valid=true;for(let dz=-7;dz<=7&&valid;dz++)for(let dx=-7;dx<=7;dx++){const i=at(x+dx,z+dz);if(data.heights[i]!==y||['water','river','cliff','ice','lava'].includes(data.tiles[i])){valid=false;break}}if(!valid)continue;const anchor=selected.buildingMode==='capital'?[72,119]:selected.buildingMode==='town'?[164,109]:[75,155];const score=Math.hypot(x-anchor[0],z-anchor[1]);if(!best||score<best.score)best={x,z,y,score}}
 if(!best)throw Error('本編の平坦な対戦区画が見つかりません');
 const {x:cx,z:cz,y:base}=best,geo=new T.BufferGeometry(),positions=[],uv=[],indices=[],normals=[],colors=[],n=radius*2+1,ids=[];for(let z=0;z<n;z++)for(let x=0;x<n;x++)ids.push(data.tiles[at(cx+x-radius,cz+z-radius)]||'grass');const atlas=makeTerrainAtlas(ids,data.season);
 function elev(x,z){return ((data.heights[at(x,z)]+data.heights[at(x-1,z)]+data.heights[at(x,z-1)]+data.heights[at(x-1,z-1)])/4-base)*.75}
 for(let z=0;z<n;z++)for(let x=0;x<n;x++){const wx=cx+x-radius,wz=cz+z-radius,id=data.tiles[at(wx,wz)]||'grass',i=positions.length/3,[u0,v0,u1,v1]=atlas.uv(id,wx,wz);for(const [dx,dz] of [[0,0],[1,0],[0,1],[1,1]]){const a=wx+dx,b=wz+dz;positions.push(x-radius-.5+dx,elev(a,b)-.012,z-radius-.5+dz);const normal=new T.Vector3(elev(a-1,b)-elev(a+1,b),2,elev(a,b-1)-elev(a,b+1)).normalize();normals.push(normal.x,normal.y,normal.z);colors.push(...terrainTint(a,b,id))}uv.push(u0,v0,u1,v0,u0,v1,u1,v1);indices.push(i,i+2,i+1,i+1,i+2,i+3)}geo.setAttribute('position',new T.Float32BufferAttribute(positions,3));geo.setAttribute('uv',new T.Float32BufferAttribute(uv,2));geo.setAttribute('normal',new T.Float32BufferAttribute(normals,3));geo.setAttribute('color',new T.Float32BufferAttribute(colors,3));geo.setIndex(indices);const terrain=new T.Mesh(geo,atlas.material);terrain.receiveShadow=true;group.add(terrain);group.userData.terrainQuality={resolution:atlas.resolution,channels:atlas.channels};

 let objects=0,buildingCount=0,landmarkCount=0;const visibleBuildings=buildings.filter(b=>Math.abs(b.x-cx)<radius+b.w/2&&Math.abs(b.z-cz)<radius+b.d/2).sort((a,b)=>Math.hypot(a.x-cx,a.z-cz)-Math.hypot(b.x-cx,b.z-cz)).slice(0,4);for(const b of visibleBuildings){const id=BUILDING_IDS[b.kind];if(!id)continue;const asset=createCatalogObject(id,{cellSize:1});asset.position.set(b.x-cx,(data.heights[at(Math.round(b.x),Math.round(b.z))]-base)*.75-.08,b.z-cz);asset.name='game_'+b.kind;group.add(asset);buildingCount++}for(const [id,x,z] of stageLandmarks(selected)){if(Math.abs(x-cx)>radius||Math.abs(z-cz)>radius||Math.hypot(x-cx,z-cz)<9||!OBJECT_CATALOG[id]||nearBuilding(x,z,1))continue;const asset=createCatalogObject(id,{cellSize:1});asset.position.set(x-cx,(data.heights[at(x,z)]-base)*.75,z-cz);group.add(asset);landmarkCount++}for(const o of selectStageObjects(data.objects,selected,data)){const x=o.x-cx,z=o.z-cz;if(Math.abs(x)>radius-1||Math.abs(z)>radius-1||Math.hypot(x,z)<8.5||objects>=24||nearBuilding(o.x,o.z,2)||nearHut(o.x,o.z,1))continue;if(!OBJECT_CATALOG[o.id]||(o.id!=='wood_fence'&&!o.id.includes('tree')))continue;const asset=createCatalogObject(o.id,{cellSize:1,season:data.season});asset.position.set(x,(data.heights[at(o.x,o.z)]-base)*.75,z);group.add(asset);objects++}
 const fadeMap=new Map(),ray=new T.Ray();function restoreFade(o){const record=fadeMap.get(o);if(!record)return;for(const [m,original,temporary] of record){m.material=original;for(const t of temporary)t.dispose()}fadeMap.delete(o)}function visibility(camera,subjects){const wanted=new Set();for(const o of group.children){if(o===terrain)continue;const box=new T.Box3().setFromObject(o);if(box.isEmpty())continue;for(const p of subjects){const d=p.clone().sub(camera),l=d.length();if(l<.2)continue;ray.set(camera,d.normalize());const hit=ray.intersectBox(box,new T.Vector3());if(hit&&hit.distanceTo(camera)<l-.25){wanted.add(o);break}}}for(const o of [...fadeMap.keys()])if(!wanted.has(o))restoreFade(o);for(const o of wanted)if(!fadeMap.has(o)){const record=[];o.traverse(m=>{if(!m.isMesh||!m.material)return;const original=m.material,temporary=[].concat(original).map(mat=>{const t=mat.clone();t.transparent=true;t.opacity=.14;t.depthWrite=false;return t});m.material=Array.isArray(original)?temporary:temporary[0];record.push([m,original,temporary])});fadeMap.set(o,record)}}
 return {group,id:selected.id,name:selected.name,sky:stageIdentity(selected).sky,origin:[cx,cz],objects,buildingCount,landmarkCount,visibility,dispose(){for(const o of [...fadeMap.keys()])restoreFade(o);const gs=new Set(),ms=new Set(),ts=new Set();group.traverse(o=>{if(o.geometry)gs.add(o.geometry);for(const m of [].concat(o.material||[])){ms.add(m);for(const v of Object.values(m))if(v?.isTexture)ts.add(v)}});gs.forEach(g=>g.dispose());ms.forEach(m=>m.dispose());ts.forEach(t=>t.dispose());group.removeFromParent()}};
}

function makeRoamingStage(id){
 const selected=ARENA_STAGES.find(s=>s.id===id)||ARENA_STAGES[0],data=gameTerrain(selected),buildings=gameBuildings(selected,data,true),group=new T.Group(),N=232,at=(x,z)=>Math.max(0,Math.min(N-1,z))*N+Math.max(0,Math.min(N-1,x));
 const blocked=new Set(),propGrid=new Map(),bridgeY=new Map(),key=(x,z)=>x+','+z,solid=(x,z)=>blocked.add(key(x,z)),objects=[],templates=new Map(),live=new Map(),terrain=new T.Group();group.add(terrain);
 const world=createArenaInteractions(group),objectKey=o=>o.id+':'+o.x+':'+o.z;const houses=[],structureCache=new Map(),collisionCache=new Map();const getStructure=b=>{if(!structureCache.has(b.id))structureCache.set(b.id,createCatalogBuildingStructure(OBJECT_CATALOG[b.id],{cellSize:1}));return structureCache.get(b.id)};const getCollision=b=>{if(!collisionCache.has(b.id))collisionCache.set(b.id,createInteriorCollisionIndex(getStructure(b)));return collisionCache.get(b.id)};
 for(const b of buildings){const id=BUILDING_IDS[b.kind],meta=OBJECT_CATALOG[id];if(!meta)continue;const enterable=!!meta.enterable&&!id.startsWith('manor_'),w=meta.widthCells,d=meta.depthCells;const house={...b,id,w,d,enterable,gate:id==='castle_001'?9:2.4};houses.push(house);objects.push({...house,building:true})}
 function interiorBlocked(b,x,z,floor=1,r=.28,height=1.8){const st=getStructure(b),base=st.floors[floor-1]?.baseY;if(base===undefined)return false;const stair=st.stair.stair;if(floor===1&&Math.hypot(x-b.x-stair.x,z-b.z-stair.z)<stair.outerRadius+r)return true;return getCollision(b).blocked(floor,x-b.x,z-b.z,base+.19,base+height,r)}

 // Exact broad-phase: preserve source order and narrow-phase collision predicates.
 const bucketSize=16,houseBuckets=new Map(),bucketKey=(x,z)=>Math.floor(x/bucketSize)+','+Math.floor(z/bucketSize);
 for(const b of houses)for(let iz=Math.floor((b.z-b.d/2-.21)/bucketSize);iz<=Math.floor((b.z+b.d/2+.21)/bucketSize);iz++)for(let ix=Math.floor((b.x-b.w/2-.21)/bucketSize);ix<=Math.floor((b.x+b.w/2+.21)/bucketSize);ix++){const k=ix+','+iz;if(!houseBuckets.has(k))houseBuckets.set(k,[]);houseBuckets.get(k).push(b)}
 const nearbyHouses=(x,z)=>houseBuckets.get(bucketKey(x,z))||[];
 function wall(x,z){return nearbyHouses(x,z).some(b=>{const dx=Math.abs(x-b.x),dz=Math.abs(z-b.z);if(dx>b.w/2+.20||dz>b.d/2+.20)return false;if(!b.enterable)return true;if(z>=b.z+b.d/2-.45&&dx<b.gate/2-.08)return false;return dx>=b.w/2-.45||dz>=b.d/2-.45})}
 const indoor=(x,z)=>nearbyHouses(x,z).find(b=>b.enterable&&Math.abs(x-b.x)<b.w/2-.35&&Math.abs(z-b.z)<b.d/2-.35);
 function addPropCollider(id,x,z,rotation=0){const meta=OBJECT_CATALOG[id];if(!meta||meta.passable)return;const tree=id.includes('tree'),fence=id==='wood_fence',w=tree?1.12:fence?2.1:meta.widthCells,d=tree?1.12:fence?.24:meta.depthCells;const p={x,z,w,d,rotation,tree,key:id+':'+x+':'+z};const radius=Math.hypot(w,d)/2;for(let iz=Math.floor(z-radius);iz<=Math.ceil(z+radius);iz++)for(let ix=Math.floor(x-radius);ix<=Math.ceil(x+radius);ix++){const k=key(ix,iz);if(!propGrid.has(k))propGrid.set(k,[]);propGrid.get(k).push(p)}}function propBlocked(x,z){for(const p of propGrid.get(key(Math.round(x),Math.round(z)))||[]){if(world.broken(p.key))continue;const dx=x-p.x,dz=z-p.z;if(p.tree?Math.hypot(dx,dz)<p.w/2:Math.abs(dx*Math.cos(p.rotation)-dz*Math.sin(p.rotation))<p.w/2&&Math.abs(dx*Math.sin(p.rotation)+dz*Math.cos(p.rotation))<p.d/2)return true}return false}
 const landmarks=stageLandmarks(selected),placed=data.arenaTownProps||landmarks;for(const [id,x,z,rotation=0] of placed){const meta=OBJECT_CATALOG[id];if(!meta)continue;objects.push({id,x,z,rotation});addPropCollider(id,x,z,rotation);if(!meta.passable)for(let dz=-Math.ceil(meta.depthCells/2);dz<=Math.ceil(meta.depthCells/2);dz++)for(let dx=-Math.ceil(meta.widthCells/2);dx<=Math.ceil(meta.widthCells/2);dx++)solid(x+dx,z+dz)}
 for(const o of data.objects){if(o.id!=='wood_fence'&&!o.id.includes('tree'))continue;if(stageBridgeRows(selected).some(row=>Math.abs(o.z-row)<=6&&Math.abs(o.x-116)<22))continue;objects.push(o);addPropCollider(o.id,o.x,o.z,o.rotation||0);solid(o.x,o.z)}
 const valid=(x,z)=>x>=1&&z>=1&&x<N-1&&z<N-1&&insideStage(selected,x,z)&&!wall(x,z)&&(!blocked.has(key(x,z))||bridgeY.has(key(x,z)))&&(bridgeY.has(key(x,z))||!['water','river','cliff','lava'].includes(data.tiles[at(x,z)]));
 let spawn=null;const anchor=selected.buildingMode==='capital'?[72,119]:selected.buildingMode==='town'?[164,109]:[75,155];for(let z=24;z<208;z+=2)for(let x=24;x<208;x+=2){const y=data.heights[at(x,z)];let ok=true;for(let dz=-3;dz<=3&&ok;dz++)for(let dx=-3;dx<=3;dx++)if(indoor(x+dx,z+dz)||!valid(x+dx,z+dz)||data.heights[at(x+dx,z+dz)]!==y){ok=false;break}if(!ok)continue;let wide=true;for(let dz=-5;dz<=5&&wide;dz++)for(let dx=-5;dx<=5;dx++){if(Math.abs(dx)<=3&&Math.abs(dz)<=3)continue;if(indoor(x+dx,z+dz)||!valid(x+dx,z+dz)||data.heights[at(x+dx,z+dz)]!==y){wide=false;break}}const score=Math.hypot(x-anchor[0],z-anchor[1])+(wide?0:35);if(!spawn||score<spawn.score)spawn={x,z,y,score}}
 if(!spawn)throw Error('本編ステージの開始位置なし');const cx=spawn.x,cz=spawn.z,base=spawn.y;
 const heightAt=(x,z)=>(data.heights[at(x,z)]-base)*.75;
 // One height lookup per vertex, instead of repeatedly scanning all houses for each face normal.
 const stride=N+3,vertexHeights=new Float32Array(stride*stride),vi=(x,z)=>(z+1)*stride+x+1;
 for(let z=-1;z<=N+1;z++)for(let x=-1;x<=N+1;x++)vertexHeights[vi(x,z)]=(heightAt(x,z)+heightAt(x-1,z)+heightAt(x,z-1)+heightAt(x-1,z-1))/4;
 // Preserve the existing first-building-wins rule at any overlapping footprint.
 for(let i=houses.length-1;i>=0;i--){const b=houses[i];if(!b.enterable)continue;const h=heightAt(Math.round(b.x),Math.round(b.z))-.07;for(let z=Math.max(-1,Math.ceil(b.z-b.d/2+.35+.5));z<=Math.min(N+1,Math.floor(b.z+b.d/2-.35+.5));z++)for(let x=Math.max(-1,Math.ceil(b.x-b.w/2+.35+.5));x<=Math.min(N+1,Math.floor(b.x+b.w/2-.35+.5));x++)if(Math.abs(x-.5-b.x)<b.w/2-.35&&Math.abs(z-.5-b.z)<b.d/2-.35)vertexHeights[vi(x,z)]=h}
 const vertex=(x,z)=>vertexHeights[vi(Math.max(-1,Math.min(N+1,x)),Math.max(-1,Math.min(N+1,z)))];
 const vertexNormals=new Float32Array(stride*stride*3);for(let z=0;z<=N;z++)for(let x=0;x<=N;x++){const dx=vertex(x-1,z)-vertex(x+1,z),dz=vertex(x,z-1)-vertex(x,z+1),len=Math.hypot(dx,2,dz),i=vi(x,z)*3;vertexNormals[i]=dx/len;vertexNormals[i+1]=2/len;vertexNormals[i+2]=dz/len}
 function ground(x,z){const house=indoor(x+cx,z+cz);if(house)return heightAt(Math.round(house.x),Math.round(house.z))+.01;const gx=x+cx+.5,gz=z+cz+.5,ix=Math.floor(gx),iz=Math.floor(gz),u=gx-ix,v=gz-iz,bx=Math.round(x+cx),bz=Math.round(z+cz);if(bridgeY.has(key(bx,bz)))return bridgeY.get(key(bx,bz));const a=vertex(ix,iz),b=vertex(ix+1,iz),c=vertex(ix,iz+1),d=vertex(ix+1,iz+1);return u+v<=1?a+(b-a)*u+(c-a)*v:d+(c-d)*(1-u)+(b-d)*(1-v)}
 const atlas=makeTerrainAtlas(data.tiles,data.season,{roam:true}),mat=atlas.material;group.userData.terrainQuality={resolution:atlas.resolution,channels:atlas.channels};
 for(let z0=0;z0<N;z0+=24)for(let x0=0;x0<N;x0+=24){const pos=[],uv=[],indices=[],normal=[],colors=[];for(let z=z0;z<Math.min(N,z0+24);z++)for(let x=x0;x<Math.min(N,x0+24);x++){const i=pos.length/3,id=data.tiles[at(x,z)]||'grass',[u0,v0,u1,v1]=atlas.uv(id,x,z);pos.push(x-cx-.5,vertex(x,z)-.012,z-cz-.5,x+1-cx-.5,vertex(x+1,z)-.012,z-cz-.5,x-cx-.5,vertex(x,z+1)-.012,z+1-cz-.5,x+1-cx-.5,vertex(x+1,z+1)-.012,z+1-cz-.5);for(const [xx,zz] of [[x,z],[x+1,z],[x,z+1],[x+1,z+1]]){const ni=vi(xx,zz)*3;normal.push(vertexNormals[ni],vertexNormals[ni+1],vertexNormals[ni+2]);colors.push(...terrainTint(xx,zz,id))}uv.push(u0,v0,u1,v0,u0,v1,u1,v1);indices.push(i,i+2,i+1,i+1,i+2,i+3)}const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(pos,3));g.setAttribute('uv',new T.Float32BufferAttribute(uv,2));g.setIndex(indices);g.setAttribute('normal',new T.Float32BufferAttribute(normal,3));g.setAttribute('color',new T.Float32BufferAttribute(colors,3));const mesh=new T.Mesh(g,mat);mesh.receiveShadow=true;terrain.add(mesh)}
 // One continuous animated water surface over the actual terrain cells. Collision remains on the authored ground.
 const waterPositions=[],waterIndices=[],waterHeight=(x,z)=>vertex(x,z)+.18;for(let z=0;z<N;z++)for(let x=0;x<N;x++){if(!/^(river|water)$/.test(data.tiles[at(x,z)]))continue;const i=waterPositions.length/3;for(const [xx,zz] of [[x,z],[x+1,z],[x,z+1],[x+1,z+1]])waterPositions.push(xx-cx-.5,waterHeight(xx,zz),zz-cz-.5);waterIndices.push(i,i+2,i+1,i+1,i+2,i+3)}const waterGeometry=new T.BufferGeometry();waterGeometry.setAttribute('position',new T.Float32BufferAttribute(waterPositions,3));waterGeometry.setIndex(waterIndices);waterGeometry.computeVertexNormals();const waterMat=new T.ShaderMaterial({uniforms:{time:{value:0},shallow:{value:new T.Color(0x527d79)},deep:{value:new T.Color(0x233e48)},sky:{value:new T.Color(stageIdentity(selected).sky)}},vertexShader:'varying vec3 vWorld; void main(){vWorld=(modelMatrix*vec4(position,1.0)).xyz;gl_Position=projectionMatrix*viewMatrix*vec4(vWorld,1.0);}',fragmentShader:'uniform float time; uniform vec3 shallow,deep,sky; varying vec3 vWorld; void main(){vec2 p=vWorld.xz;float a=sin(p.x*3.4+p.y*1.8+time*1.5);float b=sin(p.x*7.1-p.y*2.6-time*2.0);float c=sin(p.y*13.0+p.x*2.1-time*2.7);vec3 n=normalize(vec3(.085*a+.035*c,1.0,.11*b+.027*c));vec3 v=normalize(cameraPosition-vWorld);float fr=pow(1.0-max(0.0,dot(v,n)),3.0);float bands=.5+.5*sin(p.x*.61+p.y*.37+a*.3);vec3 col=mix(deep,shallow,bands*.48+.17);col=mix(col,sky,clamp(.12+fr*.56,0.0,.82));float spec=pow(max(0.0,dot(reflect(-normalize(vec3(-.4,.8,.3)),n),v)),48.0);col+=vec3(.60,.56,.43)*spec*.55;float fog=smoothstep(75.0,210.0,length(cameraPosition-vWorld));gl_FragColor=vec4(mix(col,sky,fog),1.0);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}',side:T.DoubleSide});const waterMesh=new T.Mesh(waterGeometry,waterMat);waterMesh.name='arena_flowing_water';group.add(waterMesh);
 // Low-profile shoreline gravel and rock clusters follow the real bank shape, batched in one draw call.
 const bankGeo=new T.IcosahedronGeometry(1,1),bankMat=new T.MeshStandardMaterial({color:0xffffff,roughness:.92}),bankRocks=new T.InstancedMesh(bankGeo,bankMat,720),rockTransform=new T.Object3D(),rockColor=new T.Color();let rockCount=0;for(let z=2;z<N-2;z+=2)for(let x=2;x<N-2;x++){if(rockCount>=720)break;const tile=data.tiles[at(x,z)];if(!/^(dirt|gravel|sand|rock)$/.test(tile)||![-1,1].some(dx=>/^(river|water)$/.test(data.tiles[at(x+dx,z)])))continue;if(houses.some(b=>Math.abs(x-b.x)<b.w/2+1&&Math.abs(z-b.z)<b.d/2+1))continue;if(stageBridgeRows(selected).some(row=>Math.abs(z-row)<8))continue;for(let k=0;k<3&&rockCount<720;k++){const r=Math.abs(Math.sin(x*17.37+z*31.21+k*9.13)),xx=x-cx+(k-1)*.25,zz=z-cz+(r-.5)*.65,size=.065+r*.14;rockTransform.position.set(xx,ground(xx,zz)+size*.13,zz);rockTransform.rotation.set(r*.7,r*6.28,r*.35);rockTransform.scale.set(size*(1+r*.35),size*.48,size*.83);rockTransform.updateMatrix();bankRocks.setMatrixAt(rockCount,rockTransform.matrix);rockColor.setHex(0x8e897c).multiplyScalar(.73+r*.35);bankRocks.setColorAt(rockCount++,rockColor)}}bankRocks.count=rockCount;bankRocks.receiveShadow=true;bankRocks.name='shoreline_stone_clusters';group.add(bankRocks);
 const bridgeRows=stageBridgeRows(selected);for(const [index,row] of bridgeRows.entries()){const x=116+Math.round(5*Math.sin(row*.055)),deck=Math.max(heightAt(x-8,row),heightAt(x+8,row))+1.3,asset=createCatalogObject(index===0?'stone_bridge_001':'timber_bridge_001',{cellSize:1});asset.position.set(x-cx,deck,row-cz);group.add(asset);for(let dx=-7;dx<=7;dx++)for(let dz=-4;dz<=4;dz++)bridgeY.set(key(x+dx,row+dz),deck+.09);for(const side of [-1,1])for(let step=1;step<=5;step++){const xx=x+side*(7+step),y=heightAt(xx,row)+(deck-heightAt(xx,row))*(6-step)/6;for(let dz=-4;dz<=4;dz++)bridgeY.set(key(xx,row+dz),y);const mesh=new T.Mesh(new T.BoxGeometry(.99,.18,9),new T.MeshStandardMaterial({color:0x9b978a,roughness:.95}));mesh.position.set(xx-cx,y-.09,row-cz);group.add(mesh)}}
 function passable(x,z){const gx=x+cx,gz=z+cz;const house=indoor(gx,gz);if(house)return !interiorBlocked(house,gx,gz,1,.02)&&!wall(gx,gz)&&!world.blocked({x,z},ground(x,z),1,objectKey(house),.02);const ix=Math.round(gx),iz=Math.round(gz);return insideStage(selected,ix,iz)&&ix>=1&&iz>=1&&ix<N-1&&iz<N-1&&!wall(gx,gz)&&(!propBlocked(gx,gz)||bridgeY.has(key(ix,iz)))&&(bridgeY.has(key(ix,iz))||!['water','river','cliff','lava'].includes(data.tiles[at(ix,iz)]))}
 function move(p,old){const can=(x,z)=>passable(x,z)&&passable(x+.27,z)&&passable(x-.27,z)&&passable(x,z+.27)&&passable(x,z-.27);const dx=p.x-old.x,dz=p.z-old.z,steps=Math.max(1,Math.ceil(Math.hypot(dx,dz)/.12));let x=old.x,z=old.z;for(let i=0;i<steps;i++){if(can(x+dx/steps,z))x+=dx/steps;if(can(x,z+dz/steps))z+=dz/steps}p.set(x,0,z)}
 let floorHouse=null,level=1,travel=null,travelY=0,fall=null;const routeCache=new Map();

 // Roof access uses the same interior collision index for the manual actor and AI.
 // A nearby waypoint alone is never evidence that it can be reached through a wall.
 function roofWalkable(b,x,z,floor){
  const st=getStructure(b),lx=x+cx-b.x,lz=z+cz-b.z,h=st.stair.opening;
  if(Math.abs(lx)>b.w/2-.65||Math.abs(lz)>b.d/2-.65)return false;
  if(Math.abs(lx-h.x)<h.width/2+.28&&Math.abs(lz-h.z)<h.depth/2+.28)return false;
  const y=heightAt(Math.round(b.x),Math.round(b.z))-.08+st.floors[floor-1].baseY+.12;
  return !interiorBlocked(b,x+cx,z+cz,floor,.28)&&!world.blocked({x,z},y,floor,objectKey(b));
 }
 function clearRoofSegment(b,a,q,floor){
  const n=Math.max(1,Math.ceil(Math.hypot(q.x-a.x,q.z-a.z)/.10));
  for(let i=0;i<=n;i++)if(!roofWalkable(b,a.x+(q.x-a.x)*i/n,a.z+(q.z-a.z)*i/n,floor))return false;
  return true;
 }
 function connectRoofWalk(b,route,top,plan){
  const end=route.findIndex(q=>q.ladder)-1;
  if(end<0||!plan.clearanceOK){route.accessBlocked=true;return route}
  const start=route[0],goal=route[end],valid=(x,z)=>roofWalkable(b,x,z,top);
  const check=(a,q)=>clearRoofSegment(b,a,q,top);
  if(route.slice(0,end+1).every((q,i)=>valid(q.x,q.z)&&(!i||check(route[i-1],q))))return route;
  // Rebuild the walking section, preserving the actual ladder and roof hatch waypoints.
  const way=gridRoute(start,goal,valid,.35,6000,check);
  const walk=[start,...way.map(q=>({x:q.x,z:q.z,y:start.y})),goal];
  if(walk.every((q,i)=>valid(q.x,q.z)&&(!i||check(walk[i-1],q))))return [...walk,...route.slice(end+1)];
  route.accessBlocked=true;return route;
 }
 function roofEntryIndex(b,p,route,top){
  if(route.accessBlocked)return -1;
  let index=-1,best=Infinity;
  for(let i=0;i<route.length&&!route[i].ladder&&!route[i].roofSurface;i++){
   const q=route[i],d=Math.hypot(q.x-p.x,q.z-p.z);
   if(d<(i===0?2.8:1.25)&&d<best&&clearRoofSegment(b,p,q,top)){best=d;index=i}
  }
  return index;
 }
 function routeFor(b,from,to){const k=b.x+','+b.z+','+from+','+to;if(routeCache.has(k))return routeCache.get(k);const st=getStructure(b),base={x:b.x-cx,y:heightAt(Math.round(b.x),Math.round(b.z))-.08,z:b.z-cz},top=st.floors.length;let route;if(Math.max(from,to)>top){route=buildRoofTravelRoute(st,base,top);const exit=route.findIndex(q=>q.roofSurface);route=route.slice(0,exit+1);const plan=roofAccessPlan(st,{cellSize:1});for(const q of route){if(q.ladder){q.faceYaw=Math.PI;q.z=base.z+plan.ladderZ+.42}else if(!q.roofSurface&&Math.abs(q.x-base.x-plan.ladderX)<.08&&Math.abs(q.z-base.z-plan.ladderZ)<.45)q.z=base.z+plan.ladderZ+.42}const last=route.at(-1);last.z=base.z+Math.min(plan.roofHalfDepth-.45,plan.ladderZ+(plan.castle?1.32:1.75));route=connectRoofWalk(b,route,top,plan);if(to<from)route.reverse()}else{route=buildFloorTravelRoute(st,base,from,to);if(to===1){const q=route.at(-1),s=st.stair.stair,ox=base.x+s.x,oz=base.z+s.z,a=Math.atan2(q.z-oz,q.x-ox);for(let i=1;i<=5;i++){const r=(s.innerRadius+s.outerRadius)/2+(s.outerRadius+.70-(s.innerRadius+s.outerRadius)/2)*i/5;route.push({x:ox+Math.cos(a)*r,y:base.y,z:oz+Math.sin(a)*r})}}}routeCache.set(k,route);return route}
 // Memoize the UI's roof-entry availability at exactly the same position.
 // Actual floor requests still recheck the full collision route. Invalidate on streamed or destroyed furniture.
 let roofEntryMemo=null;
 function roofEntryForInfo(b,p,route,top){const revision=world.collisionRevision();const old=roofEntryMemo;if(old&&old.b===b&&old.route===route&&old.top===top&&old.x===p.x&&old.z===p.z&&old.revision===revision)return old.index;const index=roofEntryIndex(b,p,route,top);roofEntryMemo={b,route,top,x:p.x,z:p.z,revision,index};return index}
 function floorInfo(p){if(fall)return {level:1,falling:true,travel:false,up:false,down:false,label:'落下中'};const b=floorHouse||indoor(p.x+cx,p.z+cz);if(!b)return {level:1,up:false,down:false,travel:false,label:''};const st=getStructure(b),roof=level>st.floors.length;const near=dir=>{const to=level+dir;if(to<1||to>st.floors.length+1)return false;const route=routeFor(b,level,to);const q=route[0];if(route.accessBlocked)return false;if(to>st.floors.length)return roofEntryForInfo(b,p,route,st.floors.length)>=0;return Math.hypot(q.x-p.x,q.z-p.z)<2.8};return {level,roof,travel:!!travel,up:!travel&&!roof&&near(1),down:!travel&&level>1&&near(-1),label:roof?'屋上':level+'階（階段付近で上下）'}}
 function playerGround(p){if(fall)return fall.y;if(travel)return travelY;if(!floorHouse||level===1)return ground(p.x,p.z);const st=getStructure(floorHouse),base=heightAt(Math.round(floorHouse.x),Math.round(floorHouse.z))-.08;if(level>st.floors.length)return base+roofAccessPlan(st,{cellSize:1}).roofY(p.x+cx-floorHouse.x);return base+st.floors[level-1].baseY+.08}
 function requestFloor(p,dir){const b=floorHouse||indoor(p.x+cx,p.z+cz);if(!b||travel)return false;const info=floorInfo(p);if(dir>0?!info.up:!info.down)return false;const route=routeFor(b,level,level+dir);if(route.accessBlocked)return false;let index=0;if(level===getStructure(b).floors.length&&dir>0){index=roofEntryIndex(b,p,route,level);if(index<0)return false}travelY=playerGround(p);floorHouse=b;travel={route,index,to:level+dir,dir};return true}
 function stepFloor(p,dt){if(!travel)return null;const ascending=travel.dir!==-1;if(travel.index>=travel.route.length){level=travel.to;travel=null;if(level===1)floorHouse=null;return {direction:new T.Vector3(),ladder:false,ascending}}const q=travel.route[travel.index],delta=new T.Vector3(q.x-p.x,q.y-travelY,q.z-p.z),len=delta.length(),speed=q.ladder?1.0:1.8,step=Math.min(len,speed*dt);if(len>.00001){p.x+=delta.x*step/len;p.z+=delta.z*step/len;travelY+=delta.y*step/len}if(len<=step+.00001){p.x=q.x;p.z=q.z;travelY=q.y;travel.index++;if(travel.index>=travel.route.length){level=travel.to;travel=null;if(level===1)floorHouse=null}}return {direction:delta,ladder:!!q.ladder,faceYaw:q.faceYaw??Math.PI,ascending}}
 function moveUpper(p,old,allowFall=true,dt=.033){if(!floorHouse||level===1){move(p,old);return}const b=floorHouse,st=getStructure(b),roof=level>st.floors.length,plan=roofAccessPlan(st,{cellSize:1}),halfW=roof?plan.roofHalf:b.w/2-.5,halfD=roof?plan.roofHalfDepth:b.d/2-.5;const valid=(x,z)=>{const lx=x+cx-b.x,lz=z+cz-b.z;if(Math.abs(lx)>halfW-(roof?0:.3)||Math.abs(lz)>halfD-(roof?0:.3))return false;const hole=st.stair.opening;return roof?(Math.abs(lx-plan.ladderX)>(plan.castle?1.05:1.35)||Math.abs(lz-plan.ladderZ)>(plan.castle?1.05:1.55)):(Math.abs(lx-hole.x)>hole.width/2+.2||Math.abs(lz-hole.z)>hole.depth/2+.2)&&!interiorBlocked(b,x+cx,z+cz,level,.28)&&!world.blocked({x,z},playerGround(p),level,objectKey(b))};const dx=p.x-old.x,dz=p.z-old.z,n=Math.max(1,Math.ceil(Math.hypot(dx,dz)/.12));p.copy(old);for(let i=0;i<n;i++){const x=p.x+dx/n,z=p.z+dz/n;if(roof&&allowFall&&(Math.abs(x+cx-b.x)>halfW||Math.abs(z+cz-b.z)>halfD)){const y=playerGround(p);p.set(x,0,z);fall={y,start:y,v:0,vx:dx/Math.max(.016,dt)*.42,vz:dz/Math.max(.016,dt)*.42};floorHouse=null;level=1;travel=null;return}if(valid(p.x+dx/n,p.z))p.x+=dx/n;if(valid(p.x,p.z+dz/n))p.z+=dz/n}}
 function stepFall(p,dt){if(!fall)return null;const f=fall;f.v+=9.81*dt;f.y-=f.v*dt;p.x+=f.vx*dt;p.z+=f.vz*dt;f.vx*=Math.exp(-dt*1.6);f.vz*=Math.exp(-dt*1.6);const y=ground(p.x,p.z);if(f.y<=y){const drop=Math.max(0,f.start-y),damage=Math.min(100,Math.round(Math.max(0,drop-1.6)*6));fall=null;return {landed:true,drop,damage}}return {landed:false,drop:f.start-f.y,damage:0}}
 // Each enemy owns its vertical navigation state. Temporarily scope the
 // same authored stair/ladder geometry and collision functions to that actor.
 function enemyScope(nav,fn){const saved=[floorHouse,level,travel,travelY,fall];floorHouse=nav.house||null;level=nav.level||1;travel=nav.travel||null;travelY=nav.y||0;fall=nav.fall||null;try{return fn()}finally{nav.house=floorHouse;nav.level=level;nav.travel=travel;nav.y=travelY;nav.fall=fall;[floorHouse,level,travel,travelY,fall]=saved}}
 function moveEnemy(p,old,nav,allowFall=false,dt=.033){return enemyScope(nav,()=>moveUpper(p,old,allowFall,dt))}
 function stepEnemyFall(p,nav,dt){return enemyScope(nav,()=>stepFall(p,dt))}
 function roofExitAllowed(p,old){if(!floorHouse||level<=getStructure(floorHouse).floors.length)return false;const b=floorHouse,plan=roofAccessPlan(getStructure(b),{cellSize:1});return Math.abs(p.x+cx-b.x)>plan.roofHalf||Math.abs(p.z+cz-b.z)>plan.roofHalfDepth}
 function cameraLineClear(cam,target,p){const b=floorHouse||indoor(p.x+cx,p.z+cz);if(!b||level>getStructure(b).floors.length)return true;const base=heightAt(Math.round(b.x),Math.round(b.z))-.08,index=getCollision(b),delta=target.clone().sub(cam),n=Math.ceil(delta.length()/.25),probe=cam.clone();for(let i=1;i<n-1;i++){probe.copy(cam).addScaledVector(delta,i/n);if(index.blocked(level,probe.x+cx-b.x,probe.z+cz-b.z,probe.y-base-.07,probe.y-base+.07,.06))return false}return true}
 function withRoofTest(fn){const b=houses.find(h=>h.enterable&&h.id==='castle_001')||houses.find(h=>h.enterable);if(!b)return null;const saved=[floorHouse,level,travel,travelY,fall],st=getStructure(b),plan=roofAccessPlan(st,{cellSize:1});try{floorHouse=b;level=st.floors.length+1;travel=fall=null;const p=new T.Vector3(b.x-cx,0,b.z-cz+Math.min(4,plan.roofHalfDepth*.35));return fn(p,()=>({house:b,level,travel:null}))}finally{[floorHouse,level,travel,travelY,fall]=saved}}
 function stairKey(p,nav){const b=nav?.house||indoor(p.x+cx,p.z+cz);return b?objectKey(b):null}
 function actorSurface(p,nav=null){const l=nav?nav.level||1:level,b=nav?nav.house:floorHouse,t=nav?nav.travel:travel,y=nav?enemyGround(p,nav):playerGround(p);return {key:l===1?'ground':objectKey(b)+':'+l,y,travel:!!t,falling:nav?!!nav.fall:!!fall}}
 function moveOnSurface(p,old,nav=null,allowFall=false,dt=.033){if(nav)return moveEnemy(p,old,nav,allowFall,dt);return moveUpper(p,old,allowFall,dt)}
 function enemyGround(p,nav){return nav?enemyScope(nav,()=>playerGround(p)):ground(p.x,p.z)}
 function sameFloor(p,nav){if(fall||travel||nav?.travel||nav?.fall)return false;const b=floorHouse||indoor(p.x+cx,p.z+cz),other=nav?.house||null;return level===(nav?.level||1)&&(level===1||!!b&&!!other&&objectKey(b)===objectKey(other))}
 function followEnemy(p,nav,target,dt,occupied=false){const targetHouse=floorHouse||indoor(target.x+cx,target.z+cz),targetLevel=fall?1:travel?travel.to:level;
 return enemyScope(nav,()=>{if(travel){const s=stepFloor(p,dt);return {state:!travel?'idle':s.ladder?(s.ascending?'climb_ladder':'descend_ladder'):'walk',yaw:s.ladder?s.faceYaw:Math.atan2(s.direction.x,s.direction.z)}}
 const b=floorHouse||indoor(p.x+cx,p.z+cz),goalFloor=b&&b===targetHouse?targetLevel:1;
 if(level===1&&targetLevel===1)return null;
 const sameUpper=level===goalFloor&&b===targetHouse&&level>1;if(sameUpper&&p.distanceTo(target)<1.65)return null;
 const dest=b||targetHouse;if(!dest)return null;
 let goal,dir=0;if(sameUpper)goal=target.clone();else if(b===dest&&level!==goalFloor){dir=Math.sign(goalFloor-level);const route=routeFor(dest,level,level+dir),q=route[0];goal=new T.Vector3(q.x,0,q.z);if(level===1){const stair=getStructure(dest).stair.stair,sx=dest.x-cx+stair.x,sz=dest.z-cz+stair.z,dx=q.x-sx,dz=q.z-sz,len=Math.hypot(dx,dz);if(len>.001)goal.set(sx+dx/len*(stair.outerRadius+.65),0,sz+dz/len*(stair.outerRadius+.65))}
 if(Math.hypot(p.x-q.x,p.z-q.z)<.8||p.distanceTo(goal)<.65||floorInfo(p)[dir>0?'up':'down']&&p.distanceTo(goal)<1.6){if(occupied)return {state:'idle',yaw:Math.atan2(q.x-p.x,q.z-p.z)};if(requestFloor(p,dir))return {state:'walk',yaw:Math.atan2(q.x-p.x,q.z-p.z)}}}
 else if(level===1&&b!==targetHouse&&targetHouse){const x=targetHouse.x-cx,z=targetHouse.z-cz+targetHouse.d/2;goal=new T.Vector3(x,0,z+(Math.hypot(p.x-x,p.z-z)<2?-1.1:1.1))}
 else return null;
 if(!goal)return null;const direct=goal.clone().sub(p),directLen=direct.length();if(directLen>.05){const trial=p.clone().addScaledVector(direct,directLen>dt*2.2?dt*2.2/directLen:1),old=p.clone();if(level>1)moveUpper(trial,old,false);else move(trial,old);if(trial.distanceTo(old)>=Math.min(directLen,dt*2.2)*.87){p.copy(trial);return {state:'walk',yaw:Math.atan2(direct.x,direct.z)}}}
 // Cache a short A* route around interior furniture and walls. Replan only
 // after the goal moves or the current path becomes obstructed.
 const walkable=(x,z)=>{if(level===1)return passable(x,z)&&passable(x+.27,z)&&passable(x-.27,z)&&passable(x,z+.27)&&passable(x,z-.27);const q=new T.Vector3(x,0,z),old=q.clone();old.x-=.01;moveUpper(q,old,false);return q.distanceTo(new T.Vector3(x,0,z))<.005};
 const key=Math.round(goal.x/1.5)+','+Math.round(goal.z/1.5)+','+level;nav.replan=Math.max(0,(nav.replan||0)-dt);if(nav.goal!==key||!nav.path?.length&&nav.replan<=0){nav.goal=key;nav.path=gridRoute(p,goal,walkable);nav.replan=1.2;nav.cool=.7}
 while(nav.path?.length&&p.distanceTo(nav.path[0])<.40)nav.path.shift();const waypoint=nav.path?.[0]||goal,d=waypoint.clone().sub(p),len=d.length(),old=p.clone();if(len>.05){p.addScaledVector(d.normalize(),Math.min(len,dt*2.2));if(level>1)moveUpper(p,old,false);else move(p,old)}if(p.distanceTo(old)<.001){nav.cool=(nav.cool||0)-dt;if(nav.cool<=0){nav.path=[];nav.cool=.7}}return {state:p.distanceTo(old)>.001?'walk':'idle',yaw:Math.atan2(d.x,d.z)}
 })}
 function routeEnemy(p,goal,nav,dt){if(p.distanceTo(goal)<2)return null;const key=Math.round(goal.x/2)+','+Math.round(goal.z/2);nav.routeDelay=Math.max(0,(nav.routeDelay||0)-dt);const valid=(x,z)=>passable(x,z)&&passable(x+.3,z)&&passable(x-.3,z)&&passable(x,z+.3)&&passable(x,z-.3);const d=goal.clone().sub(p);const direct=[.5,1,1.5,2].every(k=>{const x=p.x+d.x/Math.max(d.length(),.01)*k,z=p.z+d.z/Math.max(d.length(),.01)*k;return valid(x,z)});if(direct){nav.path=[];return null}if(nav.routeDelay<=0&&(nav.routeKey!==key||!nav.path?.length)){nav.routeKey=key;nav.path=gridRoute(p,goal,valid,1,650);nav.routeDelay=1.2}while(nav.path?.length&&p.distanceTo(nav.path[0])<.45)nav.path.shift();return nav.path?.[0]||null}
 function gridRoute(p,goal,valid,s=.75,maxNodes=2200,segmentClear=null){const sx=Math.round(p.x/s),sz=Math.round(p.z/s),gx=Math.round(goal.x/s),gz=Math.round(goal.z/s),id=(x,z)=>x+','+z,heur=(x,z)=>Math.hypot(x-gx,z-gz),start={x:sx,z:sz,g:0,f:heur(sx,sz),prev:null},open=[start],best=new Map([[id(sx,sz),0]]);let nearest=start;for(let i=0;i<maxNodes&&open.length;i++){open.sort((a,b)=>b.f-a.f);const n=open.pop();if(heur(n.x,n.z)<heur(nearest.x,nearest.z))nearest=n;if(heur(n.x,n.z)<.75)break;for(const [dx,dz] of [[1,0],[-1,0],[0,1],[0,-1]]){const x=n.x+dx,z=n.z+dz,k=id(x,z),g=n.g+1;if(g>=(best.get(k)??Infinity)||!valid(x*s,z*s)||segmentClear&&!segmentClear({x:n.x*s,z:n.z*s},{x:x*s,z:z*s}))continue;best.set(k,g);open.push({x,z,g,f:g+heur(x,z),prev:n})}}const out=[];for(let n=nearest;n?.prev;n=n.prev)out.unshift(new T.Vector3(n.x*s,0,n.z*s));return out}
 function mapCanvas(){const canvas=document.createElement('canvas');canvas.width=canvas.height=N;const ctx=canvas.getContext('2d'),img=ctx.createImageData(N,N);for(let z=0;z<N;z++)for(let x=0;x<N;x++){const i=(z*N+x)*4,t=data.tiles[at(x,z)],v=/water|river/.test(t)?[44,83,112]:/stone|road|cobble|brick/.test(t)?[129,123,111]:/snow/.test(t)?[198,211,215]:/sand|dirt|path/.test(t)?[139,115,82]:/rock|cliff/.test(t)?[93,91,86]:[76,103,68],shade=insideStage(selected,x,z)?1:.28;img.data.set([v[0]*shade,v[1]*shade,v[2]*shade,255],i)}ctx.putImageData(img,0,0);ctx.fillStyle='#aa9a85';for(const b of houses){ctx.fillRect(b.x-b.w/2,b.z-b.d/2,b.w,b.d);ctx.strokeStyle='#514b43';ctx.strokeRect(b.x-b.w/2,b.z-b.d/2,b.w,b.d)}ctx.fillStyle='#b3a17f';for(const k of bridgeY.keys()){const [x,z]=k.split(',').map(Number);ctx.fillRect(x,z,1,1)}return canvas}
 function clampIndoorCamera(cam,p,target=null){const b=floorHouse||indoor(p.x+cx,p.z+cz);if(!b)return;const st=getStructure(b);if(level>st.floors.length&&!travel){const groundY=playerGround(p);cam.y=Math.max(cam.y,groundY+.30);return}const floor=st.floors[Math.min(level,st.floors.length)-1],base=heightAt(Math.round(b.x),Math.round(b.z))-.08;
 const eye=target?.clone()||new T.Vector3(p.x,playerGround(p)+1.22,p.z);cam.x=Math.max(b.x-cx-b.w/2+.46,Math.min(b.x-cx+b.w/2-.46,cam.x));cam.z=Math.max(b.z-cz-b.d/2+.46,Math.min(b.z-cz+b.d/2-.46,cam.z));if(!travel)cam.y=Math.max(base+floor.baseY+.35,Math.min(cam.y,base+floor.baseY+floor.height-.25));
 const delta=cam.clone().sub(eye),length=delta.length();if(length<.001)return;const n=Math.ceil(length/.10),index=getCollision(b),probe=eye.clone();for(let i=1;i<=n;i++){probe.copy(eye).addScaledVector(delta,i/n);if(index.blocked(floor.index,probe.x+cx-b.x,probe.z+cz-b.z,probe.y-base-.14,probe.y-base+.14,.14)){cam.copy(eye).addScaledVector(delta,Math.max(.08,(i-2)/n));break}}
 }
 function interiorAudit(){const b=houses.find(h=>h.id==='castle_001');if(!b)return null;const idx=getCollision(b),st=getStructure(b),parts=idx.parts(1),pillar=parts.find(p=>p.name==='round_column_shaft'),wallPart=parts.find(p=>p.name==='room_stone_wall'),table=parts.find(p=>p.name==='carved_table_top'||p.name==='guard_station_desk');const blocks=p=>!!p&&idx.blocked(1,p.x,p.z,.19,1.8,.28);return {floorHeight:st.floors[0].height,pillarDiameter:pillar?.width,tableHeight:table?table.y+table.height/2:null,pillar:blocks(pillar),wall:blocks(wallPart),table:blocks(table),floors:st.floors.map(f=>idx.parts(f.index).length)}}

 function floorAudit(){return houses.filter(b=>b.enterable).map(b=>{const st=getStructure(b),routes=[];for(let l=1;l<=st.floors.length;l++){const route=routeFor(b,l,l+1);routes.push({from:l,to:l+1,count:route.length,climb:route.at(-1).y-route[0].y,finite:route.every(p=>[p.x,p.y,p.z].every(Number.isFinite))})}return {id:b.id,routes}})}
 function stairRepeatAudit(){const b=houses.find(h=>h.enterable&&h.kind==='house')||houses.find(h=>h.enterable);if(!b)return null;const saved=[floorHouse,level,travel,travelY,fall],route=routeFor(b,1,2),p=new T.Vector3(route[0].x,0,route[0].z),navs=[{level:1},{level:1}],enemies=[p.clone(),p.clone().add(new T.Vector3(.15,0,0))],passes=[];try{for(const targetLevel of [2,1,2,1]){floorHouse=targetLevel===1?null:b;level=targetLevel;travel=fall=null;const q=targetLevel===2?route.at(-1):routeFor(b,2,1).at(-1);p.set(q.x,0,q.z);for(let step=0;step<1600;step++){for(let i=0;i<2;i++){const other=navs[1-i],busy=!!other.travel;followEnemy(enemies[i],navs[i],p,.05,busy)}if(navs.every(n=>n.level===targetLevel&&!n.travel))break}passes.push({level:targetLevel,arrived:navs.every(n=>n.level===targetLevel&&!n.travel),combat:navs.every(n=>sameFloor(p,n))})}return passes}finally{[floorHouse,level,travel,travelY,fall]=saved}}
 function verticalAudit(){const b=houses.find(h=>h.enterable&&h.kind==='house')||houses.find(h=>h.enterable);if(!b||travel||fall||level!==1)return null;const saved=[floorHouse,level,travel,travelY,fall],st=getStructure(b),route=routeFor(b,1,2),p=new T.Vector3(route[0].x,0,route[0].z),enemy=p.clone(),nav={level:1},floors=[];try{floorHouse=b;level=2;p.set(route.at(-1).x,0,route.at(-1).z);for(let i=0;i<3500&&nav.level<2;i++)followEnemy(enemy,nav,p,.05);floors.push(nav.level);const firstHeight=enemyGround(enemy,nav);floorHouse=b;level=st.floors.length+1;const plan=roofAccessPlan(st,{cellSize:1});p.set(b.x-cx+plan.roofHalf-.04,0,b.z-cz-plan.roofHalfDepth*.40);const old=p.clone(),start=playerGround(p);p.x+=.22;moveUpper(p,old,true,.05);const started=!!fall;let landing=null;for(let i=0;fall&&i<1000;i++){const step=stepFall(p,.05);if(step?.landed)landing=step}return {enemyFloor:floors[0],firstHeight,started,drop:landing?.drop,damage:landing?.damage,start,ground:ground(p.x,p.z),landing:!fall}}finally{[floorHouse,level,travel,travelY,fall]=saved}}
 function floorTraversalAudit(){const b=houses.find(h=>h.enterable&&h.kind==='house')||houses.find(h=>h.enterable);if(!b||travel||level!==1)return null;const st=getStructure(b),route=routeFor(b,1,2),p=new T.Vector3(route[0].x,0,route[0].z),levels=[],heights=[];try{for(const dir of [...Array(st.floors.length).fill(1),...Array(st.floors.length).fill(-1)]){if(!requestFloor(p,dir))return {levels,heights,failed:true};for(let i=0;travel&&i<4000;i++)stepFloor(p,.05);if(travel)return {levels,heights,failed:true};levels.push(level);heights.push(playerGround(p))}return {levels,heights,failed:false}}finally{floorHouse=null;level=1;travel=null;travelY=0}}

 const fades=new Map(),ray=new T.Ray(),box=new T.Box3();let occluded=0;
 function clearFade(model){const record=fades.get(model);if(!record)return;for(const [mesh,original,temporary] of record){mesh.material=original;for(const m of temporary)m.dispose()}fades.delete(model)}
 const buildingParts=new WeakMap();function partsOf(model){let p=buildingParts.get(model);if(!p){p={};for(const n of ['removable_roof','interior_furniture','upper_floor_loot','interior_upper_floor_decks','interior_upper_floor_furnishings','interior_ground_floor_furnishings'])p[n]=model.getObjectByName(n);buildingParts.set(model,p)}return p}
 let lastVisibility=0,lastViewKey='';function visibility(camera,subjects,eyePosition=null){const desired=new Set(),anchor=eyePosition||subjects[0],inside=floorHouse||(anchor&&indoor(anchor.x+cx,anchor.z+cz)),viewKey=(inside?objectKey(inside):'outside')+':'+level+':'+!!travel+':'+!!eyePosition,now=performance.now();if(viewKey===lastViewKey&&now-lastVisibility<100)return occluded;lastVisibility=now;lastViewKey=viewKey;const indoors=!!inside&&level<=getStructure(inside).floors.length;for(const i of visibleIds){const model=live.get(i);if(!model)continue;const obj=objects[i],currentBuilding=!!(inside&&obj.building&&inside.x===obj.x&&inside.z===obj.z);model.visible=!world.broken(objectKey(obj))&&(!indoors||currentBuilding||Math.hypot(obj.x-cx-camera.x,obj.z-cz-camera.z)<20);const shadowsOn=currentBuilding||Math.hypot(obj.x-cx-camera.x,obj.z-cz-camera.z)<(shadowStates.get(model)?36:30);if(shadowStates.get(model)!==shadowsOn){for(const m of shadowMeshes.get(model)||[])m.castShadow=shadowsOn;shadowStates.set(model,shadowsOn)}if(!obj.building)continue;world.visible(objectKey(obj),inside&&inside.x===obj.x&&inside.z===obj.z?level:0);const roof=partsOf(model).removable_roof;const current=inside&&inside.x===obj.x&&inside.z===obj.z,st=current?getStructure(inside):null,rooftop=current&&level>st.floors.length;const groundFurniture=partsOf(model).interior_furniture;if(groundFurniture)groundFurniture.visible=!!current&&level===1;const upperLoot=partsOf(model).upper_floor_loot;if(upperLoot)for(const loot of upperLoot.children)loot.visible=!!current&&!rooftop&&loot.userData.loot?.floor===level;if(roof)roof.visible=!current||rooftop;const decks=partsOf(model).interior_upper_floor_decks,upper=partsOf(model).interior_upper_floor_furnishings,lower=partsOf(model).interior_ground_floor_furnishings;if(decks){decks.visible=!!current&&!rooftop;for(const slab of decks.children){const n=Number(slab.name.match(/floor_(\d+)_slab/)?.[1]);slab.visible=!current||!n||n<=level+Number(!!travel)}}if(upper){upper.visible=!!current&&level>1&&!rooftop;for(const f of upper.children){const n=Number(f.name.match(/floor_(\d+)_details/)?.[1]);f.visible=!n||n===level}}if(lower)lower.visible=!!current&&level===1;}for(const i of visibleIds){const m=live.get(i),o=objects[i];if(!m||!subjects.length||!m.visible||indoors||world.broken(objectKey(o))||inside&&o.building&&inside.x===o.x&&inside.z===o.z)continue;box.copy(m.userData.bounds||new T.Box3().setFromObject(m));if(box.isEmpty())continue;for(const subject of subjects){const delta=subject.clone().sub(camera),length=delta.length();if(length<.2)continue;ray.set(camera,delta.normalize());const point=ray.intersectBox(box,new T.Vector3());if(point&&point.distanceTo(camera)<length-.25){desired.add(m);break}}}for(const m of [...fades.keys()])if(!desired.has(m))clearFade(m);for(const m of desired)if(!fades.has(m)){const record=[];m.traverse(o=>{if(!o.isMesh||!o.material)return;const original=o.material,temporary=[].concat(original).map(mat=>{const c=mat.clone();c.transparent=true;c.opacity=Math.min(mat.opacity,.16);c.depthWrite=false;return c});o.material=Array.isArray(original)?temporary:temporary[0];record.push([o,original,temporary])});fades.set(m,record)}occluded=desired.size;return occluded}
 const groundDetail=createGroundDetail(group,{tileAt:(x,z)=>data.tiles[at(Math.round(x+cx),Math.round(z+cz))],ground,inside:(x,z)=>!!indoor(x+cx,z+cz)||!insideStage(selected,Math.round(x+cx),Math.round(z+cz)),season:data.season});
 // Tree trunks, roots and branches share one material; bake their existing triangles into one mesh per tree. No decimation, texture or collider change.
 function batchStaticTree(model){const byMaterial=new Map();for(const m of model.children){if(!m.isMesh||!m.geometry?.index||Array.isArray(m.material)||m.material.transparent||m.material.alphaTest>0||m.geometry.getAttribute('color'))continue;const k=m.material;if(!byMaterial.has(k))byMaterial.set(k,[]);byMaterial.get(k).push(m)}for(const [material,meshes] of byMaterial){if(meshes.length<2)continue;const parts=meshes.map(m=>{m.updateMatrix();return m.geometry.clone().applyMatrix4(m.matrix)});const merged=mergeGeometries(parts,false);parts.forEach(p=>p.dispose());if(!merged)continue;const combined=new T.Mesh(merged,material);combined.name='batched_tree_wood';combined.castShadow=meshes.some(m=>m.castShadow);combined.receiveShadow=meshes.some(m=>m.receiveShadow);for(const m of meshes){m.removeFromParent();m.geometry.dispose()}model.add(combined)}}
 const streamBuckets=new Map();let maxBuildingHalf=0;for(const [i,o] of objects.entries()){const k=bucketKey(o.x,o.z);if(!streamBuckets.has(k))streamBuckets.set(k,[]);streamBuckets.get(k).push(i);if(o.building)maxBuildingHalf=Math.max(maxBuildingHalf,Math.max(o.w||0,o.d||0)/2)}
 const treeLODTemplates=new Map();
 function treeLOD(model,id){
  let pack=treeLODTemplates.get(id);
  if(!pack){const make=(stride,growth)=>{const copy=model.clone(true);copy.traverse(m=>{if(!m.isMesh||!m.geometry?.getAttribute('color')||!m.material?.alphaTest)return;const source=m.geometry,attrs=source.attributes,count=attrs.position.count;if(count%4||source.index?.count!==count/4*6)return;const cards=count/4,selected=[];for(let k=0;k<cards;k++)if(k%stride===0||k<8||k>=cards-8)selected.push(k);const geo=new T.BufferGeometry(),indices=[];for(const [name,attr] of Object.entries(attrs)){const out=new Float32Array(selected.length*4*attr.itemSize);let p=0;for(const card of selected)for(let v=0;v<4;v++)for(let n=0;n<attr.itemSize;n++)out[p++]=attr.array[(card*4+v)*attr.itemSize+n];if(name==='position')for(let v=0;v<selected.length;v++){const c=[0,0,0];for(let t=0;t<4;t++)for(let k=0;k<3;k++)c[k]+=out[v*12+t*3+k]*.25;for(let t=0;t<4;t++)for(let k=0;k<3;k++){const idx=v*12+t*3+k;out[idx]=c[k]+(out[idx]-c[k])*growth}}geo.setAttribute(name,new T.BufferAttribute(out,attr.itemSize,attr.normalized))}for(let v=0;v<selected.length;v++){const k=v*4;indices.push(k,k+1,k+2,k,k+2,k+3)}geo.setIndex(indices);geo.computeBoundingSphere();m.geometry=geo;});return copy};pack=[make(2,1.20),make(4,1.45)];treeLODTemplates.set(id,pack)}
  const lod=new T.LOD();lod.addLevel(model,0);lod.addLevel(pack[0].clone(true),26,.15);lod.addLevel(pack[1].clone(true),65,.15);return lod
 }
 function streamList(p,current){const x=p.x+cx,z=p.z+cz,r=150+maxBuildingHalf,ids=new Set();for(let iz=Math.floor((z-r)/bucketSize);iz<=Math.floor((z+r)/bucketSize);iz++)for(let ix=Math.floor((x-r)/bucketSize);ix<=Math.floor((x+r)/bucketSize);ix++)for(const i of streamBuckets.get(ix+','+iz)||[])ids.add(i);return [...ids].map(i=>{const o=objects[i];return {o,i,d:o.building&&current&&o.x===current.x&&o.z===current.z?-1:Math.hypot(o.x-x,o.z-z)}}).filter(e=>e.d<(e.o.building?150+Math.max(e.o.w||0,e.o.d||0)/2:/tree/.test(e.o.id)?125:85)).sort((a,b)=>a.d-b.d||a.i-b.i)}
 let lastStream=-Infinity,prepared=false,preparedCount=0,visibleIds=new Set();const shadowMeshes=new WeakMap(),shadowStates=new WeakMap();
 function createStageInstance(o,i){if(live.has(i)||!OBJECT_CATALOG[o.id])return;let t=templates.get(o.id);if(!t){t=createCatalogObject(o.id,{cellSize:1,season:data.season});if(o.building&&o.enterable)addArenaChairs(t,getStructure(o),getCollision(o));if(/^(tree_deciduous_001|flower_tree_001)$/.test(o.id))batchStaticTree(t);templates.set(o.id,t)}const detail=t.clone(true),model=/tree/.test(o.id)?treeLOD(detail,o.id):detail;model.position.set(o.x-cx,(o.building?heightAt(Math.round(o.x),Math.round(o.z)):ground(o.x-cx,o.z-cz))-(o.building?.08:0),o.z-cz);model.rotation.y=o.rotation||(/tree/.test(o.id)?((Math.sin(o.x*12.9898+o.z*78.233)*43758.5453)%1)*Math.PI*2:0);if(/tree/.test(o.id)){const variation=.88+Math.abs(Math.sin(o.x*5.71+o.z*3.89))*.29;model.scale.multiplyScalar(variation)}model.traverse(m=>{if(m.isMesh){m.castShadow=true;m.receiveShadow=true;if(o.building&&/loot_item|floor_\d+_details|interior_furniture/.test(m.parent?.name||''))m.castShadow=false}});const shadows=[];model.traverse(m=>{if(m.isMesh&&m.castShadow)shadows.push(m)});shadowMeshes.set(model,shadows);shadowStates.set(model,true);model.userData.bounds=new T.Box3().setFromObject(model);group.add(model);live.set(i,model);world.register(objectKey(o),model,o.id);model.visible=false;preparedCount++}
 function stream(p,clock=0,preload=false){waterMat.uniforms.time.value=clock;if(!preload&&clock-lastStream<.10)return;lastStream=clock;groundDetail.update(p,!!floorHouse||!!travel);const current=floorHouse||indoor(p.x+cx,p.z+cz);const list=streamList(p,current),wanted=new Set(list.map(e=>e.i));if(!prepared){if(!preload)return;for(const {o,i} of list)createStageInstance(o,i)}for(const i of visibleIds)if(!wanted.has(i)){const m=live.get(i);if(m){clearFade(m);m.visible=false}}for(const i of wanted){const m=live.get(i);if(m)m.visible=!world.broken(objectKey(objects[i]))}visibleIds=wanted}
 async function prepare(p,progress=()=>{}){prepared=false;const list=objects.map((o,i)=>({o,i})).filter(({o})=>OBJECT_CATALOG[o.id]);for(let k=0;k<list.length;k++){const {o,i}=list[k];createStageInstance(o,i);if(k%24===0){progress(Math.floor(80*k/Math.max(1,list.length)));await new Promise(r=>requestAnimationFrame(r))}}await groundDetail.prepare?.({minX:-cx,maxX:N-cx,minZ:-cz,maxZ:N-cz},v=>progress(80+Math.round(v*.19)));if(preparedCount!==list.length)throw Error('ステージオブジェクト未生成 '+preparedCount+'/'+list.length);prepared=true;stream(p,0,true);group.updateMatrixWorld(true);progress(100);await new Promise(r=>requestAnimationFrame(r))}
 function preparationAudit(){return {ready:prepared,objects:preparedCount,expected:objects.filter(o=>OBJECT_CATALOG[o.id]).length,grassReady:groundDetail.audit?.().ready??false,templates:templates.size,treeLODTypes:treeLODTemplates.size}}
 return {group,id:selected.id,name:selected.name,sky:stageIdentity(selected).sky,origin:[cx,cz],roam:true,extent:N,objects:objects.length,buildingCount:buildings.length,landmarkCount:landmarks.length,bridgeCount:bridgeRows.length,propCount:placed.length,ground,playerGround,floorInfo,requestFloor,stepFloor,moveUpper,stepFall,moveEnemy,stepEnemyFall,roofExitAllowed,routeEnemy,prepare,preparationAudit,stairKey,actorSurface,moveOnSurface,cameraLineClear,withRoofTest,enemyGround,sameFloor,followEnemy,mapCanvas,clampIndoorCamera,interiorAudit,floorAudit,floorTraversalAudit,verticalAudit,stairRepeatAudit,world,interaction(p){const b=floorHouse||indoor(p.x+cx,p.z+cz);return world.nearest(p,playerGround(p),level,b?objectKey(b):null)},breakTarget(p){const b=floorHouse||indoor(p.x+cx,p.z+cz);return world.breakTarget(p,playerGround(p),level,b?objectKey(b):null)},openChest:key=>world.open(key),hitObjects(a,b,p,seen,power){const house=floorHouse||indoor(p.x+cx,p.z+cz);return world.hit(a,b,level,house?objectKey(house):null,seen,power)},resetFloors(){roofEntryMemo=null;floorHouse=null;level=1;travel=null;travelY=0;fall=null},passable,move,stream,indoor:p=>floorHouse?.id||indoor(p.x+cx,p.z+cz)?.id||null,doorAudit(){return houses.filter(b=>b.enterable&&b.kind!=='castle').map(b=>{const x=b.x-cx,z=b.z-cz+b.d/2,from=new T.Vector3(x,0,z+1),to=new T.Vector3(x,0,z-1.4);move(to,from);return {id:b.id,door:passable(x,z),wall:!passable(x+b.w/2,z-b.d/2),inside:!!indoor(to.x+cx,to.z+cz),travel:to.distanceTo(from)}})},visibility,get occluded(){return occluded},resetStream(){lastStream=-Infinity;lastViewKey='';for(const m of live.values())m.visible=false;visibleIds.clear()},dispose(){world.reset();for(const m of [...fades.keys()])clearFade(m);const gs=new Set(),ms=new Set(),ts=new Set();for(const r of [group,...templates.values(),...Array.from(treeLODTemplates.values()).flat()])r.traverse(o=>{if(o.geometry)gs.add(o.geometry);for(const m of [].concat(o.material||[])){ms.add(m);for(const v of Object.values(m))if(v?.isTexture)ts.add(v)}});gs.forEach(g=>g.dispose());ms.forEach(m=>m.dispose());ts.forEach(t=>t.dispose());group.removeFromParent();templates.clear();treeLODTemplates.clear();live.clear()}};
}
