import * as THREE from 'three';
import {terrainBlendMaterial} from './terrain-blend.mjs';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {groundAt,moveWalker} from './walk.mjs';
import {createSectorRuntime} from './sector-runtime.mjs';
import {createSectorWalker} from './sector-walker.mjs';
import {createSavedSectorLoader} from './sector-saved-loader.mjs';
import {createViewerGpuOwnership} from './sector-gpu-ownership.mjs';
import {disposeSectorRender} from './sector-render-resources.mjs';
import {compileMap} from './compile.mjs';
import {advanceWorld,worldConditions,formatWorldTime} from './environment.mjs';
import {stepTerrainEffects} from './terrain-physics.mjs';
import {movementHeading,locomotionAction,resolvedLocomotion,bindLocomotionClips,transitionLocomotion} from './avatar-motion.mjs';

import {advanceVertical} from './gravity.mjs';
export const MAP_VIEWER_BUILD_ID='erindor-walk-camera-r65';
export async function showMap(container,map,tiles,assets){return showCompiled(container,{...compileMap(map,tiles,assets),testAvatarModel:map.testAvatarModel,testAvatarId:map.testAvatarId,surfaceRequirements:map.surfaceRequirements,actionMaster:map.actionMaster,avatarMotionBindings:map.avatarMotionBindings});}
export async function showCompiled(container,compiled){
 const actionMaster=compiled.actionMaster;if(!actionMaster?.policy?.locomotion)throw Error("共通アクションマスタ未取得");
 const map={width:compiled.width,height:compiled.height,cellSizeM:compiled.cellSizeM,cells:compiled.walkCells.map(c=>({height:c.height,effect:c.effect||'normal',tile:c.tile||c.shape+':'+c.walkable,heightCorners:c.heightCorners,surfaceRelief:c.surfaceRelief,shape:c.shape,shells:c.shells,walkable:c.walkable===true||(['PHOTO_PBR_RESEARCH_GRASSLAND_20261226','PHOTO_PBR_RESEARCH_FORESTFLOOR_20261226'].includes(c.tile)&&c.shape==='flat')}))};
 const tiles=new Map(compiled.walkCells.flatMap(c=>[[c.shape+':'+c.walkable,c],...(c.tile?[[c.tile,c]]:[])]));
 const scene=new THREE.Scene();scene.background=new THREE.Color(0x91b4d1);scene.fog=new THREE.FogExp2(0x91b4d1,compiled.scenery?.meshes?.length?0.00035:0.0018);
 // Shared mobile-friendly environment presets; materials are not duplicated.
 let world=worldConditions(compiled.world||{minutes:720,season:'summer',weather:'clear',baseTemperatureC:20});
 const environment={season:world.season,weather:world.weather,time:world.isNight?'night':'day'};
 const environmentPresets={
  spring:{ground:0xa6b98c},summer:{ground:0xffffff},autumn:{ground:0xc7aa87},winter:{ground:0xc5d7e7}
 };
 const applyEnvironment=()=>{
  const season=environmentPresets[environment.season]||environmentPresets.summer;
  scene.background=new THREE.Color(environment.weather==='rain'?0x657c90:environment.weather==='storm'?0x3b4b60:environment.time==='night'?0x18283e:0x91b4d1);
  scene.fog.color.copy(scene.background);
  const intensity=environment.time==='night'?.35:environment.weather==='storm'?.55:environment.weather==='rain'?.75:1;
  sun.intensity=2*intensity;
  ambient.intensity=2*(environment.time==='night'?.35:1);
  for(const mesh of (sectorRuntime?visibleRender.flatMap(r=>r.terrainMeshes):terrainMeshes)){mesh.material.color.copy(mesh.userData.baseColor).multiply(new THREE.Color(season.ground));mesh.material.needsUpdate=true;}
 };
 const terrainMeshes=[];
 let sectorRuntime=null,sectorWalker=null,connecting=false,closed=false,pendingRuntime=null,suspendedWalker=null;const visibleSectors=new Set();let visibleRender=[];
 const loader=new GLTFLoader(),gpu=createViewerGpuOwnership(path=>loader.loadAsync(new URL('../'+path,location.href).href));
 const viewerResources=gpu.createScope(),initialResources=gpu.createScope();
 const sectorGroup=new THREE.Group();sectorGroup.name='authoritative-sector-render';scene.add(sectorGroup);
 // Derived scenery is visual only; never enters walk collision.
 const scenery=compiled.scenery,sceneryGroup=new THREE.Group();scene.add(sceneryGroup);
 if(scenery?.manifest?.centerId&&Array.isArray(scenery.meshes)){
  const center=scenery.centerOrigin;
  if(Array.isArray(center)&&center.length===3&&center.every(Number.isFinite)){
   const material=viewerResources.own(new THREE.MeshStandardMaterial({color:0xffffff,roughness:1,vertexColors:true}));
   for(const m of scenery.meshes){
    if(!Array.isArray(m.positions)||!Array.isArray(m.indices)||!Array.isArray(m.origin)||m.origin.length!==3||!m.origin.every(Number.isFinite)||m.positions.length%3||m.positions.some(v=>!Number.isFinite(v))||m.indices.some(i=>!Number.isInteger(i)||i<0||i>=m.positions.length/3))continue;
    const geometry=viewerResources.own(new THREE.BufferGeometry());
    geometry.setAttribute('position',new THREE.Float32BufferAttribute(m.positions,3));geometry.setIndex(m.indices);geometry.computeVertexNormals();
    const colors=[];for(let i=1;i<m.positions.length;i+=3){const h=m.positions[i],c=new THREE.Color(h>=1800?0xffffff:h>=1000?0xaaa9a0:h<20?0xd4c7a1:h>=300?0x71845b:0x80965f);colors.push(c.r,c.g,c.b)}geometry.setAttribute('color',new THREE.Float32BufferAttribute(colors,3));
    const mesh=new THREE.Mesh(geometry,material);mesh.position.set(m.origin[0]-center[0],m.origin[1]-center[1],m.origin[2]-center[2]);sceneryGroup.add(mesh);
   }
  }
 }


 const renderer=new THREE.WebGLRenderer({antialias:true});renderer.setPixelRatio(Math.min(devicePixelRatio,1.5));renderer.outputColorSpace=THREE.SRGBColorSpace;renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.12;renderer.domElement.dataset.dev2Renderer='webgl';container.replaceChildren(renderer.domElement);
 const camera=new THREE.PerspectiveCamera(55,1,.1,compiled.scenery?8000:500),controls=new OrbitControls(camera,renderer.domElement);
 const w=map.width*map.cellSizeM,d=map.height*map.cellSizeM;camera.position.set(w*.9,Math.max(w,d)*.8,d*1.1);controls.target.set(w/2,Math.max(0,groundAt(map,tiles,w/2,d/2)||0),d/2);controls.minPolarAngle=.12;controls.maxPolarAngle=Math.PI/2-.12;controls.minDistance=12;controls.enabled=false;controls.update();
 const ambient=new THREE.HemisphereLight(0xffffff,0x62634a,1.35);scene.add(ambient);const sun=new THREE.DirectionalLight(0xffffff,2.2);sun.position.set(30,60,20);scene.add(sun);
  let waterFrameAccumulator=0;
 const placedWaterTextures=new Map();
 // Shared low-resolution sky reflection, no per-frame reflection render pass.
 const waterSkyPixels=new Uint8Array(64*32*4);
 for(let y=0;y<32;y++)for(let x=0;x<64;x++){const h=Math.sin(Math.PI*y/31),i=(y*64+x)*4;waterSkyPixels[i]=Math.round(65+110*h);waterSkyPixels[i+1]=Math.round(100+100*h);waterSkyPixels[i+2]=Math.round(145+85*h);waterSkyPixels[i+3]=255;}
 const waterSky=viewerResources.own(new THREE.DataTexture(waterSkyPixels,64,32,THREE.RGBAFormat));
 waterSky.mapping=THREE.EquirectangularReflectionMapping;waterSky.colorSpace=THREE.SRGBColorSpace;waterSky.needsUpdate=true;

 // No procedural texture or unregistered primitive avatar fallback.
 const swordsman=new THREE.Group();swordsman.visible=false;scene.add(swordsman);
 const errors=[],obstacles=[],distanceLod=[];
 let selectedAvatar=null,avatarMixer=null,avatarActions={},avatarCurrentAction=null,avatarBindingMissing=[];
 if(typeof compiled.testAvatarModel==='string'&&/^[A-Za-z0-9_./-]+\.glb$/.test(compiled.testAvatarModel)&&!compiled.testAvatarModel.includes('..')){
  try{
   const gltf=await viewerResources.loadModel(compiled.testAvatarModel);
   const avatar=gltf.scene;
   const bounds=new THREE.Box3().setFromObject(avatar);
   const height=bounds.max.y-bounds.min.y;
   if(!Number.isFinite(height)||height<.01)throw Error('人物の寸法を取得できません');
   avatar.scale.multiplyScalar(1.8/height);
   avatar.updateMatrixWorld(true);
   const scaled=new THREE.Box3().setFromObject(avatar);
   avatar.position.y-=scaled.min.y;
   swordsman.add(avatar);selectedAvatar=avatar;
   
   if(gltf.animations?.length){
    avatarMixer=new THREE.AnimationMixer(avatar);
    const bindings=bindLocomotionClips(gltf.animations,actionMaster,compiled.avatarMotionBindings||{});
    for(const [id,clip] of Object.entries(bindings))if(clip)avatarActions[id]=avatarMixer.clipAction(clip);
    avatarBindingMissing=Object.keys(bindings).filter(id=>!bindings[id]&&(id!==actionMaster.policy.locomotion.runAction||actionMaster.policy.locomotion.runEnabled));
    const initial=resolvedLocomotion(0,actionMaster,avatarActions);
    avatarCurrentAction=initial.clip;if(avatarCurrentAction)avatarCurrentAction.play();
   }else avatarBindingMissing=[actionMaster.policy.locomotion.idleAction,actionMaster.policy.locomotion.walkAction];
  }catch(e){errors.push('操作人物GLB（代替なし）: '+e.message);}
 }

 // The shared compiler emits bounded material chunks derived exclusively from actual 2D placements.
 const initialRender=await populateSectorGeometry({compiled,map,sectorGroup,terrainMeshes,obstacles,distanceLod,placedWaterTextures,errors,renderer,waterSky,resources:initialResources});
 window.DEV2_TERRAIN_SHADER_DIAGNOSTICS=initialRender.terrainDiagnostics;
 // Prepare detached groups using the same registered-asset renderer as the initial sector.
 const buildSectorGroup=async(data,{resources,signal}={})=>{
  const group=new THREE.Group();group.name='prepared-sector-render';
  const result=await populateSectorGeometry({compiled:{...data.compiled,surfaceRequirements:compiled.surfaceRequirements},map:data.map,sectorGroup:group,terrainMeshes:[],obstacles:[],distanceLod:[],placedWaterTextures:new Map(),errors:[],renderer,waterSky,resources,signal});
  if(result.errors.length)throw Error('sector render incomplete: '+result.errors.join('; '));
  group.userData.sectorRender=result;
  return group;
 };
 // Unplaced cells remain unplaced; missing registered models are explicit errors.
 applyEnvironment();
  const panel=document.createElement('div');panel.style.cssText='display:flex;gap:6px;flex-wrap:wrap;align-items:center;padding:6px 10px;background:#1d3040';container.before(panel);let walker=null,heading=0,held=null,last=performance.now();const toggle=document.createElement('button');toggle.textContent='歩行試験';panel.append(toggle);const versionTag=document.createElement('small');versionTag.textContent='3D操作 '+MAP_VIEWER_BUILD_ID+(selectedAvatar?' / 登録人物GLB '+compiled.testAvatarId:compiled.testAvatarModel?' / 人物GLB失敗（代替なし）':' / 人物未選択（代替なし）');if(avatarBindingMissing.length)versionTag.textContent+=' / 未接続動作: '+avatarBindingMissing.join(', ');versionTag.setAttribute('role','status');panel.append(versionTag);
 const seasonSelect=document.createElement('select'),weatherSelect=document.createElement('select'),timeSelect=document.createElement('select');
 for(const [select,values] of [[seasonSelect,[['spring','春'],['summer','夏'],['autumn','秋'],['winter','冬']]],[weatherSelect,[['clear','晴れ'],['rain','雨'],['storm','嵐']]],[timeSelect,[['day','昼'],['night','夜']]]]){
  for(const [value,label] of values)select.add(new Option(label,value));
  panel.append(select);
 }
 seasonSelect.value=environment.season;weatherSelect.value=environment.weather;timeSelect.value=environment.time;
 const updateEnvironment=()=>{environment.season=seasonSelect.value;environment.weather=weatherSelect.value;world=worldConditions({...world,season:environment.season,weather:environment.weather,minutes:timeSelect.value==='night'?1320:720});environment.time=world.isNight?'night':'day';applyEnvironment();dirty=true;};
 seasonSelect.onchange=weatherSelect.onchange=timeSelect.onchange=updateEnvironment;
 const clockLabel=document.createElement('output');clockLabel.setAttribute('aria-label','ゲーム内日時と気温');panel.append(clockLabel);
 const syncClock=()=>{clockLabel.textContent='第'+world.day+'日 '+formatWorldTime(world)+' / '+world.temperatureC.toFixed(1)+'℃';};syncClock();
 const clockButton=document.createElement('button');clockButton.textContent='時間進行: 停止';panel.append(clockButton);
 let clockRunning=false,clockAccumulator=0;
 clockButton.onclick=()=>{clockRunning=!clockRunning;clockButton.textContent=clockRunning?'時間進行: 再生':'時間進行: 停止';};


 const stick=document.createElement('div');stick.setAttribute('aria-label','360度移動スティック');stick.style.cssText='position:absolute;left:16px;bottom:calc(18px + env(safe-area-inset-bottom, 0px));z-index:20;width:112px;height:112px;border-radius:50%;border:2px solid #8198aa;background:radial-gradient(circle,#384c5f,#18232b);touch-action:none;user-select:none;flex:none';const knob=document.createElement('div');knob.style.cssText='position:absolute;width:44px;height:44px;left:34px;top:34px;border-radius:50%;background:linear-gradient(135deg,#d5e5f2,#6688a6);box-shadow:0 2px 8px #0009;pointer-events:none';stick.append(knob);container.style.position='relative';container.append(stick);let stickPointer=null,stickMoveYaw=0;const resetStick=()=>{held=null;if(window.DEV2_MAP_SHARED_WALK)window.DEV2_MAP_ACTION_AXES={x:0,z:0};stickPointer=null;knob.style.transform='translate(0px,0px)'};stick.onpointerdown=e=>{if(stickPointer!==null)return;stickPointer=e.pointerId;stick.setPointerCapture(e.pointerId);updateStick(e)};function updateStick(e){if(e.pointerId!==stickPointer)return;const r=stick.getBoundingClientRect(),dx=e.clientX-(r.left+r.width/2),dy=e.clientY-(r.top+r.height/2),length=Math.hypot(dx,dy),scale=Math.min(1,42/(length||1));const deadzone=7;const magnitude=Math.min(1,Math.max(0,(length-deadzone)/(32-deadzone)));const x=length>deadzone?dx/length*magnitude:0,z=length>deadzone?dy/length*magnitude:0;held=magnitude>0?[x,z]:null;knob.style.transform='translate('+(dx*scale)+'px,'+(dy*scale)+'px)'}stick.onpointermove=updateStick;stick.onpointerup=stick.onpointercancel=stick.onlostpointercapture=e=>{if(e.pointerId===stickPointer)resetStick()};const onWindowBlur=()=>resetStick();const onVisibilityChange=()=>{if(document.hidden)resetStick()};window.addEventListener('blur',onWindowBlur);document.addEventListener('visibilitychange',onVisibilityChange);

 toggle.onclick=()=>{if(connecting)return;if(walker){suspendedWalker=walker;walker=null;eyeMode=false;eyeButton.textContent='目線視点へ';swordsman.visible=false;controls.enabled=false;toggle.textContent='歩行試験';cameraOrbit.yaw=0;cameraOrbit.pitch=.9;cameraOrbit.distance=Math.max(45,Math.hypot(w,d)*.9);controls.target.set(w/2,Math.max(0,groundAt(map,tiles,w/2,d/2)||0),d/2);applyCameraSliders();dirty=true;return;}if(sectorRuntime&&suspendedWalker){walker={...suspendedWalker};swordsman.visible=true;controls.enabled=false;toggle.textContent='俯瞰に戻る';followCamera(true);dirty=true;return;}const entrance=compiled.sourcePlacements?.find(p=>p.assetId==='P1_CAVE_ENTRANCE_V1');const approach=entrance?{i:entrance.x,j:entrance.z+3}: {i:map.width/2,j:map.height/2};const spawnOrder=Array.from({length:map.width*map.height},(_,index)=>({i:index%map.width,j:Math.floor(index/map.width)})).sort((a,b)=>Math.hypot(a.i-approach.i,a.j-approach.j)-Math.hypot(b.i-approach.i,b.j-approach.j));for(const {i,j} of spawnOrder){if(walker)break;const x=(i+.5)*map.cellSizeM,z=(j+.5)*map.cellSizeM,y=groundAt(map,tiles,x,z);if(y!==null&&!obstacles.some(o=>x>o.minX-.25&&x<o.maxX+.25&&z>o.minZ-.25&&z<o.maxZ+.25)){const probe=Math.min(.5,map.cellSizeM/4),heights=[[probe,0],[-probe,0],[0,probe],[0,-probe]].map(([dx,dz])=>groundAt(map,tiles,x+dx,z+dz));if(heights.every(h=>h!==null)&&Math.hypot((heights[0]-heights[1])/(2*probe),(heights[2]-heights[3])/(2*probe))<=Math.tan(40*Math.PI/180))walker={x,y,z}}}if(!walker){for(const {i,j} of spawnOrder){const x=(i+.5)*map.cellSizeM,z=(j+.5)*map.cellSizeM,y=groundAt(map,tiles,x,z);if(y!==null&&Number.isFinite(y)&&!obstacles.some(o=>x>o.minX-.25&&x<o.maxX+.25&&z>o.minZ-.25&&z<o.maxZ+.25)){walker={x,y,z};break;}}}if(walker){walker.vy=0;walker.grounded=true;swordsman.visible=!eyeMode;swordsman.position.set(walker.x,walker.y,walker.z);heading=entrance?Math.PI:0;swordsman.rotation.y=heading;followYaw=heading+Math.PI;followPitch=0;followCamera(true);controls.enabled=false;toggle.textContent='俯瞰に戻る';dirty=true;}else{const valid=map.cells.filter(c=>c.walkable).length;const centerX=w/2,centerZ=d/2;const centerY=groundAt(map,tiles,centerX,centerZ);const sample=map.cells.filter(c=>c.walkable).slice(0,12).map(c=>({tile:c.tile,height:c.height,corners:c.heightCorners}));console.warn('DEV2 spawn diagnostics',{walkable:valid,total:map.cells.length,obstacleCount:obstacles.length,centerY,sample});toggle.textContent='歩行開始不可（地表 '+valid+'/'+map.cells.length+'）';if(Number.isFinite(centerY)){controls.target.set(centerX,centerY,centerZ);camera.position.set(centerX+Math.max(25,w*.15),centerY+Math.max(20,w*.12),centerZ+Math.max(25,d*.15));controls.update();dirty=true;}}};
 // Right-side touch drag rotates the follow camera without stealing the left joystick.
 let followYaw=0,followPitch=0,followDistance=3.8,dragPointer=null,dragX=0,dragY=0;
 const cameraSliders=document.createElement('div');cameraSliders.setAttribute('aria-label','カメラ視点と拡大縮小');cameraSliders.style.cssText='position:absolute;right:12px;bottom:calc(160px + env(safe-area-inset-bottom,0px));z-index:22;background:#142c39e8;color:#fff;padding:8px;border:1px solid #839baa;border-radius:10px;font:12px system-ui;display:grid;grid-template-columns:auto 112px;gap:5px;align-items:center';cameraSliders.style.display='none';container.append(cameraSliders);
 const addCameraSlider=(label,min,max,value,step,action)=>{const title=document.createElement('label');title.textContent=label;const slider=document.createElement('input');slider.type='range';slider.min=String(min);slider.max=String(max);slider.step=String(step);slider.value=String(value);slider.setAttribute('aria-label',label);slider.style.width='112px';slider.oninput=()=>{action(Number(slider.value));dirty=true;};title.append();cameraSliders.append(title,slider);return slider;};
 const cameraOrbit={yaw:0,pitch:.9,distance:Math.max(45,Math.hypot(w,d)*.9)};
 const applyCameraSliders=()=>{if(walker){followCamera(true);return;}const target=controls.target;camera.position.set(target.x+Math.sin(cameraOrbit.yaw)*Math.cos(cameraOrbit.pitch)*cameraOrbit.distance,target.y+Math.sin(cameraOrbit.pitch)*cameraOrbit.distance,target.z+Math.cos(cameraOrbit.yaw)*Math.cos(cameraOrbit.pitch)*cameraOrbit.distance);camera.position.y=Math.max(camera.position.y,(groundAt(map,tiles,camera.position.x,camera.position.z)||0)+3);camera.lookAt(target);controls.update();};
 const yawSlider=addCameraSlider('左右回転',-180,180,0,1,v=>{if(walker)followYaw=v*Math.PI/180;else cameraOrbit.yaw=v*Math.PI/180;applyCameraSliders();});
 const pitchSlider=addCameraSlider('上下視点',-35,75,15,1,v=>{if(walker)followPitch=v*Math.PI/180;else cameraOrbit.pitch=Math.max(.08,(v+35)*Math.PI/180);applyCameraSliders();});
 const zoomSlider=addCameraSlider('拡大・縮小',0,100,50,1,v=>{if(walker)followDistance=2.8+(100-v)/100*18;else cameraOrbit.distance=Math.max(8,Math.hypot(w,d)*(.15+(100-v)/100*1.4));applyCameraSliders();});
 const cameraPointers=new Map();let pinchDistance=null;
 const onCameraDown=e=>{if(e.clientX<renderer.domElement.getBoundingClientRect().left+120)return;
 cameraPointers.set(e.pointerId,{x:e.clientX,y:e.clientY});renderer.domElement.setPointerCapture(e.pointerId);
 if(cameraPointers.size===1){dragPointer=e.pointerId;dragX=e.clientX;dragY=e.clientY;}
 if(cameraPointers.size===2){const [a,b]=[...cameraPointers.values()];pinchDistance=Math.hypot(a.x-b.x,a.y-b.y);dragPointer=null;}
 };
 const onCameraMove=e=>{if(!cameraPointers.has(e.pointerId))return;
 cameraPointers.set(e.pointerId,{x:e.clientX,y:e.clientY});
 if(cameraPointers.size===2){const [a,b]=[...cameraPointers.values()],next=Math.hypot(a.x-b.x,a.y-b.y);if(pinchDistance!==null&&next>1){if(walker)followDistance=Math.max(2.8,Math.min(30,followDistance*pinchDistance/next));else{cameraOrbit.distance=Math.max(8,Math.min(Math.hypot(w,d)*4,cameraOrbit.distance*pinchDistance/next));applyCameraSliders();}dirty=true;}pinchDistance=next;return;}
 if(e.pointerId!==dragPointer)return;if(walker){followYaw-=(e.clientX-dragX)*.009;followPitch=Math.max(-.15,Math.min(.65,followPitch+(e.clientY-dragY)*.006));}else{cameraOrbit.yaw-=(e.clientX-dragX)*.009;cameraOrbit.pitch=Math.max(.3,Math.min(1.35,cameraOrbit.pitch+(e.clientY-dragY)*.006));applyCameraSliders();}dragX=e.clientX;dragY=e.clientY;dirty=true;};
 const onCameraUp=e=>{cameraPointers.delete(e.pointerId);pinchDistance=null;dragPointer=null;if(cameraPointers.size===1){const [id,p]=cameraPointers.entries().next().value;dragPointer=id;dragX=p.x;dragY=p.y;}};
 renderer.domElement.style.touchAction='none';
 renderer.domElement.addEventListener('pointerdown',onCameraDown);
 renderer.domElement.addEventListener('pointermove',onCameraMove);
 renderer.domElement.addEventListener('pointerup',onCameraUp);
 renderer.domElement.addEventListener('pointercancel',onCameraUp);
 renderer.domElement.addEventListener('lostpointercapture',onCameraUp);
 const onCameraWheel=e=>{e.preventDefault();if(walker)followDistance=Math.max(2.8,Math.min(30,followDistance+Math.sign(e.deltaY)*.65));else{cameraOrbit.distance=Math.max(12,Math.min(Math.hypot(w,d)*4,cameraOrbit.distance+Math.sign(e.deltaY)*10));applyCameraSliders();}dirty=true;};
 renderer.domElement.addEventListener('wheel',onCameraWheel,{passive:false});
 let eyeMode=false;
 const eyeButton=document.createElement('button');eyeButton.textContent='目線視点へ';eyeButton.setAttribute('aria-label','目線視点と三人称を切り替え');eyeButton.style.cssText='position:absolute;right:12px;bottom:70px;z-index:21;padding:9px 12px;border-radius:9px;background:#243746ee;color:white;border:1px solid #90a7b8;font:14px system-ui';
 eyeButton.onclick=()=>{if(!walker)return;eyeMode=!eyeMode;eyeButton.textContent=eyeMode?'三人称へ戻る':'目線視点へ';swordsman.visible=!eyeMode;followPitch=0;dirty=true;};container.append(eyeButton);
 const cameraReset=document.createElement('button');cameraReset.textContent='視点を正面へ';cameraReset.setAttribute('aria-label','視点カメラを初期方向に戻す');cameraReset.style.cssText='position:absolute;right:12px;bottom:18px;z-index:21;padding:9px 12px;border-radius:9px;background:#243746dd;color:white;border:1px solid #90a7b8;font:14px system-ui';
 cameraReset.onclick=()=>{if(walker){followYaw=heading+Math.PI;followPitch=0;followDistance=3.8;followCamera(true);dirty=true;}else{cameraOrbit.yaw=0;cameraOrbit.pitch=.9;cameraOrbit.distance=Math.max(45,Math.hypot(w,d)*.9);controls.target.set(w/2,Math.max(0,groundAt(map,tiles,w/2,d/2)||0),d/2);applyCameraSliders();dirty=true;}};
 container.append(cameraReset);
 const radar=document.createElement('div');radar.setAttribute('aria-label','北固定の地形レーダー');radar.style.cssText='position:absolute;right:12px;top:12px;z-index:19;background:#10232cdd;color:#fff;padding:6px;border:1px solid #90a7b8;border-radius:9px;font:12px system-ui;pointer-events:none';const radarCanvas=document.createElement('canvas');radarCanvas.width=144;radarCanvas.height=144;radarCanvas.style.cssText='display:block;width:144px;height:144px';const radarLabel=document.createElement('div');radarLabel.textContent='N ↑ / 地形レーダー';const radarZoom=document.createElement('select');radarZoom.setAttribute('aria-label','レーダー表示範囲');radarZoom.style.cssText='width:100%;font:12px system-ui;background:#203847;color:white;padding:4px;margin-bottom:4px;pointer-events:auto';for(const [name,value] of [['近距離','9'],['区画全体','60'],['広域','150']]){const option=document.createElement('option');option.value=value;option.textContent=name;radarZoom.append(option);}radarZoom.value='60';radar.style.pointerEvents='auto';radar.append(radarLabel,radarZoom,radarCanvas);container.append(radar);let radarElapsed=0;radarZoom.onchange=()=>updateRadar();
 const updateRadar=()=>{const ctx=radarCanvas.getContext('2d');if(!ctx)return;const size=144,cx=72,cy=72;ctx.fillStyle='#142a33';ctx.fillRect(0,0,size,size);const radius=Number(radarZoom.value),stride=Math.max(1,Math.ceil((2*radius+1)/36)),cell=144/(2*radius+1);const px=walker?walker.x/map.cellSizeM:map.width/2,pz=walker?walker.z/map.cellSizeM:map.height/2;const centerHeight=walker?.y??groundAt(map,tiles,px*map.cellSizeM,pz*map.cellSizeM)??0;for(let dz=-radius;dz<=radius;dz+=stride)for(let dx=-radius;dx<=radius;dx+=stride){const i=Math.floor(px)+dx,j=Math.floor(pz)+dz,c=map.cells[j*map.width+i];if(!c)continue;const difference=(c.height??0)-centerHeight;ctx.fillStyle=c.walkable===false?'#555b62':difference>5?'#947b67':difference< -5?'#486b81':'#548454';ctx.fillRect(cx+(dx-.5)*cell,cy+(dz-.5)*cell,Math.max(1,cell*stride),Math.max(1,cell*stride));}const radarObjects=(compiled.instances||[]).filter(o=>o.placementType!=='map_tile');for(const obj of radarObjects){const gx=obj.position?.[0]/map.cellSizeM, gz=obj.position?.[2]/map.cellSizeM;if(!Number.isFinite(gx)||!Number.isFinite(gz)||Math.abs(gx-px)>radius+.5||Math.abs(gz-pz)>radius+.5)continue;const name=String(obj.assetId||'').toLowerCase();ctx.fillStyle=/road|path|bridge|道|橋/.test(name)?'#dfcf99':/river|water|lake|川|湖/.test(name)?'#4ab9ec':/tree|forest|wood|木|森/.test(name)?'#b1e36d':'#ff9e66';ctx.beginPath();ctx.arc(cx+(gx-Math.floor(px))*cell,cy+(gz-Math.floor(pz))*cell,Math.max(1.5,cell/3),0,Math.PI*2);ctx.fill();}ctx.strokeStyle='#ffffff88';ctx.strokeRect(.5,.5,size-1,size-1);ctx.save();ctx.translate(cx,cy);ctx.rotate(walker?followYaw:0);ctx.fillStyle='#ffdf65';ctx.beginPath();ctx.moveTo(0,-10);ctx.lineTo(-6,7);ctx.lineTo(6,7);ctx.closePath();ctx.fill();ctx.restore();ctx.fillStyle='#fff';ctx.fillText('N',cx-4,11);radarLabel.textContent='N ↑ / '+(walker?'高度 '+walker.y.toFixed(1)+'m':'地形')+' / 配置 '+radarObjects.length+'件';};
 updateRadar();
 const avatarEyeHeight=()=>selectedAvatar?1.56:1.65;
 const cameraRay=new THREE.Raycaster();
 const followCamera=(instant=false)=>{
  if(!walker)return;
  const eye=avatarEyeHeight(),focus=new THREE.Vector3(walker.x,walker.y+eye,walker.z);
  const forward=new THREE.Vector3(-Math.sin(followYaw)*Math.cos(followPitch),-Math.sin(followPitch),-Math.cos(followYaw)*Math.cos(followPitch));
  if(eyeMode){if(instant)camera.position.copy(focus);else camera.position.lerp(focus,1-Math.exp(-16*dtFollow));camera.lookAt(focus.clone().addScaledVector(forward,12));return;}
  const offset=new THREE.Vector3(-forward.x*followDistance,Math.max(.18,-forward.y*followDistance+.35),-forward.z*followDistance);
  let target=focus.clone().add(offset);
  const ray=target.clone().sub(focus),length=ray.length();cameraRay.set(focus,ray.normalize());cameraRay.far=length;
  scene.updateMatrixWorld(true);const cameraMeshes=[];for(const group of sectorRuntime?visibleSectors:[sectorGroup])group.traverseVisible(o=>{if(o.isMesh&&o.geometry?.attributes?.position)cameraMeshes.push(o);});
  const hits=cameraRay.intersectObjects(cameraMeshes,false).filter(hit=>hit.distance>.15);
  if(hits.length)target=focus.clone().addScaledVector(ray,Math.max(.25,hits[0].distance-.22));
  if(instant)camera.position.copy(target);else camera.position.lerp(target,1-Math.exp(-12*dtFollow));
  // Keep the camera above the sampled terrain even when collision rays miss a steep slope.
  const ground=sectorWalker?sectorWalker.floor({ ...walker,x:camera.position.x,z:camera.position.z }):groundAt(map,tiles,camera.position.x,camera.position.z);
  camera.position.y=Math.max(camera.position.y,Number.isFinite(ground)?ground+.6:walker.y+.6);
  camera.lookAt(focus);
 };
 const syncVisible=()=>{ if(sectorRuntime){const state=sectorRuntime.getState();const ready=sectorRuntime.getReadyNeighbors();const center=ready.find(e=>e.sector.id===state?.sectorId)?.sector;const next=new Set();visibleRender=[];if(center)for(const {sector,data} of ready){const group=data.renderGroup;if(!group)continue;next.add(group);group.position.set((sector.x-center.x)*480,0,(sector.z-center.z)*360);if(!visibleSectors.has(group)){scene.add(group);const tint=new THREE.Color((environmentPresets[environment.season]||environmentPresets.summer).ground);for(const mesh of group.userData.sectorRender?.terrainMeshes||[])mesh.material.color.copy(mesh.userData.baseColor).multiply(tint);dirty=true;}if(group.userData.sectorRender)visibleRender.push(group.userData.sectorRender);}for(const group of visibleSectors)if(!next.has(group)){scene.remove(group);dirty=true;}visibleSectors.clear();for(const group of next)visibleSectors.add(group);}};
 let dtFollow=.016;
 const resize=()=>{const w=Math.max(1,container.clientWidth),h=Math.max(1,container.clientHeight);renderer.setSize(w,h);camera.aspect=w/h;camera.updateProjectionMatrix()};const observer=new ResizeObserver(resize);observer.observe(container);resize();let dirty=true;controls.addEventListener('change',()=>{dirty=true});observer.disconnect();const resizeObserver=new ResizeObserver(()=>{resize();dirty=true});resizeObserver.observe(container);renderer.setAnimationLoop(()=>{
 syncVisible();
 for(const entry of sectorRuntime?visibleRender.flatMap(r=>r.distanceLod):distanceLod){
  const distance=camera.position.distanceTo(entry.group.getWorldPosition(new THREE.Vector3()));
  const level=distance>85?'far':distance>35?'mid':'near';
  if(level!==entry.level&&entry.variants[level]){
   for(const [name,variant] of Object.entries(entry.variants))if(variant)variant.visible=name===level;
   entry.level=level;dirty=true;
  }
 }
 const now=performance.now(),dt=Math.min(.05,(now-last)/1000);last=now;
 waterFrameAccumulator+=dt;
 if(waterFrameAccumulator>=1/24){for(const [texture,water] of (sectorRuntime?visibleRender.flatMap(r=>[...r.placedWaterTextures]):placedWaterTextures)){texture.offset.y=(texture.offset.y+waterFrameAccumulator*water.speed/4)%1;}if(placedWaterTextures.size||visibleRender.some(r=>r.placedWaterTextures.size))dirty=true;waterFrameAccumulator=0;}

 radarElapsed+=dt;if(radarElapsed>.25){updateRadar();radarElapsed=0;}
 if(clockRunning){clockAccumulator+=dt;if(clockAccumulator>=1){world=worldConditions(advanceWorld(world,clockAccumulator));stepTerrainEffects(map,{temperatureC:world.temperatureC,rain:world.isRaining,seconds:clockAccumulator});clockAccumulator=0;environment.time=world.isNight?'night':'day';environment.season=world.season;environment.weather=world.weather;timeSelect.value=environment.time;applyEnvironment();syncClock();dirty=true;}}
 if(walker&&!connecting){const beforeState=sectorRuntime?.getState(),beforeX=beforeState?.worldX??walker.x,beforeZ=beforeState?.worldZ??walker.z;
 const routedAxes=window.DEV2_MAP_SHARED_WALK?window.DEV2_MAP_ACTION_AXES:null;const movementAxes=window.DEV2_MAP_SHARED_WALK?(routedAxes&&Number.isFinite(routedAxes.x)&&Number.isFinite(routedAxes.z)&&Math.hypot(routedAxes.x,routedAxes.z)<=1.001&&Math.hypot(routedAxes.x,routedAxes.z)>0?[routedAxes.x,routedAxes.z]:null):held;
 if(movementAxes){const [x,z]=movementAxes;stickMoveYaw=followYaw;const configured=Number(window.DEV2_MAP_WALK_SPEED);const speedLimit=Number.isFinite(configured)?Math.max(3,Math.min(12,configured)):7;walker=(sectorWalker?sectorWalker.move.bind(sectorWalker):moveWalker.bind(null,map,tiles,obstacles))(walker,(x*Math.cos(stickMoveYaw)+z*Math.sin(stickMoveYaw))*dt*speedLimit,(z*Math.cos(stickMoveYaw)-x*Math.sin(stickMoveYaw))*dt*speedLimit);}
 const floor=sectorWalker?sectorWalker.floor(walker):groundAt(map,tiles,walker.x,walker.z);if(floor!==null&&floor<walker.y-.01){walker=advanceVertical(walker,floor,dt);}else if(floor!==null){walker.y=floor;walker.vy=0;walker.grounded=true;}
 syncVisible();const afterState=sectorRuntime?.getState();
 window.DEV2_MAP_WALK_POSITION={x:walker.x,z:walker.z,sectorId:afterState?.sectorId,worldX:afterState?.worldX,worldZ:afterState?.worldZ};
 const dx=(afterState?.worldX??walker.x)-beforeX,dz=(afterState?.worldZ??walker.z)-beforeZ,speed=Math.hypot(dx,dz)/Math.max(.001,dt);
 heading=movementHeading(dx,dz,heading);
 // Keep the camera behind the character when its movement heading changes.
 // Manual orbit remains available; movement gradually returns to follow mode.
 if(speed>.08){const desiredYaw=Math.atan2(-dx,-dz);const delta=Math.atan2(Math.sin(desiredYaw-followYaw),Math.cos(desiredYaw-followYaw));followYaw+=delta*(1-Math.exp(-12*dt));}

 if(avatarMixer){
  const {action,clip:next}=resolvedLocomotion(speed,actionMaster,avatarActions);
  if(next!==avatarCurrentAction)avatarCurrentAction=transitionLocomotion(avatarCurrentAction,next);
  if(avatarCurrentAction)avatarCurrentAction.setEffectiveTimeScale(action.id===actionMaster.policy.locomotion.idleAction?1:Math.max(.6,Math.min(1.8,speed/4)));
  avatarMixer.update(dt);
 }
 swordsman.position.y=walker.y;swordsman.position.x=walker.x;swordsman.position.z=walker.z;swordsman.rotation.y=heading;dtFollow=dt;followCamera();}else controls.update();if(walker||dirty){renderer.render(scene,camera);dirty=false}});
 return {errors,buildSectorGroup,async connectSectors({sectors,layout,assets,sectorId}){
 if(closed||connecting||sectorRuntime||!walker)throw Error('sector connection requires active walker');
 const loadRegistered=async(id,c,resources,signal)=>{const path=c.models[id];if(!path)throw Error('unregistered asset '+id);return resources.loadModel(path,signal);};
 const load=createSavedSectorLoader(layout,assets,{loadRegistered,buildGroup:buildSectorGroup,createResources:gpu.createScope});
 let active=sectorGroup;
 const runtime=createSectorRuntime(sectors,{load,dispose:disposeSectorRender,activate({next,data,previous}){
  if(!data.renderGroup||data.collisionReady!==true)throw Error('sector not ready');
  scene.add(data.renderGroup);if(active===sectorGroup){scene.remove(active);initialResources.dispose();}active=data.renderGroup;data.renderGroup.position.set(0,0,0);dirty=true;
  if(previous){const dx=next.worldX-next.x-(previous.worldX-previous.x),dz=next.worldZ-next.z-(previous.worldZ-previous.z);sceneryGroup.position.x-=dx;sceneryGroup.position.z-=dz;camera.position.x-=dx;camera.position.z-=dz;controls.target.x-=dx;controls.target.z-=dz;}
  swordsman.position.x=next.x;swordsman.position.z=next.z;
 }});
 connecting=true;pendingRuntime=runtime;try{await runtime.start(sectorId,walker.x,walker.z);if(closed)throw Error('viewer closed');sectorRuntime=runtime;sectorWalker=createSectorWalker(sectors,{runtime,getData:runtime.getData,tiles});syncVisible();}catch(e){runtime.close();throw e;}finally{connecting=false;pendingRuntime=null;}
 },gpuStats:gpu.stats,dispose(){if(closed)return;closed=true;pendingRuntime?.close();sectorRuntime?.close();renderer.setAnimationLoop(null);resizeObserver.disconnect();window.removeEventListener('blur',onWindowBlur);document.removeEventListener('visibilitychange',onVisibilityChange);if(window.DEV2_MAP_SHARED_WALK)window.DEV2_MAP_ACTION_AXES={x:0,z:0};delete window.DEV2_MAP_WALK_POSITION;panel.remove();stick.remove();radar.remove();controls.dispose();avatarMixer?.stopAllAction();gpu.close();renderer.dispose();container.replaceChildren();}};
}

