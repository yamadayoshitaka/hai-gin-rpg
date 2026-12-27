import test from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import {terrainBlendMaterial} from './terrain-blend.mjs';
test('mixed atlas retains original emission factors, uses same contour, and owns shared textures once',()=>{
 const former=globalThis.document;
 globalThis.document={createElement:()=>({getContext:()=>({fillRect(){},save(){},beginPath(){},rect(){},clip(){},drawImage(){},restore(){}})})};
 try{
  const rock=new THREE.MeshStandardMaterial({emissive:0});
  const lava=new THREE.MeshStandardMaterial({emissive:0xff4000,emissiveIntensity:2});
  const compiled={width:2,height:1,cellSizeM:4,walkCells:[{tile:'rock'},{tile:'lava'}]};
  const materials=new Map([['rock',rock],['lava',lava]]);
  const atlas=terrainBlendMaterial(compiled,materials),seam=terrainBlendMaterial(compiled,materials,'lava',atlas);
  assert(atlas.emissiveMap);assert.equal(seam.emissiveMap,atlas.emissiveMap);
  const shader={uniforms:{},vertexShader:'#include <common>\n#include <begin_vertex>',fragmentShader:'#include <common>\n#include <map_fragment>\n#include <normal_fragment_maps>\n#include <roughnessmap_fragment>\n#include <emissivemap_fragment>'};
  atlas.onBeforeCompile(shader);
  assert(shader.fragmentShader.includes('terrainSample(emissiveMap,true)'));
  assert(shader.fragmentShader.includes('terrainTex(tex,neighbor,neighbor,emission)'));
  assert.deepEqual(shader.uniforms.terrainGlow0.value.toArray(),[lava.emissive.r*2,lava.emissive.g*2,lava.emissive.b*2]);
  assert.equal(shader.uniforms.terrainGlow1.value.lengthSq(),0);
  let disposed=0;atlas.emissiveMap.addEventListener('dispose',()=>disposed++);
  seam.dispose();assert.equal(disposed,0);atlas.dispose();assert.equal(disposed,1);
  const dark=terrainBlendMaterial(compiled,new Map([['rock',rock],['lava',rock]]));assert.equal(dark.emissiveMap,null);dark.dispose();
 }finally{globalThis.document=former;}
});
