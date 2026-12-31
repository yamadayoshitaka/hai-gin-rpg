import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
// Execute the actual exported implementation with a minimal GPU allocation spy.
// The module imports browser-only Three.js, so avoid creating a WebGL context in Node.
const source=readFileSync(new URL('../dev2/objects/base-layer3-visuals.mjs',import.meta.url),'utf8');
const start=source.indexOf('export function addProceduralInstances(');
assert.ok(start>=0,'registered layer3 renderer must exist');
const functionSource=source.slice(start).replace(/^export /,'');
function createRenderer(){
 let allocated=0;
 const ctx={Number,Array,Error,profileVisual:()=>({planes:3,crown:{},foliageMaterial:{}}),siteVariation:()=>({}),
 THREE:{Matrix4:class{},Quaternion:class{},Vector3:class{constructor(){}},InstancedMesh:class{constructor(){allocated++}}}};
 vm.runInNewContext(functionSource+';globalThis.render=addProceduralInstances;',ctx);
 return {render:ctx.render,allocations:()=>allocated};
}
test('empty batch is accepted without allocating GPU buffers',()=>{
 const {render,allocations}=createRenderer();
 assert.equal(render({}, {renderProfile:'crossed_alpha_grass_instanced_v1'}, [],()=>1),true);
 assert.equal(allocations(),0);
});
test('invalid layer3 placements are rejected before GPU allocation',()=>{
 const {render,allocations}=createRenderer();
 const item={renderProfile:'crossed_alpha_grass_instanced_v1'};
 for(const site of [{x:NaN,z:1,scale:1,rotationY:0},{x:1,z:1,scale:0,rotationY:0},{x:1,z:Infinity,scale:1,rotationY:0},{x:1,z:1,scale:1,rotationY:Infinity},null]){
  assert.throws(()=>render({},item,[site],()=>1),/INVALID_LAYER3_SITE/);
 }
 assert.throws(()=>render({},item,[{x:1,z:2,scale:1,rotationY:0}],()=>Infinity),/INVALID_LAYER3_TERRAIN_HEIGHT/);
 assert.throws(()=>render({},item,{},()=>1),/INVALID_LAYER3_BATCH/);
 assert.equal(allocations(),0);
});

