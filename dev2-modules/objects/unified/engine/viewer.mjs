import materialMaster from '../../map-studio/materials.json';
import {buildObjectGraph,mapPreviewObjects} from '../../object-graph.mjs';
import {loadVerifiedApprovedObject} from '../../object-runtime-verified-loader.mjs';
import * as THREE from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import R from '@dimforge/rapier3d-compat';
import {createPhysics,materialClass} from './physics-core.mjs';
import {createAudio} from './audio-router.mjs';
import {createActionEngine} from '../../action-engine.mjs';
import {actionGuards} from '../../action-guards.mjs';
import {resolveActionTarget} from '../../action-targets.mjs';
import {createActionMotionAdapter} from '../../action-motion-adapter.mjs';
const $=id=>document.getElementById(id),scene=new THREE.Scene(),clock=new THREE.Clock();
const catalog={},registryRows=new Map();let runtimeRegistry=null,runtimeTransfer=null;let references=[],personActionMaster=null,combatEngine=null,actionSounds=null,currentDomain='',activePersonMotion='',partManifest=null,instanceRows=[];
function objectPath(p){return '../../'+p;}
async function loadRegistry(){
 const [r,t,am,ar]=await Promise.all([fetch('../../registry.json',{cache:'no-cache'}),fetch('../../asset-transfer.json',{cache:'no-cache'}),fetch('../../action-master.json',{cache:'no-store'}),fetch('../../action-rules.json')]);if(!r.ok||!t.ok||!am.ok||!ar.ok)throw Error('管理台帳の取得に失敗しました');
 const registry=await r.json();const transfer=await t.json();runtimeRegistry=registry;runtimeTransfer=transfer;references=transfer.files;
 const graph=buildObjectGraph(registry,transfer);
 if(graph.diagnostics.some(d=>d.code==='DUPLICATE_ID'))throw Error('オブジェクトID重複');personActionMaster=await am.json();combatEngine=createActionEngine({master:personActionMaster,rules:await ar.json(),guards:actionGuards,resolveTarget:resolveActionTarget,execute:createActionMotionAdapter(playMotion)});
 actionSounds=await fetch('../../action-sound-bindings.json').then(r=>r.ok?r.json():null).catch(()=>null);
 const mapModels=mapPreviewObjects(registry);
 for(const row of registry.items){registryRows.set(row.id,row);if(row.categoryId==='map_tile'){const model=mapModels.get(row.id)?.model;if(row.viewerEnabled&&model)catalog[row.id]=[row.domain,row.name,objectPath(model),row.viewerMaterialId||'STONE'];continue;}if(row.viewerEnabled&&(row.candidateModel||row.status==='approved')&&row.status!=='retired'){
   const resolved=graph.resolve(row.id,{allowCandidate:row.status!=='approved'});
   if(!resolved.ok)continue;
   const path=row.status==='approved'?row.activeModel:resolved.object.bindings.model.candidate;
   if(typeof path!=='string'||!/^(?:generated|unified\/engine\/candidates)\/[A-Za-z0-9_/-]+\.glb$/.test(path)||path.includes('..'))continue;
   catalog[row.id]=[row.domain,row.name,objectPath(path),resolved.object.bindings.material.viewerMaterialId||'WOOD_DARK_OAK'];
  }}
 if(!Object.keys(catalog).length)throw Error('有効な登録モデルなし');
}
const req=new URLSearchParams(location.search),selected=req.get('assetId');let renderer,camera,controls,sim,wrapper,mixer,audio,asset,entries,clip,serial=0,acc=0,frame=0,disposed=false,groundGrid,skeleton,fireGroup,activeAnimation=null;
const mats={WOOD:700,STONE:2300,METAL:7800,GLASS:2500,FABRIC:800};
let loading=false;const eventLog=[];
function log(e){eventLog.unshift(e);eventLog.splice(10);$('events').textContent=eventLog.map(x=>x.eventId+' '+(x.partId||'')+' '+(x.energyJ||0).toFixed(2)+' J').join('\n');audio?.play(e);}
function status(s){$('status').textContent=s;}
function assetChanged(){
 const id=$('asset').value;history.replaceState(null,'','?assetId='+id);load(id).catch(e=>status('読込失敗: '+e.message));
}
function cleanup(){
 activePersonMotion='';partManifest=null;instanceRows=[];currentDomain='';$('partDefinition').hidden=true;$('instances').hidden=true;$('instanceLink').hidden=true;$('refPanel').hidden=true;$('isolate').checked=false;
 sim?.dispose();sim=null;mixer?.stopAllAction();mixer=null;activeAnimation=null;
 if(skeleton){scene.remove(skeleton);skeleton.geometry.dispose();skeleton.material.dispose();skeleton=null;}
 if(wrapper){scene.remove(wrapper);wrapper.traverse(o=>{if(o.isMesh){o.geometry?.dispose();for(const m of [].concat(o.material||[]))m?.dispose();}});}
 for(const e of entries?.values()||[]){if(e.detached){scene.remove(e.detached);e.detached.traverse(o=>{if(o.isMesh){o.geometry?.dispose();for(const m of [].concat(o.material||[]))m?.dispose();}});}}
 entries=new Map();wrapper=null;if(fireGroup){scene.remove(fireGroup);fireGroup.traverse(o=>{o.geometry?.dispose();o.material?.dispose();});fireGroup=null;}
}
function getPose(mesh){
 mesh.updateWorldMatrix(true,true);if(!mesh.isMesh){const b=new THREE.Box3().setFromObject(mesh);return {position:b.getCenter(new THREE.Vector3()),rotation:new THREE.Quaternion(),half:b.getSize(new THREE.Vector3()).multiplyScalar(.5).max(new THREE.Vector3(.015,.015,.015))};}const g=mesh.geometry;g.computeBoundingBox();const bb=g.boundingBox,ctr=bb.getCenter(new THREE.Vector3()).applyMatrix4(mesh.matrixWorld),size=bb.getSize(new THREE.Vector3());
 const rot=new THREE.Quaternion(),scale=new THREE.Vector3(),pos=new THREE.Vector3();mesh.matrixWorld.decompose(pos,rot,scale);
 return {position:ctr,rotation:rot,half:size.multiply(scale).multiplyScalar(.5).max(new THREE.Vector3(.015,.015,.015))};
}
function getMaterial(mesh,fallback){if(!mesh.isMesh)return registryRows.get(mesh.userData.objectId)?.viewerMaterialId||fallback;const name=[].concat(mesh.material||[]).map(m=>m.name).join(' ');return /WOOD|STONE|METAL|IRON|GLASS|FABRIC|SKIN|BRASS|SLATE|GRASS|LEATHER/i.test(name)?name:fallback;}
function frameModel(root,domain,sim){
 const bbox=new THREE.Box3().setFromObject(root),center=bbox.getCenter(new THREE.Vector3()),span=Math.max(...bbox.getSize(new THREE.Vector3()).toArray(),.5);
 if(domain==='person'){camera.position.set(1.8,1.25,3.1);controls.target.set(0,.93,0);camera.near=.015;camera.far=80;}
 else{camera.position.copy(center).add(new THREE.Vector3(span*1.16,span*.72,span*1.35));camera.near=Math.max(.005,span/300);camera.far=Math.max(100,span*30);controls.target.copy(center);}
 camera.updateProjectionMatrix();controls.update();
}
function showReference(row){const ref=references.find(x=>x.role==='reference-primary'&&x.assetId===row.referenceAssetId);if(ref){$('refPanel').hidden=false;$('reference').src=objectPath(ref.path)+'?v='+ref.sha256;}}
function showPlacementLink(){const e=entries?.get($('part').value),id=e?.mesh?.userData?.objectId||e?.objectId;if(id&&catalog[id]){$('instanceLink').hidden=false;$('instanceLink').href='?assetId='+encodeURIComponent(id);$('instanceLink').textContent='配置オブジェクトを開く：'+registryRows.get(id)?.name;}else $('instanceLink').hidden=true;}
function updateCutaway(){
 if(currentDomain!=='building'||!wrapper)return;
 const cut=$('cutaway').checked,floor=$('floorView')?.value||'all';
 for(const e of entries.values()){
  const o=e.mesh,instance=o.userData?.objectId, n=o.name;
  if(e.detached)continue;
  let visible=true;
  if(cut&&!instance&&/^(roof|gable|chimney|west|east|north|south|upperWall|window|frontBelt|beam[12]|brace|cornerPost|door)/i.test(n))visible=false;
  if(floor!=='all'){const box=new THREE.Box3().setFromObject(o),ctr=box.getCenter(new THREE.Vector3());if(floor==='F1'&&ctr.y>2.75&&!/^step|stair/i.test(n))visible=false;if(floor==='F2'&&ctr.y<2.68&&!/^step|stair|floor2/i.test(n))visible=false;}
  o.visible=visible;
 }
}
function playMotion(name){
 if(!mixer||!clip)return false;
 const c=clip.find(x=>x.name===name);if(!c)return false;
 const cfg=personActionMaster?.actions?.find(x=>x.clipBinding===name);if(currentDomain==='person'&&!cfg)return false;const next=mixer.clipAction(c);if(activeAnimation&&activeAnimation!==next)activeAnimation.fadeOut(.13);
 next.reset();next.enabled=true;next.setEffectiveWeight(1);next.setLoop(cfg?.loop?THREE.LoopRepeat:THREE.LoopOnce,cfg?.loop?Infinity:1);next.clampWhenFinished=!cfg?.loop;next.fadeIn(.12).play();activeAnimation=next;
 $('clip').value=currentDomain==='person'?cfg.id:name;
 if(currentDomain==='person'){activePersonMotion=name;$('readout').textContent='戦闘モーション: '+(cfg?.label||name)+' / '+name;$('status').textContent='未承認の実モデル / 物理演算準備完了（人物モーション）';$('events').textContent='motion '+name+' / 骨格に結合';}
 else if(/open/i.test(name))audio?.play({eventId:'door_open',materialId:'WOOD',energyJ:1});
 return true;
}
async function runCombatMotion(name){if(currentDomain!=='person')return playMotion(name);const action=personActionMaster?.actions?.find(x=>x.id===name&&x.clipBinding);if(!action){status('共通アクション未登録: '+name);return false;}const result=await combatEngine.run({actionId:action.id,clip:action.clipBinding,target:{kind:'assembly',assemblyId:asset}},{instanceId:asset,objectInstance:{instanceId:asset,assemblyId:asset,domain:'person'},previewMode:true,requestedClip:action.clipBinding,registeredClips:clip.map(a=>a.name)});if(result.ok){const sound=actionSounds?.actions?.[action.id];if(sound?.soundId&&sound.event!=='foot_contact')audio?.playId(sound.soundId,'action_preview');}else status('モーション条件不成立: '+result.reason);return result.ok;}
async function load(id){
 if(!catalog[id])throw Error('有効な登録候補なし');const seq=++serial;loading=true;cleanup();status('GLB読込中');$('buttons').disabled=true;asset=id;const [domain,name,path,fallback]=catalog[id],row=registryRows.get(id);
 const root=new THREE.Group();let gltf;
 if(row.status==='approved'){
  const verified=await loadVerifiedApprovedObject({
   registry:runtimeRegistry,transfers:runtimeTransfer,objectId:id,
   baseUrl:new URL('../../',import.meta.url).href,
   parseGlb:bytes=>new Promise((resolve,reject)=>new GLTFLoader().parse(bytes,'',resolve,reject))
  });
  if(!verified.ok){
   const codes=verified.diagnostics?.map(d=>d.code)||[];
   if(codes.includes('NOT_APPROVED')||codes.includes('RUNTIME_OBJECT_NOT_APPROVED')){
    const detail=document.createElement('a');detail.href='../../viewer.html?objectId='+encodeURIComponent(id);
    detail.textContent='このGLBを個別3D品質確認ビューアで開く（実行ゲートは解除しません）';
    $('status').replaceChildren(document.createTextNode('未承認モデルは物理・アクション実行不可。個別3D品質確認を利用してください。 '),detail);
    const err=new Error('NOT_APPROVED: '+id+' — 個別3D品質確認が必要');err.previewOnly=true;throw err;
   }
   throw Error('承認済みモデルの実行ゲート拒否: '+JSON.stringify(verified.diagnostics));
  }
  gltf=verified.model;
 }else{
  // Candidate-only preview; never use this path for approved runtime.
  gltf=await new GLTFLoader().loadAsync(path);
 }
 if(seq!==serial)return;currentDomain=domain;wrapper=root;root.add(gltf.scene);scene.add(root);root.updateMatrixWorld(true);
 $('downloadModel').href=path;if(row.partDefinition){$('partDefinition').hidden=false;$('partDefinition').href=objectPath(row.partDefinition);}showReference(row);
 let meta=null;try{if(row.candidateMetadata){const mr=await fetch(objectPath(row.candidateMetadata));if(mr.ok)meta=await mr.json();}}catch{}if(seq!==serial)return;
 instanceRows=meta?.assembly?.instances||[];
 $('instanceList').replaceChildren(...instanceRows.map(i=>{const link=document.createElement('a');link.href='?assetId='+encodeURIComponent(i.objectId);link.textContent=i.floorId+' / '+i.roomId+' / '+(registryRows.get(i.objectId)?.name||i.objectId)+' ('+i.objectId+')';return link;}));$('instances').hidden=!instanceRows.length;
 $('physicalFields').hidden=domain==='person';$('buttons').hidden=domain==='person';$('combat').hidden=domain!=='person';$('isolateLabel').hidden=domain!=='person';$('floorViewLabel').hidden=domain!=='building';
 let models=[];const inInstance=o=>{for(let p=o.parent;p;p=p.parent)if(p.userData?.objectId)return true;return false;};
 root.traverse(o=>{if(o.isMesh){o.castShadow=true;o.receiveShadow=true;if(domain!=='building'||!inInstance(o))models.push(o);}if(domain==='building'&&o.userData?.objectId)models.push(o);});
 if(domain==='person'){
  root.updateMatrixWorld(true);const bound=new THREE.Box3().setFromObject(root);root.position.y=-bound.min.y;root.updateMatrixWorld(true);
  models.forEach((o,i)=>entries.set((o.userData.partId||o.name)+'#'+i,{mesh:o,materialId:getMaterial(o,fallback),detached:null}));
  $('part').replaceChildren(...[...entries].map(([id,e])=>new Option(e.mesh.userData.partId||e.mesh.name,id)));$('physicalFields').hidden=false;$('floor').parentElement.hidden=true;
  const available=personActionMaster.actions.filter(x=>x.clipBinding&&gltf.animations.some(c=>c.name===x.clipBinding));$('combat').replaceChildren(...available.map(x=>{const b=document.createElement('button');b.dataset.motion=x.id;b.textContent=x.label;return b;}));
  mixer=new THREE.AnimationMixer(gltf.scene);clip=gltf.animations;$('clip').replaceChildren(...available.map(a=>new Option(a.label,a.id)));$('animate').disabled=!available.length;
  skeleton=new THREE.SkeletonHelper(gltf.scene);skeleton.visible=false;scene.add(skeleton);$('skeleton').disabled=false;$('skeleton').checked=false;$('cutaway').disabled=true;$('cutaway').checked=false;
  const policy=personActionMaster.policy.personPreview; if(!policy)throw Error('人物品質ビューア動作ポリシー未登録');mixer.addEventListener('finished',e=>{if(e.action===activeAnimation&&policy.returnToAction)void runCombatMotion(policy.returnToAction);});loading=false;frameModel(root,domain,null);await runCombatMotion(policy.defaultAction);return;
 }
 $('floor').parentElement.hidden=false;
 if(models.length>256)throw Error('物理試験上限256部品を超過（室内家具はASSY単位）');
 const partSpec=[];for(const [i,m] of models.entries()){
  const pose=getPose(m),mid=getMaterial(m,fallback),pid=(m.name||'mesh')+'#'+i;
  let p={id:pid,center:pose.position,half:pose.half,rotation:pose.rotation,materialId:mid,massKg:Math.max(.04,pose.half.x*pose.half.y*pose.half.z*8*mats[materialClass(mid)]*.40)};
  if(domain==='map_tile'){const attr=m.geometry.attributes.position,vertices=[];for(let k=0;k<attr.count;k++){const a=new THREE.Vector3().fromBufferAttribute(attr,k).applyMatrix4(m.matrixWorld);vertices.push(a.x,a.y,a.z);}p.vertices=vertices;p.indices=m.geometry.index?Array.from(m.geometry.index.array):Array.from({length:attr.count},(_,j)=>j);}
  partSpec.push(p);entries.set(pid,{mesh:m,materialId:mid,detached:null});
 }
 if(id==='CHAIR_001'||id==='TABLE_001'){let mass=null;try{const r=await fetch(path.replace('candidate.glb','physics.json'));if(r.ok){const j=await r.json();if(Number.isFinite(j.massKg)&&j.massKg>0)mass=j.massKg;}}catch{}if(seq!==serial)return;if(mass){const sum=partSpec.reduce((n,p)=>n+p.massKg,0);for(const p of partSpec)p.massKg=p.massKg/sum*mass;}}
 sim=createPhysics(R,{id,domain,parts:partSpec,floor:$('floor').value,onEvent:log});
 root.position.copy(sim.base);root.updateMatrixWorld(true);frameModel(root,domain,sim);
 mixer=new THREE.AnimationMixer(gltf.scene);clip=gltf.animations;
 $('clip').replaceChildren(...clip.map(a=>new Option(a.name,a.name)));$('animate').disabled=!clip.length;$('part').replaceChildren(...partSpec.map(p=>new Option(p.id+(entries.get(p.id).mesh.userData.objectId?' / '+entries.get(p.id).mesh.userData.objectId:''),p.id)));
 $('skeleton').disabled=true;$('skeleton').checked=false;$('cutaway').disabled=domain!=='building';$('cutaway').checked=false;if($('floorView'))$('floorView').value='all';
 $('buttons').disabled=false;loading=false;status('未承認の実モデル / 物理演算準備完了');showPlacementLink();
 for(const b of document.querySelectorAll('[data-action]')){const act=b.dataset.action;b.disabled=domain==='map_tile'||(domain==='building'&&['lift','drop','drag','push','throw','strike'].includes(act));}
}
function detachVisuals(){if(!sim)return;for(const [id,p] of sim.pieces){const e=entries.get(id);if(!e||e.detached)continue;const g=new THREE.Group();scene.add(g);g.position.copy(p.body.translation());g.quaternion.copy(p.body.rotation());g.updateMatrixWorld(true);g.attach(e.mesh);e.detached=g;}}
function doAction(name){if(!sim||loading)return;let opt={};if(name==='break'){const partId=$('part').value,e=entries.get(partId);if(!e||e.detached)return;opt={partId,pose:getPose(e.mesh)};}if(name==='collapse'){opt.poses=Object.fromEntries([...entries].map(([id,e])=>[id,getPose(e.mesh)]));}
 if(sim.action(name,opt)){detachVisuals();status('実行: '+name);}else status('現在の状態・分類では実行できません');}
