import * as T from 'three';
import {addGaranFacialHair} from './garan-facial-groom-v7916.js?v=7927';
import {sculptIndependentMaleHair,fitP18ProjectedGroom,auditP19BeardMask} from './male-layered-hair-v7913.js?v=7927';
import {p19MaskReference} from './face-reference-p19.mjs?v=7927';
import {regressP19Face} from './face-regression-p19.js?v=7927';
import {GLTFExporter} from 'three/addons/exporters/GLTFExporter.js';
import {crossSection,FACE_CUT} from './body-demographic-rig-v3.js';
import {INDEPENDENT_HAIR_CATALOG} from './independent-hair-library-v1.js';
import {measureBaldHeadSurface,buildIndependentHairMesh} from './independent-hair-mesh-v1.js';

// Portrait-guided P2: preserve commander master bytes; differentiate derived facial anatomy.
// Portrait angles are oblique; values are authored sculpt estimates, not metric measurements.
export const ACTION_REGISTRATION_REVISION='cast-action-790';
export const PORTRAIT_FACE_REVISION='p3-hair-788';
export const MALE_HERO_REVISION='male-from-female-7920';
export const GARAN_FACE_REVISION='garan-beard-7920';
// Never silently fall back to a generated head for these six people.
export const HERO_MASTER_CAST=Object.freeze({
 'commander-female':{sex:'female',label:'女性主人公',reference:'assets/story/characters/commander/female-master.webp',identity:true},
 'commander-male':{sex:'male',label:'男性主人公',identity:true,hairCandidate:5,hair:0x302a29},
 lucia:{hairCandidate:4,sex:'female',label:'リュシア',reference:'assets/story/characters/lucia/master.webp',jaw:-.13,cheek:-.0026,nose:.0027,noseWidth:-.16,mouth:-.09,chin:-.0026,age:.10,eyeOpen:-.14,eyeTilt:.13,brow:-.0014,temple:-.035,hair:0xc5c2bf},
 iris:{hairCandidate:3,sex:'female',label:'イリス',reference:'assets/story-cinema/cast/iris.webp',jaw:-.045,cheek:.0038,nose:-.0018,noseWidth:-.08,mouth:-.045,chin:.0032,age:0,eyeOpen:.035,eyeTilt:-.045,brow:.0014,temple:.025,hair:0xd1c1a9},
 shion:{hairCandidate:14,sex:'male',label:'シオン',reference:'assets/story-cinema/cast/shion.webp',fullness:.52,protectOrbit:true,maleLid:-.18,jaw:-.025,cheek:.0003,nose:.0018,noseWidth:-.06,mouth:-.025,chin:-.0015,age:0,eyeOpen:0,eyeTilt:0,brow:-.0015,temple:-.015,hair:0x29282b},
 garan:{elderDetail:true,hairCandidate:8,sex:'male',label:'ガラン',reference:'assets/story-cinema/cast/garan.webp',fullness:1.28,protectOrbit:true,maleLid:-.12,jaw:.23,cheek:.0002,nose:.0040,noseWidth:.19,mouth:.055,chin:-.0032,age:1.25,eyeOpen:0,eyeTilt:0,brow:-.0020,temple:.04,hair:0xbab5aa}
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
 const data={id:sex,sex,name:record.name,blob:record.blob,base:record.base||'',revision:crypto.randomUUID(),source:record.provisionalMale?'male-candidate-unapproved':'viewer-selected',maleRevision:record.maleRevision||null,derivedFrom:record.derivedFrom||null,sourceModelId:record.sourceModelId||null,sourceHairStyle:record.sourceHairStyle||'original',report};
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
 const masculine=d.masculine||0,neckFade=smooth(-.060,-.025,y),jawBand=bell(y,-.020,.034),full=d.fullness||0,lower=bell(y,-.004,.046),neck=bell(y,-.043,.022)*smooth(-.060,-.038,y),orbitProtect=d.protectOrbit?1-.96*bell(y,.073,.019)*bell(ax,.035,.024)*smooth(.035,.068,z):1,broad=orbitProtect*neckFade*(masculine*(.095*jawBand+.035*bell(y,.045,.055))+full*(.085*lower+.055*neck)),chinDrop=masculine*.0045*chin*guard,browRidge=masculine*.0032*brow*guard;
 // P12 male-specific profile. Keep the original FACE_CUT seam and eyes;
 // shorten only the visible lower bust; reprofile chin/neck with a smooth field.
 const male=d.maleProfile?1:0,lipRetract=male*.0042*bell(y,.004,.012)*bell(x,0,.032)*smooth(.055,.090,z),
 chinAdvance=male*.0030*chin*guard,neckBlend=male*bell(y,-.043,.022)*smooth(-.064,-.050,y),
 rearNeck=neckBlend*(1-smooth(-.035,.040,z)),neckShort=male*.024*smooth(.005,.125,-y-.062),
 neckWidth=male*.025*bell(y,-.044,.022)*smooth(-.064,-.050,y);
 const forehead=d.elderDetail?-(.00075*bell(y,.120+.003*Math.cos(ax*43),.0018)+.00060*bell(y,.131+.002*Math.cos(ax*38),.0016)+.00045*bell(y,.111,.0018))*bell(x,0,.049)*smooth(.028,.068,z):0;
 const nasolabial=d.elderDetail?-.0011*bell(ax,.025+(.040-y)*.36,.0023)*bell(y,.019,.018)*smooth(.035,.075,z):0;
 const result=V(x*(1+broad+neckWidth)+orbitProtect*guard*(x*(d.jaw*jaw+d.mouth*mouth+(d.noseWidth||0)*noseWidth+(d.temple||0)*temple)+Math.tanh(x/.008)*age*.002*jowl),
 y-chinDrop+neckShort+(d.maleLid||0)*(y-.073)*orbit*guard+orbitProtect*guard*(d.chin*chin-age*.004*jowl+(d.eyeOpen||0)*(y-.073)*orbit+(d.eyeTilt||0)*(ax-.035)*orbit+(d.brow||0)*brow),
 z+browRidge+forehead+nasolabial-lipRetract+chinAdvance+rearNeck*.001+orbitProtect*guard*((d.cheek+full*.0035)*cheek+d.nose*nose+age*(.002*jowl-.0014*fold)-age*.0015*orbit));
 return d.preserveMouth?result.lerp(v,Math.max(.98*bell(y,.005,.013)*bell(x,0,.038)*smooth(.035,.073,z),0)):result;
}
// Keep rigid eyeballs/iris anatomically spherical. Eyelids and lashes retain
// the continuous deformation, but eyeball surfaces are not stretched.
export function isEyeGlobe(o){const n=[o.name,o.parent?.name,o.geometry?.name,...[].concat(o.material||[]).map(m=>m.name)].join(' ');return /sclera|eyeball|eye[_ -]?(?:globe|white|ball|lens|sphere)|iris|pupil|cornea|limbus|眼球|虹彩|黒目|白目|(?:^|[ _.-])eyes?(?:$|[ _.-])/i.test(n)&&!/eye[_ -]?lid|lash|brow|tear|caruncle|まぶた|眉/i.test(n)}
// Preserve complete eye surfaces, all position/normal/UV attributes, and existing morph targets.
function eyeAttributeSnapshot(root){const out=[];root.traverse(o=>{if(!o.isMesh||!isEyeGlobe(o))return;const attrs={};for(const [k,a] of Object.entries(o.geometry.attributes))if(['position','normal','uv','uv1','uv2','color'].includes(k))attrs[k]=Array.from(a.array);out.push({name:o.name,attrs})});return out}
function assertEyeSnapshot(before,root){const after=eyeAttributeSnapshot(root);if(JSON.stringify(before)!==JSON.stringify(after))throw Error('眼球・虹彩・UV保護違反');return before.length}
function applyWarp(mesh,skinSpace,d){
 if(isEyeGlobe(mesh))return;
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
// P12 local neck mesh relaxation. Weld coincident UV seam vertices for the
// positional calculation, preserve the original FACE_CUT and morph deltas.
function relaxMaleNeck(skin){
 const g=skin.geometry,p=g.attributes.position,idx=g.index;if(!idx)return;
 const groups=[],byKey=new Map(),map=new Int32Array(p.count);
 for(let i=0;i<p.count;i++){const v=V().fromBufferAttribute(p,i),key=v.toArray().map(x=>Math.round(x*1000000)).join(',');
  let j=byKey.get(key);if(j===undefined){j=groups.length;byKey.set(key,j);groups.push({v,ids:[],adj:new Set()})}map[i]=j;groups[j].ids.push(i);
 }
 for(let i=0;i<idx.count;i+=3){const a=map[idx.getX(i)],b=map[idx.getX(i+1)],c=map[idx.getX(i+2)];for(const [x,y] of [[a,b],[b,c],[c,a]])if(x!==y){groups[x].adj.add(y);groups[y].adj.add(x)}}
 const weights=groups.map(({v})=>{const y=v.y;return smooth(-.145,-.115,y)*(1-smooth(-.036,-.020,y))*(smooth(.006,.016,Math.abs(y-FACE_CUT)))*(1-smooth(.045,.075,v.z))});
 let current=groups.map(o=>o.v.clone());
 for(let k=0;k<12;k++){const next=current.map((v,i)=>{const a=groups[i].adj,w=weights[i];if(!w||!a.size)return v.clone();const avg=V();for(const j of a)avg.add(current[j]);return v.clone().lerp(avg.multiplyScalar(1/a.size),.46*w)});current=next}
 for(let j=0;j<groups.length;j++){const delta=current[j].clone().sub(groups[j].v);for(const i of groups[j].ids){p.setXYZ(i,p.getX(i)+delta.x,p.getY(i)+delta.y,p.getZ(i)+delta.z);if(!g.morphTargetsRelative)for(const m of g.morphAttributes.position||[])m.setXYZ(i,m.getX(i)+delta.x,m.getY(i)+delta.y,m.getZ(i)+delta.z)}}
 p.needsUpdate=true;g.computeVertexNormals();const n=g.attributes.normal;for(const group of groups){if(group.ids.length<2)continue;const q=V();for(const i of group.ids)q.add(V().fromBufferAttribute(n,i));q.normalize();for(const i of group.ids)n.setXYZ(i,q.x,q.y,q.z)}n.needsUpdate=true;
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
  group.userData={reference:d.reference,asset:choice.path,attribution:'Vincent Freelance / CC BY 4.0; assets/characters/hair-fitted-v1/ATTRIBUTION.md',status:'candidate-unapproved',triangles};root.add(group);
  // Only hide parent hair after the complete replacement has been constructed.
  for(const h of oldHair)h.visible=false;
  return {source,fitted,group,choice};
 }catch(e){if(group)dispose(group);fitted?.dispose();dispose(source.scene);throw e}
}
// Male-only color correction, in linear RGB; preserve existing texture details,
// alpha, geometry, UV and oral cavity. Suppress excess red, not all lip color.
export function neutralMaleLipRGB(r,g,b,strength=1){
 const k=T.MathUtils.clamp(strength,0,1),red=Math.max(0,r-(g+b)*.5),neutral=(g+b)*.5;
 return [r-red*.72*k,g+red*.27*k,b+red*.24*k].map(x=>T.MathUtils.clamp(x,0,1));
}
function neutralizeMaleLip(mesh,skin,skinSpace){
 const n=meshName(mesh);if(isEyeGlobe(mesh)||isHair(mesh)||/teeth|tooth|tongue|gum|mouth[_ -]?(?:cavity|interior|inside)|oral|lash|brow/i.test(n))return;
 const named=/(?:lip|lipstick|唇|mouth[_ -]?rim)/i.test(n);
 if(!named&&mesh!==skin)return;
 const g=mesh.geometry,p=g.attributes.position,world=skinSpace.clone().multiply(mesh.matrixWorld);
 if(!p)return;
 const mats=[].concat(mesh.material||[]);
 const hasMap=mats.some(m=>m?.map),source=g.attributes.color;
 // For a mapped surface use a local RGB modulation on vertices; no shared
 // texture editing, no change to eye or mouth-interior texture pixels.
 let colors=source;if(!colors&&hasMap){const a=new Float32Array(p.count*3);a.fill(1);colors=new T.Float32BufferAttribute(a,3);g.setAttribute('color',colors)}
 if(colors){for(let i=0;i<p.count;i++){const a=V().fromBufferAttribute(p,i).applyMatrix4(world),mask=named?1:smooth(.036,.078,a.z)*bell(a.y,.005,.011)*bell(a.x,0,.034);if(mask<.001)continue;const r=colors.getX(i),gg=colors.getY(i),bb=colors.getZ(i);const out=hasMap?[r*(1-.43*mask),gg*(1-.025*mask),bb*(1-.010*mask)]:neutralMaleLipRGB(r,gg,bb,mask);colors.setXYZ(i,...out)}colors.needsUpdate=true}
 const out=mats.map(mat=>{const c=mat.clone();if(colors)c.vertexColors=true;
 if(named){if(c.color){if(c.map&&!colors)c.color.multiply(new T.Color(.76,.96,.98));else if(!c.map){const rgb=neutralMaleLipRGB(c.color.r,c.color.g,c.color.b,1);c.color.setRGB(...rgb)}}if('roughness'in c)c.roughness=Math.max(.56,c.roughness||0);if('metalness'in c)c.metalness=0}
 return c});mesh.material=Array.isArray(mesh.material)?out:out[0];
}
// Rebuild from an explicitly selected, registered female master; never edit its bytes.
export async function buildMaleMasterFromFemale(loader,female){
 if(!female||female.sex!=='female')throw Error('先に女性主人公の親GLBを登録してください');
 const {g,skin,hair,report}=await parseMaster(loader,female);const root=g.scene;
 let fittedHair=null;try{root.updateMatrixWorld(true);const inv=skin.matrixWorld.clone().invert();
 const design={maleProfile:true,masculine:2.35,fullness:.62,protectOrbit:true,maleLid:-.22,jaw:.19,cheek:.0008,nose:-.0022,noseWidth:.18,mouth:.015,chin:-.0010,age:0,eyeOpen:0,eyeTilt:0,brow:-.0030,temple:.045};
 const eyeBefore=eyeAttributeSnapshot(root);const nodes=[];root.traverse(o=>{if(o.isMesh)nodes.push(o)});
 for(const o of nodes){if(isHair(o))continue;applyWarp(o,inv,design);refinePortraitMaterial(o,skin,design);
  neutralizeMaleLip(o,skin,inv);
 }
 relaxMaleNeck(skin);assertEyeSnapshot(eyeBefore,root);
 for(const h of hair)h.visible=false;
 root.updateMatrixWorld(true);const proxy=new T.Mesh(skin.geometry,skin.material);proxy.matrixAutoUpdate=false;proxy.matrix.copy(skin.matrixWorld);
 fittedHair=await fitCastHair(loader,root,skin,hair,HERO_MASTER_CAST['commander-male']);
 const animations=g.animations.filter(c=>c.tracks.every(t=>!hair.some(h=>t.name.startsWith(h.name+'.')||t.name.startsWith(h.uuid+'.'))));
 const out=await new GLTFExporter().parseAsync(root,{binary:true,onlyVisible:true,animations});
 if(!(out instanceof ArrayBuffer))throw Error('男性GLB出力失敗');
 const blob=new Blob([out],{type:'model/gltf-binary'}),check=await parseMaster(loader,{blob});try{for(const n of report.morphs)if(!check.report.morphs.includes(n))throw Error('男性表情欠落 '+n)}finally{dispose(check.g.scene)}
 return {name:'MALE_FROM_E106_P12_v7920.glb',blob,base:'',provisionalMale:true,maleRevision:MALE_HERO_REVISION,derivedFrom:female.revision,sourceModelId:'male-from-'+female.sourceModelId};
 }finally{dispose(root);if(fittedHair){fittedHair.fitted.dispose();dispose(fittedHair.source.scene)}}
}
// P15: derive each identity directly from the registered E106, not from P12/P14.
export async function buildE106MaleCandidate(loader,id,female){
 if(!['commander-male','garan','shion'].includes(id))throw Error('P15対象外');
 if(!female||female.sex!=='female'||!/^E106_HERO_WITH_HAIR\.glb$/i.test(female.name))throw Error('E106女性親が未登録です（別素体への自動代替は行いません）');
 const {g,skin,hair,report}=await parseMaster(loader,female),root=g.scene;
 let proxy=null,proxyMat=null;
 try{
  root.updateMatrixWorld(true);const inv=skin.matrixWorld.clone().invert();
  const old=id==='garan',ninja=id==='shion';
  const design={preserveMouth:true,maleProfile:false,masculine:old?1.35:ninja?.85:1.12,fullness:old?.78:ninja?.33:.55,protectOrbit:true,maleLid:0,jaw:old?.20:ninja?.06:.12,cheek:old?.0012:.0008,nose:old?.0032:ninja?.0014:.0018,noseWidth:old?.16:.07,mouth:0,chin:old?-.0018:-.0007,age:old?.85:0,eyeOpen:0,eyeTilt:0,brow:old?-.0014:-.0008,temple:old?.035:.015,elderDetail:old};
  const eyesBefore=eyeAttributeSnapshot(root),nodes=[];root.traverse(o=>{if(o.isMesh)nodes.push(o)});
  if(eyesBefore.length<2)throw Error('E106眼球メッシュ不足');
  // Keep oral geometry and its exact morph targets; no global eye or mouth rescale.
  for(const o of nodes){
   if(isHair(o)||isEyeGlobe(o))continue;
   const label=meshName(o);
   if(/teeth|tooth|tongue|gum|oral|mouth[_ -]?(?:cavity|inside|interior)|(?:upper|lower)[_ -]?lip/i.test(label))continue;
   applyWarp(o,inv,design);
   if(o!==skin&&/(?:lip|唇)/i.test(label))neutralizeMaleLip(o,skin,inv);
  }
  assertEyeSnapshot(eyesBefore,root);
  // Make a neutral scalp proxy in skin-local coordinates; transfer generated
  // hair to the exact same transform as the source skin.
  const localEyes=new T.Box3();
  for(const o of nodes){if(!isEyeGlobe(o))continue;const a=o.geometry.attributes.position,m=inv.clone().multiply(o.matrixWorld);for(let i=0;i<a.count;i++)localEyes.expandByPoint(V().fromBufferAttribute(a,i).applyMatrix4(m))}
  proxyMat=new T.MeshBasicMaterial({side:T.DoubleSide});
  proxy=new T.Mesh(skin.geometry.clone(),proxyMat);proxy.geometry.morphAttributes={};proxy.updateMatrixWorld(true);
  const localRoot=new T.Group(),groom=sculptIndependentMaleHair(proxy,localRoot,localEyes,id,HERO_MASTER_CAST[id].hair,{p15:true});
  const transform=root.matrixWorld.clone().invert().multiply(skin.matrixWorld);
  groom.matrixAutoUpdate=false;groom.matrix.copy(transform);root.add(groom);
  const hidden=new Set(hair);for(const o of hair)o.visible=false;
  const hairTargets=new Set();for(const o of hair){hairTargets.add(o.name);hairTargets.add(o.uuid);for(let p=o.parent;p&&p!==root;p=p.parent){if(/hair|wig/i.test(p.name)){hairTargets.add(p.name);hairTargets.add(p.uuid)}}}
  const animations=g.animations.map(c=>{const clone=c.clone();clone.tracks=clone.tracks.filter(t=>![...hairTargets].some(n=>n&&t.name.startsWith(n+'.')));return clone}).filter(c=>c.tracks.length);
  if(old)addGaranFacialHair(root,skin,animations,{eyes:localEyes});
  root.updateMatrixWorld(true);
  const bytes=await new GLTFExporter().parseAsync(root,{binary:true,onlyVisible:true,animations});
  const blob=new Blob([bytes],{type:'model/gltf-binary'}),check=await parseMaster(loader,{blob});
  try{
   assertEyeSnapshot(eyesBefore,check.g.scene);
   const needed=new Set();for(const o of nodes)if(!hidden.has(o)&&!isHair(o))Object.keys(o.morphTargetDictionary||{}).forEach(n=>needed.add(n));
   for(const n of needed)if(!check.report.morphs.includes(n))throw Error('E106顔表情欠落 '+n);
   if(check.g.animations.length!==animations.length)throw Error('E106顔アニメーション欠落');
   const validation={source:female.name,sourceRevision:female.revision,eyeAttributesPreserved:true,sourceEyeMeshes:eyesBefore.length,morphs:check.report.morphs,sourceFaceMorphs:[...needed],animations:check.g.animations.map(c=>c.name),hairMeshes:check.report.hairMeshes,hairTriangles:check.report.hairTriangles,eyeCount:eyesBefore.length,beard:old,measurements:measureFaceContours(check.skin),groom:groom.userData,visualApproval:false};
   return {blob,validation,name:HERO_MASTER_CAST[id].label+'_P15_v7923.glb'};
  }finally{dispose(check.g.scene)}
 }finally{proxy?.geometry.dispose();proxyMat?.dispose();dispose(root)}
}
// P16 replaces only scalp hair on a previously registered P15/P16 GLB.
export async function repairP15Hair(loader,id,record,reference=null){
 if(!['commander-male','garan','shion'].includes(id)||!record||record.castId!==id||!['p15-e106-candidate','p16-hair-candidate','p17-projection-candidate','p18-mask-candidate','p19-four-view-candidate'].includes(record.maleRevision))throw Error('P19顔ベースが必要です');
 const {g,skin,hair,report}=await parseMaster(loader,record),root=g.scene;
 let proxy,mat;
 try{
  root.updateMatrixWorld(true);
  const eyeUV=scene=>{const rows=[];scene.traverse(o=>{if(!o.isMesh||!isEyeGlobe(o))return;const attrs={};for(const [k,a] of Object.entries(o.geometry.attributes))if(['uv','uv1','uv2','color'].includes(k))attrs[k]=Array.from(a.array);rows.push({name:o.name,attrs})});return JSON.stringify(rows)};
  const beforeUV=eyeUV(root),face=regressP19Face(root,skin,id,{isEyeGlobe,isHair}),localEyes=face.eyes,ref=reference||p19MaskReference(id);
  const sourceMorphs=new Set();root.traverse(o=>{if(o.isMesh&&!isHair(o)&&!/^GARAN_(MOUSTACHE|CHIN_BEARD|SIDEBURN|EYEBROW)/i.test(o.name))Object.keys(o.morphTargetDictionary||{}).forEach(n=>sourceMorphs.add(n))});
  mat=new T.MeshBasicMaterial({side:T.DoubleSide});proxy=new T.Mesh(skin.geometry.clone(),mat);proxy.geometry.morphAttributes={};proxy.updateMatrixWorld(true);
  const groom=sculptIndependentMaleHair(proxy,new T.Group(),localEyes,id,HERO_MASTER_CAST[id].hair,{p19:true});
  const projection=fitP18ProjectedGroom(proxy,groom,localEyes,ref,{maxIterations:12});
  root.matrixWorld.clone().invert().multiply(skin.matrixWorld).decompose(groom.position,groom.quaternion,groom.scale);groom.updateMatrix();root.add(groom);
  const obsoleteNames=new Set();for(const o of hair){o.visible=false;obsoleteNames.add(o.name);obsoleteNames.add(o.uuid)}
  const animations=g.animations.map(c=>c.clone());
  for(const c of animations)c.tracks=c.tracks.filter(t=>![...obsoleteNames].some(n=>n&&t.name.startsWith(n+'.')));
  let beardReport=null,beardProjection=null;
  if(id==='garan'){
   const previous=[];root.traverse(o=>{if(/^GARAN_FACIAL_GROOM/i.test(o.name))previous.push(o)});const names=new Set();
   for(const group of previous){group.traverse(o=>{names.add(o.name);names.add(o.uuid)});group.removeFromParent();dispose(group)}
   for(const c of animations)c.tracks=c.tracks.filter(t=>![...names].some(n=>n&&t.name.startsWith(n+'.')));
   const rebuilt=addGaranFacialHair(root,skin,animations,{eyes:localEyes,p18:true,faceAnchors:face.faceAnchors});beardReport=rebuilt.userData;
   root.updateMatrixWorld(true);beardProjection=auditP19BeardMask(skin,rebuilt,localEyes,ref);
  }
  const clips=animations.filter(c=>c.tracks.length);
  const bytes=await new GLTFExporter().parseAsync(root,{binary:true,onlyVisible:true,animations:clips});
  const blob=new Blob([bytes],{type:'model/gltf-binary'}),check=await parseMaster(loader,{blob});
  try{
   if(beforeUV!==eyeUV(check.g.scene))throw Error('P19虹彩UV保持違反');
   if(check.g.animations.length!==clips.length)throw Error('P19アニメーション欠落');
   for(const n of sourceMorphs)if(!check.report.morphs.includes(n))throw Error('P19表情欠落 '+n);
   check.g.scene.traverse(o=>{if(o.isMesh)for(const a of [o.geometry.attributes.position,...(o.geometry.morphAttributes.position||[])])for(const v of a.array)if(!Number.isFinite(v))throw Error('P19不正頂点 '+o.name)});
   return {name:HERO_MASTER_CAST[id].label+'_P19_v7927.glb',blob,validation:{...record.validation,fullFace:true,hairOnly:false,eyeAttributesPreserved:false,eyeUVPreserved:true,nonHairAttributesPreserved:false,faceRegression:face.report,projection,beardRepair:beardReport,beardProjection,sourceFaceMorphs:[...sourceMorphs],morphs:check.report.morphs,animations:check.g.animations.map(c=>c.name),hairMeshes:check.report.hairMeshes,hairTriangles:check.report.hairTriangles,measurements:measureFaceContours(check.skin),groom:groom.userData,visualApproval:false,releaseApproved:false}};
  }finally{dispose(check.g.scene)}
 }finally{proxy?.geometry.dispose();mat?.dispose();dispose(root)}
}
// Sample neutral face silhouettes in skin-local units; not calibrated 2D artwork measurements.
export function measureFaceContours(skin){
 const p=skin.geometry.attributes.position,box=new T.Box3().setFromBufferAttribute(p),size=box.getSize(V()),rows=[];
 for(let i=0;i<=32;i++){const y=box.min.y+size.y*i/32;let left=Infinity,right=-Infinity,front=-Infinity,back=Infinity,n=0;
  for(let j=0;j<p.count;j++)if(Math.abs(p.getY(j)-y)<=size.y/64){left=Math.min(left,p.getX(j));right=Math.max(right,p.getX(j));front=Math.max(front,p.getZ(j));back=Math.min(back,p.getZ(j));n++}
  if(n)rows.push({y,left,right,front,back,vertices:n});
 }return {space:'skin-local GLB units',bounds:{min:box.min.toArray(),max:box.max.toArray()},rows,referenceStatus:'model measurements; artwork registration and visual comparison pending'};
}
export async function verifyMaleFace(loader,blob,expectedMorphs=[]){
 const c=await parseMaster(loader,{blob});try{
  for(const n of expectedMorphs)if(!c.report.morphs.includes(n))throw Error('表情欠落 '+n);
  c.g.scene.traverse(o=>{if(!o.isMesh)return;for(const a of [o.geometry.attributes.position,...(o.geometry.morphAttributes.position||[])]){if(!a||!Array.from(a.array).every(Number.isFinite))throw Error('頂点異常 '+o.name)}});
  const beard=c.g.scene.getObjectByName('GARAN_FACIAL_GROOM_P12');const groom=[];c.g.scene.traverse(o=>{if(o.isMesh&&/^HAIR_male-hair-/.test(o.name))groom.push({name:o.name,triangles:(o.geometry.index?.count||o.geometry.attributes.position.count)/3})});if(!groom.length)throw Error('P12 authored groom absent');
  return {measurements:measureFaceContours(c.skin),morphs:c.report.morphs,skinVertices:c.report.skinVertices,beard:beard?.userData||null,groom};
 }finally{dispose(c.g.scene)}
}
// P13 exact-byte independent candidate intake. No sculpting, recolouring or hair fitting.
export async function inspectIndependentCast(loader,id,record){
 if(!['commander-male','garan','shion'].includes(id))throw Error('対象外');
 if(record.castId||/MALE_FROM_E|(?:^|[_-])P(?:10|11|12)(?:[_-]|$)|^E\\d+_HERO_WITH_HAIR/i.test(record.name||''))throw Error('女性親・旧派生モデルは登録できません');
 const female=await masterRecord('female');
 if(female&&female.blob.size===record.blob.size){
  const digest=async b=>new Uint8Array(await crypto.subtle.digest('SHA-256',await b.arrayBuffer()));
  const [a,b]=await Promise.all([digest(female.blob),digest(record.blob)]);
  if(a.every((x,i)=>x===b[i]))throw Error('女性親と同一のGLBは登録できません');
 }
 const c=await parseMaster(loader,record);
 try{
  let beard=false,eyeCount=0;
  c.g.scene.traverse(o=>{if(!o.isMesh)return;
   if(isEyeGlobe(o))eyeCount++;
   if(/beard|mustache|moustache|sideburn|facial.groom|髭/i.test(meshName(o)))beard=true;
   for(const a of [o.geometry.attributes.position,...(o.geometry.morphAttributes.position||[])])if(!a||!Array.from(a.array).every(Number.isFinite))throw Error('頂点異常 '+o.name);
  });
  if(eyeCount<2)throw Error('独立した左右の眼球が必要です');
  if(id==='garan'&&!beard)throw Error('ガラン専用の髭メッシュが必要です');
  return {kind:'independent-source-review',source:record.name,visualApproval:false,measurements:measureFaceContours(c.skin),...c.report,eyeCount,beard};
 }finally{dispose(c.g.scene)}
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
  if(!d.identity){const eyeBefore=eyeAttributeSnapshot(root);const meshes=[];root.traverse(o=>{if(o.isMesh)meshes.push(o)});for(const o of meshes){const name=meshName(o);if(isHair(o))continue;applyWarp(o,inv,d);refinePortraitMaterial(o,skin,d)}assertEyeSnapshot(eyeBefore,root);if(d.sex==='male'&&record.maleRevision===MALE_HERO_REVISION)relaxMaleNeck(skin);replacement=await fitCastHair(loader,root,skin,hair,d);if(id==='garan'){root.updateMatrixWorld(true);addGaranFacialHair(root,skin,g.animations)}}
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
