import test from 'node:test';
import assert from 'node:assert/strict';
import * as T from 'three';
import {masonrySample,createMasonryTextures,improveUntexturedMasonry,architecturalSample,createArchitectureTextures,improveArchitectureMaterials} from '../src/world-surface-textures.mjs';
test('masonry repeat and mortar height',()=>{
 for(const [u,v] of [[.11,.23],[.75,.91],[.3,.5]]){const a=masonrySample(u,v),b=masonrySample(u+1,v-1);for(const k of ['h','c','rough'])assert.ok(Math.abs(a[k]-b[k])<1e-9);}
 assert.ok(masonrySample(.125,.0625).h>masonrySample(0,0).h);
});
test('three PBR channels have correct resolution and repeat modes',()=>{
 const t=createMasonryTextures(32);for(const m of Object.values(t)){assert.equal(m.image.data.length,32*32*4);assert.equal(m.wrapS,T.RepeatWrapping);assert.equal(m.wrapT,T.RepeatWrapping);assert.ok(m.generateMipmaps);}
 assert.equal(t.map.colorSpace,T.SRGBColorSpace);assert.equal(t.normalMap.colorSpace,T.NoColorSpace);
});
test('fallback preserves existing authored material and skips non-stone',()=>{
 const g=new T.Group(),base=new T.MeshStandardMaterial(),authored=new T.MeshStandardMaterial({map:new T.Texture()});
 for(const [name,material] of [['stone_outer_wall',base],['stone_wall_2',base],['stone_wall_authored',authored],['wood_door',base]]){const m=new T.Mesh(new T.BoxGeometry(),material);m.name=name;g.add(m);}
 const a=improveUntexturedMasonry(g);assert.equal(a.meshes,2);assert.equal(a.materials,1);assert.equal(g.children[0].material,g.children[1].material);assert.equal(g.children[2].material,authored);assert.equal(g.children[3].material,base);
});

test('wood and roof texture samples repeat and retain authored texture channels',()=>{
 for(const kind of ['wood','roof']){
  const a=architecturalSample(kind,.17,.31),b=architecturalSample(kind,1.17,-.69);
  for(const k of ['h','c','rough'])assert.ok(Math.abs(a[k]-b[k])<1e-8);
  const maps=createArchitectureTextures(kind,32);for(const t of Object.values(maps))assert.equal(t.image.data.length,4096);
 }
 const root=new T.Group(),base=new T.MeshStandardMaterial(),normal=new T.Texture(),mapped=new T.MeshStandardMaterial({map:new T.Texture()}),partial=new T.MeshStandardMaterial({normalMap:normal});
 for(const [name,mat] of [['wood_door',base],['wood_door_second',base],['roof_gabled',partial],['roof_gabled_existing',mapped],['metal_door',base]]){const m=new T.Mesh(new T.BoxGeometry(),mat);m.name=name;root.add(m);}
 const audit=improveArchitectureMaterials(root);assert.equal(audit.wood,2);assert.equal(audit.roof,1);assert.equal(root.children[0].material,root.children[1].material);assert.equal(root.children[2].material.normalMap,normal);assert.equal(root.children[3].material,mapped);assert.equal(root.children[4].material,base);
});