function render(){
 if(disposed)return;frame=requestAnimationFrame(render);let dt=Math.min(clock.getDelta(),.1);
 if(!loading)mixer?.update(dt);
 if(sim&&!loading){acc+=dt;while(acc>=1/60){sim.step();acc-=1/60;}wrapper.position.copy(sim.main.translation());wrapper.quaternion.copy(sim.main.rotation());wrapper.updateMatrixWorld(true);if(catalog[asset]?.[0]==='building'&&activeAnimation){wrapper.updateMatrixWorld(true);for(const [id,e] of entries)if(!e.detached)sim.syncStaticPart(id,getPose(e.mesh));}detachVisuals();
 for(const [id,p] of sim.pieces){const e=entries.get(id);if(e?.detached){e.detached.position.copy(p.body.translation());e.detached.quaternion.copy(p.body.rotation());}}
 if(sim.heat>0){for(const e of entries.values())if(['WOOD','FABRIC'].includes(materialClass(e.materialId)))e.mesh.traverse(o=>{if(o.isMesh)for(const m of [].concat(o.material||[])){if(m?.color){m.userData.startColor??=m.color.clone();m.color.copy(m.userData.startColor).lerp(new THREE.Color(0x211511),sim.heat*.95);}}});}
 if(sim.burning){if(!fireGroup){fireGroup=new THREE.Group();const geo=new THREE.SphereGeometry(.08,6,5);for(let i=0;i<18;i++){let flame=new THREE.Mesh(geo,new THREE.MeshBasicMaterial({color:i%2?0xff7a19:0xffd14d,transparent:true,opacity:.65}));fireGroup.add(flame);}scene.add(fireGroup);}const t=performance.now()/1000,base=sim.main.translation();fireGroup.position.copy(base);fireGroup.children.forEach((f,i)=>{let v=(t*.72+i/18)%1;f.position.set(Math.sin(i*9.8+t)*.24,v*.9+.25,Math.cos(i*7.1)*.24);f.scale.setScalar((1-v)*1.4+.2);});}else if(fireGroup){scene.remove(fireGroup);fireGroup=null;}
 $('readout').textContent='位置 '+[sim.main.translation().x,sim.main.translation().y,sim.main.translation().z].map(v=>v.toFixed(2)).join(', ')+' m / 質量 '+sim.main.mass().toFixed(2)+' kg / 分離 '+sim.pieces.size+' / 燃焼 '+Math.round(sim.heat*100)+'%';
 }
 controls.update();renderer.render(scene,camera);
}
async function init(){
 await loadRegistry();
 $('asset').replaceChildren(new Option('対象モデルを選択してください',''),...Object.entries(catalog).map(([id,x])=>new Option(x[1],id)));
 if(selected){
  if(catalog[selected])$('asset').value=selected;
  else {
   const known=registryRows.get(selected);
   $('asset').add(new Option((known?.name||selected)+'（3Dモデル未登録）',selected));
   $('asset').value=selected;
   status('対象 '+selected+' は3Dモデル未登録です。別オブジェクトには切り替えません。');
  }
 }
 await R.init();
 renderer=new THREE.WebGLRenderer({antialias:true,alpha:false,powerPreference:'high-performance'});renderer.setPixelRatio(Math.min(devicePixelRatio,1.6));renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFSoftShadowMap;renderer.outputColorSpace=THREE.SRGBColorSpace;renderer.setClearColor(0x1b2430);$('viewport').append(renderer.domElement);camera=new THREE.PerspectiveCamera(43,1,.01,100);controls=new OrbitControls(camera,renderer.domElement);controls.enableDamping=true;
 function size(){let w=$('viewport').clientWidth,h=$('viewport').clientHeight;renderer.setSize(w,h);camera.aspect=w/h;camera.updateProjectionMatrix();}new ResizeObserver(size).observe($('viewport'));size();
 scene.add(new THREE.HemisphereLight(0xecefff,0x59626b,2.2));const sun=new THREE.DirectionalLight(0xffe8d1,3);sun.position.set(4,9,5);sun.castShadow=true;sun.shadow.mapSize.set(1024,1024);scene.add(sun);
 const floor=new THREE.Mesh(new THREE.PlaneGeometry(80,80),new THREE.MeshStandardMaterial({color:0x59616a,roughness:.9}));floor.rotation.x=-Math.PI/2;floor.receiveShadow=true;scene.add(floor);groundGrid=new THREE.GridHelper(80,80,0x89949d,0x737e85);groundGrid.position.y=.002;scene.add(groundGrid);
 // Already-registered DEV2 CC0 audio paths, not legacy runtime imports.
 try{const base=new URL('../../../audio/',location.href),res=await fetch(new URL('assets/audio-assets.json',base));if(!res.ok)throw Error('音源台帳なし');audio=createAudio(await res.json(),{base,notify:s=>$('audioStatus').textContent=s});}catch(e){$('audioStatus').textContent=e.message;}
 $('sound').onclick=async()=>{if(!audio)return;await audio.enable();audio.play({eventId:'impact',materialId:'WOOD_DARK_OAK',energyJ:4});};
 const materialSelect=document.createElement('select');materialSelect.replaceChildren(new Option('部品材質変更',''),...materialMaster.materials.map(m=>new Option(m.name,m.id)));$('part').after(materialSelect);materialSelect.onchange=()=>{const id=$('part').value,mid=materialSelect.value,m=materialMaster.materials.find(m=>m.id===mid),e=entries.get(id);if(!m||!e||!sim?.setPartMaterial(id,mid))return;e.materialId=mid;const root=e.detached||e.mesh;root.traverse(o=>{if(!o.isMesh)return;const apply=old=>{const n=old.clone();n.color?.set(m.color);n.roughness=m.roughness;n.metalness=m.metalness;n.userData={...n.userData,startColor:undefined};return n;};o.material=Array.isArray(o.material)?o.material.map(apply):apply(o.material);});materialSelect.value='';};
 const applyFloor=()=>{const id=$('floor').value;const {color,roughness,metalness}=materialMaster.materials.find(m=>m.id===id)||materialMaster.materials[0];floor.material.color.set(color);floor.material.roughness=roughness;floor.material.metalness=metalness;sim?.setFloor(id);};applyFloor();
 $('asset').onchange=assetChanged;$('reset').onclick=assetChanged;$('floor').onchange=applyFloor;
 $('buttons').addEventListener('click',e=>{if(e.target.dataset.action)doAction(e.target.dataset.action);});
 $('skeleton').onchange=()=>{if(skeleton)skeleton.visible=$('skeleton').checked;};$('cutaway').onchange=updateCutaway;$('floorView').onchange=updateCutaway;
 $('part').onchange=()=>{showPlacementLink();if(currentDomain==='person'&&$('isolate').checked)for(const [id,e] of entries)e.mesh.visible=id===$('part').value;};
 $('isolate').onchange=()=>{if(currentDomain==='person')for(const [id,e] of entries)e.mesh.visible=!$('isolate').checked||id===$('part').value;};
 $('animate').onclick=()=>runCombatMotion($('clip').value);$('combat').addEventListener('click',e=>{if(e.target.dataset.motion)runCombatMotion(e.target.dataset.motion);});
 if(catalog[$('asset').value])await load($('asset').value);else status(selected?'3Dモデル未登録: '+selected:'3Dモデルを選択してください');render();
}
window.addEventListener('pagehide',()=>{disposed=true;cancelAnimationFrame(frame);cleanup();audio?.dispose();renderer?.dispose();});
init().catch(e=>{if(!e.previewOnly)status('初期化失敗: '+e.message);$('buttons').disabled=true;});

