import test from 'node:test';
import assert from 'node:assert/strict';
import * as T from 'three';
import {masonrySample,createMasonryTextures,improveUntexturedMasonry} from '../src/world-surface-textures.mjs';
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
