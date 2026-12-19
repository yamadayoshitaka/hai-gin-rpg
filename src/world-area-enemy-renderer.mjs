import * as THREE from 'three';
import {clone as cloneRig} from 'three/addons/utils/SkeletonUtils.js';
import {ENEMY_PREVIEW,selectPreviewEnemies} from './world-area-enemy-preview.mjs';

// Reuse the player's rig and material/geometry references. One pooled detailed
// enemy; shared four-angle impostors are rendered from that exact same model.
export function createPreviewEnemyView(renderer,scene){
 const root=new THREE.Group();root.name='dev-enemies';scene.add(root);
 const detailRoot=new THREE.Group();detailRoot.visible=false;root.add(detailRoot);
 const ringGeo=new THREE.RingGeometry(.39,.54,24);ringGeo.rotateX(-Math.PI/2);
 const rings=new THREE.InstancedMesh(ringGeo,new THREE.MeshBasicMaterial({color:0xe44a36,transparent:true,opacity:.9,depthWrite:false,side:THREE.DoubleSide}),ENEMY_PREVIEW.maxVisible);rings.count=0;rings.frustumCulled=false;root.add(rings);
 const markerCanvas=document.createElement('canvas');markerCanvas.width=markerCanvas.height=32;
 const ctx=markerCanvas.getContext('2d');ctx.fillStyle='#ed624e';ctx.beginPath();ctx.moveTo(16,2);ctx.lineTo(30,16);ctx.lineTo(16,30);ctx.lineTo(2,16);ctx.closePath();ctx.fill();
 const markerMaterial=new THREE.SpriteMaterial({map:new THREE.CanvasTexture(markerCanvas),alphaTest:.3});
 const sprites=Array.from({length:ENEMY_PREVIEW.maxVisible},()=>{const s=new THREE.Sprite(markerMaterial);s.visible=false;root.add(s);return s;});
 let source=null,model=null,mixer=null,detailId=null,captureScene=null,captureCamera=null,centerY=.9,extent=2,angles=[],lastPlan=-Infinity,oldPlacements=null,oldQuality=-1,oldEnabled=false,selection={visible:[],detail:null},lastAnimate=0,lastCapture=-Infinity;
 const matrix=new THREE.Matrix4();
 function setHero(hero,clips){
  if(!hero||source===hero)return;
  source=hero;model=cloneRig(hero);model.visible=true;detailRoot.add(model);
  mixer=new THREE.AnimationMixer(model);const idle=clips.find(c=>c.name==='idle');if(idle){mixer.clipAction(idle).play();mixer.update(0.05);}
  model.updateMatrixWorld(true);const box=new THREE.Box3().setFromObject(model),size=box.getSize(new THREE.Vector3());
  centerY=(box.max.y+box.min.y)/2;extent=Math.max(1.9,size.y*1.15,size.x*1.2,size.z*1.2);
  captureScene=new THREE.Scene();captureScene.add(new THREE.HemisphereLight(0xffffff,0x65704e,1.6));
  const light=new THREE.DirectionalLight(0xffffff,2);light.position.set(3,5,2);captureScene.add(light);
  const half=extent/2;captureCamera=new THREE.OrthographicCamera(-half,half,half,-half,.1,15);
  lastPlan=-Infinity;
 }
 function capture(index){
  if(!model||angles[index])return;
  const target=new THREE.WebGLRenderTarget(256,256,{depthBuffer:true,stencilBuffer:false});
  const oldTarget=renderer.getRenderTarget(),oldColor=renderer.getClearColor(new THREE.Color()),oldAlpha=renderer.getClearAlpha(),oldAuto=renderer.autoClear;
  const angle=index*Math.PI/2,dist=extent*2+2;
  // Temporarily move the same idle clone into an isolated capture scene.
  const previousVisible=model.visible;captureScene.add(model);model.visible=true;
  captureCamera.position.set(Math.sin(angle)*dist,centerY,Math.cos(angle)*dist);captureCamera.lookAt(0,centerY,0);
  try{renderer.setRenderTarget(target);renderer.setClearColor(0x000000,0);renderer.autoClear=true;renderer.render(captureScene,captureCamera);
   angles[index]={target,material:new THREE.SpriteMaterial({map:target.texture,color:0xffc2b5,alphaTest:.3,transparent:true,depthWrite:true})};
  }catch(error){target.dispose();console.warn('Enemy impostor preparation failed',error);}
  finally{detailRoot.add(model);model.visible=previousVisible;renderer.setRenderTarget(oldTarget);renderer.setClearColor(oldColor,oldAlpha);renderer.autoClear=oldAuto;}
 }
 function update({placements=[],x,z,camera,now,quality=0,enabled=true}){
  let planChanged=false;if(placements!==oldPlacements||quality!==oldQuality||enabled!==oldEnabled||now-lastPlan>=ENEMY_PREVIEW.updateMs){planChanged=true;
   oldPlacements=placements;oldQuality=quality;oldEnabled=enabled;lastPlan=now;
   selection=selectPreviewEnemies(placements,x,z,{previousDetail:detailId,quality,enabled});
  }
  const {visible,detail}=selection;detailId=model&&detail?detail.id:null;
  if(model&&visible.length&&now-lastCapture>=200){
   const next=[0,1,2,3].find(i=>!angles[i]);if(next!==undefined){lastCapture=now;capture(next);}
  }
  const fallback=angles.find(Boolean)?.material??markerMaterial;
  detailRoot.visible=!!detailId;
  if(detailId){
   detailRoot.position.fromArray(detail.position);detailRoot.rotation.y=detail.yaw;
   if(now-lastAnimate>=66){mixer?.update(Math.min(.12,(now-lastAnimate)/1000));lastAnimate=now;}
  }else lastAnimate=now;
  let slot=0;
  for(let i=0;i<visible.length;i++){
   const e=visible[i],[px,py,pz]=e.position;
   if(planChanged){matrix.makeTranslation(px,py+.025,pz);rings.setMatrixAt(i,matrix);}
   if(e.id===detailId)continue;
   const s=sprites[slot++],a=Math.atan2(camera.position.x-px,camera.position.z-pz)-e.yaw,index=((Math.round(a/(Math.PI/2))%4)+4)%4;
   s.material=angles[index]?.material??fallback;
   const ready=s.material!==markerMaterial;s.position.set(px,py+(ready?centerY:1.65),pz);s.scale.setScalar(ready?extent:.28);s.visible=true;
  }
  for(let i=slot;i<sprites.length;i++)sprites[i].visible=false;
  if(planChanged){rings.count=visible.length;rings.instanceMatrix.needsUpdate=true;}
  return {placed:placements.length,visible:visible.length,detail:detailId?1:0,impostors:angles.filter(Boolean).length,modelReady:!!model};
 }
 return {setHero,update,root};
}
