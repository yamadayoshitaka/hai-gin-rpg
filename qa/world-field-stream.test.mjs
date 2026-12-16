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
 finishGear(g);assert.equal(g.children[0].material,g.children[1].material);assert.ok(g.children[0].material.map);assert.notEqual(g.children[0].material.map,g.children[0].material.roughnessMap);assert.ok(g.children[0].material.roughnessMap.image.data[1]>0);assert.equal(g.children[2].material,mat);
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

import {readFileSync} from 'node:fs';
import {wallTravel,boxContact,slopeTravel,walkableNormal} from '../src/world-movement-policy.mjs';
test('field collision sweep slides along straight and rotated walls at 10, 30 and 60 fps',()=>{
 const html=readFileSync('silver-reign-field.html','utf8');
 const code=html.slice(html.indexOf('const walkSpeed=castleWalkSpeed'),html.indexOf('playerGroundSpeed=Math.hypot'));
 const step=new Function('T','local','feet','dir','dt','wallTravel','boxContact','slopeTravel','walkableNormal',`
 const castleWalkSpeed=()=>5.6,castleCombatActive=()=>false,castleBuffs={},move='',magnitude=1,coverNormal=null,sneaking=false;
 const castleWalkGround=()=>false,stageRay=(...args)=>new T.Raycaster(...args),castleRayCandidates=(r,o)=>o,worldLandscape=null,castleStepHeight=()=>false;
 const ray=stageRay(),guardBoxes=[],wallBoxes=[],furnitureBoxes=[],root=null,stealthUnits=[],vy=0;
 `+code);
 for(const angle of [0,.42,1.2])for(const fps of [10,30,60]){
  const wall=new T.Mesh(new T.BoxGeometry(.1,4,50),new T.MeshBasicMaterial({side:T.DoubleSide}));
  wall.rotation.y=angle;wall.updateMatrixWorld(true);
  const normal=new T.Vector3(1,0,0).applyQuaternion(wall.quaternion),along=new T.Vector3(0,0,1).applyQuaternion(wall.quaternion);
  const feet=normal.clone().multiplyScalar(.265),dir=along.clone().addScaledVector(normal,-.26).normalize();
  for(let i=0;i<fps;i++)step(T,[wall],feet,dir,1/fps,wallTravel,boxContact,slopeTravel,walkableNormal);
  assert.ok(feet.dot(normal)>.24);assert.ok(feet.dot(along)>5.2);
  const before=feet.clone();step(T,[wall],feet,normal.clone().negate(),1/fps,wallTravel,boxContact,slopeTravel,walkableNormal);
  assert.ok(feet.distanceTo(before)<1e-6);
 }
});

test('unlocked chase keeps forward travel centered during turns and wall compression',()=>{
 const html=readFileSync('silver-reign-field.html','utf8');
 const start=html.indexOf('function lookWalk()');
 const fn=html.slice(start,html.indexOf('$("cameraMode").onclick',start));
 const make=new Function('T',`
 let lookYaw=0,lookPitch=0,castleLock=null,castleCamReady=false,castleCamLast=0,castleCamAngle=.6,castleCamScanAt=0;
 let castleCameraFrameAt=-Infinity,clearance=1,combat=false;
 const feet=new T.Vector3(),camera=new T.PerspectiveCamera(60,1,.02,500),castleCamPosition=feet.clone(),castleCamFocus=feet.clone();
 const validCastleLock=()=>false,tickWalkActor=()=>{},coverNormal=null,takedown=false,sneaking=false,thirdPerson=true,castleCombatActive=()=>combat;
 const castleSafeCamera=(eye,end)=>eye.clone().lerp(end,clearance);
 ${fn}
 return (yaw,pitch,gap,battle)=>{
  lookYaw=yaw;lookPitch=pitch;combat=battle;clearance=gap;castleCameraFrameAt=-Infinity;
  castleCamLast=performance.now()-17;
  const forward=new T.Vector3(Math.sin(yaw),0,-Math.cos(yaw));
  feet.addScaledVector(forward,.17);
  lookWalk();camera.updateMatrixWorld(true);
  return {gap:camera.position.distanceTo(feet.clone().setY(1.65)),axis:camera.getWorldDirection(new T.Vector3()).setY(0).normalize().dot(forward),center:feet.clone().addScaledVector(forward,4).project(camera).x};
 };
 `);
 const sample=make(T);
 for(const combat of [false,true])for(const gap of [1,.22,.05,1])for(let i=0;i<24;i++){
  const r=sample(i*Math.PI/12,Math.sin(i)*.95,gap,combat);
  assert.ok(r.axis>.999999);assert.ok(Math.abs(r.center)<1e-8);
  assert.ok(r.gap<=Math.hypot(3.2,combat?1.35:.8)*gap+1e-7);
 }
});
