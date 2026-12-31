import {test} from 'node:test';
import assert from 'node:assert/strict';
import {compileSectorLayer3,compileSectorRoads,compileSectorGround,resolveRoadSurfaceAssetId} from '../dev2/objects/base-sector-runtime.mjs';
import {createRoadVegetationClearance} from '../dev2/ui/road-vegetation-clearance.mjs';
import {createTerrainTriangleHeight} from '../dev2/ui/terrain-triangle-height.mjs';
const world={columns:2,rows:2,sectorSize:256};
const B=(x,z,records=[])=>({basePlacementId:'base-'+x+':'+z,geometry:{gridIndex:[x,z]},surfaceObjectPlacements:records});
const eligible=id=>({id,placementReady:true,temporaryApproval:true,approved:false});
const items=[eligible('ERD_FOREST_TEXTURE_CLUSTER_V1'),eligible('grass'),eligible('rail'),{...eligible('assy'),assetType:'composite_assy'}];
const roads=[{id:'road-a',widthM:4.8,guardrailPitchM:2.4,guardrailAssetId:'rail',centerline:[{x:0,z:128},{x:512,z:128}]},{id:'road-b',widthM:4.8,guardrailPitchM:2.4,guardrailAssetId:'rail',centerline:[{x:128,z:20},{x:128,z:230}]}];
const network={coordinateSystem:'WORLD_XZ_METERS',roads};
const terrain={seaLevel:0,height:()=>3,vertexHeight:()=>3,normalAt:()=>[0,1,0]};
const assy=new Map([['assy',{composition:[{assetId:'grass',weight:1},{assetId:'ERD_FOREST_TEXTURE_CLUSTER_V1',weight:2}]}]]);
test('empty saved layer remains empty; unauthorized placements fail closed',()=>{
 const args={items,assemblyDefinitions:assy,network,terrain,world};
 assert.equal(compileSectorLayer3({...args,base:B(0,0)}).placementStats.candidates,0);
 assert.throws(()=>compileSectorLayer3({...args,base:B(0,0,[{placementId:'bad',assetId:'unregistered'}])}),/配置不可/);
});
test('saved forest and assembly remain deterministic and keep placement identities',()=>{
 const records=[{placementId:'a',assetId:'ERD_FOREST_TEXTURE_CLUSTER_V1',countCandidates:120,seed:123,placementRegionUV:[.1,.1,.9,.9]},{placementId:'b',assetId:'assy',countCandidates:90,seed:456,placementRegionUV:[.1,.1,.9,.9]}];
 const args={base:B(0,0,records),items,assemblyDefinitions:assy,network,terrain,world};
 const result=compileSectorLayer3(args),again=compileSectorLayer3(args);
 assert.deepEqual(result,again);assert.equal(result.placementStats.candidates,210);
 const accepted=result.groups.flatMap(g=>g.sites);
 assert.equal(accepted.length,result.placementStats.accepted);
 const ids=accepted.map(s=>JSON.stringify(s.placementRef));
 assert.equal(new Set(ids).size,ids.length);
 assert.ok(result.placementStats.rejectedRoad>0);
 assert.ok(accepted.every(s=>s.x>=0&&s.x<256&&s.z>=0&&s.z<256&&!createRoadVegetationClearance(network).isExcluded(s.x,s.z)));
 const added=compileSectorLayer3({...args,base:B(0,0,[...records,{...records[0],placementId:'new',seed:789}])});
 assert.deepEqual(added.groups.flatMap(g=>g.sites).filter(s=>s.placementRef.placementId!=='new'),accepted);
});
test('road clips to saved sector and rail identities do not cross sector ownership or junctions',()=>{
 const args={items,network,terrain,world},a=compileSectorRoads({...args,base:B(0,0)}),b=compileSectorRoads({...args,base:B(1,0)});
 assert.equal(a.roadIds.length,2);assert.equal(b.roadIds.length,1);
 assert.ok(a.positions.every((v,i)=>i%3!==0||(v>=-1e-8&&v<=256+1e-8)));
 assert.ok(b.positions.every((v,i)=>i%3!==0||(v>=256-1e-8&&v<=512+1e-8)));
 assert.ok(a.rails.length>0&&b.rails.length>0);
 assert.ok(a.rails.every(r=>r.x<256&&Math.hypot(r.x-128,r.z-128)>=5));
 assert.ok(b.rails.every(r=>r.x>=256));
});
test('ground uses collision triangles and shared UV phase, not independent tessellation',()=>{
 const t={...terrain,vertexHeight:(x,z)=>((x*z)%900)/10};
 const height=createTerrainTriangleHeight(t.vertexHeight,256,2,2,8);
 const a=compileSectorGround(B(0,0),t,world),b=compileSectorGround(B(1,0),t,world);
 assert.deepEqual(a.indices.slice(0,6),[0,9,1,9,10,1]);
 assert.equal(a.positions.length,81*3);
 for(let z=0;z<=8;z++){
  const ai=z*9+8,bi=z*9;
  assert.deepEqual(a.positions.slice(3*ai,3*ai+3),b.positions.slice(3*bi,3*bi+3));
  assert.deepEqual(a.uvs.slice(2*ai,2*ai+2),b.uvs.slice(2*bi,2*bi+2));
 }
 assert.equal(height(8,8),(t.vertexHeight(0,0)*.5+t.vertexHeight(0,32)*.25+t.vertexHeight(32,0)*.25));
});

