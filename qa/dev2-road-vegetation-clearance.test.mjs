import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createRoadVegetationClearance,ROAD_RAIL_OFFSET_FACTOR,ROAD_TREE_CANOPY_BUFFER_M} from '../dev2/ui/road-vegetation-clearance.mjs';

const network=JSON.parse(readFileSync(new URL('../dev2/erindor-stage-road-network.json',import.meta.url),'utf8'));
const exclusion=createRoadVegetationClearance(network);

test('all 105 canonical registered roads are protected without another road source',()=>{
 assert.equal(network.roads.length,105);
 assert.equal(exclusion.roadCount,network.roads.length);
 assert.ok(exclusion.segmentCount>=105);
 for(const road of network.roads)for(let i=1;i<road.centerline.length;i++){
  const a=road.centerline[i-1],b=road.centerline[i];
  for(const t of [0,.25,.5,.75,1]){
   assert.equal(exclusion.isExcluded(a.x+(b.x-a.x)*t,a.z+(b.z-a.z)*t),true,road.id+' centerline');
  }
 }
});

test('tree trunks and canopies cannot intrude into the guardrail corridor',()=>{
 for(const road of network.roads){
  const a=road.centerline[0],b=road.centerline[1];
  const dx=b.x-a.x,dz=b.z-a.z,len=Math.hypot(dx,dz);
  const midX=(a.x+b.x)/2,midZ=(a.z+b.z)/2;
  const nx=-dz/len,nz=dx/len,edge=road.widthM*.5*ROAD_RAIL_OFFSET_FACTOR+ROAD_TREE_CANOPY_BUFFER_M;
  for(const side of [-1,1]){
   assert.equal(exclusion.isExcluded(midX+nx*side*(edge-.05),midZ+nz*side*(edge-.05)),true,road.id+' inside');
  }
 }
});

test('trees far from the network remain eligible; no forest-wide wipeout',()=>{
 assert.equal(exclusion.isExcluded(-10000,-10000),false);
 assert.equal(exclusion.isExcluded(100000,100000),false);
});

test('bad road source fails closed rather than silently disabling clearance',()=>{
 assert.throws(()=>createRoadVegetationClearance({coordinateSystem:'WRONG',roads:[]}),/INVALID_CANONICAL_ROAD_NETWORK/);
 assert.throws(()=>createRoadVegetationClearance({coordinateSystem:'WORLD_XZ_METERS',roads:[{id:'bad',widthM:0,centerline:[]}]}),/INVALID_REGISTERED_ROAD/);
});

test('runtime filters both render instances and registered trunk collision before creating either',()=>{
 const viewer=readFileSync(new URL('../dev2/erindor-walk-prototype.html',import.meta.url),'utf8');
 const gate=viewer.indexOf('if(isForestTree && roadClearance.isExcluded(px,pz))');
 const batch=viewer.indexOf('groups.get(key).sites.push(');
 const collision=viewer.indexOf('baseLayer3Contact.registerTree(');
 assert.ok(gate>0 && batch>gate && collision>gate,'road gate precedes graphics and physics');
 assert.match(viewer,/const network=await canonicalRoadNetworkPromise/);
 assert.match(viewer,/const roadClearance=createRoadVegetationClearance\(await canonicalRoadNetworkPromise\)/);
});

test('forest quality uses shared texture assets rather than one GPU texture per sector',()=>{
 const viewer=readFileSync(new URL('../dev2/erindor-walk-prototype.html',import.meta.url),'utf8');
 assert.match(viewer,/const proceduralFoliageVisuals=new Map\(\)/);
 assert.match(viewer,/proceduralFoliageVisuals\.get\(item\.renderProfile\)/);
 assert.match(viewer,/foliageCanvas\.width=side;foliageCanvas\.height=side/);
 assert.match(viewer,/side=isTree\?512:256/);
 assert.match(viewer,/barkCanvas\.width=128;barkCanvas\.height=256/);
 assert.match(viewer,/new THREE\.InstancedMesh\(geom,material,batch\.length\)/);
 assert.match(viewer,/alphaTest:\.43/);
});

test('terrain material detail remains a single cached 128px tile with no geometry or draw-call increase',()=>{
 const viewer=readFileSync(new URL('../dev2/erindor-walk-prototype.html',import.meta.url),'utf8');
 assert.match(viewer,/function terrainPattern\(path,kind\)/);
 assert.match(viewer,/const size=128,canvas=document\.createElement\('canvas'\)/);
 assert.match(viewer,/const stone=id\.includes\('rock'\)/);
 assert.match(viewer,/const soil=id\.includes\('sand'\)/);
 assert.match(viewer,/const meadow=id\.includes\('forest'\)/);
 assert.match(viewer,/const key=path\+':'\+kind/);
 assert.match(viewer,/textureCache\.has\(key\)/);
 assert.match(viewer,/foliageTexture\.generateMipmaps=true/);
 assert.match(viewer,/barkTexture\.generateMipmaps=true/);
});

