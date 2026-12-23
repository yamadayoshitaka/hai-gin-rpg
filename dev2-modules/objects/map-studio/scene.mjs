import * as THREE from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {groundAt,moveWalker} from './walk.mjs';
import {compileMap} from './compile.mjs';
import {createTerrainTextures} from './terrain-textures.mjs';
import {loadCandidateTerrainTextures} from './terrain-candidate-loader.mjs';
import {advanceWorld,worldConditions,formatWorldTime} from './environment.mjs';
import {stepTerrainEffects} from './terrain-physics.mjs';
import {movementHeading,gaitPose,locomotionAction,bindLocomotionClips,transitionLocomotion} from './avatar-motion.mjs';
import actionMaster from '../action-master.json';
import {advanceVertical} from './gravity.mjs';
export const MAP_VIEWER_BUILD_ID='shared-walk-20261224-r53';
export async function showMap(container,map,tiles,assets){return showCompiled(container,{...compileMap(map,tiles,assets),testAvatarModel:map.testAvatarModel,surfaceRequirements:map.surfaceRequirements});}
export async function showCompiled(container,compiled){
 const map={width:compiled.width,height:compiled.height,cellSizeM:compiled.cellSizeM,cells:compiled.walkCells.map(c=>({height:c.height,effect:c.effect||'normal',tile:c.tile||c.shape+':'+c.walkable}))};
 const tiles=new Map(compiled.walkCells.flatMap(c=>[[c.shape+':'+c.walkable,c],...(c.tile?[[c.tile,c]]:[])]));
 const scene=new THREE.Scene();scene.background=new THREE.Color(0x91b4d1);scene.fog=new THREE.FogExp2(0x91b4d1,.0018);
 // Shared mobile-friendly environment presets; materials are not duplicated.
 let world=worldConditions(compiled.world||{minutes:720,season:'summer',weather:'clear',baseTemperatureC:20});
 const environment={season:world.season,weather:world.weather,time:world.isNight?'night':'day'};
 const environmentPresets={
  spring:{ground:0xa6b98c},summer:{ground:0xffffff},autumn:{ground:0xc7aa87},winter:{ground:0xc5d7e7}
 };
 const applyEnvironment=()=>{
  const season=environmentPresets[environment.season]||environmentPresets.summer;
  scene.background=new THREE.Color(environment.weather==='rain'?0x657c90:environment.weather==='storm'?0x3b4b60:environment.time==='night'?0x18283e:0x91b4d1);
  const intensity=environment.time==='night'?.35:environment.weather==='storm'?.55:environment.weather==='rain'?.75:1;
  sun.intensity=2*intensity;
  ambient.intensity=2*(environment.time==='night'?.35:1);
  for(const mesh of terrainMeshes){mesh.material.color.copy(mesh.userData.baseColor).multiply(new THREE.Color(season.ground));mesh.material.needsUpdate=true;}
 };
 const terrainMeshes=[];

 const renderer=new THREE.WebGLRenderer({antialias:true});renderer.setPixelRatio(Math.min(devicePixelRatio,1.5));renderer.outputColorSpace=THREE.SRGBColorSpace;renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.12;container.replaceChildren(renderer.domElement);
 const camera=new THREE.PerspectiveCamera(55,1,.1,500),controls=new OrbitControls(camera,renderer.domElement);
 const w=map.width*map.cellSizeM,d=map.height*map.cellSizeM;camera.position.set(w*.9,Math.max(w,d)*.8,d*1.1);controls.target.set(w/2,0,d/2);controls.update();
 const ambient=new THREE.HemisphereLight(0xffffff,0x62634a,1.35);scene.add(ambient);const sun=new THREE.DirectionalLight(0xffffff,2.2);sun.position.set(30,60,20);scene.add(sun);
 const terrainTextures=createTerrainTextures(THREE);
 // Shared GPU texture UV animation: water flows without per-cell meshes or texture regeneration.
 const animatedWaterTextures=['water'].map(id=>terrainTextures.get(id)).filter(Boolean);
 const animatedWaterfallTextures=['waterfall'].map(id=>terrainTextures.get(id)).filter(Boolean);
 let waterFrameAccumulator=0;
 const placedWaterTextures=new Map();
 // Shared low-resolution sky reflection, no per-frame reflection render pass.
 const waterSkyPixels=new Uint8Array(64*32*4);
 for(let y=0;y<32;y++)for(let x=0;x<64;x++){const h=Math.sin(Math.PI*y/31),i=(y*64+x)*4;waterSkyPixels[i]=Math.round(65+110*h);waterSkyPixels[i+1]=Math.round(100+100*h);waterSkyPixels[i+2]=Math.round(145+85*h);waterSkyPixels[i+3]=255;}
 const waterSky=new THREE.DataTexture(waterSkyPixels,64,32,THREE.RGBAFormat);
 waterSky.mapping=THREE.EquirectangularReflectionMapping;waterSky.colorSpace=THREE.SRGBColorSpace;waterSky.needsUpdate=true;

 // Reuse one GPU material per terrain class. No per-cell material allocation.
 const terrainMaterialCache=new Map();
 // Temporarily remove the old visible 3D map while preserving source data, viewer controls and collision metadata.
 const renderLegacyTerrain=false;
 for(const g of (renderLegacyTerrain?compiled.terrain:[])){
  const geo=new THREE.BufferGeometry();geo.setAttribute('position',new THREE.Float32BufferAttribute(g.vertices,3));geo.setIndex(g.indices);if(Array.isArray(g.normals)&&g.normals.length===g.vertices.length)geo.setAttribute('normal',new THREE.Float32BufferAttribute(g.normals,3));else geo.computeVertexNormals();
  const uv=[],colors=[],vertical=['cliff','boundary','waterfall','rock-detail'].includes(g.id);
  const normals=geo.getAttribute('normal');
  for(let i=0;i<g.vertices.length;i+=3){
   const x=g.vertices[i],y=g.vertices[i+1],z=g.vertices[i+2],n=i/3;
   // Continuous world-space UVs prevent texture resets at map-chip edges.
   uv.push((vertical?z:x)/2,(vertical?y:z)/2);
   // Subtle low-frequency variation reduces repeated texture grid appearance.
   // The function depends only on world coordinates, so shared edges agree.
   const variation=.92+.08*Math.sin(x*.17+Math.sin(z*.11))*Math.cos(z*.19-x*.07);
   const slope=Math.max(0,1-Math.abs(normals.getY(n)));
   const shade=Math.max(.69,Math.min(1.06,variation*(1-slope*.16)));
   colors.push(shade,shade,shade);
  }
  const authoredUvs=Array.isArray(g.uvs)&&g.uvs.length===g.vertices.length/3*2&&!vertical?g.uvs:uv;
  geo.setAttribute('uv',new THREE.Float32BufferAttribute(authoredUvs,2));
  geo.setAttribute('color',new THREE.Float32BufferAttribute(colors,3));
  const terrainMaterialId=g.materialId||null;
  const key=g.id+'|'+(terrainMaterialId||'')+'|'+(g.color||'');
  let material=terrainMaterialCache.get(key);
  if(!material){
   const mapTexture=terrainTextures.get(g.id);
   const roughnessByMaterial={TERRAIN_GRASS:.98,TERRAIN_SOIL:1,TERRAIN_SAND:1,TERRAIN_SNOW:.94,TERRAIN_WATER:.08,STONE:.9};
   const normalTexture=terrainTextures.get(g.id+':normal')||null;
   material=new THREE.MeshStandardMaterial({color:mapTexture?0xffffff:g.color,map:mapTexture||null,normalMap:normalTexture,normalScale:new THREE.Vector2(.45,.45),roughness:roughnessByMaterial[terrainMaterialId]??.92,metalness:0,vertexColors:true,transparent:['water','water-foam'].includes(g.id),opacity:g.id==='water'?.68:g.id==='water-foam'?.72:1,depthWrite:!['water','water-foam'].includes(g.id),side:vertical?THREE.DoubleSide:THREE.FrontSide});
   material.userData.materialId=terrainMaterialId;terrainMaterialCache.set(key,material);
  }
  const mesh=new THREE.Mesh(geo,material);mesh.userData.baseColor=new THREE.Color(terrainTextures.has(g.id)?0xffffff:g.color);terrainMeshes.push(mesh);scene.add(mesh);
 }
 // Candidate textures are loaded only after explicit per-tile approval; never block first frame.
 let candidateDisposed=false;
 const candidateTextures=new Map();
 void loadCandidateTerrainTextures(THREE).then(loaded=>{
  if(candidateDisposed){for(const t of new Set(loaded.values()))t.dispose();return;}
  for(const [id,texture] of loaded){candidateTextures.set(id,texture);if(id==='water')animatedWaterTextures.push(texture);if(id==='waterfall')animatedWaterfallTextures.push(texture);for(const [key,material] of terrainMaterialCache){if(key.startsWith(id+'|')){material.map=texture;material.needsUpdate=true;dirty=true;}}}
 }).catch(error=>console.warn('Terrain candidate fallback:',error));
 // Lightweight temporary swordsman for traversal testing; no character GLB is modified.
 const swordsman=new THREE.Group();swordsman.visible=false;
 const armor=new THREE.MeshStandardMaterial({color:0x687f96,metalness:.5,roughness:.48});
 const cloth=new THREE.MeshStandardMaterial({color:0x253b57,roughness:.85});
 const skin=new THREE.MeshStandardMaterial({color:0xd7b295,roughness:.9});
 const steel=new THREE.MeshStandardMaterial({color:0xbecbd4,metalness:.8,roughness:.28});
 const part=(geometry,material,x,y,z)=>{const o=new THREE.Mesh(geometry,material);o.position.set(x,y,z);swordsman.add(o);return o;};
 part(new THREE.CylinderGeometry(.22,.27,.7,8),armor,0,1.15,0);
 part(new THREE.SphereGeometry(.16,8,6),skin,0,1.65,0);
 part(new THREE.ConeGeometry(.21,.28,8),armor,0,1.87,0);
 const leftLeg=part(new THREE.BoxGeometry(.13,.66,.15),cloth,-.13,.43,0);
 const rightLeg=part(new THREE.BoxGeometry(.13,.66,.15),cloth,.13,.43,0);
 const leftArm=part(new THREE.BoxGeometry(.12,.62,.13),armor,-.32,1.17,0);
 const rightArm=part(new THREE.BoxGeometry(.12,.62,.13),armor,.32,1.17,0);
 const blade=part(new THREE.BoxGeometry(.065,.8,.045),steel,.42,.83,.1);
 part(new THREE.BoxGeometry(.25,.05,.1),steel,.42,.45,.1);
 scene.add(swordsman);
 const loader=new GLTFLoader(),cache=new Map(),errors=[],obstacles=[];
 let selectedAvatar=null,avatarMixer=null,avatarIdleAction=null,avatarWalkAction=null,avatarCurrentAction=null;
 if(typeof compiled.testAvatarModel==='string'&&/^[A-Za-z0-9_./-]+\.glb$/.test(compiled.testAvatarModel)&&!compiled.testAvatarModel.includes('..')){
  try{
   const gltf=await loader.loadAsync(new URL('../'+compiled.testAvatarModel,location.href).href);
   const avatar=gltf.scene;
   const bounds=new THREE.Box3().setFromObject(avatar);
   const height=bounds.max.y-bounds.min.y;
   if(!Number.isFinite(height)||height<.01)throw Error('人物の寸法を取得できません');
   avatar.scale.multiplyScalar(1.8/height);
   avatar.updateMatrixWorld(true);
   const scaled=new THREE.Box3().setFromObject(avatar);
   avatar.position.y-=scaled.min.y;
   swordsman.add(avatar);selectedAvatar=avatar;
   for(const child of [...swordsman.children])if(child!==avatar)child.visible=false;
   if(gltf.animations?.length){avatarMixer=new THREE.AnimationMixer(avatar);const clips=gltf.animations;const bindings=bindLocomotionClips(clips,actionMaster,compiled.avatarMotionBindings||{});avatarIdleAction=bindings.idle?avatarMixer.clipAction(bindings.idle):null;avatarWalkAction=bindings.walk?avatarMixer.clipAction(bindings.walk):null;avatarCurrentAction=avatarIdleAction||avatarWalkAction||avatarMixer.clipAction(clips[0]);avatarCurrentAction.play();if(avatarCurrentAction===avatarWalkAction&&!avatarIdleAction)avatarCurrentAction.paused=true;}
  }catch(e){errors.push('操作人物GLB: '+e.message);}
 }

 const correctedTileMaterials=new Map();
 // r52: disable per-cell UV rotation. It made the existing grass atlas visibly striped.
 const tileSurfaceMaterials=new Map();
 const placedTileCells=new Set();
 const tileCellKey=(x,z)=>x+':'+z;
 await Promise.all(compiled.instances.map(async p=>{try{const model=compiled.models[p.assetId];if(!cache.has(p.assetId))cache.set(p.assetId,loader.loadAsync(new URL('../'+model,location.href).href));const gltf=await cache.get(p.assetId),obj=gltf.scene.clone(true),t=p;obj.position.set(...t.position);obj.rotation.y=t.rotationY;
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
 if(t.placementType==='map_tile'){
  // Preserve approved GLB artwork; correct excessive darkening without replacing texture assets.
  obj.traverse(child=>{
   if(!child.isMesh)return;
   // Preserve the approved GLB's original UVs.
   const matsOriginal=child.material;const mats=Array.isArray(matsOriginal)?matsOriginal:[matsOriginal];
   child.material=mats.map(source=>{
    if(!source)return source;
    if(correctedTileMaterials.has(source))return correctedTileMaterials.get(source);
    const mat=source.clone();
    if(mat.color)mat.color.setRGB(1,1,1);
    if('metalness' in mat)mat.metalness=0;
    if('roughness' in mat)mat.roughness=Math.max(.82,mat.roughness||0);
    const water=compiled.surfaceRequirements?.[t.assetId];
    if(water?.surfaceType==='water'&&water.runtimeEnabled===true){mat.transparent=water.transparent===true;mat.opacity=water.geometry==='vertical'?.82:.65;mat.depthWrite=false;mat.roughness=.18;mat.metalness=0;mat.envMap=waterSky;mat.envMapIntensity=.7;mat.side=THREE.DoubleSide;if(mat.normalMap){mat.normalMap=mat.normalMap.clone();mat.normalMap.wrapS=mat.normalMap.wrapT=THREE.RepeatWrapping;mat.normalMap.needsUpdate=true;placedWaterTextures.set(mat.normalMap,{speed:Number(water.flowSpeedMps)||0,vertical:water.geometry==='vertical'});}}
    if(mat.map){
     mat.map.colorSpace=THREE.SRGBColorSpace;
     mat.map.anisotropy=Math.min(8,renderer.capabilities.getMaxAnisotropy());
     // Color texture is not a valid height map; r51 bump caused false relief.
    }
    correctedTileMaterials.set(source,mat);
    return mat;
   });
   if(!tileSurfaceMaterials.has(t.assetId)){
    const candidate=Array.isArray(child.material)?child.material[0]:child.material;
    if(candidate?.map)tileSurfaceMaterials.set(t.assetId,candidate);
   }
   if(!Array.isArray(matsOriginal))child.material=child.material[0];
  });
 }
 if(t.placementType==='map_tile'){
  const gx=Math.floor(t.position[0]/map.cellSizeM),gz=Math.floor(t.position[2]/map.cellSizeM);
  placedTileCells.add(tileCellKey(gx,gz));
 }
 scene.add(obj);obj.updateMatrixWorld(true);
 // Existing ASSY child GLBs are rendered as independent parts at local offsets.
 if(Array.isArray(p.assemblyParts)&&p.assemblyParts.length){
  const assembly=new THREE.Group();assembly.position.copy(obj.position);assembly.rotation.y=obj.rotation.y;assembly.scale.copy(obj.scale);scene.add(assembly);
  await Promise.all(p.assemblyParts.map(async part=>{try{
   if(!/^[A-Za-z0-9_./-]+\.glb$/.test(part.model)||part.model.includes('..'))throw Error('invalid assembly model');
   if(!cache.has(part.model))cache.set(part.model,loader.loadAsync(new URL('../'+part.model,location.href).href));
   // Prevent duplicated furniture when the parent GLB already contains a named instance.
   // A merged parent mesh cannot be safely decomposed: keep the parent as authoritative.
   const names=[];obj.traverse(node=>{if(node.isMesh)names.push((node.name||'').toLowerCase())});
   const id=(part.assetId||'').toLowerCase();
   const alreadyIncluded=id&&names.some(name=>name.includes(id)||name.includes(id.replace(/_\d+$/,'')));
   if(alreadyIncluded)return;
   const child=(await cache.get(part.model)).scene.clone(true);
   child.position.fromArray(part.position);child.rotation.set(...part.rotation);child.scale.fromArray(part.scale);
   assembly.add(child);
  }catch(error){errors.push('ASSY '+p.assetId+'/'+part.assetId+': '+error.message)}}));
 }
if(p.placementType!=='map_tile')obj.traverse(mesh=>{if(!mesh.isMesh)return;const b=new THREE.Box3().setFromObject(mesh);if(!b.isEmpty())obstacles.push({minX:b.min.x,maxX:b.max.x,minY:b.min.y,maxY:b.max.y,minZ:b.min.z,maxZ:b.max.z,walkSurface:/floor|tread|step|landing|床|踏板|踊り場/i.test(mesh.name)&&b.max.y-b.min.y<=.4});});}catch(e){errors.push(p.assetId+': '+e.message)}}));
 // A missing registered tile must never expose the sky beneath the walk grid.
 // Backfill only cells with no tile instance, using a loaded registered surface material.
 // Keep the 2D walk-cell heights authoritative and do not add a second asset registry.
 const fallbackMaterial=tileSurfaceMaterials.get('MAP_TILE_SEAMLESS_GRASS')||
  [...tileSurfaceMaterials.values()][0]||new THREE.MeshStandardMaterial({color:0x647b53,roughness:1});
 const backfillGeometry=new THREE.PlaneGeometry(map.cellSizeM,map.cellSizeM);
 backfillGeometry.rotateX(-Math.PI/2);
 // Ground under every registered chip also closes subpixel seams at fitted GLB edges.
 // The 2D height grid remains authoritative; these are only visual supports.
 const backfillCells=[];
 const cliffSupports=[];
 const cliffCellKeys=new Set(compiled.instances.filter(p=>p.placementType==='map_tile'&&/CLIFF|WATERFALL/.test(p.assetId||'')).map(p=>tileCellKey(Math.floor(p.position[0]/map.cellSizeM),Math.floor(p.position[2]/map.cellSizeM))));
 for(let z=0;z<map.height;z++)for(let x=0;x<map.width;x++){
  const y=Number(map.cells[z*map.width+x]?.height)||0;
  backfillCells.push({x,z,y});
  if(cliffCellKeys.has(tileCellKey(x,z))){
   const neighbors=[[x-1,z],[x+1,z],[x,z-1],[x,z+1]].filter(([nx,nz])=>nx>=0&&nz>=0&&nx<map.width&&nz<map.height);
   const low=Math.min(y,...neighbors.map(([nx,nz])=>Number(map.cells[nz*map.width+nx]?.height)||0));
   if(y-low>.1)cliffSupports.push({x,z,top:y-.05,bottom:low-.12});
  }
 }
 if(backfillCells.length){
  const backing=new THREE.InstancedMesh(backfillGeometry,fallbackMaterial,backfillCells.length);
  const matrix=new THREE.Matrix4();
  backfillCells.forEach((c,i)=>{matrix.makeTranslation((c.x+.5)*map.cellSizeM,c.y-.035,(c.z+.5)*map.cellSizeM);backing.setMatrixAt(i,matrix);});
  backing.instanceMatrix.needsUpdate=true;backing.frustumCulled=false;
  scene.add(backing);
 }
 if(cliffSupports.length){
  const supportGeometry=new THREE.BoxGeometry(map.cellSizeM*.995,1,map.cellSizeM*.995);
  const supportMaterial=tileSurfaceMaterials.get('MAP_TILE_SEAMLESS_ROCK')||fallbackMaterial;
  const supports=new THREE.InstancedMesh(supportGeometry,supportMaterial,cliffSupports.length);
  const transform=new THREE.Matrix4(),scale=new THREE.Matrix4(),translate=new THREE.Matrix4();
  cliffSupports.forEach((c,i)=>{
   const depth=c.top-c.bottom;
   scale.makeScale(1,depth,1);
   translate.makeTranslation((c.x+.5)*map.cellSizeM,(c.top+c.bottom)/2,(c.z+.5)*map.cellSizeM);
   transform.multiplyMatrices(translate,scale);
   supports.setMatrixAt(i,transform);
  });
  supports.instanceMatrix.needsUpdate=true;supports.frustumCulled=false;
  scene.add(supports);
 }
 applyEnvironment();
  const panel=document.createElement('div');panel.style.cssText='display:flex;gap:6px;flex-wrap:wrap;align-items:center;padding:6px 10px;background:#1d3040';container.before(panel);let walker=null,heading=0,held=null,last=performance.now(),gaitElapsed=0;const toggle=document.createElement('button');toggle.textContent='歩行試験';panel.append(toggle);const versionTag=document.createElement('small');versionTag.textContent='3D操作 '+MAP_VIEWER_BUILD_ID+(selectedAvatar?' / 人物GLB読込成功':compiled.testAvatarModel?' / 人物GLB失敗・代替剣士':' / テスト剣士');versionTag.setAttribute('role','status');panel.append(versionTag);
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


 const stick=document.createElement('div');stick.setAttribute('aria-label','360度移動スティック');stick.style.cssText='position:absolute;left:16px;bottom:calc(18px + env(safe-area-inset-bottom, 0px));z-index:20;width:112px;height:112px;border-radius:50%;border:2px solid #8198aa;background:radial-gradient(circle,#384c5f,#18232b);touch-action:none;user-select:none;flex:none';const knob=document.createElement('div');knob.style.cssText='position:absolute;width:44px;height:44px;left:34px;top:34px;border-radius:50%;background:linear-gradient(135deg,#d5e5f2,#6688a6);box-shadow:0 2px 8px #0009;pointer-events:none';stick.append(knob);container.style.position='relative';container.append(stick);let stickPointer=null,stickMoveYaw=0;const resetStick=()=>{held=null;if(window.DEV2_MAP_SHARED_WALK)window.DEV2_MAP_ACTION_AXES={x:0,z:0};stickPointer=null;knob.style.transform='translate(0px,0px)'};stick.onpointerdown=e=>{if(stickPointer!==null)return;stickPointer=e.pointerId;stickMoveYaw=followYaw;stick.setPointerCapture(e.pointerId);updateStick(e)};function updateStick(e){if(e.pointerId!==stickPointer)return;const r=stick.getBoundingClientRect(),dx=e.clientX-(r.left+r.width/2),dy=e.clientY-(r.top+r.height/2),length=Math.hypot(dx,dy),scale=Math.min(1,42/(length||1));const deadzone=7;const magnitude=Math.min(1,Math.max(0,(length-deadzone)/(42-deadzone)));const x=length>deadzone?dx/length*magnitude:0,z=length>deadzone?dy/length*magnitude:0;held=magnitude>0?[x,z]:null;knob.style.transform='translate('+dx*scale+'px,'+dy*scale+'px)'}stick.onpointermove=updateStick;stick.onpointerup=stick.onpointercancel=stick.onlostpointercapture=e=>{if(e.pointerId===stickPointer)resetStick()};const onWindowBlur=()=>resetStick();const onVisibilityChange=()=>{if(document.hidden)resetStick()};window.addEventListener('blur',onWindowBlur);document.addEventListener('visibilitychange',onVisibilityChange);

 toggle.onclick=()=>{if(walker){walker=null;eyeMode=false;eyeButton.textContent='目線視点へ';swordsman.visible=false;controls.enabled=true;toggle.textContent='歩行試験';camera.position.set(w*.9,Math.max(w,d)*.8,d*1.1);controls.target.set(w/2,0,d/2);controls.update();dirty=true;return;}const spawnOrder=Array.from({length:map.width*map.height},(_,index)=>({i:index%map.width,j:Math.floor(index/map.width)})).sort((a,b)=>Math.hypot(a.i-map.width/2,a.j-map.height/2)-Math.hypot(b.i-map.width/2,b.j-map.height/2));for(const {i,j} of spawnOrder){if(walker)break;const x=(i+.5)*map.cellSizeM,z=(j+.5)*map.cellSizeM,y=groundAt(map,tiles,x,z);if(y!==null&&!obstacles.some(o=>x>o.minX-.25&&x<o.maxX+.25&&z>o.minZ-.25&&z<o.maxZ+.25))walker={x,y,z}}if(walker){walker.vy=0;walker.grounded=true;swordsman.visible=!eyeMode;swordsman.position.set(walker.x,walker.y,walker.z);followYaw=0;followPitch=0;followCamera(true);controls.enabled=false;toggle.textContent='俯瞰に戻る';dirty=true;}else{toggle.textContent='歩行可能な地形なし';}};
 // Right-side touch drag rotates the follow camera without stealing the left joystick.
 let followYaw=0,followPitch=0,followDistance=3.8,dragPointer=null,dragX=0,dragY=0;
 const cameraPointers=new Map();let pinchDistance=null;
 const onCameraDown=e=>{if(!walker||e.clientX<renderer.domElement.getBoundingClientRect().left+120)return;
 cameraPointers.set(e.pointerId,{x:e.clientX,y:e.clientY});renderer.domElement.setPointerCapture(e.pointerId);
 if(cameraPointers.size===1){dragPointer=e.pointerId;dragX=e.clientX;dragY=e.clientY;}
 if(cameraPointers.size===2){const [a,b]=[...cameraPointers.values()];pinchDistance=Math.hypot(a.x-b.x,a.y-b.y);dragPointer=null;}
 };
 const onCameraMove=e=>{if(!cameraPointers.has(e.pointerId))return;
 cameraPointers.set(e.pointerId,{x:e.clientX,y:e.clientY});
 if(cameraPointers.size===2){const [a,b]=[...cameraPointers.values()],next=Math.hypot(a.x-b.x,a.y-b.y);if(pinchDistance!==null&&next>1){followDistance=Math.max(2.8,Math.min(11,followDistance*pinchDistance/next));dirty=true;}pinchDistance=next;return;}
 if(e.pointerId!==dragPointer)return;followYaw-=(e.clientX-dragX)*.009;followPitch=Math.max(-.85,Math.min(1.15,followPitch+(e.clientY-dragY)*.006));dragX=e.clientX;dragY=e.clientY;dirty=true;};
 const onCameraUp=e=>{cameraPointers.delete(e.pointerId);pinchDistance=null;dragPointer=null;if(cameraPointers.size===1){const [id,p]=cameraPointers.entries().next().value;dragPointer=id;dragX=p.x;dragY=p.y;}};
 renderer.domElement.style.touchAction='none';
 renderer.domElement.addEventListener('pointerdown',onCameraDown);
 renderer.domElement.addEventListener('pointermove',onCameraMove);
 renderer.domElement.addEventListener('pointerup',onCameraUp);
 renderer.domElement.addEventListener('pointercancel',onCameraUp);
 renderer.domElement.addEventListener('lostpointercapture',onCameraUp);
 const onCameraWheel=e=>{if(!walker)return;e.preventDefault();followDistance=Math.max(2.8,Math.min(11,followDistance+Math.sign(e.deltaY)*.65));dirty=true;};
 renderer.domElement.addEventListener('wheel',onCameraWheel,{passive:false});
 let eyeMode=false;
 const eyeButton=document.createElement('button');eyeButton.textContent='目線視点へ';eyeButton.setAttribute('aria-label','目線視点と三人称を切り替え');eyeButton.style.cssText='position:absolute;right:12px;bottom:70px;z-index:21;padding:9px 12px;border-radius:9px;background:#243746ee;color:white;border:1px solid #90a7b8;font:14px system-ui';
 eyeButton.onclick=()=>{if(!walker)return;eyeMode=!eyeMode;eyeButton.textContent=eyeMode?'三人称へ戻る':'目線視点へ';swordsman.visible=!eyeMode;followPitch=0;dirty=true;};container.append(eyeButton);
 const cameraReset=document.createElement('button');cameraReset.textContent='視点を正面へ';cameraReset.setAttribute('aria-label','視点カメラを初期方向に戻す');cameraReset.style.cssText='position:absolute;right:12px;bottom:18px;z-index:21;padding:9px 12px;border-radius:9px;background:#243746dd;color:white;border:1px solid #90a7b8;font:14px system-ui';
 cameraReset.onclick=()=>{if(walker){followYaw=heading+Math.PI;followPitch=0;followDistance=3.8;dirty=true;}else{camera.position.set(w*.9,Math.max(w,d)*.8,d*1.1);controls.target.set(w/2,0,d/2);controls.update();dirty=true;}};
 container.append(cameraReset);
 const avatarEyeHeight=()=>{if(!selectedAvatar)return 1.65;const bounds=new THREE.Box3().setFromObject(selectedAvatar);const height=bounds.max.y-bounds.min.y;return Number.isFinite(height)&&height>.5&&height<5?Math.max(1,Math.min(2.5,height*.87)):1.65;};
 const cameraRay=new THREE.Raycaster(),cameraMeshes=[];
 scene.traverse(o=>{if(o.isMesh&&o!==swordsman&&!swordsman.getObjectById(o.id)&&o.geometry?.attributes?.position)cameraMeshes.push(o);});
 const followCamera=(instant=false)=>{
  if(!walker)return;
  const eye=avatarEyeHeight(),focus=new THREE.Vector3(walker.x,walker.y+eye,walker.z);
  const forward=new THREE.Vector3(-Math.sin(followYaw)*Math.cos(followPitch),-Math.sin(followPitch),-Math.cos(followYaw)*Math.cos(followPitch));
  if(eyeMode){if(instant)camera.position.copy(focus);else camera.position.lerp(focus,1-Math.exp(-16*dtFollow));camera.lookAt(focus.clone().addScaledVector(forward,12));return;}
  const offset=new THREE.Vector3(-forward.x*followDistance,Math.max(.18,-forward.y*followDistance+.35),-forward.z*followDistance);
  let target=focus.clone().add(offset);
  const ray=target.clone().sub(focus),length=ray.length();cameraRay.set(focus,ray.normalize());cameraRay.far=length;
  const hits=cameraRay.intersectObjects(cameraMeshes,false).filter(hit=>hit.distance>.15);
  if(hits.length)target=focus.clone().addScaledVector(ray,Math.max(.25,hits[0].distance-.22));
  if(instant)camera.position.copy(target);else camera.position.lerp(target,1-Math.exp(-12*dtFollow));
  camera.lookAt(focus);
 };
 let dtFollow=.016;
 const resize=()=>{const w=Math.max(1,container.clientWidth),h=Math.max(1,container.clientHeight);renderer.setSize(w,h);camera.aspect=w/h;camera.updateProjectionMatrix()};const observer=new ResizeObserver(resize);observer.observe(container);resize();let dirty=true;controls.addEventListener('change',()=>{dirty=true});observer.disconnect();const resizeObserver=new ResizeObserver(()=>{resize();dirty=true});resizeObserver.observe(container);renderer.setAnimationLoop(()=>{const now=performance.now(),dt=Math.min(.05,(now-last)/1000);last=now;
 waterFrameAccumulator+=dt;
 if(waterFrameAccumulator>=1/24){const flow=compiled.waterFlow||{dx:0,dz:0};for(const texture of animatedWaterTextures){texture.offset.x=(texture.offset.x+waterFrameAccumulator*flow.dx*.12)%1;texture.offset.y=(texture.offset.y+waterFrameAccumulator*flow.dz*.12)%1;}for(const texture of animatedWaterfallTextures){texture.offset.y=(texture.offset.y-waterFrameAccumulator*.18)%1;}for(const [texture,water] of placedWaterTextures){const axis=water.vertical?'x':'y';texture.offset[axis]=(texture.offset[axis]-waterFrameAccumulator*water.speed/4)%1;}if(placedWaterTextures.size)dirty=true;waterFrameAccumulator=0;if(flow.dx||flow.dz||animatedWaterfallTextures.length)dirty=true;}

 if(clockRunning){clockAccumulator+=dt;if(clockAccumulator>=1){world=worldConditions(advanceWorld(world,clockAccumulator));stepTerrainEffects(map,{temperatureC:world.temperatureC,rain:world.isRaining,seconds:clockAccumulator});clockAccumulator=0;environment.time=world.isNight?'night':'day';environment.season=world.season;environment.weather=world.weather;timeSelect.value=environment.time;applyEnvironment();syncClock();dirty=true;}}
 if(walker){const beforeX=walker.x,beforeZ=walker.z;
 const routedAxes=window.DEV2_MAP_SHARED_WALK?window.DEV2_MAP_ACTION_AXES:null;const movementAxes=window.DEV2_MAP_SHARED_WALK?(routedAxes&&Number.isFinite(routedAxes.x)&&Number.isFinite(routedAxes.z)&&Math.hypot(routedAxes.x,routedAxes.z)<=1.001&&Math.hypot(routedAxes.x,routedAxes.z)>0?[routedAxes.x,routedAxes.z]:null):held;
 if(movementAxes){const [x,z]=movementAxes;const configured=Number(window.DEV2_MAP_WALK_SPEED);const speedLimit=Number.isFinite(configured)?Math.max(3,Math.min(12,configured)):7;walker=moveWalker(map,tiles,obstacles,walker,(x*Math.cos(stickMoveYaw)+z*Math.sin(stickMoveYaw))*dt*speedLimit,(z*Math.cos(stickMoveYaw)-x*Math.sin(stickMoveYaw))*dt*speedLimit);}
 const floor=groundAt(map,tiles,walker.x,walker.z);if(floor!==null&&floor<walker.y-.01){walker=advanceVertical(walker,floor,dt);}else if(floor!==null){walker.y=floor;walker.vy=0;walker.grounded=true;}
 const dx=walker.x-beforeX,dz=walker.z-beforeZ,speed=Math.hypot(dx,dz)/Math.max(.001,dt);
 heading=movementHeading(dx,dz,heading);
 // Keep the camera behind the character when its movement heading changes.
 // Manual orbit remains available; movement gradually returns to follow mode.
 if(speed>.08){const desiredYaw=Math.atan2(-dx,-dz);const delta=Math.atan2(Math.sin(desiredYaw-followYaw),Math.cos(desiredYaw-followYaw));followYaw+=delta*(1-Math.exp(-12*dt));}

 if(speed>.01)gaitElapsed+=dt;const pose=gaitPose(gaitElapsed,speed);if(avatarMixer){const action=locomotionAction(speed,actionMaster);const moving=action.id!=='idle';const next=moving?(avatarWalkAction||avatarIdleAction):(avatarIdleAction||avatarWalkAction);if(next&&next!==avatarCurrentAction){if(avatarCurrentAction)avatarCurrentAction.paused=false;next.paused=false;avatarCurrentAction=transitionLocomotion(avatarCurrentAction,next);}if(avatarCurrentAction){avatarCurrentAction.paused=!moving&&!avatarIdleAction;avatarCurrentAction.setEffectiveTimeScale(moving?Math.max(.6,Math.min(1.8,speed/4)):1);}avatarMixer.update(dt);}
 leftLeg.rotation.x=pose.leftLeg;rightLeg.rotation.x=pose.rightLeg;leftArm.rotation.x=pose.leftArm;rightArm.rotation.x=pose.rightArm;
 swordsman.position.y=walker.y+pose.bob;swordsman.position.x=walker.x;swordsman.position.z=walker.z;swordsman.rotation.y=heading;dtFollow=dt;followCamera();}else controls.update();if(walker||dirty){renderer.render(scene,camera);dirty=false}});
 return {errors,dispose(){candidateDisposed=true;for(const t of new Set(candidateTextures.values()))t.dispose();renderer.setAnimationLoop(null);resizeObserver.disconnect();window.removeEventListener('blur',onWindowBlur);document.removeEventListener('visibilitychange',onVisibilityChange);if(window.DEV2_MAP_SHARED_WALK)window.DEV2_MAP_ACTION_AXES={x:0,z:0};panel.remove();stick.remove();controls.dispose();const geometries=new Set(),materials=new Set(),textures=new Set();scene.traverse(o=>{if(o.geometry)geometries.add(o.geometry);for(const m of [].concat(o.material||[])){materials.add(m);for(const v of Object.values(m))if(v?.isTexture)textures.add(v)}});textures.forEach(t=>t.dispose());materials.forEach(m=>m.dispose());geometries.forEach(g=>g.dispose());for(const texture of terrainTextures.values())texture.dispose();renderer.dispose();container.replaceChildren();}};
}
