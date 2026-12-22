import * as THREE from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import R from '@dimforge/rapier3d-compat/rapier.es.js';
import {createPhysics,materialClass} from './physics-core.mjs';
import {createAudio} from './audio-router.mjs';
const $=id=>document.getElementById(id),scene=new THREE.Scene(),clock=new THREE.Clock();
const catalog={
 CHAIR_001:['object','椅子','../../generated/CHAIR_001/candidate.glb','WOOD_DARK_OAK'],
 TABLE_001:['object','テーブル','../../generated/TABLE_001/candidate.glb','WOOD_DARK_OAK'],
 CHANDELIER_002:['object','シャンデリア','../../generated/CHANDELIER_002/candidate.glb','WOOD_DARK_OAK'],
 BUILDING_DETAILED_001:['building','2階建て民家（内装・改良）','./candidates/BUILDING_DETAILED_001/candidate.glb','STONE_GREY_DRAFT'],
 BUILDING_CANDIDATE_001:['building','建築物（旧試作）','../examples/BUILDING_CANDIDATE_001/candidate.glb','STONE_GREY_DRAFT'],
 MAP_TILE_CANDIDATE_001:['map_tile','高低差マップ','../examples/MAP_TILE_CANDIDATE_001/candidate.glb','GRASS_DRAFT'],
 PERSON_RIGGED_HULL_001:['person','軍師（68骨・原画外形）','./candidates/PERSON_RIGGED_HULL_001/candidate.glb','FABRIC_BLACK_DRAFT'],
 PERSON_CANDIDATE_001:['person','人物（旧試作）','../examples/PERSON_CANDIDATE_001/candidate.glb','FABRIC_BLACK_DRAFT']
};
const req=new URLSearchParams(location.search),selected=req.get('assetId');let renderer,camera,controls,sim,wrapper,mixer,audio,asset,entries,clip,serial=0,acc=0,frame=0,disposed=false,groundGrid,skeleton,fireGroup,activeAnimation=null;
const mats={WOOD:700,STONE:2300,METAL:7800,GLASS:2500,FABRIC:800};
let loading=false;const eventLog=[];
function log(e){eventLog.unshift(e);eventLog.splice(10);$('events').textContent=eventLog.map(x=>x.eventId+' '+(x.partId||'')+' '+(x.energyJ||0).toFixed(2)+' J').join('\n');audio?.play(e);}
function status(s){$('status').textContent=s;}
function assetChanged(){
 const id=$('asset').value;history.replaceState(null,'','?assetId='+id);load(id).catch(e=>status('読込失敗: '+e.message));
}
function cleanup(){
 sim?.dispose();sim=null;mixer?.stopAllAction();mixer=null;activeAnimation=null;
 if(skeleton){scene.remove(skeleton);skeleton.geometry.dispose();skeleton.material.dispose();skeleton=null;}
 if(wrapper){scene.remove(wrapper);wrapper.traverse(o=>{if(o.isMesh){o.geometry?.dispose();for(const m of [].concat(o.material||[]))m?.dispose();}});}
 for(const e of entries?.values()||[]){if(e.detached){scene.remove(e.detached);e.detached.traverse(o=>{if(o.isMesh){o.geometry?.dispose();for(const m of [].concat(o.material||[]))m?.dispose();}});}}
 entries=new Map();wrapper=null;if(fireGroup){scene.remove(fireGroup);fireGroup.traverse(o=>{o.geometry?.dispose();o.material?.dispose();});fireGroup=null;}
}
function getPose(mesh){
 mesh.updateWorldMatrix(true,false);const g=mesh.geometry;g.computeBoundingBox();const bb=g.boundingBox,ctr=bb.getCenter(new THREE.Vector3()).applyMatrix4(mesh.matrixWorld),size=bb.getSize(new THREE.Vector3());
 const rot=new THREE.Quaternion(),scale=new THREE.Vector3(),pos=new THREE.Vector3();mesh.matrixWorld.decompose(pos,rot,scale);
 return {position:ctr,rotation:rot,half:size.multiply(scale).multiplyScalar(.5).max(new THREE.Vector3(.015,.015,.015))};
}
function getMaterial(mesh,fallback){const name=[].concat(mesh.material||[]).map(m=>m.name).join(' ');return /WOOD|STONE|METAL|IRON|GLASS|FABRIC|SKIN|BRASS|SLATE|GRASS|LEATHER/i.test(name)?name:fallback;}
async function load(id){
 if(!catalog[id])throw Error('未登録候補');const seq=++serial;loading=true;cleanup();status('GLB読込中');$('buttons').disabled=true;asset=id;const [domain,name,path,fallback]=catalog[id];$('assetName').textContent=name;
 const root=new THREE.Group(),gltf=await new GLTFLoader().loadAsync(path);if(seq!==serial)return;
 wrapper=root;root.add(gltf.scene);scene.add(root);root.updateMatrixWorld(true);
 let models=[];root.traverse(o=>{if(o.isMesh)models.push(o);});
 if(models.length>256)throw Error('物理試験上限256部品を超過');
 const partSpec=[];for(const [i,m] of models.entries()){
  const pose=getPose(m),mid=getMaterial(m,fallback),pid=(m.name||'mesh')+'#'+i;
  let p={id:pid,center:pose.position,half:pose.half,rotation:pose.rotation,materialId:mid,massKg:Math.max(.04,pose.half.x*pose.half.y*pose.half.z*8*mats[materialClass(mid)]*.40)};
  if(domain==='map_tile'){const attr=m.geometry.attributes.position,vertices=[];for(let k=0;k<attr.count;k++){const a=new THREE.Vector3().fromBufferAttribute(attr,k).applyMatrix4(m.matrixWorld);vertices.push(a.x,a.y,a.z);}p.vertices=vertices;p.indices=m.geometry.index?Array.from(m.geometry.index.array):Array.from({length:attr.count},(_,j)=>j);}
  if(domain==='person')p.massKg=Math.max(.01,p.massKg);partSpec.push(p);entries.set(pid,{mesh:m,materialId:mid,detached:null});m.castShadow=true;m.receiveShadow=true;
 }
 if(domain==='person'||id==='CHAIR_001'||id==='TABLE_001'){let mass=domain==='person'?68:null;if(!mass){try{const r=await fetch(path.replace('candidate.glb','physics.json'));if(r.ok){const j=await r.json();if(Number.isFinite(j.massKg)&&j.massKg>0)mass=j.massKg;}}catch{}}if(seq!==serial)return;if(mass){const sum=partSpec.reduce((n,p)=>n+p.massKg,0);for(const p of partSpec)p.massKg=p.massKg/sum*mass;}}
 sim=createPhysics(R,{id,domain,parts:partSpec,floor:$('floor').value,onEvent:log});
 root.position.copy(sim.base);root.updateMatrixWorld(true);
 const bbox=new THREE.Box3().setFromObject(root),center=bbox.getCenter(new THREE.Vector3()),span=Math.max(...bbox.getSize(new THREE.Vector3()).toArray(),.5);
 camera.position.copy(center).add(new THREE.Vector3(span*1.65,span*.95,span*1.9));camera.near=Math.max(.005,span/300);camera.far=Math.max(100,span*30);camera.updateProjectionMatrix();controls.target.copy(center);controls.update();
 // Model animations remain independent from the rigid-body root.
 mixer=new THREE.AnimationMixer(gltf.scene);clip=gltf.animations;
 $('clip').replaceChildren(...clip.map(a=>new Option(a.name,a.name)));$('animate').disabled=!clip.length;$('part').replaceChildren(...partSpec.map(p=>new Option(p.id,p.id)));
 $('skeleton').disabled=domain!=='person';$('skeleton').checked=false;$('cutaway').disabled=domain!=='building';$('cutaway').checked=false;
 if(domain==='person'){skeleton=new THREE.SkeletonHelper(gltf.scene);skeleton.visible=false;scene.add(skeleton);}
 $('buttons').disabled=false;loading=false;status('未承認の実モデル / 物理演算準備完了');
 for(const b of document.querySelectorAll('[data-action]')){const a=b.dataset.action;b.disabled=domain==='map_tile'||(domain==='building'&&['lift','drop','drag','push','throw','strike'].includes(a))||(domain==='person'&&['break','collapse','burn'].includes(a));}
}
function detachVisuals(){if(!sim)return;for(const [id,p] of sim.pieces){const e=entries.get(id);if(!e||e.detached)continue;const g=new THREE.Group();scene.add(g);g.position.copy(p.body.translation());g.quaternion.copy(p.body.rotation());g.updateMatrixWorld(true);g.attach(e.mesh);e.detached=g;}}
function doAction(name){if(!sim||loading)return;let opt={};if(name==='break'){const partId=$('part').value,e=entries.get(partId);if(!e||e.detached)return;opt={partId,pose:getPose(e.mesh)};}if(name==='collapse'){opt.poses=Object.fromEntries([...entries].map(([id,e])=>[id,getPose(e.mesh)]));}
 if(sim.action(name,opt)){detachVisuals();status('実行: '+name);}else status('現在の状態・分類では実行できません');}
