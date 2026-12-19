import {chromium} from 'playwright';
import assert from 'node:assert/strict';
const browser=await chromium.launch({headless:true,args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
try{
 const page=await browser.newPage();await page.goto('http://127.0.0.1:4173/qa/map-environment-fixture.html');
 const report=await page.evaluate(async()=>{
  const T=await import('https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js');
  const {bakeMobileActor,mobileActorGeometry,mobileActorMaterial,animateMobileGeometry,readMobileActor,writeMobileActor}=await import('/src/world-mobile-actor.mjs');
  const {createPreviewEnemyView}=await import('/src/world-area-enemy-renderer.mjs');
  const root=new T.Group(),g=new T.BoxGeometry(.6,1.5,.4,12,16,8),m=new T.Mesh(g,new T.MeshStandardMaterial({color:0x556677}));m.name='animated';m.position.y=.75;root.add(m);
  const clips=['idle','walk','run','crouch_idle','crouch_walk'].map(name=>new T.AnimationClip(name,1,[new T.NumberKeyframeTrack('animated.position[x]',[0,.5,1],[0,.2,0])]));
  const a=await bakeMobileActor(T,root,clips);await writeMobileActor('qa',a);const cached=await readMobileActor('qa');
  const geo=mobileActorGeometry(T,cached.player),before=geo.attributes.position.array.slice();animateMobileGeometry(geo,cached.player,'walk',.4);
  const changed=geo.attributes.position.array.some((x,i)=>Math.abs(x-before[i])>.01);
  const renderer=new T.WebGLRenderer({canvas:document.querySelector('canvas')});const scene=new T.Scene(),camera=new T.PerspectiveCamera(60,1,.1,100);camera.position.set(0,4,8);camera.lookAt(0,0,0);scene.add(new T.HemisphereLight(0xffffff,0x777777,2));
  scene.add(new T.Mesh(geo,mobileActorMaterial(T)));const enemy=createPreviewEnemyView(renderer,scene);enemy.setAsset(cached);
  const stats=enemy.update({placements:[{id:'e',position:[1,0,0],yaw:0,speed:1}],x:0,z:0,now:100});renderer.render(scene,camera);
  return {changed,player:a.player.triangles,enemy:a.enemy.triangles,stats,drawCalls:renderer.info.render.calls,cache:cached.version};
 });
 assert(report.changed);assert(report.player>0&&report.player<=24000);assert(report.enemy>0&&report.enemy<=3500);assert(report.stats.modelReady&&report.stats.visible===1);assert(report.drawCalls<=4);assert.equal(report.cache,1);console.log(JSON.stringify(report));
}finally{await browser.close();}