test('registered v1 road surface fallback is explicit; unknown schemas fail closed',()=>{
 const canonical={...network,schemaVersion:1,canonical:true};
 assert.deepEqual(resolveRoadSurfaceAssetId(canonical),{id:'DEV2_SURFACE_ROAD_GRAVEL_V1',binding:'legacy-registered-v1'});
 assert.deepEqual(resolveRoadSurfaceAssetId({...canonical,surfaceAssetId:'material'}),{id:'material',binding:'network'});
 assert.throws(()=>resolveRoadSurfaceAssetId(network));
});

test('layer-3 runtime rejects malformed anchors and transforms before instancing',()=>{
 const args={items,assemblyDefinitions:assy,network,terrain,world};
 const record={placementId:'bad-anchor',assetId:'grass',countCandidates:1,x:20,z:30};
 const check=(changes,pattern)=>assert.throws(()=>compileSectorLayer3({...args,base:B(0,0,[{...record,...changes}])}),pattern);
 check({z:null},/アンカー座標不正/);
 check({x:Infinity},/アンカー座標不正/);
 check({z:NaN},/アンカー座標不正/);
 check({scale:0},/配置変換/);
 check({rotationY:Infinity},/配置変換/);
 check({slopeLimitDeg:91},/配置変換/);
 assert.equal(compileSectorLayer3({...args,base:B(0,0,[record])}).placementStats.candidates,1);
});

test('canonical sector rejects registered trees and rocks inside road clearance before instance creation',()=>{
 const placements=[
  {placementId:'tree-road',assetId:'ERD_FOREST_TEXTURE_CLUSTER_V1',x:50,z:128,scale:1,rotationY:0},
  {placementId:'rock-road',assetId:'rock',x:60,z:128,scale:1,rotationY:0},
  {placementId:'grass-safe',assetId:'grass',x:50,z:50,scale:1,rotationY:0}
 ];
 const result=compileSectorLayer3({
  base:B(0,0,placements),items:[...items,eligible('rock')],assemblyDefinitions:assy,
  network,terrain,world
 });
 assert.equal(result.placementStats.candidates,3);
 assert.equal(result.placementStats.rejectedRoad,2);
 assert.equal(result.placementStats.accepted,1);
 assert.deepEqual(result.groups.map(g=>g.id),['grass']);
 assert.equal(result.groups[0].sites.length,1);
 assert.equal(result.groups[0].sites[0].placementRef.placementId,'grass-safe');
});

test('registered ASSY composition fails closed on missing, unknown and nonpositive child weights',()=>{
 const base=B(0,0,[{placementId:'assembly-test',assetId:'assy',countCandidates:12,seed:123}]);
 const args={base,items,network,terrain,world};
 assert.throws(()=>compileSectorLayer3({...args,assemblyDefinitions:new Map()}),/ASSY定義不足/);
 for(const composition of [
  [{assetId:'unregistered',weight:1}],
  [{assetId:'grass',weight:0}],
  [{assetId:'grass',weight:NaN}],
  [],
  [{assetId:'grass',weight:1},{assetId:'ERD_FOREST_TEXTURE_CLUSTER_V1',weight:-2}]
 ])assert.throws(()=>compileSectorLayer3({...args,assemblyDefinitions:new Map([['assy',{composition}]])}),/ASSY構成不正/);
 const okay=compileSectorLayer3({...args,assemblyDefinitions:assy});
 assert.equal(okay.placementStats.candidates,12);
 assert.ok(okay.groups.every(g=>g.id==='grass'||g.id==='ERD_FOREST_TEXTURE_CLUSTER_V1'));
 assert.equal(okay.placementStats.candidates,okay.placementStats.accepted+okay.placementStats.rejectedRoad+okay.placementStats.rejectedWater+okay.placementStats.rejectedSlope);
});

test('terrain collision sampler fails closed on nonfinite vertex and unsafe mesh dimensions',()=>{
 for(const invalid of [NaN,Infinity,-Infinity,undefined]){
  const height=createTerrainTriangleHeight(()=>invalid,256,2,2,8);
  assert.throws(()=>height(10,10),/invalid canonical terrain vertex height/);
 }
 for(const dims of [[256,2.5,2,8],[256,2,1.5,8],[1e308,2,2,8],[256,Number.MAX_SAFE_INTEGER,2,8]]){
  assert.throws(()=>createTerrainTriangleHeight(()=>0,...dims),/invalid terrain mesh/);
 }
});