test('mobile near-mid-far foliage LOD only hides existing shared instanced planes',()=>{
 const viewer=readFileSync(new URL('../dev2/erindor-walk-prototype.html',import.meta.url),'utf8');
 assert.match(viewer,/isInstancedFoliage:true/);
 assert.match(viewer,/if\(batch\.isInstancedFoliage\)/);
 assert.match(viewer,/const near=dist<260,mid=dist<470/);
 assert.match(viewer,/plane===1&&mid/);
 assert.match(viewer,/plane===2&&near/);
 assert.match(viewer,/plane===3&&near/);
 assert.match(viewer,/for\(const mesh of batch\.meshes\)mesh\.visible=visible/);
});

test('positive canopy radius expands clearance across spatial index cells without affecting zero-radius checks',()=>{
 const isolated={coordinateSystem:'WORLD_XZ_METERS',roads:[{id:'r',widthM:4,guardrailPitchM:2.4,centerline:[{x:0,z:0},{x:100,z:0}]}]};
 const gate=createRoadVegetationClearance(isolated,{cellSizeM:16});
 assert.equal(gate.isExcluded(50,12),false);
 assert.equal(gate.isExcluded(50,12,6),true);
 assert.equal(gate.isExcluded(50,20,6),false);
 assert.equal(gate.isExcluded(50,12),false);
 assert.throws(()=>gate.isExcluded(50,12,Infinity),/INVALID_TREE_CLEARANCE_POINT/);
 assert.throws(()=>gate.isExcluded(50,12,-1),/INVALID_TREE_CLEARANCE_POINT/);
});

test('rejects infinite road dimensions and coordinate overflow before building the spatial index',()=>{
 const make=(widthM,guardrailPitchM,a,b)=>({coordinateSystem:'WORLD_XZ_METERS',roads:[{id:'edge',widthM,guardrailPitchM,centerline:[a,b]}]});
 const a={x:0,z:0},b={x:20,z:0};
 assert.throws(()=>createRoadVegetationClearance(make(Infinity,2.4,a,b)),/INVALID_REGISTERED_ROAD/);
 assert.throws(()=>createRoadVegetationClearance(make(4,Infinity,a,b)),/INVALID_REGISTERED_ROAD/);
 assert.throws(()=>createRoadVegetationClearance(make(4,2.4,{x:-1e308,z:0},{x:1e308,z:0})),/INVALID_ROAD_COORDINATE/);
});

test('rejects pathological spatial-index allocations and unbounded query radii',()=>{
 const make=(widthM,a,b)=>({coordinateSystem:'WORLD_XZ_METERS',roads:[{id:'bounded',widthM,guardrailPitchM:2.4,centerline:[a,b]}]});
 const a={x:0,z:0},b={x:20,z:0};
 assert.throws(()=>createRoadVegetationClearance(make(1e308,a,b)),/INVALID_REGISTERED_ROAD|ROAD_CLEARANCE_INDEX_BUDGET/);
 assert.throws(()=>createRoadVegetationClearance(make(4,a,{x:1e7,z:0}),{cellSizeM:1}),/ROAD_CLEARANCE_INDEX_BUDGET/);
 const gate=createRoadVegetationClearance(make(4,a,b),{cellSizeM:16});
 assert.throws(()=>gate.isExcluded(0,0,100000),/TREE_CLEARANCE_QUERY_BUDGET/);
 assert.equal(gate.isExcluded(10,0),true);
});

test('limits aggregate spatial index size across individually valid segments',()=>{
 const roads=Array.from({length:5},(_,i)=>({id:'wide-'+i,widthM:300,guardrailPitchM:2.4,centerline:[{x:i*2000,z:0},{x:i*2000+500,z:0}]}));
 assert.throws(()=>createRoadVegetationClearance({coordinateSystem:'WORLD_XZ_METERS',roads},{cellSizeM:1}),/ROAD_CLEARANCE_INDEX_BUDGET/);
});

test('malformed registered road vertices and unsafe query cells fail closed',()=>{
 const road=(centerline)=>({coordinateSystem:'WORLD_XZ_METERS',roads:[{id:'malformed',widthM:4,guardrailPitchM:2.4,centerline}]});
 assert.throws(()=>createRoadVegetationClearance(road([null,{x:1,z:1}])),/INVALID_ROAD_COORDINATE/);
 assert.throws(()=>createRoadVegetationClearance(road([{x:0,z:0},null])),/INVALID_ROAD_COORDINATE/);
 const gate=createRoadVegetationClearance(road([{x:0,z:0},{x:20,z:0}]));
 assert.throws(()=>gate.isExcluded(1e308,0),/INVALID_TREE_CLEARANCE_POINT/);
 assert.equal(gate.isExcluded(10,0),true);
});