test('registered foliage uses shared 512px alpha-cutout leaf atlas and mipmaps',()=>{
 assert.match(source,/const side=isTree\?512:256,foliageCanvas=/);
 assert.match(source,/foliageCanvas\.width=side;foliageCanvas\.height=side/);
 assert.match(source,/ctx\.quadraticCurveTo\(-leafLength\*\.15,-leafWidth\*1\.45/);
 assert.match(source,/ctx\.clip\(\)/);
 assert.match(source,/foliageTexture\.generateMipmaps=true/);
 assert.match(source,/alphaTest:\.43,side:THREE\.DoubleSide/);
 assert.match(source,/proceduralFoliageVisuals\.set\(item\.renderProfile,visual\)/);
});

test('terrain height is sampled once per site rather than once per instanced foliage plane',()=>{
 assert.match(source,/const siteHeights=new Float64Array\(batch\.length\)/);
 assert.match(source,/siteHeights\[siteIndex\]=y/);
 assert.match(source,/position\.set\(site\.x,siteHeights\[i\]/);
 assert.doesNotMatch(source,/position\.set\(site\.x,height\(site\.x,site\.z\)/);
});

test('deterministic foliage variants are resolved once per placement across planes',()=>{
 assert.match(source,/const siteVariants=new Array\(batch\.length\)/);
 assert.match(source,/const variant=siteVariation\(item,site\)/);
 assert.match(source,/const site=batch\[i\],v=siteVariants\[i\],factor=/);
 assert.doesNotMatch(source,/const site=batch\[i\],v=siteVariation\(item,site\)/);
});


const registry=JSON.parse(readFileSync(new URL('../dev2/objects/registry.json',import.meta.url),'utf8'));
const variantProfiles=[
 ['14-01','ERD_GRASS_TUFT_INSTANCED_V1','crossed_alpha_grass_instanced_v1'],
 ['14-02','ERD_WILDFLOWER_INSTANCED_V1','crossed_alpha_flower_instanced_v1'],
 ['14-03','ERD_LOW_SHRUB_INSTANCED_V1','crossed_alpha_shrub_instanced_v1'],
 ['14-04','ERD_FIELD_ROCK_INSTANCED_V1','lowpoly_rock_instanced_v1'],
 ['14-05','ERD_FOREST_TEXTURE_CLUSTER_V1','crossed_alpha_foliage_instanced_v1']
];
for(const [stage,id,profile] of variantProfiles){
 test(stage+' registered visual variants have ten distinct valid presets and deterministic placement selection',()=>{
  const item=registry.items.find(x=>x.id===id);
  assert.ok(item,'registered object missing: '+id);
  assert.equal(item.renderProfile,profile);
  assert.equal(item.visualVariants?.length,10);
  const signatures=new Set(item.visualVariants.map(v=>JSON.stringify(v)));
  assert.equal(signatures.size,10,'ten variants must be distinct');
  for(const v of item.visualVariants){
   assert.ok(Number.isFinite(v.scale)&&v.scale>0);
   if(v.rotationY!==undefined)assert.ok(Number.isFinite(v.rotationY));
   if(v.color!==undefined)assert.match(v.color,/^#[0-9a-f]{6}$/i);
  }
  assert.match(source,/function siteVariation\(item,site\)/);
  assert.match(source,/stableIndex\(site\.placementRef,list\.length\)/);
  assert.match(source,/const variant=siteVariation\(item,site\)/);
 });
}

test('layer3 instance scales are precomputed once per placement using bounded typed storage',()=>{
 assert.match(source,/const siteFactors=new Float32Array\(batch\.length\)/);
 assert.match(source,/siteFactors\[siteIndex\]=site\.scale\*\(Number\.isFinite\(variant\.scale\)/);
 assert.match(source,/const site=batch\[i\],v=siteVariants\[i\],factor=siteFactors\[i\]/);
});

test('real instance batch samples terrain and resolves variants once per site, not per plane',()=>{
 const sites=[{x:1,z:2,scale:2,rotationY:0,placementRef:'a'},{x:3,z:4,scale:1,rotationY:.2,placementRef:'b'}];
 let heights=0,variants=0,meshes=0,matrices=0;
 class Vector3{set(){return this}setScalar(){return this}}
 class Quaternion{setFromAxisAngle(){return this}}
 class Matrix4{compose(){return this}}
 class Color{constructor(){}}
 class InstancedMesh{
  constructor(geometry,material,count){assert.equal(count,2);meshes++;this.instanceMatrix={};this.userData={};}
  setMatrixAt(){matrices++}
  computeBoundingSphere(){}
 }
 const scene={add(){}};
 const ctx={Number,Array,Error,Float64Array,Float32Array,
  profileVisual:()=>({planes:3,crown:{},foliageMaterial:{}}),
  siteVariation:()=>{variants++;return {scale:1.5}},
  THREE:{Matrix4,Quaternion,Vector3,Color,InstancedMesh}};
 vm.runInNewContext(functionSource+';globalThis.render=addProceduralInstances;',ctx);
 assert.equal(ctx.render(scene,{id:'grass',renderProfile:'crossed_alpha_grass_instanced_v1'},sites,()=>{heights++;return 2}),true);
 assert.equal(heights,2);
 assert.equal(variants,2);
 assert.equal(meshes,3);
 assert.equal(matrices,6);
});

test('canonical near/mid/far LOD preserves primary foliage and trunks while reducing redundant planes',()=>{
 const start=source.indexOf('export function updateProceduralLod(');
 const end=source.indexOf('export function addProceduralInstances(',start);
 assert.ok(start>=0&&end>start);
 const ctx={Number,Array,Error};
 vm.runInNewContext(source.slice(start,end).replace(/^export /,'')+';globalThis.lod=updateProceduralLod;',ctx);
 const meshes=[0,1,2,3].map(layer3LodPlane=>({userData:{layer3LodPlane},visible:true}));
 assert.equal(ctx.lod(meshes,100),0);
 assert.deepEqual(meshes.map(m=>m.visible),[true,true,true,true]);
 assert.equal(ctx.lod(meshes,250),1);
 assert.deepEqual(meshes.map(m=>m.visible),[true,true,false,true]);
 assert.equal(ctx.lod(meshes,700),2);
 assert.deepEqual(meshes.map(m=>m.visible),[true,false,false,true]);
 assert.throws(()=>ctx.lod(meshes,NaN),/INVALID_LAYER3_LOD/);
 const viewer=readFileSync(new URL('../dev2/objects/base-3d.html',import.meta.url),'utf8');
 assert.match(viewer,/addProceduralInstances\(content,item,group\.sites,h,foliageLodMeshes\)/);
 assert.match(viewer,/const foliageLodMeshes=\[\];[\s\S]*for\(const group of groups\)/);
 assert.match(viewer,/updateProceduralLod\(foliageLodMeshes,orbitRadius\)/);
 assert.match(viewer,/root\.dataset\.layer3LodTier=String\(updateProceduralLod\(foliageLodMeshes,orbitRadius\)\)/);
 assert.match(viewer,/root\.dataset\.layer3VisiblePlanes=String\(foliageLodMeshes\.filter/);
});
