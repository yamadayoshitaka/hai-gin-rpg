import {chromium} from 'playwright';
import assert from 'node:assert/strict';
const browser=await chromium.launch({headless:true,args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
try{
 const page=await browser.newPage();await page.goto('http://127.0.0.1:4173/qa/map-environment-fixture.html');
 const report=await page.evaluate(async()=>{
 const T=await import('https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js');
 const {prepareQualityActor}=await import('/src/product-game/world-quality-actor.mjs'),{createPreviewEnemyView}=await import('/src/product-game/world-area-enemy-renderer.mjs');
 const root=new T.Group(),body=new T.Mesh(new T.SphereGeometry(.4,64,32),new T.MeshStandardMaterial({color:0x556677}));body.name='armor';body.position.y=.5;root.add(body);
 const face=new T.Mesh(new T.SphereGeometry(.2,32,16),new T.MeshStandardMaterial({color:0xe0aa95}));face.name='face';face.position.y=1.5;root.add(face);
 const faceGeometry=face.geometry,faceIndex=face.geometry.index.array.slice(),faceUV=face.geometry.attributes.uv.array.slice(),faceMaterial=face.material;
 const audit=await prepareQualityActor(T,root);const exact=face.geometry===faceGeometry&&face.material===faceMaterial&&faceIndex.every((v,i)=>v===face.geometry.index.array[i])&&faceUV.every((v,i)=>v===face.geometry.attributes.uv.array[i]);
 const clips=['idle','walk','slash_down','sword_guard'].map(name=>new T.AnimationClip(name,1,[new T.NumberKeyframeTrack('armor.position[x]',[0,.5,1],[0,.2,0])]));
 const renderer=new T.WebGLRenderer({canvas:document.querySelector('canvas')});const scene=new T.Scene(),camera=new T.PerspectiveCamera(60,1,.1,100);camera.position.set(0,4,8);camera.lookAt(0,0,0);scene.add(new T.HemisphereLight(0xffffff,0x777777,2));
 const enemies=createPreviewEnemyView(renderer,scene);await enemies.setQualityRig(root,clips,s=>s.clone(true));const placements=[{id:'near',position:[1,0,0],yaw:0,speed:0,action:'attack'},{id:'far',position:[15,0,0],yaw:1,speed:1}];const stats=enemies.update({placements,x:0,z:0,camera,now:1000});renderer.render(scene,camera);
 placements[0].alive=false;const next=enemies.update({placements,x:0,z:0,camera,now:1200});
 const expired=enemies.update({placements,x:0,z:0,camera,now:6000});return {exact,audit,stats,next,expired,drawCalls:renderer.info.render.calls};
 });
 assert(report.exact);assert(report.audit.protectedMeshes>=1);assert(report.audit.triangles<=report.audit.sourceTriangles);assert(report.stats.modelReady&&report.stats.detail===1&&report.stats.impostors===100);assert.equal(report.next.visible,2);assert.equal(report.expired.visible,1);console.log(JSON.stringify(report));
}finally{await browser.close();}
