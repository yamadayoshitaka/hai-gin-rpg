import assert from 'node:assert/strict';
import test from 'node:test';
import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {createRegionalRuntime} from '../src/world-regional-runtime.mjs';
import {finishGear,taperArc,strikeMap,limitPreviewTextures} from '../src/world-field-detail.mjs';
import {regionalSurface} from '../src/world-mapchips.mjs';
import {movementBudget} from '../src/world-movement-policy.mjs';

test('far site uses one preview, merges static leaves and swaps to full collision meshes',async()=>{
 const saved=GLTFLoader.prototype.loadAsync,oldFetch=globalThis.fetch;
 globalThis.location={href:'https://example.invalid/silver-reign-field.html'};
 const requests=[],site={id:'town',position:[200,0],bounds:[190,210,-10,10],baseHeight:0,asset:'../../stage-output/site.glb',lod_variants:{'lod-1':{url:'mid.glb'},'lod-2':{url:'far.glb'}}};
 globalThis.fetch=async()=>({ok:true,json:async()=>({sites:[site]})});
 GLTFLoader.prototype.loadAsync=async url=>{
  requests.push(url.split('/').pop());
  const scene=new T.Group(),mat=new T.MeshStandardMaterial();
  for(let i=0;i<20;i++){const box=new T.Mesh(new T.BoxGeometry(),mat);box.position.x=i*.1;scene.add(box);}
  return {scene};
 };
 const group=new T.Group(),p=new T.Vector3(),flush=()=>new Promise(r=>setImmediate(r));
 try{
  const runtime=await createRegionalRuntime(group,[0,0,0]);
  runtime.tick(p,500,1,0);await flush();
  assert.deepEqual(requests,['far.glb']);assert.equal(group.children.length,1);
  assert.equal(group.children[0].children.length,1);
  runtime.tick(p,1000,1,0);await flush();assert.equal(requests.length,1);
  p.x=90;runtime.tick(p,1500,1,0);await flush();assert.equal(requests[1],'mid.glb');
  p.x=200;assert.ok(await runtime.prepare(p,'town'));
  assert.equal(requests[2],'site.glb');assert.equal(group.children.length,1);
  assert.equal(runtime.nearby(p,new Map()).length,20);
  runtime.dispose();assert.equal(group.children.length,0);
 }finally{GLTFLoader.prototype.loadAsync=saved;globalThis.fetch=oldFetch;}
});
test('material reuse and protected surfaces',()=>{
 const g=new T.Group(),mat=new T.MeshStandardMaterial();
 for(const name of ['armor','armor','face']){const m=new T.Mesh(new T.BoxGeometry(),mat);m.name=name;g.add(m);}
 finishGear(g);assert.equal(g.children[0].material,g.children[1].material);assert.ok(g.children[0].material.map);assert.equal(g.children[2].material,mat);
 const arc=taperArc(new T.RingGeometry(.72,1.02,24,1,.1,Math.PI*1.18));assert.ok(arc.attributes.position.array.every(Number.isFinite));assert.equal(strikeMap(false),strikeMap(false));
 const sites=[{bounds:[-10,10,-10,10]}];for(const id of ['tile-straight','tile-river','tile-cliff'])assert.equal(regionalSurface(sites,0,0,id),id);
 assert.equal(movementBudget({fps:1}).pressure,3);
});
test('preview resolution cap retains aspect ratio',async()=>{
 globalThis.createImageBitmap=async (img,o)=>({width:o.resizeWidth,height:o.resizeHeight});
 const t=new T.Texture({width:1024,height:512});t.flipY=false;
 const m=new T.Mesh(new T.BoxGeometry(),new T.MeshStandardMaterial({map:t}));
 await limitPreviewTextures(m,256);assert.equal(t.image.width,256);assert.equal(t.image.height,128);
 delete globalThis.createImageBitmap;
});