function render(){
 if(disposed)return;frame=requestAnimationFrame(render);let dt=Math.min(clock.getDelta(),.1);
 if(sim&&!loading){acc+=dt;while(acc>=1/60){sim.step();acc-=1/60;}wrapper.position.copy(sim.main.translation());wrapper.quaternion.copy(sim.main.rotation());wrapper.updateMatrixWorld(true);mixer?.update(dt);if(catalog[asset]?.[0]==='building'&&activeAnimation){wrapper.updateMatrixWorld(true);for(const [id,e] of entries)if(!e.detached)sim.syncStaticPart(id,getPose(e.mesh));}detachVisuals();
 for(const [id,p] of sim.pieces){const e=entries.get(id);if(e?.detached){e.detached.position.copy(p.body.translation());e.detached.quaternion.copy(p.body.rotation());}}
 if(sim.heat>0){for(const e of entries.values())if(['WOOD','FABRIC'].includes(materialClass(e.materialId)))for(const m of [].concat(e.mesh.material||[])){if(m.color){m.userData.startColor??=m.color.clone();m.color.copy(m.userData.startColor).lerp(new THREE.Color(0x211511),sim.heat*.95);}}}
 if(sim.burning){if(!fireGroup){fireGroup=new THREE.Group();const geo=new THREE.SphereGeometry(.08,6,5);for(let i=0;i<18;i++){let flame=new THREE.Mesh(geo,new THREE.MeshBasicMaterial({color:i%2?0xff7a19:0xffd14d,transparent:true,opacity:.65}));fireGroup.add(flame);}scene.add(fireGroup);}const t=performance.now()/1000,base=sim.main.translation();fireGroup.position.copy(base);fireGroup.children.forEach((f,i)=>{let v=(t*.72+i/18)%1;f.position.set(Math.sin(i*9.8+t)*.24,v*.9+.25,Math.cos(i*7.1)*.24);f.scale.setScalar((1-v)*1.4+.2);});}else if(fireGroup){scene.remove(fireGroup);fireGroup=null;}
 $('readout').textContent='位置 '+[sim.main.translation().x,sim.main.translation().y,sim.main.translation().z].map(v=>v.toFixed(2)).join(', ')+' m / 質量 '+sim.main.mass().toFixed(2)+' kg / 分離 '+sim.pieces.size+' / 燃焼 '+Math.round(sim.heat*100)+'%';
 }
 controls.update();renderer.render(scene,camera);
}
async function init(){
 $('asset').replaceChildren(...Object.entries(catalog).map(([id,x])=>new Option(x[1],id)));if(catalog[selected])$('asset').value=selected;
 await R.init();
 renderer=new THREE.WebGLRenderer({antialias:true,alpha:false,powerPreference:'high-performance'});renderer.setPixelRatio(Math.min(devicePixelRatio,1.6));renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFSoftShadowMap;renderer.outputColorSpace=THREE.SRGBColorSpace;renderer.setClearColor(0x1b2430);$('viewport').append(renderer.domElement);camera=new THREE.PerspectiveCamera(43,1,.01,100);controls=new OrbitControls(camera,renderer.domElement);controls.enableDamping=true;
 function size(){let w=$('viewport').clientWidth,h=$('viewport').clientHeight;renderer.setSize(w,h);camera.aspect=w/h;camera.updateProjectionMatrix();}new ResizeObserver(size).observe($('viewport'));size();
 scene.add(new THREE.HemisphereLight(0xecefff,0x59626b,2.2));const sun=new THREE.DirectionalLight(0xffe8d1,3);sun.position.set(4,9,5);sun.castShadow=true;sun.shadow.mapSize.set(1024,1024);scene.add(sun);
 const floor=new THREE.Mesh(new THREE.PlaneGeometry(80,80),new THREE.MeshStandardMaterial({color:0x59616a,roughness:.9}));floor.rotation.x=-Math.PI/2;floor.receiveShadow=true;scene.add(floor);groundGrid=new THREE.GridHelper(80,80,0x89949d,0x737e85);groundGrid.position.y=.002;scene.add(groundGrid);
 // Already-registered DEV2 CC0 audio paths, not legacy runtime imports.
 try{const base=new URL('../../../audio/',location.href),res=await fetch(new URL('assets/audio-assets.json',base));if(!res.ok)throw Error('音源台帳なし');audio=createAudio(await res.json(),{base,notify:s=>$('audioStatus').textContent=s});}catch(e){$('audioStatus').textContent=e.message;}
 $('sound').onclick=async()=>{if(!audio)return;await audio.enable();audio.play({eventId:'impact',materialId:'WOOD_DARK_OAK',energyJ:4});};
 $('asset').onchange=assetChanged;$('reset').onclick=assetChanged;$('floor').onchange=()=>sim?.setFloor($('floor').value);
 $('buttons').addEventListener('click',e=>{if(e.target.dataset.action)doAction(e.target.dataset.action);});
 $('skeleton').onchange=()=>{if(skeleton)skeleton.visible=$('skeleton').checked;};$('cutaway').onchange=()=>{for(const e of entries.values())if(/roof|gable|chimney|frontWall|upperWall|window|south|frontBelt|beam[12]|brace|cornerPost/i.test(e.mesh.name))e.mesh.visible=!$('cutaway').checked;};
 $('animate').onclick=()=>{if(!mixer)return;mixer.stopAllAction();const a=clip.find(x=>x.name===$('clip').value);if(!a)return;activeAnimation=mixer.clipAction(a);activeAnimation.setLoop(THREE.LoopOnce,1);activeAnimation.clampWhenFinished=true;activeAnimation.reset().play();if(/open/i.test(a.name))audio?.play({eventId:'door_open',materialId:'WOOD',energyJ:1});};
 await load($('asset').value);render();
}
window.addEventListener('pagehide',()=>{disposed=true;cancelAnimationFrame(frame);cleanup();audio?.dispose();renderer?.dispose();});
init().catch(e=>{status('初期化失敗: '+e.message);$('buttons').disabled=true;});
