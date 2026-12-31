import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const load=path=>readFileSync(new URL('../'+path,import.meta.url),'utf8');
const registry=JSON.parse(load('dev2/objects/registry.json'));
const bases=JSON.parse(load('dev2/erindor-natural-base-placements.json'));
const viewer=load('dev2/erindor-walk-prototype.html');
const expected=['ERD_GRASS_TUFT_INSTANCED_V1','ERD_WILDFLOWER_INSTANCED_V1','ERD_LOW_SHRUB_INSTANCED_V1','ERD_FIELD_ROCK_INSTANCED_V1'];
test('every new natural layer-3 item has a unique registered master with provisional status',()=>{
 const ids=registry.items.map(x=>x.id);
 assert.equal(new Set(ids).size,ids.length);
 for(const id of expected){
  const item=registry.items.find(x=>x.id===id);
  assert.ok(item,id);assert.equal(item.placementReady,true);assert.equal(item.approved,false);
  assert.equal(item.temporaryApproval,true);assert.equal(item.viewerEnabled,true);
  assert.ok(item.renderProfile.endsWith('_instanced_v1'));
 }
});
test('spawn-sector third-layer nature uses registered IDs and canonical 2D bases',()=>{
 assert.equal(bases.basePlacements.length,800);
 const ids=new Set(registry.items.map(x=>x.id));
 for(const base of bases.basePlacements)for(const placement of base.surfaceObjectPlacements||[])
  assert.ok(ids.has(placement.assetId),placement.assetId);
 for(const id of expected){
  const p=bases.basePlacements.flatMap(x=>x.surfaceObjectPlacements||[]).filter(x=>x.assetId===id);
  assert.equal(p.length,9,id);
  assert.ok(p.every(x=>x.placementId&&x.countCandidates>0&&x.followBaseHeight));
 }
 assert.equal(bases.basePlacements.flatMap(x=>x.surfaceObjectPlacements||[]).filter(x=>x.assetId==='ERD_FOREST_TEXTURE_CLUSTER_V1').length,3010);
});
test('viewer renders approved-to-place instanced flowers grass shrubs and rocks only via registered placements',()=>{
 assert.match(viewer,/const eligible=new Map\(registryItems\.filter\(item=>item\.placementReady/);
 assert.match(viewer,/const id=site\.assetId,item=eligible\.get\(id\)/);
 assert.match(viewer,/item\.renderProfile\?\.startsWith\('crossed_alpha_'\)/);
 assert.match(viewer,/item\.renderProfile==='lowpoly_rock_instanced_v1'/);
 assert.match(viewer,/new THREE\.InstancedMesh\(visual\.geometry,visual\.material,batch\.length\)/);
 assert.match(viewer,/!isForestTree && roadClearance\.isExcluded\(px,pz\)/);
});

test('natural objects have enough deterministic instanced density near third-person spawn to be visible',()=>{
 const center=bases.basePlacements.find(b=>b.geometry.gridIndex[0]===20&&b.geometry.gridIndex[1]===10);
 assert.ok(center);
 const counts={ERD_GRASS_TUFT_INSTANCED_V1:180,ERD_WILDFLOWER_INSTANCED_V1:72,ERD_LOW_SHRUB_INSTANCED_V1:20,ERD_FIELD_ROCK_INSTANCED_V1:16};
 for(const [id,n] of Object.entries(counts)){
  const p=center.surfaceObjectPlacements.find(x=>x.assetId===id);
  assert.equal(p.countCandidates,n,id);
  assert.deepEqual(p.placementRegionUV,[.23,.23,.77,.77],id);
 }
 assert.match(viewer,/if\(Math\.hypot\(nearestX-x,nearestZ-z\)>450\)continue/);
 assert.match(viewer,/new THREE\.InstancedMesh\(geom,material,batch\.length\)/);
});

test('wildflowers use distinct petals and shared atlas rather than tree leaf-only silhouette',()=>{
 assert.match(viewer,/if\(isFlower\)\{/);
 assert.match(viewer,/const blossomColors=\[/);
 assert.match(viewer,/for\(let bloom=0;bloom<42;bloom\+\+\)/);
 assert.match(viewer,/for\(let petal=0;petal<5;petal\+\+\)/);
 assert.match(viewer,/ctx\.ellipse\(cx\+Math\.cos\(a\)/);
 assert.match(viewer,/const side=isTree\?512:256/);
 assert.match(viewer,/proceduralFoliageVisuals\.set\(item\.renderProfile,visual\)/);
});

test('stone and foliage visual quality stays instanced and texture-budgeted',()=>{
 assert.match(viewer,/stoneCanvas\.width=stoneCanvas\.height=128/);
 assert.match(viewer,/const stoneTexture=new THREE\.CanvasTexture\(stoneCanvas\)/);
 assert.match(viewer,/mesh\.setColorAt\(i,new THREE\.Color\(\)\.setRGB\(tint,tint\*\.99,tint\*\.94\)\)/);
 assert.match(viewer,/const palette=isFlower\?/);
 assert.match(viewer,/isGrass\?15\+rand\(\)\*23/);
 assert.match(viewer,/new THREE\.InstancedMesh\(visual\.geometry,visual\.material,batch\.length\)/);
});

test('leaf and grass cutouts bake tonal shading and veins without adding draw calls',()=>{
 assert.match(viewer,/const shade=ctx\.createLinearGradient/);
 assert.match(viewer,/ctx\.clip\(\)/);
 assert.match(viewer,/shade\.addColorStop\(0,/);
 assert.match(viewer,/ctx\.quadraticCurveTo\(0,-leafWidth\*\.2,leafLength\*\.55,0\)/);
 assert.match(viewer,/alphaTest:\.43/);
 assert.match(viewer,/foliageTexture\.generateMipmaps=true/);
 assert.match(viewer,/proceduralFoliageVisuals\.set\(item\.renderProfile,visual\)/);
});
