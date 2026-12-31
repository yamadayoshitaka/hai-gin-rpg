import test from 'node:test';import assert from 'node:assert/strict';import {readFileSync} from 'node:fs';
import {createHdSampler,makeHdPbrMaps} from '../dev2/ui/terrain-hd-pbr.mjs';
import {createDensityDraft} from '../dev2/ui/layer3-density-draft.mjs';
const json=p=>JSON.parse(readFileSync(new URL('../'+p,import.meta.url),'utf8'));
const world=json('dev2/erindor-natural-base-placements.json'),registry=json('dev2/objects/registry.json'),road=json('dev2/erindor-stage-road-network.json');
test('protect canonical sectors and forest placement identities',()=>{assert.equal(world.basePlacements.length,800);const rows=world.basePlacements.flatMap(x=>x.surfaceObjectPlacements||[]);assert.equal(rows.filter(x=>x.assetId==='ERD_FOREST_TEXTURE_CLUSTER_V1').length,3010);assert.equal(new Set(rows.map(x=>x.placementId)).size,rows.length);assert.equal((road.roads||road.segments||road.roadSegments).length,105);});
test('50 visual variants registered, strictly provisional',()=>{const r=registry.items.filter(x=>x.visualVariants);assert.equal(r.length,5);for(const x of r){assert.equal(x.visualVariants.length,10);assert.equal(new Set(x.visualVariants.map(v=>v.id)).size,10);assert.ok(x.visualVariants.every(v=>v.approval==='provisional'&&!v.photorealApproved));assert.equal(x.approved,false)}});
test('HD periodic profiles on all registered terrain materials',()=>{for(const r of registry.items.filter(x=>x.pbrMaps)){const p=r.hdPbrProfile;assert.equal(p.mobileSize,1024);assert.equal(p.desktopSize,2048);assert.equal(p.photorealApproved,false);const fn=createHdSampler(p);for(const v of [0,.125,.5,.875]){assert.deepEqual(fn(0,v),fn(1,v));assert.deepEqual(fn(v,0),fn(v,1));}}});
test('3x candidate generation preserves every original record and source',()=>{const before=JSON.stringify(world),draft=createDensityDraft(world,registry);assert.equal(JSON.stringify(world),before);assert.equal(draft.added,6038);let original=0,expanded=0;for(let i=0;i<800;i++){const a=world.basePlacements[i].surfaceObjectPlacements||[],b=draft.world.basePlacements[i].surfaceObjectPlacements||[];assert.deepEqual(b.slice(0,a.length),a);original+=a.reduce((n,p)=>n+(p.countCandidates||1),0);expanded+=b.reduce((n,p)=>n+(p.countCandidates||1),0);}assert.equal(expanded,original*3);assert.equal(draft.approval,'provisional');assert.throws(()=>createDensityDraft(draft.world,registry));});

test('HD PBR channel validation rejects malformed candidate material before canvas allocation',()=>{
 const p=registry.items.find(x=>x.hdPbrProfile).hdPbrProfile;
 assert.throws(()=>makeHdPbrMaps({...p,base:[0,255,NaN]},1024),/Invalid registered HD candidate PBR channels/);
 assert.throws(()=>makeHdPbrMaps({...p,roughness:1.5},1024),/Invalid registered HD candidate PBR channels/);
 assert.throws(()=>makeHdPbrMaps({...p,relief:-1},1024),/Invalid registered HD candidate PBR channels/);
 assert.throws(()=>makeHdPbrMaps({...p,accent:[0,128]},1024),/Invalid registered HD candidate PBR channels/);
 assert.throws(()=>makeHdPbrMaps(p,512),/Unsupported HD candidate size/);
});

test('real 1024 PBR raster yields opaque color, normalized normal and grayscale roughness channels',()=>{
 const p=registry.items.find(x=>x.hdPbrProfile).hdPbrProfile;
 const previous=globalThis.document;
 globalThis.document={createElement(type){
  assert.equal(type,'canvas');
  const canvas={width:0,height:0};
  canvas.getContext=kind=>{
   assert.equal(kind,'2d');
   return {createImageData:(w,h)=>({data:new Uint8ClampedArray(w*h*4)}),
           putImageData:image=>{canvas.pixels=image.data;}};
  };
  return canvas;
 }};
 try{
  const maps=makeHdPbrMaps(p,1024);
  assert.deepEqual(Object.keys(maps),['baseColor','normal','roughness']);
  for(const canvas of Object.values(maps)){
   assert.equal(canvas.width,1024);assert.equal(canvas.height,1024);
   assert.equal(canvas.pixels.length,1024*1024*4);
  }
  const color=maps.baseColor.pixels,normal=maps.normal.pixels,rough=maps.roughness.pixels;
  let varied=false;
  for(const i of [0,1,13,431,32768,500000,1048575]){
   const k=i*4;
   for(const data of [color,normal,rough])assert.equal(data[k+3],255,'PBR alpha must be opaque');
   assert.equal(rough[k],rough[k+1]);
   assert.equal(rough[k],rough[k+2]);
   assert.ok(rough[k]>=89&&rough[k]<=255,'roughness stays physically bounded');
   assert.ok(normal[k+2]>=128&&normal[k+2]<=255,'normal map retains positive Z');
   const decoded=[normal[k],normal[k+1],normal[k+2]].map(channel=>2*channel/255-1);
   assert.ok(Math.abs(Math.hypot(...decoded)-1)<.015,'normal direction must be unit length');
   varied ||= color[k]!==color[0]||color[k+1]!==color[1]||color[k+2]!==color[2];
  }
  assert.ok(varied,'HD color surface must have registered microstructure');
 }finally{if(previous===undefined)delete globalThis.document;else globalThis.document=previous;}
});
