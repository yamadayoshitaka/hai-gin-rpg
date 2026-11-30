import * as T from 'three';
import {GLTFExporter} from 'three/addons/exporters/GLTFExporter.js';
import {crossSection,FACE_CUT} from './body-demographic-rig-v3.js';
import {INDEPENDENT_HAIR_CATALOG} from './independent-hair-library-v1.js';
import {measureBaldHeadSurface,buildIndependentHairMesh} from './independent-hair-mesh-v1.js';

// Portrait-guided P2: preserve commander master bytes; differentiate derived facial anatomy.
// Portrait angles are oblique; values are authored sculpt estimates, not metric measurements.
export const ACTION_REGISTRATION_REVISION='cast-action-790';
export const PORTRAIT_FACE_REVISION='p3-hair-788';
// Never silently fall back to a generated head for these six people.
export const HERO_MASTER_CAST=Object.freeze({
 'commander-female':{sex:'female',label:'女性主人公',reference:'assets/story/characters/commander/female-master.webp',identity:true},
 'commander-male':{sex:'male',label:'男性主人公',identity:true},
 lucia:{hairCandidate:4,sex:'female',label:'リュシア',reference:'assets/story/characters/lucia/master.webp',jaw:-.13,cheek:-.0026,nose:.0027,noseWidth:-.16,mouth:-.09,chin:-.0026,age:.10,eyeOpen:-.14,eyeTilt:.13,brow:-.0014,temple:-.035,hair:0xc5c2bf},
 iris:{hairCandidate:3,sex:'female',label:'イリス',reference:'assets/story-cinema/cast/iris.webp',jaw:-.045,cheek:.0038,nose:-.0018,noseWidth:-.08,mouth:-.045,chin:.0032,age:0,eyeOpen:.035,eyeTilt:-.045,brow:.0014,temple:.025,hair:0xd1c1a9},
 shion:{hairCandidate:10,sex:'male',label:'シオン',reference:'assets/story-cinema/cast/shion.webp',jaw:-.13,cheek:-.0034,nose:.0026,noseWidth:-.13,mouth:-.035,chin:-.0023,age:0,eyeOpen:-.16,eyeTilt:.12,brow:-.0026,temple:-.025,hair:0x29282b},
 garan:{hairCandidate:7,sex:'male',label:'ガラン',reference:'assets/story-cinema/cast/garan.webp',jaw:.14,cheek:-.0042,nose:.0048,noseWidth:.18,mouth:.075,chin:-.0032,age:.90,eyeOpen:-.16,eyeTilt:-.065,brow:-.0030,temple:.025,hair:0xbab5aa}
});
const DB='hai-gin-viewer-masters-v782';
function database(name,store){return new Promise((ok,no)=>{const r=indexedDB.open(name,1);r.onupgradeneeded=()=>{if(!r.result.objectStoreNames.contains(store))r.result.createObjectStore(store,{keyPath:'id'})};r.onsuccess=()=>ok(r.result);r.onerror=()=>no(r.error)})}
async function transaction(name,store,mode,fn){const db=await database(name,store);try{return await new Promise((ok,no)=>{const t=db.transaction(store,mode),r=fn(t.objectStore(store));t.oncomplete=()=>ok(r.result);t.onerror=t.onabort=()=>no(t.error||Error('master storage unavailable'))})}finally{db.close()}}
const validRecord=r=>r?.blob instanceof Blob&&r.blob.size>20;
export async function masterRecord(sex){
 if(!['female','male'].includes(sex))throw Error('invalid master sex');
 const fixed=await transaction(DB,'masters','readonly',s=>s.get(sex));
 return validRecord(fixed)?fixed:null;
}
function meshName(o){return [o.name,o.parent?.name,o.geometry?.name,...[].concat(o.material||[]).map(m=>m.name)].join(' ')}
function isHair(o){return o.isMesh&&/HAIR|sublocks|wig/i.test(meshName(o))&&!/eyebrow|eyelash|brow_fiber|lash_fiber/i.test(meshName(o))}
function dispose(root){const geo=new Set(),mat=new Set(),tex=new Set();root?.traverse(o=>{if(o.isMesh){geo.add(o.geometry);for(const m of [].concat(o.material||[])){mat.add(m);for(const v of Object.values(m))if(v?.isTexture)tex.add(v)}}});for(const t of tex)t.dispose();for(const g of geo)g?.dispose();for(const m of mat)m.dispose()}
function inventory(scene){
 const skinRoot=scene.getObjectByName('R8_SKIN');if(!skinRoot)throw Error('R8_SKIN首接続対応の主人公GLBが必要です');
 let skin=null,best=-1;skinRoot.traverse(o=>{if(!o.isMesh||!o.geometry.attributes.position)return;try{const s=crossSection(o.geometry,FACE_CUT);if(s.n>best){best=s.n;skin=o}}catch{}});
 if(!skin)throw Error('首断面を持つ親モデルが必要です');
 const hair=[],morph=new Set();let tris=0,meshes=0;scene.traverse(o=>{if(!o.isMesh)return;meshes++;Object.keys(o.morphTargetDictionary||{}).forEach(n=>morph.add(n));if(isHair(o)&&o.visible){hair.push(o);tris+=(o.geometry.index?.count||o.geometry.attributes.position.count)/3}});
 if(!hair.length||tris<100)throw Error('髪付きの親GLBを登録してください（スキンヘッド不可）');
 if(![...morph].some(n=>/joy|smile/i.test(n))||![...morph].some(n=>/viseme[_ -]?a|vowela|jawopen|mouthopen/i.test(n)))throw Error('表情・口パク対応の親GLBが必要です');
 return {skin,hair,report:{meshes,hairMeshes:hair.length,hairTriangles:tris,morphs:[...morph],skinVertices:skin.geometry.attributes.position.count}};
}
async function parseMaster(loader,record){if(!validRecord(record))throw Error('親モデル未登録');const g=await loader.parseAsync(await record.blob.arrayBuffer(),record.base||'');try{return {g,...inventory(g.scene)}}catch(e){dispose(g.scene);throw e}}
export async function registerMaster(loader,sex,record){
 if(!['female','male'].includes(sex))throw Error('invalid master sex');
 const {g,report}=await parseMaster(loader,record);dispose(g.scene);
 const data={id:sex,sex,name:record.name,blob:record.blob,base:record.base||'',revision:crypto.randomUUID(),source:record.provisionalMale?'male-candidate-unapproved':'viewer-selected',sourceModelId:record.sourceModelId||null,sourceHairStyle:record.sourceHairStyle||'original',report};
 await transaction(DB,'masters','readwrite',s=>s.put(data));return data;
}
const V=(x=0,y=0,z=0)=>new T.Vector3(x,y,z),bell=(x,c,w)=>Math.exp(-.5*((x-c)/w)**2),smooth=(a,b,x)=>T.MathUtils.smoothstep(x,a,b);
// Continuous face-space field; apply to facial skin, eyes, lashes, brows and
// oral components, including each morph endpoint. Fade to zero at scalp/neck.
export function portraitWarp(v,d){
 const x=v.x,y=v.y,z=v.z,ax=Math.abs(x);
 const guard=smooth(-.060,-.035,y)*(1-smooth(.059,.078,ax))*smooth(.025,.075,z)*(1-smooth(.111,.137,y));
 const jaw=bell(y,-.018,.028)*smooth(.018,.045,ax),cheek=bell(ax,.046,.018)*bell(y,.031,.026),nose=bell(x,0,.015)*bell(y,.043,.022),mouth=bell(y,.006,.015)*bell(ax,.018,.018),chin=bell(x,0,.030)*bell(y,-.028,.018);
 const age=d.age||0,jowl=bell(ax,.041,.016)*bell(y,-.005,.024),fold=bell(ax,.018+(.045-y)*.40,.0048)*bell(y,.021,.019);
 const orbit=bell(ax,.035,.020)*bell(y,.073,.017),brow=bell(ax,.036,.024)*bell(y,.098,.013),temple=bell(ax,.060,.021)*bell(y,.085,.030);
 const noseWidth=bell(ax,.013,.012)*bell(y,.032,.018);
 return V(x+guard*(x*(d.jaw*jaw+d.mouth*mouth+(d.noseWidth||0)*noseWidth+(d.temple||0)*temple)+Math.tanh(x/.008)*age*.002*jowl),
 y+guard*(d.chin*chin-age*.004*jowl+(d.eyeOpen||0)*(y-.073)*orbit+(d.eyeTilt||0)*(ax-.035)*orbit+(d.brow||0)*brow),
 z+guard*(d.cheek*cheek+d.nose*nose+age*(.002*jowl-.0014*fold)-age*.0015*orbit));
}
// Keep rigid eyeballs/iris anatomically spherical. Eyelids and lashes retain
// the continuous deformation, but eyeball surfaces are not stretched.
function isEyeGlobe(o){const n=[o.name,o.geometry?.name,...[].concat(o.material||[]).map(m=>m.name)].join(' ');return /sclera|eyeball|eye_globe|iris|pupil|cornea/i.test(n)&&!/eyelid|eye_lid|lash|brow/i.test(n)}
function applyWarp(mesh,skinSpace,d){
 const old=mesh.geometry,g=old.clone();mesh.geometry=g;const p=g.attributes.position;
 if(!p||p.itemSize!==3)throw Error('invalid facial vertex attribute');
 const world=skinSpace.clone().multiply(mesh.matrixWorld),inv=world.clone().invert();
 const base=Float32Array.from(p.array),morph=g.morphAttributes.position||[],rel=g.morphTargetsRelative,orig=morph.map(a=>Float32Array.from(a.array));
 const normal=g.attributes.normal,morphNormals=g.morphAttributes.normal||[],oldNormal=normal?Float32Array.from(normal.array):null,oldMorphNormals=morphNormals.map(a=>Float32Array.from(a.array));
 const point=(x,y,z)=>portraitWarp(V(x,y,z).applyMatrix4(world),d).applyMatrix4(inv);
 // Push normals through inverse-transpose of local deformation Jacobian.
 // Unlike recomputing normals per UV island, this preserves split-normal continuity.
 const eps=.00004,unit=(x,y,z)=>V(x,y,z),jac=new T.Matrix3(),nmat=new T.Matrix3();
 const rigid=isEyeGlobe(mesh);
 for(let i=0;i<p.count;i++){
  const k=i*3,x=base[k],y=base[k+1],z=base[k+2],q=rigid?V(x,y,z):point(x,y,z);p.setXYZ(i,q.x,q.y,q.z);
  for(let j=0;j<morph.length;j++){const a=orig[j],e=rigid?V(a[k]+(rel?x:0),a[k+1]+(rel?y:0),a[k+2]+(rel?z:0)):point(a[k]+(rel?x:0),a[k+1]+(rel?y:0),a[k+2]+(rel?z:0));if(rel)e.sub(q);morph[j].setXYZ(i,e.x,e.y,e.z)}
  if(normal&&!rigid){
   const dx=point(x+eps,y,z).sub(q).multiplyScalar(1/eps),dy=point(x,y+eps,z).sub(q).multiplyScalar(1/eps),dz=point(x,y,z+eps).sub(q).multiplyScalar(1/eps);
   jac.set(dx.x,dy.x,dz.x,dx.y,dy.y,dz.y,dx.z,dy.z,dz.z);
   if(Math.abs(jac.determinant())<1e-5)throw Error('invalid facial deformation Jacobian');
   nmat.copy(jac).invert().transpose();
   const n=unit(oldNormal[k],oldNormal[k+1],oldNormal[k+2]).applyMatrix3(nmat).normalize();normal.setXYZ(i,n.x,n.y,n.z);
   for(let j=0;j<morphNormals.length;j++){const a=oldMorphNormals[j],e=unit(a[k]+(rel?oldNormal[k]:0),a[k+1]+(rel?oldNormal[k+1]:0),a[k+2]+(rel?oldNormal[k+2]:0)).applyMatrix3(nmat).normalize();if(rel)e.sub(n);morphNormals[j].setXYZ(i,e.x,e.y,e.z)}
  }
 }
 p.needsUpdate=true;for(const a of [...morph,...morphNormals])a.needsUpdate=true;if(normal)normal.needsUpdate=true;
 // Tangents are derived from the deformed normals and UVs, if applicable.
 if(g.attributes.tangent&&g.index&&g.attributes.uv&&normal&&!rigid)g.computeTangents();
 g.computeBoundingBox();g.computeBoundingSphere();
}
// Restrained PBR corrections on derivatives only. Preserve every source texture,
// color attribute, alpha setting and lip material. Do not recolor teeth/cornea.
function refinePortraitMaterial(mesh,skin,d){
 const name=meshName(mesh),sclera=/sclera|eye_white/i.test(name)&&!/iris|cornea|pupil/i.test(name);
 if(mesh!==skin&&!sclera)return;
 const mats=[].concat(mesh.material).map(m=>{if(!m?.isMeshStandardMaterial)return m;const n=m.clone();
  if(sclera){if(n.color&&!n.map&&!n.vertexColors)n.color.multiply(new T.Color(.91,.88,.85));n.roughness=Math.max(.30,Math.min(.48,n.roughness));}
  else{n.metalness=0;n.roughness=Math.max(.52,Math.min(.76,n.roughness));}
  return n;});mesh.material=Array.isArray(mesh.material)?mats:mats[0];
}
function recolorHair(mesh,d){const mats=[].concat(mesh.material).map(m=>{const n=m.clone();const target=new T.Color(d.hair);const old=m.color?.clone()||new T.Color(1,1,1);if(n.color){if(n.map||n.vertexColors){const peak=Math.max(target.r,target.g,target.b,.001);n.color.copy(target).multiplyScalar(1/Math.max(.55,peak));if(d.hair===0x29282b)n.color.multiplyScalar(.22)}else n.color.copy(target);n.color.lerp(old,.08)}return n});mesh.material=Array.isArray(mesh.material)?mats:mats[0]}
// Reuse intact attributed hair-card GLBs, fitted to the actual derivative skin.
// Candidate catalogue choices require visual approval; do not claim exact braids.
async function fitCastHair(loader,root,skin,oldHair,d){
 const choice=INDEPENDENT_HAIR_CATALOG[d.sex]?.[d.hairCandidate-1];if(!choice)throw Error('個別髪候補未設定');
 const source=await loader.loadAsync(choice.path);let fitted=null,group=null;
 try{
  root.updateMatrixWorld(true);
  const proxy=new T.Mesh(skin.geometry,skin.material);proxy.name='actual_skin';proxy.matrixAutoUpdate=false;proxy.matrix.copy(skin.matrixWorld);
  const scalp=measureBaldHeadSurface(T,proxy);
  fitted=buildIndependentHairMesh(T,source.scene,{headSize:{width:scalp.width,height:scalp.height,depth:scalp.depth},headScalp:{...scalp,frontZ:scalp.front},color:'#'+d.hair.toString(16).padStart(6,'0')});
  fitted.root.updateMatrixWorld(true);const normal=fitted.root.getObjectByName('intact-original-glb'),inv=root.matrixWorld.clone().invert();
  if(!normal)throw Error('髪の正常表示メッシュなし');
  group=new T.Group();group.name='CAST_HAIR_'+choice.id;let triangles=0;
  normal.traverse(o=>{if(!o.isMesh)return;const geo=o.geometry.clone();geo.applyMatrix4(inv.clone().multiply(o.matrixWorld));const p=geo.attributes.position;for(let i=0;i<p.count;i++){if(!Number.isFinite(p.getX(i)+p.getY(i)+p.getZ(i)))throw Error('髪頂点異常')}
   triangles+=(geo.index?.count||p.count)/3;const mat=Array.isArray(o.material)?o.material.map(x=>x.clone()):o.material.clone();const mesh=new T.Mesh(geo,mat);mesh.name='HAIR_'+choice.id+'_'+o.name;group.add(mesh)});
  if(triangles<100)throw Error('髪の形状不足');
  group.userData={reference:d.reference,asset:choice.path,status:'candidate-unapproved',triangles};root.add(group);
  // Only hide parent hair after the complete replacement has been constructed.
  for(const h of oldHair)h.visible=false;
  return {source,fitted,group,choice};
 }catch(e){if(group)dispose(group);fitted?.dispose();dispose(source.scene);throw e}
}
export const PRIORITY_ORDER=['commander-female','commander-male','lucia','garan','iris','shion'];
export async function deriveHero(loader,id,part='combined',parent=null){
 const d=HERO_MASTER_CAST[id];if(!d)throw Error('対象外');
 const record=parent||await masterRecord(d.sex);if(!record)throw Error(d.sex==='female'?'顔ビューアで使用中の女性主人公を親モデルに登録してください':'顔ビューアで使用中の男性主人公を親モデルに登録してください');
 const {g,skin,hair,report}=await parseMaster(loader,record);let replacement=null;
 try{
  // Commander: exact existing bytes, including animation and textures.
  if(d.identity&&part==='combined')return {blob:record.blob,name:record.name,base:record.base||'',source:record.name,report,exact:true};
  const root=g.scene;root.updateMatrixWorld(true);const inv=skin.matrixWorld.clone().invert();
  if(!d.identity){const meshes=[];root.traverse(o=>{if(o.isMesh)meshes.push(o)});for(const o of meshes){const name=meshName(o);if(isHair(o))continue;applyWarp(o,inv,d);refinePortraitMaterial(o,skin,d)}replacement=await fitCastHair(loader,root,skin,hair,d)}
  if(part!=='combined')root.traverse(o=>{if(o.isMesh)o.visible=o.visible&&(part==='hair'?isHair(o):!isHair(o))});
  const out=await new GLTFExporter().parseAsync(root,{binary:true,onlyVisible:true,animations:part==='combined'?g.animations:[]});
  if(!(out instanceof ArrayBuffer))throw Error('GLB出力形式不一致');
  return {blob:new Blob([out],{type:'model/gltf-binary'}),name:id+'_'+part+'_master_P3_v788.glb',base:'',source:record.name,report,exact:false};
 }finally{dispose(g.scene);if(replacement){replacement.fitted.dispose();dispose(replacement.source.scene)}}
}

