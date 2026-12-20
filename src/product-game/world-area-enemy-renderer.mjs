import * as THREE from 'https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js';
import {ENEMY_PREVIEW,selectPreviewEnemies} from './world-area-enemy-preview.mjs';
import {mobileActorGeometry,mobileActorMaterial,animateMobileGeometry} from './world-mobile-actor.mjs';
// Shared animated pose buffers, two instanced draws and one nearby detail draw.
export function createPreviewEnemyView(renderer,scene){
 const root=new THREE.Group();root.name='dev-enemies';scene.add(root);
 const ringGeo=new THREE.RingGeometry(.39,.54,16);ringGeo.rotateX(-Math.PI/2);const max=ENEMY_PREVIEW.maxVisible;
 const rings=new THREE.InstancedMesh(ringGeo,new THREE.MeshBasicMaterial({color:0xffffff,depthWrite:false,side:THREE.DoubleSide}),max);rings.count=0;rings.frustumCulled=false;root.add(rings);
 let asset=null,groups={},detailMesh=null,detailId=null,selection={visible:[],detail:null},last=-Infinity,lastAnim=-Infinity,oldPlacements;
 const dummy=new THREE.Object3D();
 const gaitFrames=24,recoveryFrames=5;const recoveryAtlases=new Map(),recoveryClock=new Map();
 let qualityRig=null,qualityMixer=null,qualityAction=null,qualityActionSerial=null,qualityClips=[],frames=[],captureTargets=[],sprites=[],lastQualityAt=0,qualitySize=2,qualityCenter=.9;
 async function setQualityRig(source,clips,clone,progress=()=>{}){
  qualityClips=clips;qualityRig=new THREE.Group();const model=clone(source);qualityRig.add(model);root.add(qualityRig);qualityRig.visible=false;qualityMixer=new THREE.AnimationMixer(model);
  const temp=clone(source),captureScene=new THREE.Scene();captureScene.add(temp,new THREE.HemisphereLight(0xffffff,0x65704e,1.6));const light=new THREE.DirectionalLight(0xffffff,2);light.position.set(3,5,2);captureScene.add(light);
  const box=new THREE.Box3().setFromObject(temp),size=box.getSize(new THREE.Vector3());qualityCenter=(box.min.y+box.max.y)/2;qualitySize=Math.max(size.y*1.22,size.x*1.3,size.z*1.3,1.8);
  const half=qualitySize/2,cam=new THREE.OrthographicCamera(-half,half,half,-half,.01,20),mix=new THREE.AnimationMixer(temp);
  const oldTarget=renderer.getRenderTarget(),oldColor=renderer.getClearColor(new THREE.Color()),oldAlpha=renderer.getClearAlpha(),oldAuto=renderer.autoClear;
  try{for(let gait=0;gait<=gaitFrames;gait++){const clip=clips.find(c=>c.name===(gait?'walk':'idle'));if(!clip)throw Error('Enemy locomotion clip missing');mix.stopAllAction();mix.clipAction(clip).reset().play();mix.setTime(gait?clip.duration*(gait-1)/gaitFrames:0);temp.updateMatrixWorld(true);
    for(let angle=0;angle<4;angle++){const a=angle*Math.PI/2;cam.position.set(Math.sin(a)*5,qualityCenter,Math.cos(a)*5);cam.lookAt(0,qualityCenter,0);const target=new THREE.WebGLRenderTarget(192,192);captureTargets.push(target);renderer.setRenderTarget(target);renderer.setClearColor(0x000000,0);renderer.autoClear=true;renderer.render(captureScene,cam);frames.push(new THREE.SpriteMaterial({map:target.texture,alphaTest:.15,transparent:true,depthWrite:true}));}
    progress('遠距離敵の表示データ '+(gait+1)+'/'+(gaitFrames+1));await new Promise(r=>setTimeout(r,0));
  }
  for(const clip of clips.filter(c=>/^(knockup_|down_|idle_down_|getup_|recover_guard$)/.test(c.name))){const atlas=[];recoveryAtlases.set(clip.name,atlas);mix.stopAllAction();const action=mix.clipAction(clip).reset().setLoop(THREE.LoopOnce,1);action.clampWhenFinished=true;action.play();const count=clip.name.startsWith('idle_down_')?1:recoveryFrames;for(let frame=0;frame<count;frame++){mix.setTime(clip.duration*frame/Math.max(1,count-1));temp.updateMatrixWorld(true);for(let angle=0;angle<4;angle++){const a=angle*Math.PI/2;cam.position.set(Math.sin(a)*5,qualityCenter,Math.cos(a)*5);cam.lookAt(0,qualityCenter,0);const target=new THREE.WebGLRenderTarget(96,96);captureTargets.push(target);renderer.setRenderTarget(target);renderer.setClearColor(0x000000,0);renderer.autoClear=true;renderer.render(captureScene,cam);atlas.push(new THREE.SpriteMaterial({map:target.texture,alphaTest:.15,transparent:true,depthWrite:true}));}}progress('遠距離復帰 '+clip.name);await new Promise(r=>setTimeout(r,0));}
  }catch(error){root.remove(qualityRig);qualityRig=null;qualityMixer=null;for(const material of [...frames,...[...recoveryAtlases.values()].flat()])material.dispose();recoveryAtlases.clear();for(const target of captureTargets)target.dispose();frames=[];captureTargets=[];throw error;}finally{renderer.setRenderTarget(oldTarget);renderer.setClearColor(oldColor,oldAlpha);renderer.autoClear=oldAuto;mix.stopAllAction();}
  sprites=Array.from({length:max},()=>{const s=new THREE.Sprite(frames[0]);s.visible=false;root.add(s);return s;});last=-Infinity;
 }
 function updateQuality({placements,x,z,camera,now,quality,enabled}){
  if(placements!==oldPlacements||now-last>=100||!enabled){oldPlacements=placements;last=now;selection=selectPreviewEnemies(placements,x,z,{previousDetail:detailId,quality:0,enabled});}
  const {visible,detail}=selection;const nextDetailId=detail?.id??null;if(nextDetailId!==detailId){qualityMixer.stopAllAction();qualityAction=null;qualityActionSerial=null;lastQualityAt=now;}detailId=nextDetailId;qualityRig.visible=!!detailId;
  if(detailId){qualityRig.position.fromArray(detail.position);qualityRig.rotation.y=detail.yaw;const recovery=detail.alive===false?(qualityClips.find(c=>/^down_/.test(c.name))?.name??'death'):detail.recoveryClip;const names=recovery?[recovery,...(recovery.startsWith('getup')||recovery.startsWith('recover')?['recover']:recovery.startsWith('idle_down')?['down','defeated']:['fall_back','down'])]:detail.npc?['idle']:detail.action==='attack'?[detail.actionClip,'slash_down','slash_diag','attack']:detail.speed>.1?['combat_walk','walk']:['combat_idle','idle'];const clip=names.map(n=>qualityClips.find(c=>c.name===n)).find(Boolean)||qualityClips.find(c=>c.name==='idle');
   if(clip&&(qualityAction?.getClip()!==clip||(detail.action==='attack'&&qualityActionSerial!==detail.actionSerial))){qualityActionSerial=detail.actionSerial;qualityAction?.fadeOut(.12);qualityAction=qualityMixer.clipAction(clip);qualityAction.reset();const oneShot=Boolean((recovery&&!recovery.startsWith('idle_down'))||detail.action==='attack');qualityAction.setLoop(oneShot?THREE.LoopOnce:THREE.LoopRepeat,oneShot?1:Infinity);qualityAction.clampWhenFinished=oneShot;qualityAction.fadeIn(.12).play();}
   if(now-lastQualityAt>=16){qualityMixer.update(Math.min(.12,(now-lastQualityAt)/1000));lastQualityAt=now;}
  }else lastQualityAt=now;
  for(const id of recoveryClock.keys())if(!visible.some(e=>e.id===id&&(e.recoveryClip||e.alive===false)))recoveryClock.delete(id);
  let slot=0,i=0;for(const e of visible){dummy.position.set(e.position[0],e.position[1]+.025,e.position[2]);dummy.rotation.set(0,0,0);dummy.updateMatrix();rings.setColorAt(i,new THREE.Color(e.npc?0x3cb7b2:0xe44a36));rings.setMatrixAt(i++,dummy.matrix);if(e.id===detailId)continue;const sprite=sprites[slot++];if(!sprite)continue;const a=Math.atan2(camera.position.x-e.position[0],camera.position.z-e.position[2])-e.yaw,angle=((Math.round(a/(Math.PI/2))%4)+4)%4,gait=e.speed>.1?1+Math.floor(now/32.5)%gaitFrames:0;const recoveryClip=e.alive===false?(qualityClips.find(c=>/^down_/.test(c.name))?.name??'death'):e.recoveryClip;const atlas=recoveryAtlases.get(recoveryClip);if(atlas){let clock=recoveryClock.get(e.id);if(clock?.clip!==recoveryClip){clock={clip:recoveryClip,at:now};recoveryClock.set(e.id,clock);}const duration=qualityClips.find(c=>c.name===recoveryClip)?.duration||1;const count=atlas.length/4;const frame=Math.min(count-1,Math.floor(Math.max(0,now-clock.at)/1000/duration*count));sprite.material=atlas[frame*4+angle];}else{recoveryClock.delete(e.id);sprite.material=frames[gait*4+angle]||frames[0];}sprite.position.set(e.position[0],e.position[1]+qualityCenter,e.position[2]);sprite.scale.setScalar(qualitySize);sprite.visible=true;}
  for(let j=slot;j<sprites.length;j++)sprites[j].visible=false;rings.count=i;rings.instanceMatrix.needsUpdate=true;if(rings.instanceColor)rings.instanceColor.needsUpdate=true;return {placed:placements.filter(e=>!e.npc).length,visible:visible.filter(e=>!e.npc).length,detail:detailId?1:0,impostors:frames.length,modelReady:true};
 }

 function setAsset(a){if(!a||a===asset)return;asset=a;for(const mesh of [...Object.values(groups),detailMesh].filter(Boolean)){root.remove(mesh);mesh.geometry.dispose();mesh.material.dispose();}
 groups={};for(const name of ['idle','walk']){const mesh=new THREE.InstancedMesh(mobileActorGeometry(THREE,a.enemy),mobileActorMaterial(THREE,0xffc0b2),max);mesh.count=0;mesh.frustumCulled=false;root.add(mesh);groups[name]=mesh;}
 detailMesh=new THREE.Mesh(mobileActorGeometry(THREE,a.player),mobileActorMaterial(THREE,0xffc0b2));detailMesh.visible=false;detailMesh.frustumCulled=false;root.add(detailMesh);last=-Infinity;}
 function update({placements=[],x,z,camera,now,quality=0,enabled=true}){
 if(qualityRig)return updateQuality({placements,x,z,camera,now,quality,enabled});
 if(placements!==oldPlacements||now-last>=100||!enabled){oldPlacements=placements;last=now;selection=selectPreviewEnemies(placements,x,z,{previousDetail:detailId,quality,enabled});}
 const {visible,detail}=selection;detailId=asset&&detail?detail.id:null;
 if(detailMesh){detailMesh.visible=!!detailId;if(detailId){detailMesh.position.fromArray(detail.position);detailMesh.rotation.y=detail.yaw;}}
 const count={idle:0,walk:0};let i=0;
 for(const e of visible){dummy.position.set(e.position[0],e.position[1]+.025,e.position[2]);dummy.rotation.set(0,0,0);dummy.updateMatrix();rings.setColorAt(i,new THREE.Color(e.npc?0x3cb7b2:0xe44a36));rings.setMatrixAt(i++,dummy.matrix);
 if(!asset||e.id===detailId)continue;const name=e.speed>.1?'walk':'idle';dummy.position.fromArray(e.position);dummy.rotation.y=e.yaw;dummy.updateMatrix();groups[name].setMatrixAt(count[name]++,dummy.matrix);}
 rings.count=i;rings.instanceMatrix.needsUpdate=true;if(rings.instanceColor)rings.instanceColor.needsUpdate=true;
 for(const name of Object.keys(groups)){groups[name].count=count[name];groups[name].instanceMatrix.needsUpdate=true;}
 if(asset&&now-lastAnim>=33){lastAnim=now;for(const name of Object.keys(groups))if(count[name])animateMobileGeometry(groups[name].geometry,asset.enemy,name,now/1000);if(detailId)animateMobileGeometry(detailMesh.geometry,asset.player,detail.speed>.1?'walk':'idle',now/1000);}
 return {placed:placements.filter(e=>!e.npc).length,visible:visible.filter(e=>!e.npc).length,detail:detailId?1:0,impostors:0,modelReady:!!asset};
 }
 return {setAsset,setQualityRig,update,root};
}