export async function populateSectorGeometry({compiled,map,sectorGroup,terrainMeshes,obstacles,distanceLod,placedWaterTextures,errors,renderer,waterSky,resources,signal}){
 if(!resources)throw Error('GPU scope required');
 const own=resource=>resources.own(resource);
 const loadModel=path=>resources.loadModel(path,signal);
const correctedTileMaterials=new Map();
 const loadRegistered=async (id)=>{
  const model=compiled.models[id];if(typeof model!=='string'||!model.endsWith('.glb')||model.includes('..')||model.startsWith('/'))throw Error('invalid registered GLB '+id);
  return loadModel(model);
 };
 const terrainMaterialCache=new Map();
 await Promise.all((compiled.terrain||[]).filter(g=>g.geometryType==='registered-placement-surface').map(async g=>{
  try{
   const gltf=await loadRegistered(g.assetId);
   const materialKey=g.assetId+':'+(g.surfaceRole||'ground');let material=terrainMaterialCache.get(materialKey);
   if(!material){
    let original=null;gltf.scene.traverse(o=>{if(o.isMesh&&!original){const m=Array.isArray(o.material)?o.material[0]:o.material;if(m?.map)original=m}});
    if(!original)throw Error('登録GLBのPBR材質がありません');
    material=own(original.clone());
    if(g.surfaceRole==='shell')material.side=THREE.DoubleSide;if(g.surfaceRole==='seam'){material.side=THREE.DoubleSide;material.polygonOffset=true;material.polygonOffsetFactor=-1;material.polygonOffsetUnits=-2;material.depthWrite=true;}terrainMaterialCache.set(materialKey,material);
   }
   const geo=own(new THREE.BufferGeometry());geo.setAttribute('position',new THREE.Float32BufferAttribute(g.vertices,3));geo.setAttribute('normal',new THREE.Float32BufferAttribute(g.normals,3));geo.setAttribute('uv',new THREE.Float32BufferAttribute(g.uvs,2));geo.setIndex(g.indices);
   const mesh=new THREE.Mesh(geo,material);mesh.userData.baseColor=material.color.clone();mesh.userData.surfaceRole=g.surfaceRole||'ground';mesh.userData.registeredAssetId=g.assetId;if(g.surfaceRole==='seam'){mesh.renderOrder=100+Math.max(0,Number(g.seamOverlayPriority)||0);mesh.material.depthWrite=false;}terrainMeshes.push(mesh);sectorGroup.add(mesh);
  }catch(e){errors.push('地形 '+g.assetId+'（代替なし）: '+e.message);}
 }));
 const landMaterials=new Map([...terrainMaterialCache].filter(([k])=>k.endsWith(':ground')).map(([k,m])=>[k.slice(0,-7),m]));
 const atlasMissingIds=[...new Set((compiled.walkCells||[]).filter(c=>c?.shape!=='water').map(c=>c?.tile).filter(id=>id!=null&&!landMaterials.has(id)))];
 const atlasGridValid=Array.isArray(compiled.walkCells)&&compiled.walkCells.length===compiled.width*compiled.height;
 const atlasRejectionReasons=[
  ...(landMaterials.size<2?['insufficient_registered_materials']:[]),
  ...(Math.ceil(Math.sqrt(landMaterials.size))>4?['atlas_capacity_exceeded']:[]),
  ...(!atlasGridValid?['walk_grid_size_mismatch']:[]),
  ...(atlasMissingIds.length?['walk_cell_material_not_loaded']:[]),
  ...(!(compiled.cellSizeM>0)?['invalid_cell_size']:[])
 ];
 const blendedMaterial=terrainBlendMaterial(compiled,landMaterials,null,null,own);if(blendedMaterial)own(blendedMaterial);
 if(!blendedMaterial&&landMaterials.size>1)errors.push('登録PBR Atlas未適用: '+(atlasRejectionReasons.join(', ')||'unknown_rejection')+'; missing='+atlasMissingIds.join(','));
 if(blendedMaterial){const seamAtlases=new Map();for(const mesh of terrainMeshes){if(mesh.userData.surfaceRole==='ground'){mesh.material=blendedMaterial;mesh.userData.baseColor=blendedMaterial.color.clone();}else if(mesh.userData.surfaceRole==='seam'){const id=mesh.userData.registeredAssetId;if(!seamAtlases.has(id)){const atlas=terrainBlendMaterial(compiled,landMaterials,id,blendedMaterial,own);if(atlas){own(atlas);atlas.side=THREE.DoubleSide;atlas.polygonOffset=true;atlas.polygonOffsetFactor=-1;atlas.polygonOffsetUnits=-2;atlas.depthWrite=false;}seamAtlases.set(id,atlas);}const atlas=seamAtlases.get(id);if(atlas){mesh.material=atlas;mesh.userData.baseColor=atlas.color.clone();}}}}
 // Read-only diagnostics for CI: proves the actual registered terrain shader compiled on GPU.
 const terrainDiagnostics=()=>({groundMeshes:terrainMeshes.filter(m=>m.userData.surfaceRole==='ground').length,blendedGroundMeshes:terrainMeshes.filter(m=>m.userData.surfaceRole==='ground'&&m.material===blendedMaterial).length,compiled:blendedMaterial?.userData.terrainShaderCompiled??null,cacheKey:blendedMaterial?.customProgramCacheKey?.()??null,materialCount:landMaterials.size,registeredMaterialIds:[...landMaterials.keys()],walkCellCount:compiled.walkCells?.length,gridCellCount:compiled.width*compiled.height,missingWalkCellIds:[...new Set((compiled.walkCells||[]).map(c=>c?.tile).filter(id=>id!=null&&!landMaterials.has(id)))],atlasGridSide:Math.ceil(Math.sqrt(landMaterials.size)),atlasRejectionReasons,atlasMissingIds});
 await Promise.all(compiled.instances.filter(p=>!p.compiledSurface).map(async p=>{try{const gltf=await loadRegistered(p.assetId),obj=gltf.scene.clone(true),t=p;obj.position.set(...t.position);obj.rotation.set(0,0,0);
 if(t.placementType==='map_tile'||(Number.isInteger(t.widthCells)&&Number.isInteger(t.depthCells)&&(t.widthCells>1||t.depthCells>1))){
  obj.updateMatrixWorld(true);const box=new THREE.Box3().setFromObject(obj),size=new THREE.Vector3();box.getSize(size);
  const targetW=(t.placementType==='map_tile'?1:t.widthCells)*map.cellSizeM,targetD=(t.placementType==='map_tile'?1:t.depthCells)*map.cellSizeM;
  if(size.x>.001&&size.z>.001){obj.scale.x*=targetW/size.x;obj.scale.z*=targetD/size.z;}
  if(t.placementType==='map_tile'){
   // GLB origins are not guaranteed to be the surface centre. Anchor the
   // scaled geometry to the actual 2D cell centre and to its authored height.
   obj.updateMatrixWorld(true);
   const fitted=new THREE.Box3().setFromObject(obj);
   const centre=fitted.getCenter(new THREE.Vector3());
   obj.position.x+=t.position[0]-centre.x;
   obj.position.z+=t.position[2]-centre.z;
   obj.position.y+=t.position[1]-fitted.min.y;
  }
 }
 if(Array.isArray(t.scale))obj.scale.multiply(new THREE.Vector3(...t.scale));
 obj.rotation.set(t.rotationX||0,t.rotationY||0,t.rotationZ||0);
 if(t.placementType==='map_tile'){
  // Preserve approved GLB artwork; correct excessive darkening without replacing texture assets.
  obj.traverse(child=>{
   if(!child.isMesh)return;
   // Preserve the approved GLB's original UVs.
   const matsOriginal=child.material;const mats=Array.isArray(matsOriginal)?matsOriginal:[matsOriginal];
   child.material=mats.map(source=>{
    if(!source)return source;
    let byAsset=correctedTileMaterials.get(source);if(!byAsset){byAsset=new Map();correctedTileMaterials.set(source,byAsset);}if(byAsset.has(t.assetId))return byAsset.get(t.assetId);
    const mat=own(source.clone());

    const water=compiled.surfaceRequirements?.[t.assetId];
    if(water?.surfaceType==='water'&&water.runtimeEnabled===true&&(!water.materialName||mat.name===water.materialName)){mat.transparent=water.transparent===true;mat.opacity=water.geometry==='vertical'?.82:.65;mat.depthWrite=false;mat.roughness=.18;mat.metalness=0;mat.envMap=waterSky;mat.envMapIntensity=.7;mat.side=THREE.DoubleSide;if(mat.normalMap){mat.normalMap=own(mat.normalMap.clone());mat.normalMap.wrapS=mat.normalMap.wrapT=THREE.RepeatWrapping;mat.normalMap.needsUpdate=true;placedWaterTextures.set(mat.normalMap,{speed:Number(water.flowSpeedMps)||0,vertical:water.geometry==='vertical'});}}
    if(mat.map){
     mat.map=own(mat.map.clone());mat.map.colorSpace=THREE.SRGBColorSpace;mat.map.needsUpdate=true;
     mat.map.anisotropy=Math.min(8,renderer.capabilities.getMaxAnisotropy());
     // Color texture is not a valid height map; r51 bump caused false relief.
    }
    byAsset.set(t.assetId,mat);
    return mat;
   });
   if(!Array.isArray(matsOriginal))child.material=child.material[0];
  });
 }
 if(compiled.lodModels?.[p.assetId]&&p.placementType!=='map_tile'){
  const levels=compiled.lodModels[p.assetId];
  const group=new THREE.Group();
  group.position.copy(obj.position);group.rotation.copy(obj.rotation);group.scale.copy(obj.scale);
  const variants={near:obj,mid:null,far:null};
  obj.position.set(0,0,0);obj.rotation.set(0,0,0);obj.scale.set(1,1,1);
  group.add(obj);sectorGroup.add(group);
  for(const level of ['mid','far']){
   try{
    const path=levels[level];
    const variant=(await loadModel(path)).scene.clone(true);
    variant.visible=false;group.add(variant);variants[level]=variant;
   }catch(error){errors.push('LOD '+p.assetId+' '+level+': '+error.message);}
  }
  distanceLod.push({group,variants,level:'near'});
 }else sectorGroup.add(obj);
 obj.updateMatrixWorld(true);
 // Existing ASSY child GLBs are rendered as independent parts at local offsets.
 if(Array.isArray(p.assemblyParts)&&p.assemblyParts.length){
  const assembly=new THREE.Group();const parent=obj.parent===sectorGroup?obj:obj.parent;assembly.position.copy(parent.position);assembly.rotation.copy(parent.rotation);assembly.scale.copy(parent.scale);sectorGroup.add(assembly);
  await Promise.all(p.assemblyParts.map(async part=>{try{
   if(!/^[A-Za-z0-9_./-]+\.glb$/.test(part.model)||part.model.includes('..'))throw Error('invalid assembly model');
   
   // Prevent duplicated furniture when the parent GLB already contains a named instance.
   // A merged parent mesh cannot be safely decomposed: keep the parent as authoritative.
   const names=[];obj.traverse(node=>{if(node.isMesh)names.push((node.name||'').toLowerCase())});
   const id=(part.assetId||'').toLowerCase();
   const alreadyIncluded=id&&names.some(name=>name.includes(id)||name.includes(id.replace(/_\d+$/,'')));
   if(alreadyIncluded)return;
   const child=(await loadModel(part.model)).scene.clone(true);
   child.position.fromArray(part.position);child.rotation.set(...part.rotation);child.scale.fromArray(part.scale);
   assembly.add(child);
  }catch(error){errors.push('ASSY '+p.assetId+'/'+part.assetId+': '+error.message)}}));
 }
if(p.placementType!=='map_tile'&&p.collision?.type!=='none'){sectorGroup.updateMatrixWorld(true);obj.traverse(mesh=>{if(!mesh.isMesh)return;const b=new THREE.Box3().setFromObject(mesh);if(!b.isEmpty())obstacles.push({minX:b.min.x,maxX:b.max.x,minY:b.min.y,maxY:b.max.y,minZ:b.min.z,maxZ:b.max.z,walkSurface:/floor|tread|step|landing|床|踏板|踊り場/i.test(mesh.name)&&b.max.y-b.min.y<=.4});});}}catch(e){errors.push(p.assetId+': '+e.message)}}));
 
 signal?.throwIfAborted();
 return {sectorGroup,terrainMeshes,obstacles,distanceLod,placedWaterTextures,errors,terrainDiagnostics,resources};
 }


// DEV2 preview publication checkpoint: 2026-12-28.

// Integration retry after sector regression repair.

// Retry integration after isolated approval fixture correction.

// Retry integration after release inventory gate correction.

// Retry integration after atlas regression signature update.