export async function registeredHero(id){
 if(!HERO_MASTER_CAST[id])return null;
 const r=await transaction('hai-gin-glb-viewer','models','readonly',s=>s.get('cast:'+id));
 return validRecord(r)&&r.batchRevision?r:null;
}
export async function splitRegisteredHero(loader,record,part){
 if(part==='combined')return record.blob;
 if(!['face','hair'].includes(part))throw Error('invalid part');
 const {g}=await parseMaster(loader,record);
 try{g.scene.traverse(o=>{if(o.isMesh)o.visible=part==='hair'?isHair(o):!isHair(o)});
 const b=await new GLTFExporter().parseAsync(g.scene,{binary:true,onlyVisible:true});
 if(!(b instanceof ArrayBuffer))throw Error('GLB出力失敗');return new Blob([b],{type:'model/gltf-binary'});
 }finally{dispose(g.scene)}
}
export async function saveRegisteredFull(id,revision,fullBlob,fullJpg,actionNames=[]){
 const db=await database('hai-gin-glb-viewer','models');
 try{return await new Promise((ok,no)=>{const t=db.transaction('models','readwrite'),s=t.objectStore('models'),q=s.get('cast:'+id);
 q.onsuccess=()=>{const r=q.result;if(!r||r.batchRevision!==revision){t.abort();return}s.put({...r,fullBlob,fullJpg,fullRevision:revision,actionRevision:ACTION_REGISTRATION_REVISION,actionNames})};
 t.oncomplete=()=>ok();t.onerror=t.onabort=()=>no(t.error||Error('顔登録が更新されたため全身保存を中止'));
 })}finally{db.close()}
}
export function downloadRegistered(blob,name){
 if(!(blob instanceof Blob))throw Error('未生成です');
 const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),30000);
}
