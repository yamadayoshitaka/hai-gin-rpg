import {worldBuildingLights,selectBuildingLights,sceneLightProfile} from './architecture-lighting.mjs';
import {objectMasterRevision} from './object-registration-optimization.mjs';
import {worldCameraTarget,smoothWorldCamera} from './world-area-enemy-preview.mjs';
import {createPreviewEnemyView} from './world-area-enemy-renderer.mjs';
import {setFallbackPlacementVisible as setPreparedPlacementVisible} from './map-studio-buildings.mjs';
import {planPreparedBuildingVisibility} from './optimization-building-prepared-visibility.mjs';
import {createPreparedBuildingStream} from './optimization-building-prepared-stream.mjs';
import {loadPreparedBuildingBuilder,fetchPreparedBuildingManifest} from './optimization-building-prepared-loader.mjs';
import {preloadArchitectureTextures} from './architecture-texture-loader.mjs';
import {getArchitectureTiming} from './building-compiler.mjs';
import {createOptimizationCache} from './optimization-cache.mjs';
import {createOptimizationFrameBudget} from './optimization-frame-budget.mjs';
import {createOptimizationChunkIndex} from './optimization-chunk-index.mjs';
import {createOptimizationRequestQueue} from './optimization-request-queue.mjs';
import {distanceToOptimizationBounds,optimizationLODTransition,createOptimizationLODAdmission,createOptimizationLODState,ERYNDOR_WORLD_LOD} from './optimization-lod.mjs';
import {ERYNDOR_LEGACY_OPTIMIZATION,mobileTextureLimit} from './optimization-legacy-settings.mjs';
import {indexNearPlacements,indexNearBuildings,nearChunkPlan,buildingsForChunks,createNearBuildingStream} from './near-chunk-policy.mjs';
import {prepareQualityActor} from './world-quality-actor.mjs';
import {restoreDeferredBuildingBatch,bakeBuildings,disposeMapBuildings,restoreDeferredBuilding,restoreDeferredBuildingIncremental,planBuildingFallbackBatches,buildFallbackBatch,setFallbackPlacementVisible,planNearBuildingBatches,buildNearBuildingBatchIncremental,prewarmNearDefinitionBuckets} from './map-studio-buildings.mjs';
import {materialPixels} from './map-studio-material-pixels.mjs';
import * as THREE from 'https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js';

// Deterministic seamless material maps, generated once and shared by all tile instances.
function surface(id,tint=null,variant=id,category='prop'){const {color,normal,N}=materialPixels(id,tint,variant,Math.min(512,mobileTextureLimit(category)));
function tex(data,srgb){const t=new THREE.DataTexture(data,N,N);t.colorSpace=srgb?THREE.SRGBColorSpace:THREE.NoColorSpace;t.wrapS=t.wrapT=THREE.RepeatWrapping;t.magFilter=THREE.LinearFilter;t.minFilter=THREE.LinearMipmapLinearFilter;t.generateMipmaps=true;t.anisotropy=4;t.needsUpdate=true;return t}
return {map:tex(color,true),normalMap:tex(normal,false)};
}

const CHUNK=8, PIXELS=128;
// One hexadecimal nibble per tile: grass=1, snow=2, water=4, footprints=8.
export function environmentFlags(def){const e=def?.resolvedProfile?.environment||{};return (e.layer==='grass'?1:0)|(e.snow?2:0)|(e.layer==='water'?4:0)|(e.footprints?8:0)}
export function rampGeometryProfile(def){const d=def?.dimensions;if(def?.model?.type!=='ramp'||!d||![d.width,d.depth,d.height].every(v=>Number.isFinite(v)&&v>0))return null;return {width:d.width,depth:d.depth,height:d.height,angleDegrees:Math.atan2(d.height,d.depth)*180/Math.PI,material:def.material,walkable:def.collision?.walkable===true};}
export function createRampGeometry(profile){const {width:w,depth:d,height:h}=profile||{};if(![w,d,h].every(v=>Number.isFinite(v)&&v>0))throw Error('Invalid ramp dimensions');const v=[[-w/2,0,-d/2],[w/2,0,-d/2],[-w/2,0,d/2],[w/2,0,d/2],[-w/2,h,d/2],[w/2,h,d/2]];const faces=[[0,4,1],[1,4,5],[0,4,2],[1,3,5],[2,4,3],[3,4,5],[0,2,1],[1,2,3]];const pos=[],uv=[];for(const f of faces){for(let i=0;i<3;i++){pos.push(...v[f[i]]);uv.push(...[[0,0],[0,1],[1,1]][i])}}const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));g.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));g.computeVertexNormals();g.computeBoundingBox();g.computeBoundingSphere();return g;}
export function elevationGeometryProfile(def){const d=def?.dimensions,type=def?.model?.type;if(!['step','cliff','stairs'].includes(type)||!d||![d.width,d.depth,d.height].every(v=>Number.isFinite(v)&&v>0))return null;const count=type==='stairs'?Math.max(1,Math.min(64,Math.ceil(d.height/.2))):1;return {type,width:d.width,depth:d.depth,height:d.height,material:def.material,walkable:def.collision?.walkable===true,parts:Array.from({length:count},(_,i)=>{const h=d.height*(i+1)/count;return {position:[0,h/2,-d.depth/2+d.depth*(i+.5)/count],size:[d.width,h,d.depth/count]}})};}
export function resolveSocialDisposition(actor,target,{state,master,activeHostility=false,explicitEncounter=false,safeZone=false}={}){
 if(!actor?.id||!target?.id||actor.id===target.id)return null;
 const social=actor.profile?.social||{},other=target.profile?.social||{},key=JSON.stringify([actor.id,target.id]);
 const personal=state?.relations?.[key]??social.relationshipOverrides?.find(v=>v.targetId===target.id)??master?.defaultPersonal??{};
 const faction=social.factionId&&other.factionId?(social.factionId===other.factionId?'same':'different'):'unknown';
 const affinity=master?.factionDefaults?.[faction]??0;
 const value=k=>Number.isFinite(personal[k])?personal[k]:0;
 const score=Math.max(-100,Math.min(100,value('trust')*.5+value('affection')*.3+value('respect')*.2+affinity*.25));
 const attitude=score>=50?'loyal':score>=20?'friendly':score<=-50?'hostile':score<=-20?'wary':'neutral';
 const combatAllowed=!safeZone&&(activeHostility===true||explicitEncounter===true);
 return {score,attitude,dialogueStyle:attitude,cooperationAllowed:!combatAllowed&&score>=20,combatAllowed,action:combatAllowed?'combat':score<=-50?'avoid':score>=20?'cooperate':'ordinary'};
}
export function applyRelationshipEvent(state,event,master){
 const dimensions=['trust','affection','respect'],min=master?.scale?.min??-100,max=master?.scale?.max??100;
 if(!event||typeof event.id!=='string'||!event.id||typeof event.sourceId!=='string'||!event.sourceId||typeof event.targetId!=='string'||!event.targetId||event.sourceId===event.targetId||!Number.isFinite(min)||!Number.isFinite(max)||min>max||!event.delta||!dimensions.some(k=>Object.hasOwn(event.delta,k))||!dimensions.every(k=>!Object.hasOwn(event.delta,k)||Number.isFinite(event.delta[k])))return {state,applied:false,reason:'invalid-event'};
 const previous=state||{},applied=previous.appliedEventIds||[];
 if(applied.includes(event.id))return {state:previous,applied:false,reason:'already-applied'};
 const key=JSON.stringify([event.sourceId,event.targetId]),relations=previous.relations||{},base=relations[key]||event.initial||master?.defaultPersonal||{},next={};
 for(const k of dimensions){const v=Number.isFinite(base[k])?base[k]:0;next[k]=Math.max(min,Math.min(max,v+(event.delta[k]??0)));}
 return {state:{...previous,relations:{...relations,[key]:next},appliedEventIds:[...applied,event.id]},applied:true,relationship:next};
}
export function resolveDailyActivity(character,hour){
 if(!Number.isFinite(hour))return null;
 const p=character?.profile,r=p?.dailyRoutine,f=p?.storyPlacement?.facilityPlacement;if(!r||!f)return null;
 const h=((hour%24)+24)%24,night=r.shift==='night',wake=night?18:r.wakeHour,sleep=night?8:r.sleepHour;
 if(!Number.isFinite(wake)||!Number.isFinite(sleep))return null;
 const elapsed=(h-wake+24)%24,awake=(sleep-wake+24)%24;
 if(elapsed>=awake)return {activity:'sleep',facilityType:f.homeType};
 if(elapsed>=1&&elapsed<(night?12:9))return {activity:'work',facilityType:f.workType};
 return {activity:'leisure',facilityType:f.leisureType??f.homeType};
}
export function findFacilityRoute(nodes,links,startId,endId){
 const ids=new Set((nodes||[]).map(n=>n.id));if(!ids.has(startId)||!ids.has(endId))return null;
 const dist=new Map([[startId,0]]),prev=new Map(),pending=new Set(ids);
 const adjacency=new Map();for(const l of links||[]){if(l.enabled===false||l.walkable!==true||!ids.has(l.from)||!ids.has(l.to)||!Number.isFinite(l.cost)||l.cost<=0)continue;const add=(a,b)=>{if(!adjacency.has(a))adjacency.set(a,[]);adjacency.get(a).push({to:b,link:l});};add(l.from,l.to);if(l.bidirectional===true)add(l.to,l.from);}
 while(pending.size){let u=null,best=Infinity;for(const id of pending){const v=dist.get(id)??Infinity;if(v<best){u=id;best=v;}}if(u===null)break;pending.delete(u);if(u===endId){const steps=[];let v=u;while(v!==startId){const p=prev.get(v);steps.unshift({from:p.from,to:v,linkId:p.link.id,type:p.link.type});v=p.from;}return {cost:best,steps};}for(const e of adjacency.get(u)||[]){const n=best+e.link.cost;if(pending.has(e.to)&&n<(dist.get(e.to)??Infinity)){dist.set(e.to,n);prev.set(e.to,{from:u,link:e.link});}}}
 return null;
}
export function buildMultiFloorFacility(facility,{floors=[],obstacles=[],links=[],spacing=1.5,edgeMargin=.6,radius=.35,height=1.8}={}){
 const points=[],levels=[],ids=new Set();
 for(const floor of floors){if(!floor.id||ids.has(floor.id)||!Array.isArray(floor.position)||!floor.dimensions)continue;ids.add(floor.id);
 const walkable=createFacilityWalkability({floors:floor.supports||[],obstacles:[...obstacles,...(floor.obstacles||[])],radius,height});
 const result=buildFacilitySpawnPoints({...facility,...floor,id:facility.id+':'+floor.id,capacity:floor.capacity},{spacing,edgeMargin,isWalkable:walkable});
 points.push(...result.spawnPoints.map(p=>({...p,floorId:floor.id})));levels.push({id:floor.id,capacity:result.capacity});
 }
 const transitions=links.filter(l=>['stairs','elevator','ramp'].includes(l.type)&&ids.has(l.fromFloorId)&&ids.has(l.toFloorId)&&l.fromFloorId!==l.toFloorId&&l.enabled!==false).map(l=>({...l,status:'requires-navigation-validation'}));
 const limit=Number.isInteger(facility.capacity)&&facility.capacity>=0?facility.capacity:points.length;
 return {...facility,capacity:Math.min(limit,points.length),spawnPoints:points,levels,transitions};
}
export function createFacilityWalkability({floors=[],obstacles=[],radius=.35,height=1.8,tolerance=.08}={}){
 const valid=b=>Array.isArray(b?.min)&&Array.isArray(b?.max)&&b.min.length===3&&b.max.length===3&&b.min.every((v,i)=>Number.isFinite(v)&&Number.isFinite(b.max[i])&&v<=b.max[i]);
 const supports=floors.filter(b=>valid(b)&&b.walkable===true),blocks=obstacles.filter(b=>valid(b)&&b.collisionEnabled!==false);
 return p=>{
 if(!Array.isArray(p)||p.length!==3||!p.every(Number.isFinite)||![radius,height,tolerance].every(Number.isFinite)||radius<=0||height<=0||tolerance<0)return false;
 const [x,y,z]=p;
 if(!supports.some(b=>Math.abs(y-b.max[1])<=tolerance&&x-radius>=b.min[0]&&x+radius<=b.max[0]&&z-radius>=b.min[2]&&z+radius<=b.max[2]))return false;
 return !blocks.some(b=>b.max[1]>y+tolerance&&b.min[1]<y+height&&x+radius>b.min[0]&&x-radius<b.max[0]&&z+radius>b.min[2]&&z-radius<b.max[2]);
 };
}
export function buildFacilitySpawnPoints(facility,{spacing=1.5,edgeMargin=.6,isWalkable}={}){
 const {id,position,dimensions,yaw=0}=facility||{},w=dimensions?.width,d=dimensions?.depth;
 if(!id||!Array.isArray(position)||position.length!==3||!position.every(Number.isFinite)||![w,d,spacing,edgeMargin,yaw].every(Number.isFinite)||spacing<=0||edgeMargin<0||w<2*edgeMargin||d<2*edgeMargin||typeof isWalkable!=='function')return {capacity:0,spawnPoints:[],status:'requires-walkable-floor'};
 const nx=Math.min(128,Math.floor((w-2*edgeMargin)/spacing)+1),nz=Math.min(128,Math.floor((d-2*edgeMargin)/spacing)+1),points=[];
 const limit=Number.isInteger(facility.capacity)&&facility.capacity>=0?Math.min(facility.capacity,512):512;
 for(let z=0;z<nz&&points.length<limit;z++)for(let x=0;x<nx&&points.length<limit;x++){
 const u=(x-(nx-1)/2)*spacing,v=(z-(nz-1)/2)*spacing;
 const p=[position[0]+u*Math.cos(yaw)+v*Math.sin(yaw),position[1],position[2]-u*Math.sin(yaw)+v*Math.cos(yaw)];
 if(isWalkable(p,facility)===true)points.push({id:id+':'+x+':'+z,position:p,walkable:true});
 }
 return {capacity:points.length,spawnPoints:points,status:'validated-by-caller'};
}
export function resolveCharacterPlacements(characters,facilities,{territoryId,chapter,playerId,loadedFacilityIds}={}) {
 const loaded=new Set(loadedFacilityIds||[]),used=new Map(),seen=new Set(),placements=[],unresolved=[];
 for(const c of characters||[]){
  if(!c?.id||seen.has(c.id))continue;seen.add(c.id);
  if(c.id.startsWith('commander-')&&c.id!==playerId)continue;
  const p=c.profile?.storyPlacement,f=p?.facilityPlacement;if(!p||!f)continue;
  const event=p.events?.find(e=>e.chapter===chapter);
  const region=event?.territoryId??p.territoryId??p.initialTerritoryId;
  if(region!==territoryId)continue;
  const type=f.facilityType??f.workType??f.homeType;
  const candidates=(facilities||[]).filter(x=>x.territoryId===region&&x.type===type&&loaded.has(x.id)&&Number.isInteger(x.capacity)&&x.capacity>0);
  let placed=false;
  for(const x of candidates){const taken=used.get(x.id)||new Set();const point=(x.spawnPoints||[]).find(s=>s.id&&!taken.has(s.id)&&s.walkable===true&&Array.isArray(s.position)&&s.position.length===3&&s.position.every(Number.isFinite));if(taken.size>=x.capacity||!point)continue;taken.add(point.id);used.set(x.id,taken);placements.push({characterId:c.id,facilityId:x.id,spawnPointId:point.id,position:[...point.position]});placed=true;break;}
  if(!placed)unresolved.push({characterId:c.id,territoryId:region,facilityType:type,reason:'no-loaded-walkable-capacity'});
 }
 return {placements,unresolved};
}
export function resolveObjectMass(def,physicsMaster,{meshVolume=null,scale=1}={}){const p=def?.physics||{},d=def?.dimensions||{},density=physicsMaster?.materialProfiles?.[p.materialProfile]?.density;const positive=v=>Number.isFinite(v)&&v>0;if(!positive(scale))return {massKg:null,source:'invalid-scale'};if(positive(p.massKg))return {massKg:p.massKg*scale**3,source:'explicit'};if(!positive(density))return {massKg:null,source:'missing-density'};let volume=meshVolume,source='mesh-volume';if(!positive(volume)){if(![d.width,d.height,d.depth].every(positive)||!positive(p.solidFraction)||p.solidFraction>1)return {massKg:null,source:'missing-volume'};volume=d.width*d.height*d.depth*p.solidFraction;source='bounding-volume-estimate'}return {massKg:density*volume*scale**3,source};}
export function elevationSurfaceAt(prop,x,z){const g=prop?.geometryProfile,d=g?.dimensions,type=g?.model?.type,s=prop?.scale||1;if(!d||!prop.position||!['ramp','step','cliff','stairs'].includes(type)||![d.width,d.depth,d.height,s].every(v=>Number.isFinite(v)&&v>0))return null;const [px,py,pz]=prop.position,a=prop.yaw||0,dx=(x-px)/s,dz=(z-pz)/s,u=dx*Math.cos(a)-dz*Math.sin(a),v=dx*Math.sin(a)+dz*Math.cos(a);if(Math.abs(u)>d.width/2||Math.abs(v)>d.depth/2)return null;const t=Math.max(0,Math.min(1,v/d.depth+.5)),n=Math.max(1,Math.min(64,Math.ceil(d.height/.2))),h=type==='ramp'?d.height*t:type==='stairs'?d.height*Math.min(n,Math.floor(t*n)+1)/n:d.height;return {height:py+h*s,walkable:g.collision?.walkable===true,type};}
export function heightAt(map,x,z){const h=map.heights;if(!h)return 0;const i=Math.max(0,Math.min(map.width-1,Math.floor(x))),j=Math.max(0,Math.min(map.height-1,Math.floor(z))),u=Math.max(0,Math.min(1,x-i)),v=Math.max(0,Math.min(1,z-j)),k=j*(map.width+1)+i,a=h[k],b=h[k+1],c=h[k+map.width+1],d=h[k+map.width+2];return u+v<=1?a+(b-a)*u+(c-a)*v:d+(c-d)*(1-u)+(b-d)*(1-v)}
const frameYield=()=>new Promise(r=>setTimeout(r,0));
async function prepareFarGroundData(p){const f=p.scenery?.ground;if(!f)return null;const pos=[],colors=[],uv=[],s=p.tileSize||5,[ox,oz]=f.offset;const palette=id=>/^water/.test(id)?0x426c83:/^road|^dirt/.test(id)?0x9a8060:/^rock|^stone/.test(id)?0x89877f:0x647c48;for(let z=0;z<f.height;z++){if(z%8===0)await frameYield();for(let x=0;x<f.width;x++){const a=ox+x*s,b=oz+z*s;if(a>=0&&b>=0&&a<p.width*s&&b<p.height*s)continue;const stride=f.width+1,h=(i,j)=>f.heights[j*stride+i],col=new THREE.Color(palette(f.tiles[z*f.width+x]));const v=[[a,h(x,z),b],[a,h(x,z+1),b+s],[a+s,h(x+1,z),b],[a+s,h(x+1,z+1),b+s]];for(const i of [0,1,2,2,1,3]){pos.push(...v[i]);colors.push(col.r,col.g,col.b);uv.push(v[i][0]/s,v[i][2]/s)}}}return {pos:new Float32Array(pos),colors:new Float32Array(colors),uv:new Float32Array(uv)};}
function canvasOf(w,h){const c=document.createElement('canvas');c.width=w;c.height=h;return c}
function toBlob(c,type,quality){return new Promise((resolve,reject)=>c.toBlob(b=>b?resolve(b):reject(Error('画像生成失敗')),type,quality))}
export async function compileMap(map,defs,person,tileSize,progress=()=>{},objectMaster=null,previous=null){
  if(map.tiles.length!==map.width*map.height||map.tiles.some(id=>!defs.has(id)))throw Error('マップデータが不正です');
  const start=performance.now(),sources=new Map(),chunks=[],collision=map.tiles.map(id=>defs.get(id).walkable?1:0);
  async function prepareSource(id){if(sources.has(id))return;
    progress('素材画像を準備: '+id);await frameYield();
    const c=canvasOf(512,512),n=canvasOf(512,512),cg=c.getContext('2d'),ng=n.getContext('2d');
    if(['grass','dirt','road','water','stone','sand'].includes(defs.get(id).baseTileId||id)){
      const t=surface(defs.get(id).baseTileId||id,defs.get(id).color,id,'terrain');cg.putImageData(new ImageData(new Uint8ClampedArray(t.map.image.data),t.map.image.width,t.map.image.height),0,0);ng.putImageData(new ImageData(new Uint8ClampedArray(t.normalMap.image.data),t.normalMap.image.width,t.normalMap.image.height),0,0);t.map.dispose();t.normalMap.dispose();
    }else{cg.fillStyle=defs.get(id).color;cg.fillRect(0,0,512,512);ng.fillStyle='rgb(128,128,255)';ng.fillRect(0,0,512,512)}
    sources.set(id,{c,n});
  }
  const total=Math.ceil(map.width/CHUNK)*Math.ceil(map.height/CHUNK),prior=new Map((previous?.width===map.width&&previous?.height===map.height&&previous?.tileSize===tileSize?previous.chunks:[]).map(c=>[c.x+','+c.y,c]));let reusedChunks=0;
  const origin=map.continentOrigin,priorOrigin=previous?.continentOrigin;
  const shifted=Array.isArray(origin)&&Array.isArray(priorOrigin)&&previous.tileSize===tileSize;
  const dx=shifted?(origin[0]-priorOrigin[0])/tileSize:0,dz=shifted?(origin[1]-priorOrigin[1])/tileSize:0;
  const edgeProfile=(x,y,w,h,width,height)=>[x===0,y===0,x+w===width,y+h===height].join(',');
  for(let y=0;y<map.height;y+=CHUNK)for(let x=0;x<map.width;x+=CHUNK){
    progress('地面・道路を統合 '+(chunks.length+1)+' / '+total);await frameYield();
    const w=Math.min(CHUNK,map.width-x),h=Math.min(CHUNK,map.height-y),ids=[],heightValues=[];for(let j=Math.max(0,y-1);j<Math.min(map.height,y+h+1);j++)for(let i=Math.max(0,x-1);i<Math.min(map.width,x+w+1);i++)ids.push(map.tiles[j*map.width+i]);for(let j=y;j<=y+h;j++)for(let i=x;i<=x+w;i++)heightValues.push(map.heights?.[j*(map.width+1)+i]??0);const unique=[...new Set(ids)],chunkKey=JSON.stringify([1,x,y,w,h,ids,heightValues,unique.map(id=>defs.get(id))]),old=prior.get((x+dx)+','+(y+dz));if(old?.chunkKey){const expected=JSON.stringify([1,x+dx,y+dz,w,h,ids,heightValues,unique.map(id=>defs.get(id))]);if(old.chunkKey===expected&&edgeProfile(x,y,w,h,map.width,map.height)===edgeProfile(old.x,old.y,old.w,old.h,previous.width,previous.height)){chunks.push(dx||dz?{...old,x,y,chunkKey}:old);reusedChunks++;continue;}}for(const id of unique)await prepareSource(id);const c=canvasOf(w*PIXELS,h*PIXELS),n=canvasOf(c.width,c.height),cg=c.getContext('2d'),ng=n.getContext('2d');
    for(let j=0;j<h;j++)for(let i=0;i<w;i++){const tx=x+i,tz=y+j,id=map.tiles[tz*map.width+tx],t=sources.get(id);cg.drawImage(t.c,i*PIXELS,j*PIXELS,PIXELS,PIXELS);ng.drawImage(t.n,i*PIXELS,j*PIXELS,PIXELS,PIXELS);
      // Bake soft land-material transitions; water boundaries stay exact for shoreline masks.
      for(const [dx,dz] of [[-1,0],[1,0],[0,-1],[0,1]]){const ax=tx+dx,az=tz+dz;if(ax<0||az<0||ax>=map.width||az>=map.height)continue;const other=map.tiles[az*map.width+ax];if(other===id||((environmentFlags(defs.get(id))|environmentFlags(defs.get(other)))&4))continue;const neighbor=sources.get(other),p=PIXELS,band=16,ox=i*p,oy=j*p;const bx=dx<0?0:dx>0?p-band:0,by=dz<0?0:dz>0?p-band:0,bw=dx?band:p,bh=dz?band:p;
      for(let k=0;k<band;k++){const q=1-k/band,alpha=.5*q*q,xx=dx<0?bx+k:dx>0?bx+band-1-k:bx,yy=dz<0?by+k:dz>0?by+band-1-k:by,sw=dx?1:bw,sh=dz?1:bh;for(const [ctx,img] of [[cg,neighbor.c],[ng,neighbor.n]]){ctx.globalAlpha=alpha;ctx.drawImage(img,xx*4,yy*4,sw*4,sh*4,ox+xx,oy+yy,sw,sh);ctx.globalAlpha=1}}}
    }
    const [color,normal]=await Promise.all([toBlob(c,'image/webp',.92),toBlob(n,'image/png')]);const heights=Array.from({length:(w+1)*(h+1)},(_,i)=>map.heights?.[(y+Math.floor(i/(w+1)))*(map.width+1)+x+i%(w+1)]??0);const environmentMask=Array.from({length:w*h},(_,i)=>environmentFlags(defs.get(map.tiles[(y+Math.floor(i/w))*map.width+x+i%w])).toString(16)).join('');const waterEdges=Array.from({length:w*h},(_,k)=>{if(!(parseInt(environmentMask[k],16)&4))return '0';const i=x+k%w,j=y+Math.floor(k/w);let bits=0;for(const [dx,dz,bit] of [[-1,0,1],[1,0,2],[0,-1,4],[0,1,8]]){const a=i+dx,b=j+dz;if(a>=0&&b>=0&&a<map.width&&b<map.height&&!(environmentFlags(defs.get(map.tiles[b*map.width+a]))&4))bits|=bit}return bits.toString(16)}).join('');chunks.push({x,y,w,h,color,normal,heights,environmentMask,waterEdges,chunkKey});
  }
  const bakedBuildings=map.buildings?.length?bakeBuildings(map,objectMaster):null;
  const bakedSceneryBuildings=map.scenery?.buildings?.length?bakeBuildings({...map,buildings:map.scenery.buildings},objectMaster):null;
  const preparedBuildingData=await fetchPreparedBuildingManifest(bakedBuildings);
  const farGroundData=await prepareFarGroundData({...map,tileSize});
  // Conservative footprint of each compiled assembly, including entrances.
  const footprints=(bakedBuildings?.placements||[]).map(p=>{
   const c=Math.cos(p.yaw),s=Math.sin(p.yaw),k=p.scale;
   const points=bakedBuildings.definitions[p.objectId].leaves.flatMap(l=>l.corners.map(([x,y,z])=>[p.position[0]+k*(c*x+s*z),p.position[2]+k*(-s*x+c*z)]));
   return {minX:Math.min(...points.map(v=>v[0])),maxX:Math.max(...points.map(v=>v[0])),minZ:Math.min(...points.map(v=>v[1])),maxZ:Math.max(...points.map(v=>v[1]))};
  });
  const clearRails=(map.guardrails||[]).filter(r=>{
   const dx=Math.abs(Math.cos(r.yaw))*r.length/2+.5,dz=Math.abs(Math.sin(r.yaw))*r.length/2+.5;
   return !footprints.some(b=>r.x+dx>=b.minX-1&&r.x-dx<=b.maxX+1&&r.z+dz>=b.minZ-1&&r.z-dz<=b.maxZ+1);
  });
  return {format:'sr-map-baked-v1',width:map.width,height:map.height,tileSize,tiles:map.tiles.slice(),...(map.continentId?{continentId:map.continentId}:{}),...(map.stageId?{stageId:map.stageId}:{}),...(map.layoutRevision?{layoutRevision:map.layoutRevision}:{}),continentOrigin:map.continentOrigin?.slice(),heights:map.heights,enemies:structuredClone(map.enemies||[]),spawn:structuredClone(map.spawn),person:structuredClone(person),collision,chunks,guardrails:structuredClone(clearRails).map(r=>{if(!['guardrail-wood','guardrail-stone'].includes(r.objectId))return r;const catalog=Array.isArray(objectMaster)?objectMaster:objectMaster?.objects;const def=objectMaster instanceof Map?objectMaster.get(r.objectId):Array.isArray(catalog)?catalog.find(x=>x.id===r.objectId):objectMaster?.[r.objectId];return def?.dimensions?{...r,geometryProfile:{dimensions:structuredClone(def.dimensions),material:def.material}}:r}),props:structuredClone(map.props||[]).map(q=>{const catalog=Array.isArray(objectMaster)?objectMaster:objectMaster?.objects;const def=objectMaster instanceof Map?objectMaster.get(q.objectId):Array.isArray(catalog)?catalog.find(x=>x.id===q.objectId):objectMaster?.[q.objectId];return (['signpost','milestone','ramp','step','cliff','stairs'].includes(def?.model?.type))&&def.dimensions?{...q,geometryProfile:{dimensions:structuredClone(def.dimensions),material:def.material,model:structuredClone(def.model),collision:structuredClone(def.collision)}}:q}),vegetation:structuredClone(map.vegetation||[]),scenery:structuredClone(map.scenery||null),sceneryBuildings:bakedSceneryBuildings,farGroundData,interior:map.interior?{...structuredClone(map.interior),tiles:map.tiles.slice()}:null,buildings:bakedBuildings,...(preparedBuildingData??{}),enablePreparedBuildingPrefetch:!!preparedBuildingData?.buildingPreparedManifest,enablePreparedBuildingSwap:!!preparedBuildingData?.buildingPreparedManifest,freezeLegacyBuildingFallback:false,sourceKey:JSON.stringify([map,person,tileSize,[...defs.values()],8,objectMaster?.objects?objectMasterRevision(objectMaster):null]),metrics:{reusedChunks,rebuiltChunks:chunks.length-reusedChunks,beforeTriangles:map.tiles.length*2,afterTriangles:chunks.reduce((n,c)=>n+(c.heights.every(h=>h===c.heights[0])?2:c.w*c.h*2),0),imageBytes:chunks.reduce((n,c)=>n+c.color.size+c.normal.size,0),compileMs:performance.now()-start}};
}
function validatePackage(p){
 if(p?.enemies!==undefined&&(!Array.isArray(p.enemies)||p.enemies.length>2000||p.enemies.some(e=>typeof e.id!=='string'||e.objectId!=='enemy-commander-female'||!Array.isArray(e.position)||e.position.length!==3||!e.position.every(Number.isFinite))))throw Error('敵配置データが不正です');
 if(p?.guardrails!==undefined&&(!Array.isArray(p.guardrails)||p.guardrails.length>100000||p.guardrails.some(r=>!['guardrail-wood','guardrail-stone'].includes(r.objectId)||![r.x,r.y,r.z,r.yaw,r.length].every(Number.isFinite)||r.length<=0||r.length>5.01)))throw Error('ガードレール配置データが不正です');
  if(p?.format!=='sr-map-baked-v1'||!Number.isInteger(p.width)||!Number.isInteger(p.height)||p.width<1||p.height<1||!Number.isFinite(p.tileSize)||p.tileSize<=0||p.collision?.length!==p.width*p.height||!p.person||!p.spawn||!Array.isArray(p.chunks)||!p.chunks.length)throw Error('最適化済みマップが不正です');
  if(p.tiles!==undefined&&(!Array.isArray(p.tiles)||p.tiles.length!==p.width*p.height||p.tiles.some(t=>typeof t!=='string')))throw Error('保存済み2Dタイルが不正です');
  if(p.chunks.some(c=>c.waterEdges!==undefined&&(typeof c.waterEdges!=='string'||c.waterEdges.length!==c.w*c.h||!/^[0-9a-f]+$/.test(c.waterEdges))))throw Error('水際マスクが不正です');
  if(p.chunks.some(c=>c.environmentMask!==undefined&&(typeof c.environmentMask!=='string'||c.environmentMask.length!==c.w*c.h||!/^[0-9a-f]+$/.test(c.environmentMask))))throw Error('環境マスクが不正です');
  if(p.chunks.some(c=>!(c.color instanceof Blob)||!(c.normal instanceof Blob)||![c.x,c.y,c.w,c.h].every(Number.isInteger)||c.w<1||c.h<1||c.x<0||c.y<0||c.x+c.w>p.width||c.y+c.h>p.height))throw Error('チャンクデータが不正です');
}
function database(){return new Promise((res,rej)=>{const r=indexedDB.open('silver-reign-map-packages',1);r.onupgradeneeded=()=>r.result.createObjectStore('maps');r.onsuccess=()=>res(r.result);r.onerror=()=>rej(r.error)})}
export async function saveMapPackage(p){validatePackage(p);const db=await database();try{await new Promise((res,rej)=>{const t=db.transaction('maps','readwrite');t.objectStore('maps').put(p,'dev');t.oncomplete=res;t.onerror=()=>rej(t.error);t.onabort=()=>rej(t.error)})}finally{db.close()}}
export async function loadMapPackage(){const db=await database();try{return await new Promise((res,rej)=>{const r=db.transaction('maps').objectStore('maps').get('dev');r.onsuccess=()=>res(r.result);r.onerror=()=>rej(r.error)})}finally{db.close()}}
const dataURL=b=>new Promise((res,rej)=>{const r=new FileReader();r.onload=()=>res(r.result);r.onerror=()=>rej(r.error);r.readAsDataURL(b)});
export async function exportMapPackage(p){validatePackage(p);const chunks=await Promise.all(p.chunks.map(async c=>({...c,color:await dataURL(c.color),normal:await dataURL(c.normal)})));return new Blob([JSON.stringify({...p,chunks,sourceKey:undefined})],{type:'application/json'})}
export async function importMapPackage(raw){if(raw?.format!=='sr-map-baked-v1')throw Error('マップ形式が不正です');const decode=async url=>{if(typeof url!=='string'||!/^data:image\/(png|webp);base64,/.test(url))throw Error('画像形式が不正です');return (await fetch(url)).blob()};const p={...raw,chunks:await Promise.all(raw.chunks.map(async c=>({...c,color:await decode(c.color),normal:await decode(c.normal)})))};validatePackage(p);return p}

export function createMapRenderer(canvas,{drawDiagnostics=false,fastWorld=false}={}){
const renderer=new THREE.WebGLRenderer({canvas,antialias:!fastWorld,powerPreference:'high-performance'});renderer.setPixelRatio(Math.min(devicePixelRatio,1.5));const scene=new THREE.Scene();scene.background=new THREE.Color(0xa5c3d2);scene.fog=new THREE.Fog(0xa5c3d2,85,165);const camera=new THREE.PerspectiveCamera(65,1,.1,220);const skyLight=new THREE.HemisphereLight(0xffffff,0x65704e,2);scene.add(skyLight);const light=new THREE.DirectionalLight(0xffffff,2);light.position.set(20,35,15);scene.add(light);const localLights=Array.from({length:4},()=>{const l=new THREE.PointLight(0xffb66b,0,1,2);scene.add(l);return l;});let lightPackage=null,lightSources=[],lightSelection=[],lastLightAt=-Infinity,lightWeather={night:false,weather:'clear'};const terrain=new THREE.Group();scene.add(terrain);const terrainFallback=new THREE.Group();scene.add(terrainFallback);function clearTerrainFallback(){flatTerrainFallbackIndex.clear();for(const m of [...terrainFallback.children]){terrainFallback.remove(m);m.dispose?.();m.geometry.dispose();m.material.dispose()}}// Group flat fallback chunks by spatial cell and preserve individual LOD handles.
function planFlatTerrainFallbacks(p){const groups=new Map();for(const c of p.chunks){if(c.heights&&!c.heights.every(h=>h===c.heights[0]))continue;const key=Math.floor(c.x/(CHUNK*2))+','+Math.floor(c.y/(CHUNK*2));if(!groups.has(key))groups.set(key,[]);groups.get(key).push({key:c.x+','+c.y,position:[(c.x+c.w/2)*p.tileSize,(c.heights?.[0]??0)-.025,(c.y+c.h/2)*p.tileSize],size:[c.w*p.tileSize,c.h*p.tileSize]});}return groups;}
function createFlatTerrainFallbackBatch(entries){
 const geometry=new THREE.PlaneGeometry(1,1);geometry.rotateX(-Math.PI/2);
 const mesh=new THREE.InstancedMesh(geometry,new THREE.MeshStandardMaterial({color:0x647c48,roughness:1}),entries.length);
 const slots=new Map(),o=new THREE.Object3D();
 entries.forEach((entry,i)=>{o.position.set(...entry.position);o.scale.set(entry.size[0],1,entry.size[1]);o.updateMatrix();mesh.setMatrixAt(i,o.matrix);slots.set(entry.key,{slot:i,matrix:o.matrix.clone(),visible:true});});
 mesh.instanceMatrix.needsUpdate=true;mesh.computeBoundingSphere();mesh.userData.terrainFallbackSlots=slots;return mesh;
}
function setFlatTerrainFallbackVisible(mesh,key,visible){
 const slots=mesh.userData.terrainFallbackSlots,entry=slots?.get(key);if(!entry)return false;
 if(entry.visible===visible)return true;
 mesh.setMatrixAt(entry.slot,visible?entry.matrix:new THREE.Matrix4().makeScale(0,0,0));
 entry.visible=visible;mesh.instanceMatrix.needsUpdate=true;
 mesh.visible=[...slots.values()].some(slot=>slot.visible);
 return true;
}
const flatTerrainFallbackIndex=new Map();
function findTerrainFallback(key){return flatTerrainFallbackIndex.get(key)||terrainFallback.children.find(q=>q.userData.chunkKey===key);}
function showTerrainFallback(mesh,key,visible){if(!setFlatTerrainFallbackVisible(mesh,key,visible))mesh.visible=visible;}
let fallbackPackage=null;function updateTerrainFallback(p,forceKey=null){if(fallbackPackage!==p){clearTerrainFallback();fallbackPackage=p;const loadedKeys=new Set(terrain.children.map(m=>m.userData.chunkKey));for(const entries of planFlatTerrainFallbacks(p).values()){const mesh=createFlatTerrainFallbackBatch(entries);terrainFallback.add(mesh);for(const entry of entries){flatTerrainFallbackIndex.set(entry.key,mesh);if(loadedKeys.has(entry.key))showTerrainFallback(mesh,entry.key,false);}}}const loaded=new Set(terrain.children.map(m=>m.userData.chunkKey)),existing=new Set(terrainFallback.children.map(m=>m.userData.chunkKey));for(const c of p.chunks){if((loaded.has(c.x+','+c.y)&&forceKey!==c.x+','+c.y)||existing.has(c.x+','+c.y)||flatTerrainFallbackIndex.has(c.x+','+c.y))continue;const flat=!c.heights||c.heights.every(h=>h===c.heights[0]);const g=new THREE.PlaneGeometry(c.w*p.tileSize,c.h*p.tileSize,flat?1:c.w,flat?1:c.h);g.rotateX(-Math.PI/2);const pos=g.attributes.position;for(let i=0;i<pos.count;i++)pos.setY(i,(flat?(c.heights?.[0]??0):(c.heights?.[i]??0))-.025);if(!flat)g.computeVertexNormals();const m=new THREE.Mesh(g,new THREE.MeshStandardMaterial({color:0x647c48,roughness:1}));m.position.set((c.x+c.w/2)*p.tileSize,0,(c.y+c.h/2)*p.tileSize);m.userData.chunkKey=c.x+','+c.y;terrainFallback.add(m)}}const buildings=new THREE.Group();scene.add(buildings);const roadside=new THREE.Group();scene.add(roadside);const actor=new THREE.Group();scene.add(actor);const enemyView=createPreviewEnemyView(renderer,scene);let cameraZoom=null,cameraPackage=null,environmentKey=null;const cameraSample=new THREE.Vector3();const coarsePointer=typeof matchMedia==='function'&&matchMedia('(pointer:coarse)').matches;let baked=null,signature='',actorKey='',lastW=0,lastH=0,hero=null,heroAction=null,heroMixer=null,heroClips=[];const matrix=new THREE.Matrix4();const surfaces=new Map();
const envClock={value:0},envSnow={value:0},envWind={value:.3};
const envQuality={value:1};let qualityLevel=0,frameSum=0,frameCount=0,qualityAt=0,goodWindows=0,lastFrame=0;
let footLast=null,footSide=1,footMarks=[],footDirty=new Set(),footChunks=new Map(),footFadeAt=0;
let envTint=null;let envSeason='spring',envIndex=new Map(),envKey='',envLast=0,grassMesh=null,grassTexture=null;
function grassInit(){
 if(grassMesh)return;
 const c=canvasOf(mobileTextureLimit('grass'),mobileTextureLimit('grass')),g=c.getContext('2d');g.scale(mobileTextureLimit('grass')/512,mobileTextureLimit('grass')/512);
 let seed=713;const rnd=()=>((seed=Math.imul(seed,1664525)+1013904223|0)>>>0)/4294967296;
 for(let i=0;i<42;i++){const x=75+rnd()*362,h=120+rnd()*365,w=3+rnd()*10,bend=(rnd()-.5)*160,tip=x+bend;const grad=g.createLinearGradient(x,510,tip,510-h);grad.addColorStop(0,'#304321');grad.addColorStop(.55,['#537b31','#729343','#41672c'][i%3]);grad.addColorStop(1,'#a8bd67');g.fillStyle=grad;g.beginPath();g.moveTo(x-w,510);g.quadraticCurveTo(x+bend*.2-w,510-h*.55,tip,510-h);g.quadraticCurveTo(x+bend*.35+w,510-h*.48,x+w,510);g.fill();g.strokeStyle='rgba(190,210,120,.38)';g.lineWidth=1;g.beginPath();g.moveTo(x,510);g.quadraticCurveTo(x+bend*.2,510-h*.55,tip,510-h);g.stroke()}
 grassTexture=new THREE.CanvasTexture(c);grassTexture.colorSpace=THREE.SRGBColorSpace;
 const geo=new THREE.PlaneGeometry(.75,.65);geo.translate(0,.325,0);
 const mat=new THREE.MeshBasicMaterial({map:grassTexture,alphaTest:.48,side:THREE.DoubleSide});
 mat.onBeforeCompile=sh=>{sh.uniforms.envClock=envClock;sh.uniforms.envWind=envWind;sh.vertexShader='uniform float envClock; uniform float envWind;\n'+sh.vertexShader;sh.vertexShader=sh.vertexShader.replace('#include <begin_vertex>',`#include <begin_vertex>
 vec3 root=instanceMatrix[3].xyz;vec2 d=cameraPosition.xz-root.xz;vec2 right=normalize(vec2(d.y,-d.x)+vec2(.0001));float sway=0.0;float dist2=dot(d,d);if(dist2<${(ERYNDOR_LEGACY_OPTIMIZATION.grass.swayStopM**2).toFixed(1)}){sway=sin(envClock*2.0+dot(root.xz,vec2(.8,.43)))*envWind*position.y*position.y*(1.0-smoothstep(${(ERYNDOR_LEGACY_OPTIMIZATION.grass.swayFadeStartM**2).toFixed(1)},${(ERYNDOR_LEGACY_OPTIMIZATION.grass.swayStopM**2).toFixed(1)},dist2));}transformed.xz=right*position.x+vec2(sway,sway*.3);`);};
 grassMesh=new THREE.InstancedMesh(geo,mat,1000);grassMesh.count=0;grassMesh.frustumCulled=false;grassMesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);scene.add(grassMesh);
}
function indexEnvironment(p){footLast=null;footMarks=[];footDirty.clear();footChunks=new Map(terrain.children.filter(m=>m.userData.footUniform).map(m=>[m.userData.chunkKey,m]));envIndex=new Map(p.chunks.map(c=>[c.x+','+c.y,c]));envKey='';if(grassMesh)grassMesh.count=0}
let grassBuildingPackage=null;const grassBuildingIndex=new Map();function grassUnderBuilding(p,x,z){if(grassBuildingPackage!==p){grassBuildingPackage=p;grassBuildingIndex.clear();for(const q of p?.buildings?.placements||[]){const b=p.buildings.definitions[q.objectId]?.bounds;if(!b||!q.scale)continue;const radius=Math.hypot(Math.max(Math.abs(b.min[0]),Math.abs(b.max[0])),Math.max(Math.abs(b.min[2]),Math.abs(b.max[2])))*Math.abs(q.scale);for(let j=Math.floor((q.position[2]-radius)/30);j<=Math.floor((q.position[2]+radius)/30);j++)for(let i=Math.floor((q.position[0]-radius)/30);i<=Math.floor((q.position[0]+radius)/30);i++){const key=i+','+j;if(!grassBuildingIndex.has(key))grassBuildingIndex.set(key,[]);grassBuildingIndex.get(key).push(q);}}}for(const q of grassBuildingIndex.get(Math.floor(x/30)+','+Math.floor(z/30))||[]){const b=p.buildings.definitions[q.objectId]?.bounds;if(!b||!q.scale)continue;const dx=x-q.position[0],dz=z-q.position[2],a=q.yaw||0,u=(dx*Math.cos(a)-dz*Math.sin(a))/q.scale,v=(dx*Math.sin(a)+dz*Math.cos(a))/q.scale;if(u>=b.min[0]&&u<=b.max[0]&&v>=b.min[2]&&v<=b.max[2])return true}return false}
let grassSlotKeys=[];let grassCachePackage=null;const grassPlacementCache=new Map();function updateGrass(p,x,z,now,yaw=0,speed=0){if(grassCachePackage!==p){grassPlacementCache.clear();grassCachePackage=p;grassSlotKeys=[];}if(!p){if(grassMesh)grassMesh.count=0;return}const key=[Math.floor(x),Math.floor(z),envSeason,weatherType,qualityLevel].join(':');if(key===envKey||now-envLast<ERYNDOR_LEGACY_OPTIMIZATION.grass.updateIntervalMs)return;envKey=key;envLast=now;grassInit();let n=0,dirtyStart=Infinity,dirtyEnd=-1,grassPending=false,grassNewTiles=0;const size=p.tileSize,limit=ERYNDOR_LEGACY_OPTIMIZATION.grass.radiusByQualityM[qualityLevel],cap=ERYNDOR_LEGACY_OPTIMIZATION.grass.maxInstancesByQuality[qualityLevel],r=Math.ceil(limit/size),cx=Math.floor(x),cz=Math.floor(z),season=envSeason==='winter'?.2:envSeason==='autumn'?.7:1;grassMesh.material.color.set(envSeason==='autumn'?0xc9ae79:envSeason==='winter'?0xb4b49b:0xffffff);
 const prepare=(i,j)=>{if(i<0||j<0||i>=p.width||j>=p.height)return;const c=envIndex.get(Math.floor(i/CHUNK)*CHUNK+','+Math.floor(j/CHUNK)*CHUNK);if(!c?.environmentMask||!(parseInt(c.environmentMask[(j-c.y)*c.w+i-c.x],16)&1))return;const cacheKey=i+','+j;let placements=grassPlacementCache.get(cacheKey);if(!placements){if(grassNewTiles>=ERYNDOR_LEGACY_OPTIMIZATION.grass.maxNewTilesPerUpdate||!currentFrameBudget.reserve({estimatedMs:.2})){grassPending=true;return;}grassNewTiles++;placements=[];let seed=Math.imul(i+1,73856093)^Math.imul(j+1,19349663);const rnd=()=>((seed=Math.imul(seed,1664525)+1013904223|0)>>>0)/4294967296;for(let k=0;k<16;k++){const a=i+rnd(),b=j+rnd(),scale=.55+rnd()*.65;placements.push(grassUnderBuilding(p,a*size,b*size)?null:[a*size,heightAt(p,a,b),b*size,scale]);}grassPlacementCache.set(cacheKey,placements);if(grassPlacementCache.size>ERYNDOR_LEGACY_OPTIMIZATION.grass.cacheTiles)grassPlacementCache.delete(grassPlacementCache.keys().next().value);}return placements;};
 const add=(i,j,near)=>{if(n>=cap)return;const cacheKey=i+','+j;const placements=prepare(i,j);if(!placements)return;const count=Math.max(0,Math.floor((near?16:4)*season*(weatherType==='snow'?.5:1)));for(let k=0;k<count&&n<cap;k++){const q=placements[k];if(!q)continue;const [a,y,b,scale]=q;const slotKey=cacheKey+':'+k;if(grassSlotKeys[n]!==slotKey){matrix.makeScale(scale,scale,scale);matrix.setPosition(a,y,b);grassMesh.setMatrixAt(n,matrix);grassSlotKeys[n]=slotKey;dirtyStart=Math.min(dirtyStart,n);dirtyEnd=n;}n++}};
 const candidates=[];for(let j=cz-r;j<=cz+r;j++)for(let i=cx-r;i<=cx+r;i++){const d=Math.hypot(i+.5-x,j+.5-z)*size;if(d<=limit)candidates.push({i,j,d});}const lead=Math.min(ERYNDOR_LEGACY_OPTIMIZATION.grass.prefetchDistanceTiles,r,Math.max(0,speed)*5/size),px=x+Math.sin(yaw)*lead,pz=z+Math.cos(yaw)*lead;const priority=q=>q.d<=15?q.d:15+.25*(q.d-15)+.75*Math.max(0,Math.hypot(q.i+.5-px,q.j+.5-pz)*size-15);const preparationOrder=[...candidates].sort((a,b)=>priority(a)-priority(b));for(const q of preparationOrder){if(grassNewTiles>=ERYNDOR_LEGACY_OPTIMIZATION.grass.maxNewTilesPerUpdate)break;prepare(q.i,q.j);}candidates.sort((a,b)=>a.d-b.d);for(const {i,j,d} of candidates){if(n>=cap)break;add(i,j,d<=15);}if(speed>0.1&&cap>0&&grassNewTiles<ERYNDOR_LEGACY_OPTIMIZATION.grass.maxNewTilesPerUpdate){const aheadX=x+Math.sin(yaw)*Math.min(ERYNDOR_LEGACY_OPTIMIZATION.grass.prefetchDistanceTiles,r),aheadZ=z+Math.cos(yaw)*Math.min(ERYNDOR_LEGACY_OPTIMIZATION.grass.prefetchDistanceTiles,r);const pending=candidates.filter(q=>!grassPlacementCache.has(q.i+','+q.j)).sort((a,b)=>Math.hypot(a.i+.5-aheadX,a.j+.5-aheadZ)-Math.hypot(b.i+.5-aheadX,b.j+.5-aheadZ));for(const q of pending){if(grassNewTiles>=ERYNDOR_LEGACY_OPTIMIZATION.grass.maxNewTilesPerUpdate)break;prepare(q.i,q.j);}}if(grassPending)envKey='';grassMesh.count=n;if(dirtyEnd>=0){const attr=grassMesh.instanceMatrix;if(typeof attr.addUpdateRange==='function')attr.addUpdateRange(dirtyStart*16,(dirtyEnd-dirtyStart+1)*16);attr.needsUpdate=true;}
}
const blankFoot=new THREE.DataTexture(new Uint8Array(1),1,1,THREE.RedFormat);blankFoot.needsUpdate=true;
function updateQuality(now){if(lastFrame){const ms=now-lastFrame;if(ms>0&&ms<5000){frameSum+=ms;frameCount++}}lastFrame=now;if(now-qualityAt<1000)return;qualityAt=now;if(frameCount<1){frameSum=frameCount=0;return}const fps=1000*frameCount/frameSum;frameSum=frameCount=0;const target=fps<30?4:fps<40?3:fps<50?2:fps<57?1:0;if(target>qualityLevel){qualityLevel=Math.min(target,qualityLevel+(fps<30?2:1));goodWindows=0}else if(target<qualityLevel&&fps>=59){if(++goodWindows>=5){qualityLevel--;goodWindows=0}}else goodWindows=0;envQuality.value=1-qualityLevel*.25;}
function updateFootprints(p,x,z,yaw,speed,now){
 if(!p||envSnow.value<.1){footLast=null;if(footMarks.length){for(const f of footMarks)footDirty.add(f.key);footMarks=[]} }else{
 const size=p.tileSize,wx=x*size,wz=z*size;
 if(!footLast)footLast=[wx,wz];
 const d=Math.hypot(wx-footLast[0],wz-footLast[1]);
 if(d>4){footLast=[wx,wz]}else if(speed>.1&&d>.58){footLast=[wx,wz];footSide=-footSide;const fx=wx+Math.cos(yaw)*footSide*.13,fz=wz-Math.sin(yaw)*footSide*.13,i=Math.floor(fx/size),j=Math.floor(fz/size),key=Math.floor(i/CHUNK)*CHUNK+','+Math.floor(j/CHUNK)*CHUNK,c=envIndex.get(key);if(c?.environmentMask&&(parseInt(c.environmentMask[(j-c.y)*c.w+i-c.x],16)&8)){footMarks.push({key,x:fx,z:fz,yaw,time:now});footDirty.add(key);if(footMarks.length>128)footDirty.add(footMarks.shift().key)}}
 if(now-footFadeAt>2000){footFadeAt=now;footMarks=footMarks.filter(f=>{const keep=Math.hypot(f.x-wx,f.z-wz)<25&&now-f.time<(weatherType==='snow'?25000:90000);if(!keep||weatherType==='snow')footDirty.add(f.key);return keep})}
 }
 if(!footDirty.size)return;
 for(const key of footDirty){const m=footChunks.get(key),c=envIndex.get(key);if(!m||!c)continue;const marks=footMarks.filter(f=>f.key===key);if(!marks.length){m.userData.footTex?.dispose();m.userData.footTex=null;m.userData.footUniform.value=blankFoot;continue}
 const res=256,bytes=m.userData.footTex?.image.data||new Uint8Array(res*res);bytes.fill(0);for(const f of marks){const u=(f.x/p.tileSize-c.x)/c.w*res,v=(f.z/p.tileSize-c.y)/c.h*res,rx=res/(c.w*p.tileSize),rz=res/(c.h*p.tileSize),fade=weatherType==='snow'?Math.max(0,1-(now-f.time)/25000):1;for(let j=Math.max(0,Math.floor(v-rz*.22));j<Math.min(res,v+rz*.22+1);j++)for(let i=Math.max(0,Math.floor(u-rx*.22));i<Math.min(res,u+rx*.22+1);i++){const a=(i+.5-u)/rx,b=(j+.5-v)/rz,side=a*Math.cos(f.yaw)-b*Math.sin(f.yaw),forward=a*Math.sin(f.yaw)+b*Math.cos(f.yaw);if(side*side/.009+forward*forward/.032<1)bytes[j*res+i]=Math.max(bytes[j*res+i],Math.round(230*fade));}}
 if(!m.userData.footTex){m.userData.footTex=new THREE.DataTexture(bytes,res,res,THREE.RedFormat);m.userData.footTex.magFilter=THREE.LinearFilter;m.userData.footUniform.value=m.userData.footTex}m.userData.footTex.needsUpdate=true;
 }footDirty.clear();
}
function attachEnvironmentMaterial(mesh,c){if(!c.environmentMask)return;const bytes=new Uint8Array(c.w*c.h*2);for(let i=0;i<c.w*c.h;i++){bytes[i*2]=parseInt(c.environmentMask[i],16)*17;bytes[i*2+1]=parseInt(c.waterEdges?.[i]||'0',16)*17}const mask=new THREE.DataTexture(bytes,c.w,c.h,THREE.RGFormat);mask.needsUpdate=true;mesh.userData.envTexture=mask;mesh.userData.chunkKey=c.x+','+c.y;mesh.userData.footUniform={value:blankFoot};mesh.material.onBeforeCompile=sh=>{sh.uniforms.envMask={value:mask};sh.uniforms.envChunk={value:new THREE.Vector4(c.x,c.y,c.w,c.h)};sh.uniforms.envClock=envClock;sh.uniforms.envSnow=envSnow;sh.uniforms.envQuality=envQuality;sh.uniforms.footMask=mesh.userData.footUniform;sh.fragmentShader='uniform sampler2D envMask; uniform vec4 envChunk; uniform float envClock; uniform float envSnow; uniform float envQuality; uniform sampler2D footMask;\n'+sh.fragmentShader;sh.fragmentShader=sh.fragmentShader.replace('#include <color_fragment>',`#include <color_fragment>
 vec2 tileUV=vec2(vMapUv.x,1.0-vMapUv.y);vec2 envData=texture2D(envMask,tileUV).rg;float flags=floor(envData.r*15.0+.5);
 float snowy=mod(floor(flags/2.0),2.0);float watery=mod(floor(flags/4.0),2.0);
 diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.83,.88,.93),snowy*envSnow);\n if(snowy*envSnow>.01){float footprint=texture2D(footMask,tileUV).r;diffuseColor.rgb*=1.0-footprint*snowy*envSnow*.45;}
 if(watery>.5){
 vec2 p=envChunk.xy+tileUV*envChunk.zw;vec2 f=fract(p);float edges=floor(envData.g*15.0+.5);float shore=1.0;
 if(mod(edges,2.0)>.5)shore=min(shore,f.x);
 if(mod(floor(edges/2.0),2.0)>.5)shore=min(shore,1.0-f.x);
 if(mod(floor(edges/4.0),2.0)>.5)shore=min(shore,f.y);
 if(mod(floor(edges/8.0),2.0)>.5)shore=min(shore,1.0-f.y);
 float wave=0.0;float foam=0.0;
 if(envQuality>.25&&length(vViewPosition)<80.0){wave=sin(dot(p,vec2(11.0,7.0))+envClock*1.7)*sin(dot(p,vec2(-5.0,13.0))-envClock*.9);if(envQuality>.5&&length(vViewPosition)<25.0)foam=(1.0-smoothstep(.025,.10,shore))*smoothstep(.1,.7,wave);}
 float fresnel=pow(1.0-clamp(abs(dot(normalize(vNormal),normalize(vViewPosition))),0.0,1.0),3.0);
 vec3 waterColor=mix(vec3(.28,.53,.49),vec3(.13,.32,.46),smoothstep(0.0,.6,shore));
 diffuseColor.rgb=mix(diffuseColor.rgb,waterColor,.42+wave*.08);
 diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.63,.75,.82),fresnel*.32+max(0.0,wave)*.05);
 diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.86,.92,.93),foam*.65);
 }`);};mesh.material.customProgramCacheKey=()=> 'sr-env-mask-v3';}

function clear(group){for(const m of [...group.children]){group.remove(m);if(m.isInstancedMesh)m.dispose?.();m.userData.footTex?.dispose();m.userData.envTexture?.dispose();if(m.userData.dungeonSurface&&!m.userData.sharedRoadsideSurface){m.material.map?.dispose();m.material.normalMap?.dispose()}if(!m.userData.sharedVegetation){if(m.geometry!==roadsideUnitBox)m.geometry?.dispose();m.material?.dispose()}else if(m.userData.vegetationFadeMaterial)m.material?.dispose()}}
function build(map,defs,size){if(baked){for(const m of terrain.children){m.material.map?.dispose();m.material.normalMap?.dispose()}baked=null}clear(terrain);envTint=null;const buckets=new Map();map.tiles.forEach((id,i)=>{if(!buckets.has(id))buckets.set(id,[]);buckets.get(id).push(i)});for(const [id,indices] of buckets){const geo=new THREE.PlaneGeometry(size,size);geo.rotateX(-Math.PI/2);const def=defs.get(id),base=def.baseTileId||id,textured=['grass','dirt','road','water','stone','sand'].includes(base);if(textured&&!surfaces.has(id))surfaces.set(id,surface(base,def.color,id,'terrain'));const mat=new THREE.MeshStandardMaterial({color:textured?0xffffff:defs.get(id).color,roughness:1,...(surfaces.get(id)||{}),normalScale:new THREE.Vector2(.65,.65)});const mesh=new THREE.InstancedMesh(geo,mat,indices.length);indices.forEach((i,k)=>{matrix.makeTranslation((i%map.width+.5)*size,0,(Math.floor(i/map.width)+.5)*size);mesh.setMatrixAt(k,matrix)});mesh.instanceMatrix.needsUpdate=true;mesh.computeBoundingSphere();terrain.add(mesh)}}
function buildActor(p){clear(actor);const h=p.height,r=p.radius;const body=new THREE.Mesh(new THREE.CapsuleGeometry(r*.65,h*.36,4,8),new THREE.MeshStandardMaterial({color:p.appearance.color}));body.position.y=h*.48;actor.add(body);const head=new THREE.Mesh(new THREE.SphereGeometry(h*.105,12,8),new THREE.MeshStandardMaterial({color:0xc7aa89}));head.position.y=h*.87;actor.add(head);for(const side of [-1,1]){const leg=new THREE.Mesh(new THREE.CapsuleGeometry(r*.24,h*.24,3,6),new THREE.MeshStandardMaterial({color:0x303c4b}));leg.position.set(side*r*.34,h*.19,0);actor.add(leg)}}
// Reuse the production Open World action export; never register or create a substitute actor.
let heroAnimationAt=0;
async function loadHeroine(progress){
 if(hero)return;
 const root=new URL(location.pathname.includes('/map-studio-dev/')?'../':'./',location.href);
 const id='commander-female';
 let cache=null,key=null,blob=null,mobileKey=null;
 try{
  const snapshot=await fetch(new URL('src/snapshot.json',root),{cache:'no-cache'}).then(r=>r.ok?r.json():null);
  const {registeredHero}=await import(new URL('src/hero-master-v781.js',root).href);
  const record=await registeredHero(id);
  if(record?.batchRevision||snapshot?.source_commit)mobileKey='v1:'+id+':'+(record?.batchRevision||snapshot.source_commit)+':master-job-v1';
  if(record?.batchRevision&&snapshot?.source_commit&&'caches' in window){
   cache=await caches.open('world-player-motion-v2');
   key=new URL('stage-motion-cache/'+encodeURIComponent(id)+'/'+encodeURIComponent(record.batchRevision+'-'+snapshot.source_commit+'-master-job-v1'),root).href;
   
  }
 }catch(e){console.warn('Existing world actor cache unavailable',e);cache=null;key=null;}
 
 if(cache&&key)try{const hit=await cache.match(key);if(hit)blob=await hit.blob();}catch(e){console.warn('Source actor cache read',e);}
 const {GLTFLoader}=await import('three/addons/loaders/GLTFLoader.js');
 const {finishGear}=await import(new URL('src/world-field-detail.mjs',root).href);
 const parse=async b=>{
  const gltf=await new GLTFLoader().parseAsync(await b.arrayBuffer(),'');
  let profile,bones=0;
  gltf.scene.traverse(o=>{if(o.userData.stageBodyProfile)profile=o.userData.stageBodyProfile;if(o.isBone)bones++});
  const names=gltf.animations.filter(a=>a.tracks.length).map(a=>a.name);
  if(profile?.castId!==id||!bones||!['idle','walk','run','crouch_idle','crouch_walk'].every(n=>names.includes(n)))throw Error('女主人公の骨格・基本動作の検査失敗');
  return {gltf,profile,names,bones};
 };
 let result;
 if(blob){try{result=await parse(blob)}catch(e){console.warn('Cached world model invalid',e);if(cache&&key)await cache.delete(key);blob=null;}}
 if(!result){
  progress('女主人公・既存アクションを準備中…');
  const frame=document.createElement('iframe');frame.src=new URL('world-action-export.html?stageExport=1&motion=master-job-v1',root).href;
  frame.style.cssText='position:fixed;width:320px;height:240px;left:-10000px;top:0;pointer-events:none';document.body.append(frame);
  try{
   const start=performance.now();while(typeof frame.contentWindow?.stageExportCast!=='function'){if(performance.now()-start>60000)throw Error('アクション工房の接続失敗');await new Promise(r=>setTimeout(r,250))}
   const bytes=await Promise.race([frame.contentWindow.stageExportCast(id),new Promise((_,reject)=>setTimeout(()=>reject(Error('女主人公生成タイムアウト')),120000))]);
   blob=new Blob([bytes],{type:'model/gltf-binary'});result=await parse(blob);
  }finally{frame.remove()}
  if(cache&&key)try{await cache.put(key,new Response(blob,{headers:{'Content-Type':'model/gltf-binary'}}))}catch(e){console.warn('World actor cache write unavailable',e)}
 }
 const {gltf,profile,names,bones}=result;
 finishGear(gltf.scene);
 const actorTextures=new Set();gltf.scene.traverse(o=>{if(!o.isMesh)return;for(const m of Array.isArray(o.material)?o.material:[o.material]){if(!m)continue;for(const t of Object.values(m))if(t?.isTexture)actorTextures.add(t);}});
 const actorTextureAudit=[];for(const t of actorTextures){const im=t.image;if(!im?.width||!im?.height)continue;const width=im.width,height=im.height,limit=Math.max(1024,mobileTextureLimit('face'));let resized=false;
 if(Math.max(width,height)>limit&&!t.isCompressedTexture&&!t.isDataTexture&&!t.isVideoTexture&&typeof createImageBitmap==='function'){try{const scale=limit/Math.max(width,height);const bitmap=await createImageBitmap(im,{resizeWidth:Math.max(1,Math.round(width*scale)),resizeHeight:Math.max(1,Math.round(height*scale)),resizeQuality:'high'});t.image=bitmap;t.needsUpdate=true;resized=true;}catch(e){console.warn('Actor texture resize skipped',t.name,e);}}
 actorTextureAudit.push({name:t.name,width,height,limit,resized,runtimeWidth:t.image.width,runtimeHeight:t.image.height});}
 gltf.scene.updateMatrixWorld(true);const bounds=new THREE.Box3().setFromObject(gltf.scene);
 if(!Number.isFinite(bounds.min.y)||bounds.isEmpty())throw Error('女主人公のモデル範囲が不正');
 gltf.scene.position.y-=bounds.min.y;gltf.scene.updateMatrixWorld(true);
 let qualityAudit=null;if(fastWorld){qualityAudit=await prepareQualityActor(THREE,gltf.scene,progress);const {clone}=await import('three/addons/utils/SkeletonUtils.js');await enemyView.setQualityRig(gltf.scene,gltf.animations,clone,progress);}
 clear(actor);hero=gltf.scene;actor.add(hero);
 heroMixer=new THREE.AnimationMixer(hero);heroClips=gltf.animations;actorKey='';
 window.mapStudioHeroAudit={id,source:'world-action-export.html',bones,clips:names,height:profile.heightM,bytes:blob.size,textures:actorTextureAudit,quality:qualityAudit,weaponMotion:{draw:names.includes('draw_sword'),sheathe:names.includes('sheathe_sword'),idle:names.includes('combat_idle'),walk:names.includes('combat_walk')},weaponNodes:[]};hero.traverse(o=>{if(/sword|weapon|sheath|scabbard/i.test(o.name))window.mapStudioHeroAudit.weaponNodes.push({name:o.name,parent:o.parent?.name,type:o.type});});window.mapStudioHeroAudit.weaponTracks=Object.fromEntries(heroClips.filter(c=>['idle','walk','combat_idle','combat_walk','draw_sword','sheathe_sword'].includes(c.name)).map(c=>[c.name,c.tracks.filter(t=>window.mapStudioHeroAudit.weaponNodes.some(n=>n.name&&t.name.startsWith(n.name+'.'))).map(t=>t.name)]));
}
let previousHeroCommand=null;
function animateHero(speed,crouch,dt,combat=false,combatAction=null){
 if(!heroMixer)return;
 const moving=speed>.012,running=moving&&speed>3.65,preferred=combatAction==='wall-cover'?(moving?['wall_walk','cover_walk','crouch_walk']:['wall_idle','cover_idle','crouch_idle']):combatAction==='draw_sword'?['draw_sword']:combatAction==='sheathe_sword'?['sheathe_sword']:combatAction==='stealth-kill'?['takedown','assassination','slash_down']:combatAction==='cast'?['cast','magic_cast','skill','attack']:combatAction==='ranged'?['ranged','bow_shot','attack']:combatAction==='skill'?['skill','attack']:combatAction==='attack'?['slash_down','slash_diag','attack']:combatAction==='guard'?['sword_guard','high_guard']:combat?[moving?'combat_walk':'combat_idle',moving?'walk':'idle']:[crouch?(moving?'crouch_walk':'crouch_idle'):running?'run':moving?'walk':'idle'];
 const clip=preferred.map(n=>heroClips.find(a=>a.name===n)).find(Boolean)||heroClips.find(a=>a.name===(combat?(moving?'combat_walk':'combat_idle'):(moving?'walk':'idle')))||heroClips.find(a=>a.name==='idle');
 const commandChanged=previousHeroCommand!==combatAction;previousHeroCommand=combatAction;
 if(clip&&(heroAction?.getClip()!==clip||(commandChanged&&combatAction))){const next=heroMixer.clipAction(clip);next.reset().setLoop(['draw_sword','sheathe_sword','takedown','assassination','slash_down','slash_diag','attack'].includes(clip.name)?THREE.LoopOnce:THREE.LoopRepeat,['draw_sword','sheathe_sword','takedown','assassination','slash_down','slash_diag','attack'].includes(clip.name)?1:Infinity).setEffectiveWeight(1).fadeIn(.12).play();next.clampWhenFinished=['draw_sword','sheathe_sword','takedown','assassination','slash_down','slash_diag','attack'].includes(clip.name);if(heroAction!==next)heroAction?.fadeOut(.12);heroAction=next}
 if(heroAction)heroAction.setEffectiveTimeScale(combatAction?1:moving?Math.max(.45,Math.min(2.5,speed*heroAction.getClip().duration/1.75)):1);
 heroAnimationAt+=dt;if(heroAnimationAt>=(combat?.033:.05)){heroMixer.update(heroAnimationAt);heroAnimationAt=0;}
}
let environmentOnly=false,actorMode='hero',lightActor=null;
async function setActorMode(mode,p,progress=()=>{}){if(!['hero','light','none'].includes(mode))throw Error('Invalid actor mode');if(mode==='hero'){if(lightActor){for(const m of lightActor.children){m.geometry?.dispose();m.material?.dispose()}actor.remove(lightActor);lightActor=null}await loadHeroine(progress);if(hero&&hero.parent!==actor)actor.add(hero);if(hero)hero.visible=true;}else{if(hero)hero.visible=false;if(!lightActor){const saved=hero;if(saved)actor.remove(saved);buildActor(p);lightActor=new THREE.Group();for(const m of [...actor.children])lightActor.add(m);actor.add(lightActor);if(saved)actor.add(saved)}lightActor.visible=mode==='light'}actorMode=mode;}

async function buildFarGround(p){const data=p.farGroundData??await prepareFarGroundData(p);if(!data)return;const {pos,colors,uv}=data;if(!pos.length)return;const geo=new THREE.BufferGeometry();geo.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));geo.setAttribute('color',new THREE.Float32BufferAttribute(colors,3));geo.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));geo.computeVertexNormals();const canvas=canvasOf(64,64),ctx=canvas.getContext('2d'),image=ctx.createImageData(64,64);for(let j=0;j<4096;j++){const v=225+Math.floor((Math.sin(j*12.9898)*43758.5453%1+1)%1*30);image.data.set([v,v,v,255],j*4)}ctx.putImageData(image,0,0);const tex=new THREE.CanvasTexture(canvas);tex.wrapS=tex.wrapT=THREE.RepeatWrapping;tex.colorSpace=THREE.SRGBColorSpace;roadside.add(new THREE.Mesh(geo,new THREE.MeshStandardMaterial({map:tex,vertexColors:true,roughness:1})))}
async function buildFarScenery(p){if(!p.scenery)return;await buildFarGround(p);buildVegetation({vegetation:p.scenery.vegetation},true);if(p.sceneryBuildings?.placements?.length){const groups=new Map();for(const q of p.sceneryBuildings.placements){const key=Math.floor(q.position[0]/80)+','+Math.floor(q.position[2]/80);if(!groups.has(key))groups.set(key,[]);groups.get(key).push(q);}for(const list of groups.values())roadside.add(restoreDeferredBuildingBatch(THREE,p.sceneryBuildings,list,'far'));return;}const o=new THREE.Object3D();for(const [kind,list] of Object.entries(p.scenery).filter(([kind])=>kind==='buildings')){if(!list.length)continue;const trees=kind==='vegetation',parts=trees?[[new THREE.ConeGeometry(1.5,5,5),0x405b39,2.5]]:[[new THREE.BoxGeometry(1,1,1),0x918778,0],[new THREE.ConeGeometry(1,1,4),0x72534a,1]];for(const [geo,color,offset] of parts){const mesh=new THREE.InstancedMesh(geo,new THREE.MeshStandardMaterial({color,roughness:1}),list.length);list.forEach((q,i)=>{const [x,y,z]=q.position,k=q.scale||1,castle=q.objectId.includes('castle'),tower=q.objectId.includes('tower'),w=castle?20:tower?4:8,h=castle?6:tower?9:3.5,d=castle?16:tower?4:6;o.position.set(x,y+(trees?offset:offset?h+1:h/2)*k,z);o.rotation.set(0,(q.yaw||0)+(offset&&!trees?Math.PI/4:0),0);o.scale.set(trees?k:w*k*(offset?.72:1),trees?k:(offset?2:h)*k,trees?k:d*k*(offset?.72:1));o.updateMatrix();mesh.setMatrixAt(i,o.matrix)});mesh.instanceMatrix.needsUpdate=true;mesh.computeBoundingSphere();roadside.add(mesh)}}}
function buildDungeonStairs(p){if(!p.interior)return;const portals=[p.interior.stairsDown,p.interior.stairsUp].filter(Boolean);if(!portals.length)return;const mesh=new THREE.InstancedMesh(new THREE.BoxGeometry(1,1,1),new THREE.MeshStandardMaterial({color:0x888178,roughness:.95}),portals.length*8),o=new THREE.Object3D();let n=0;for(const q of portals){const up=q===p.interior.stairsUp;for(let i=0;i<8;i++){const h=(up?i+1:8-i)*.15;o.position.set(q.x*p.tileSize,h/2,q.z*p.tileSize+(i-3.5)*.35);o.scale.set(2.4,h,.35);o.updateMatrix();mesh.setMatrixAt(n++,o.matrix)}}mesh.instanceMatrix.needsUpdate=true;mesh.computeBoundingSphere();roadside.add(mesh)}
function buildDungeonShell(p){if(!p.interior)return;const {tiles,walkableTiles}=p.interior,walk=new Set(walkableTiles),s=p.tileSize,H=4,boxes=[];const open=(x,z)=>x>=0&&z>=0&&x<p.width&&z<p.height&&walk.has(tiles[z*p.width+x]);for(let z=0;z<p.height;z++)for(let x=0;x<p.width;x++){if(!open(x,z))continue;const X=(x+.5)*s,Z=(z+.5)*s;boxes.push([X,H+.2,Z,s,.4,s]);for(const [dx,dz] of [[1,0],[-1,0],[0,1],[0,-1]])if(!open(x+dx,z+dz))boxes.push([X+dx*s/2,H/2,Z+dz*s/2,dx?.35:s,H,dz?.35:s]);}if(!boxes.length)return;const mesh=new THREE.InstancedMesh(new THREE.BoxGeometry(1,1,1),new THREE.MeshStandardMaterial({color:0xffffff,roughness:.96,...surface('stone',p.interior.type==='cave'?'#625d55':'#77716a',p.interior.type==='cave'?'rock-weathered':'stone-dark'),normalScale:new THREE.Vector2(.8,.8)}),boxes.length),o=new THREE.Object3D();boxes.forEach(([x,y,z,a,b,c],i)=>{o.position.set(x,y,z);o.scale.set(a,b,c);o.updateMatrix();mesh.setMatrixAt(i,o.matrix)});mesh.instanceMatrix.needsUpdate=true;mesh.computeBoundingSphere();mesh.userData.dungeonSurface=true;roadside.add(mesh);const lamps=[];for(let z=0;z<p.height;z++)for(let x=0;x<p.width;x++)if(open(x,z)&&((x+z*3)%11===0))lamps.push([(x+.5)*s,2.7,(z+.5)*s]);const glow=new THREE.InstancedMesh(new THREE.SphereGeometry(.15,6,4),new THREE.MeshBasicMaterial({color:0xffbc68}),lamps.length);lamps.forEach(([x,y,z],i)=>{o.position.set(x,y,z);o.scale.setScalar(1);o.updateMatrix();glow.setMatrixAt(i,o.matrix)});glow.instanceMatrix.needsUpdate=true;roadside.add(glow);for(const pos of lamps.slice(0,4)){const light=new THREE.PointLight(0xffbd76,18,16,2);light.position.set(...pos);roadside.add(light)}}
const vegetationResources=new Map();
function vegetationResource(type,far,index,part){
 const key=type+':'+far+':'+index;
 if(!vegetationResources.has(key))vegetationResources.set(key,{geometry:part.g(),material:new THREE.MeshStandardMaterial({color:part.c,roughness:.95})});
 return vegetationResources.get(key);
}
const vegetationChunks=new Map();
function buildChunkVegetation(p){
 for(const chunk of vegetationChunks.values())lodAdmission.finish(chunk);vegetationChunks.clear();mergedNearVegetation=[];mergedNearSignature='[]';
 const index=indexNearPlacements({vegetation:p.vegetation||[]});
 for(const [key,bucket] of index.chunks){const start=roadside.children.length;buildVegetation({vegetation:bucket.vegetation||[]},true);const fallback=roadside.children.slice(start);vegetationChunks.set(key,{list:bucket.vegetation||[],fallback,near:null});}
}
let mergedNearVegetation=[],mergedNearSignature='';
function updateChunkVegetation(keys,requestKeys=keys,worldX=null,worldZ=null){
 const wanted=new Set(keys),requested=new Set(requestKeys);
 if(Number.isFinite(worldX)&&Number.isFinite(worldZ)){for(const [key,c] of vegetationChunks){const [cx,cz]=key.split(',').map(Number),size=ERYNDOR_LEGACY_OPTIMIZATION.building.chunkSizeM;const distance=distanceToOptimizationBounds(worldX,worldZ,[cx*size,cz*size,(cx+1)*size,(cz+1)*size]);c.lodState??=createOptimizationLODState(ERYNDOR_WORLD_LOD.objects,'far');c.desiredLOD=c.lodState.update(distance).desired;if(c.desiredLOD==='near'){wanted.add(key);requested.add(key);}else{wanted.delete(key);requested.delete(key);}}}
 // Prepare at most one intermediate chunk per scheduled turn; keep existing fallback until ready.
 for(const c of vegetationChunks.values()){if(c.desiredLOD==='far'&&c.middle&&!c.middle.some(m=>m.visible)){for(const m of c.middle){roadside.remove(m);m.dispose?.();}c.middle=null;break;}}
 for(const c of vegetationChunks.values()){if(c.desiredLOD==='middle'&&!c.middle){const start=roadside.children.length;buildVegetation({vegetation:c.list},'middle');c.middle=roadside.children.slice(start);for(const m of c.middle)m.visible=false;break;}}
 for(const c of vegetationChunks.values()){const fallbackVisible=c.fallback.some(m=>m.visible)||c.middle?.some(m=>m.visible);if(!fallbackVisible)continue;const useMiddle=c.desiredLOD!=='far'&&!!c.middle?.length;for(const m of c.fallback)m.visible=!useMiddle;for(const m of c.middle||[])m.visible=useMiddle;}
 for(const [key,c] of vegetationChunks)if(c.buildParts&&!requested.has(key)){for(const m of c.buildParts){roadside.remove(m);m.dispose?.();}delete c.buildParts;delete c.buildType;delete c.buildOffset;}
 for(const [key,c] of vegetationChunks)if(c.near){if(!wanted.has(key)&&!c.fadeOut){c.fadeFrom=c.near[0]?.material.opacity??1;c.fadeStart=performance.now();c.fadeOut=true;for(const m of c.near){m.material.transparent=true;m.material.depthWrite=false;m.material.needsUpdate=true;}}else if(requested.has(key)&&c.fadeOut){c.fadeFrom=c.near[0]?.material.opacity??0;c.fadeStart=performance.now();c.fadeOut=false;}}
 for(const key of requested){const c=vegetationChunks.get(key);if(!c||c.near)continue;const type=c.buildType??0;const types=['tree-pine','tree-oak'];const list=c.list.filter(q=>q.objectId===types[type]);const offset=c.buildOffset??0;const end=Math.min(list.length,offset+32);const start=roadside.children.length;buildVegetation({vegetation:list.slice(offset,end)});const batch=roadside.children.slice(start);for(const m of batch)m.visible=false;c.buildParts??=[];c.buildParts.push(...batch);if(end<list.length){c.buildOffset=end;break;}delete c.buildOffset;c.buildType=type+1;if(c.buildType<types.length)break;c.near=c.buildParts;delete c.buildParts;delete c.buildType;if(c.near.length){for(const m of c.near)m.visible=false;c.fadeStart=performance.now();for(const m of c.near){m.material=m.material.clone();m.userData.vegetationFadeMaterial=true;m.userData.vegetationOriginal={opacity:m.material.opacity,transparent:m.material.transparent,depthWrite:m.material.depthWrite};m.material.transparent=true;m.material.opacity=0;m.material.depthWrite=false;}}break;}
}
function tickVegetationTransitions(now){
 for(const c of vegetationChunks.values()){if(c.fadeStart==null||!c.near)continue;if(!c.fadeOut&&!prepareWorldTexture(c.near,c))continue;if(!c.fadeAdmitted){if(!lodAdmission.tryStart(c,currentFrameBudget))continue;c.fadeAdmitted=true;c.fadeStart=now;}if(!c.fadeOut)for(const m of c.near)m.visible=true;const w=optimizationLODTransition({fromId:'far',toId:'near',ready:true,elapsedMs:now-c.fadeStart});for(const m of c.near){m.material.opacity=c.fadeOut?(c.fadeFrom??1):(c.fadeFrom??0)*w.fromWeight+(m.userData.vegetationOriginal?.opacity??1)*w.toWeight;if(w.complete&&!c.fadeOut){m.material.transparent=m.userData.vegetationOriginal?.transparent??false;m.material.depthWrite=m.userData.vegetationOriginal?.depthWrite??true;m.material.needsUpdate=true;}}if(w.complete){if(c.fadeOut&&c.desiredLOD==='near'){c.fadeOut=false;c.fadeFrom=c.near[0]?.material.opacity??1;c.fadeStart=now;continue;}if(c.fadeOut){const useMiddle=c.desiredLOD!=='far'&&!!c.middle?.length;for(const m of c.fallback)m.visible=!useMiddle;for(const m of c.middle||[])m.visible=useMiddle;for(const m of c.near){roadside.remove(m);m.dispose?.();if(m.userData.vegetationFadeMaterial)m.material.dispose();}c.near=null;}else{for(const m of c.fallback)m.visible=false;for(const m of c.middle||[])m.visible=false;}c.fadeStart=null;c.fadeFrom=0;c.fadeOut=false;c.fadeAdmitted=false;lodAdmission.finish(c);}}
}
function buildVegetation(p,far=false){
 const middle=far==='middle',distant=far===true;
 const o=new THREE.Object3D(),instanceColor=new THREE.Color();
 for(const type of ['tree-pine','tree-oak']){
 const list=(p.vegetation||[]).filter(q=>q.objectId===type&&Array.isArray(q.position)&&q.position.length===3&&q.position.every(Number.isFinite));if(!list.length)continue;
 const pine=type==='tree-pine',parts=[{g:()=>new THREE.CylinderGeometry(.13,.24,3.6,distant?3:middle?4:6),y:1.8,c:0x705039},{g:()=>pine?new THREE.ConeGeometry(1.35,3.5,distant?4:middle?6:8):new THREE.IcosahedronGeometry(1.65,distant||middle?0:1),y:3.7,c:pine?0x345438:0x526b35},{g:()=>pine?new THREE.ConeGeometry(.9,2.5,distant?4:middle?6:8):new THREE.IcosahedronGeometry(1.25,distant||middle?0:1),y:5,c:pine?0x45613b:0x607b40}];
 for(const [partIndex,part] of parts.entries()){const resource=vegetationResource(type,far,partIndex,part);const mesh=new THREE.InstancedMesh(resource.geometry,resource.material,list.length);mesh.userData.sharedVegetation=true;list.forEach((q,i)=>{const [x,y,z]=q.position,s=Math.max(.4,Math.min(2,q.scale||1));o.position.set(x,y+part.y*s,z);o.rotation.set(0,q.yaw||0,0);o.scale.setScalar(s);o.updateMatrix();mesh.setMatrixAt(i,o.matrix);mesh.setColorAt(i,instanceColor.setScalar(.85+(i%7)*.035))});mesh.instanceMatrix.needsUpdate=true;mesh.computeBoundingSphere();roadside.add(mesh)}
 }
}
function buildElevationProps(p,far=false){const entries=[];let count=0;for(const id of ['step-stone','cliff-rock','stairs-stone']){const list=(p.props||[]).filter(q=>q.objectId===id);if(!list.length)continue;const profile=elevationGeometryProfile(list[0].geometryProfile);if(!profile)continue;if(far&&profile.type==='stairs')profile.parts=[{position:[0,profile.height/2,0],size:[profile.width,profile.height,profile.depth]}];entries.push({list,profile});count+=list.length*profile.parts.length;}
 if(!count)return;
 const key='roadside-prop:stone';if(!far&&!surfaces.has(key))surfaces.set(key,surface('stone',null,'stone-signpost'));
 const mesh=new THREE.InstancedMesh(roadsideUnitBox,far?new THREE.MeshBasicMaterial({color:0x88847b}):new THREE.MeshStandardMaterial({color:0xffffff,roughness:.92,...surfaces.get(key)}),count),o=new THREE.Object3D();let i=0;for(const {list,profile} of entries)for(const q of list){const [x,y,z]=q.position,a=q.yaw||0,s=q.scale||1,c=Math.cos(a),sn=Math.sin(a);o.rotation.set(0,a,0);for(const part of profile.parts){const [dx,dy,dz]=part.position,[sx,sy,sz]=part.size;o.position.set(x+(dx*c+dz*sn)*s,y+dy*s,z+(-dx*sn+dz*c)*s);o.scale.set(sx*s,sy*s,sz*s);o.updateMatrix();mesh.setMatrixAt(i++,o.matrix)}}mesh.instanceMatrix.needsUpdate=true;mesh.computeBoundingSphere();roadside.add(mesh)}
function buildRamps(p,far=false){
 const entries=[];
 for(const id of ['slope-gentle','slope-steep']){
 const list=(p.props||[]).filter(q=>q.objectId===id);if(!list.length)continue;
 const profile=rampGeometryProfile(list[0].geometryProfile);if(profile)for(const q of list)entries.push({q,profile});
 }
 if(!entries.length)return;
 const key='roadside-prop:stone';if(!far&&!surfaces.has(key))surfaces.set(key,surface('stone',null,'stone-signpost'));
 const mesh=new THREE.InstancedMesh(createRampGeometry({width:1,depth:1,height:1}),far?new THREE.MeshBasicMaterial({color:0x88847b}):new THREE.MeshStandardMaterial({color:0xffffff,roughness:.92,...surfaces.get(key)}),entries.length),o=new THREE.Object3D();
 entries.forEach(({q,profile},i)=>{const s=q.scale||1;o.position.set(...q.position);o.rotation.set(0,q.yaw||0,0);o.scale.set(profile.width*s,profile.height*s,profile.depth*s);o.updateMatrix();mesh.setMatrixAt(i,o.matrix)});
 mesh.instanceMatrix.needsUpdate=true;mesh.computeBoundingSphere();roadside.add(mesh);
}
function buildProps(p,far=false){const buckets=new Map();const shapes={'signpost-wood':[[0,.9,0,.12,1.8,.12,0x725039],[0,1.65,0,.9,.32,.12,0x956b42]],'signpost-junction':[[0,1,0,.14,2,.14,0x725039],[0,1.7,0,1.1,.3,.14,0x956b42]],'warning-sign':[[0,.8,0,.12,1.6,.12,0x725039],[0,1.45,0,.65,.55,.12,0xa78645]],'signpost-stone':[[0,.55,0,.45,1.1,.35,0x88847b]],'milestone-stone':[[0,.4,0,.35,.8,.35,0x88847b]],'border-marker':[[0,.5,0,.4,1,.4,0x88847b]]};for(const q of p.props||[]){if(!Object.hasOwn(shapes,q.objectId)&&['signpost','milestone'].includes(q.geometryProfile?.model?.type))shapes[q.objectId]=[];}for(const [id,fallback] of Object.entries(shapes)){const list=(p.props||[]).filter(q=>q.objectId===id);if(!list.length)continue;const profile=list[0].geometryProfile,d=profile?.dimensions;let parts=fallback;if(d&&[d.width,d.height,d.depth].every(v=>Number.isFinite(v)&&v>0)){const {width:w,height:h,depth:z}=d;if(profile.model?.type==='milestone')parts=[[0,h/2,0,w,h,z,0x88847b]];else if(profile.model?.type==='signpost'){const n=Math.max(1,Math.min(8,Math.floor(profile.model.boards||1))),bh=Math.min(h*.22,h*.65/n);parts=[[0,h/2,0,Math.min(w*.13,z),h,z*.65,0x725039]];for(let j=0;j<n;j++)parts.push([0,h-bh/2-j*bh*1.15,0,w,bh,z*.5,0x956b42])}}const materialId=['wood','stone'].includes(profile?.material)?profile.material:(id.includes('stone')||id==='border-marker'?'stone':'wood');const bucketKey=far?'far':materialId;if(!buckets.has(bucketKey))buckets.set(bucketKey,{materialId,entries:[],count:0});const bucket=buckets.get(bucketKey);bucket.entries.push({list,parts});bucket.count+=list.length*parts.length;}
 for(const {materialId,entries,count} of buckets.values()){const key='roadside-prop:'+materialId;if(!far&&!surfaces.has(key))surfaces.set(key,surface(materialId,null,materialId+'-signpost'));const mesh=new THREE.InstancedMesh(roadsideUnitBox,far?new THREE.MeshBasicMaterial({color:0x88847b}):new THREE.MeshStandardMaterial({color:0xffffff,roughness:.9,...surfaces.get(key),normalScale:new THREE.Vector2(.65,.65)}),count),o=new THREE.Object3D();let i=0;for(const {list,parts} of entries){const transforms=list.map(q=>{const a=q.yaw||0;return {position:q.position,s:q.scale||1,a,c:Math.cos(a),sn:Math.sin(a)};});for(const [dx,dy,dz,sx,sy,sz,color] of parts){transforms.forEach(({position:[x,y,z],s,a,c,sn})=>{o.position.set(x+(dx*c+dz*sn)*s,y+dy*s,z+(-dx*sn+dz*c)*s);o.rotation.set(0,a,0);o.scale.set(sx*s,sy*s,sz*s);o.updateMatrix();mesh.setMatrixAt(i++,o.matrix)});}}mesh.instanceMatrix.needsUpdate=true;mesh.computeBoundingSphere();roadside.add(mesh)}}
const roadsideUnitBox=new THREE.BoxGeometry(1,1,1);
let roadsideQueue=null,roadsideBuckets=null;const roadsideBuilt=new Map(),roadsideFallbacks=new Map(),roadsideTransitions=new Map();
function buildRoadsideFallbacks(){
 for(const [key,b] of roadsideBuckets){const start=roadside.children.length;const stages=[()=>buildRoadside({guardrails:b.guardrails||[]},false,true),()=>buildProps({props:b.props||[]},true),()=>buildRamps({props:b.props||[]},true),()=>buildElevationProps({props:b.props||[]},true)];for(let stage=0;stage<stages.length;stage++){const offset=roadside.children.length;stages[stage]();for(const mesh of roadside.children.slice(offset)){mesh.userData.roadsideStage=stage;mesh.userData.roadsideChunk=key;mesh.frustumCulled=true;}}roadsideFallbacks.set(key,roadside.children.slice(start));}
}
function installRoadsideDetail(key){const meshes=buildRoadsideChunk(key,roadsideBuckets.get(key));roadsideBuilt.set(key,meshes);roadsideTransitions.set(key,{start:performance.now(),out:false});for(const m of meshes){m.visible=false;m.material.transparent=true;m.material.opacity=0;m.material.depthWrite=false;}
}
const lodAdmission=createOptimizationLODAdmission();
function tickRoadsideTransitions(now){
 for(const [key,t] of roadsideTransitions){if(!t.out&&!prepareWorldTexture(roadsideBuilt.get(key)||[],t))continue;if(!t.admitted){if(!lodAdmission.tryStart('roadside:'+key,currentFrameBudget))continue;t.admitted=true;t.start=now;}const w=optimizationLODTransition({fromId:'far',toId:'near',ready:true,elapsedMs:now-t.start});for(const m of roadsideBuilt.get(key)||[]){if(!t.out)m.visible=true;m.material.opacity=t.out?t.initial:Math.max(m.material.opacity,(t.initial??0)*w.fromWeight+w.toWeight);if(w.complete&&!t.out){m.material.transparent=false;m.material.depthWrite=true;m.material.needsUpdate=true;}}if(w.complete){if(t.out&&roadsideLODStates.get(key)?.stats().desired!=='far'&&roadsideLODStates.has(key)){t.out=false;t.initial=roadsideBuilt.get(key)?.[0]?.material.opacity??1;t.start=now;continue;}if(t.out){for(const m of roadsideFallbacks.get(key)||[])m.visible=true;for(const m of roadsideBuilt.get(key)||[]){roadside.remove(m);m.dispose?.();if(m.geometry!==roadsideUnitBox)m.geometry?.dispose();m.material?.dispose();}roadsideBuilt.delete(key);}else for(const m of roadsideFallbacks.get(key)||[])m.visible=false;roadsideTransitions.delete(key);lodAdmission.finish('roadside:'+key);}}
}
const roadsideLODStates=new Map();
function roadsideDesiredLOD(key,x,z){const [a,b]=key.split(',').map(Number);let state=roadsideLODStates.get(key);if(!state){state=createOptimizationLODState(ERYNDOR_WORLD_LOD.objects,'far');roadsideLODStates.set(key,state);}return state.update(distanceToOptimizationBounds(x,z,[a*30,b*30,(a+1)*30,(b+1)*30])).desired;}
function prioritizeRoadside(x,z,direction=[0,0]){
 if(!roadsideQueue||!roadsideBuckets)return;
 const n=Math.hypot(...direction),ux=n?direction[0]/n:0,uz=n?direction[1]/n:0;
 const cx=Math.floor(x/30),cz=Math.floor(z/30),wanted=[];
 // Roadside visibility uses a wider window than high-detail buildings.
 for(let dz=-4;dz<=4;dz++)for(let dx=-4;dx<=4;dx++){const key=(cx+dx)+','+(cz+dz),b=roadsideBuckets.get(key);if(!roadsideBuilt.has(key)&&(b?.props?.length||b?.guardrails?.length)){const tier=roadsideDesiredLOD(key,x,z);if(tier!=='far')wanted.push({key,priority:(tier==='near'?100:0)-(Math.hypot(dx,dz)<=1?Math.hypot(dx,dz):1+.25*(Math.hypot(dx,dz)-1)+.75*Math.max(0,Math.hypot(dx-ux,dz-uz)-1))});}}
 roadsideQueue.retainOnly(wanted.map(q=>q.key));roadsideQueue.enqueueAll(wanted);
 for(const [key,meshes] of roadsideBuilt){const [a,b]=key.split(',').map(Number);const tier=roadsideDesiredLOD(key,x,z);if(tier!=='far'){for(const m of meshes){delete m.userData.roadsideFarSince;if(m.userData.roadsideTier===tier)continue;if(!('roadsideNormal' in m.userData))m.userData.roadsideNormal=m.material.normalMap??null;const normal=tier==='near'?m.userData.roadsideNormal:null;if(m.material.normalMap!==normal){m.material.normalMap=normal;m.material.needsUpdate=true;}m.userData.roadsideTier=tier;}if(roadsideTransitions.get(key)?.out){roadsideTransitions.set(key,{start:performance.now(),out:false,initial:meshes[0]?.material.opacity??0,admitted:roadsideTransitions.get(key)?.admitted??false});}else if(!roadsideTransitions.has(key)){for(const m of meshes)m.visible=true;for(const m of roadsideFallbacks.get(key)||[])m.visible=false;}continue;}if(roadsideTransitions.get(key)?.out)continue;const now=performance.now();const last=meshes[0]?.userData.roadsideFarSince;if(last===undefined){for(const m of meshes)m.userData.roadsideFarSince=now;continue;}if(now-last<750)continue;const initial=meshes[0]?.material.opacity??1;for(const m of meshes){m.material.transparent=true;m.material.depthWrite=false;m.material.needsUpdate=true;}roadsideTransitions.set(key,{start:performance.now(),out:true,initial,admitted:roadsideTransitions.get(key)?.admitted??false});}
}
function buildChunkRoadside(p){
 roadsidePartial=null;
 clear(roadside);
 // Visual chunk index only: baked collision and elevation data remain authoritative.
 const index=roadside.userData.nearPlacementIndex||indexNearPlacements({props:p.props||[],guardrails:(p.guardrails||[]).map(r=>({...r,position:[r.x,r.y,r.z]}))});
 roadsideBuilt.clear();roadsideFallbacks.clear();roadsideLODStates.clear();for(const key of roadsideTransitions.keys())lodAdmission.finish('roadside:'+key);roadsideTransitions.clear();roadsideBuckets=index.chunks;buildRoadsideFallbacks();roadsideQueue=createOptimizationRequestQueue({agingPerSecond:1,maxAgeBoost:10});
 const sx=p.spawn.x*p.tileSize,sz=p.spawn.z*p.tileSize;
 prioritizeRoadside(sx,sz);
 // Keep initial spawn vicinity available before the first frame.
 // Keep fallback visible; detail is generated by the bounded roadside pump.
}
let roadsidePartial=null;
const roadsideStageCostMs=[1,1,1,1];
function pumpRoadside(budget){
 if(!roadsideQueue||(!roadsidePartial&&!roadsideQueue.stats().pending)||!budget.reserve({estimatedMs:1}))return;
 if(!roadsidePartial){const q=roadsideQueue.take(1,1)[0];if(!q)return;roadsidePartial={q,stage:0,meshes:[],queue:roadsideQueue};}
 const job=roadsidePartial,{q}=job,b=roadsideBuckets.get(q.key);
 if(roadsideLODStates.get(q.key)?.stats().desired!=='near'){for(const m of job.meshes)m.visible=false;for(const m of roadsideFallbacks.get(q.key)||[])m.visible=true;}
 if(!b||roadsideLODStates.get(q.key)?.stats().desired==='far'){for(const m of roadsideFallbacks.get(q.key)||[])m.visible=true;for(const m of job.meshes){roadside.remove(m);m.dispose?.();if(m.geometry!==roadsideUnitBox)m.geometry?.dispose();m.material?.dispose();}job.queue.complete(q.key,q.token);roadsidePartial=null;return;}
 const start=roadside.children.length,items=job.stage===0?(b.guardrails||[]):(b.props||[]),offset=job.offset??0,end=Math.min(items.length,offset+Math.max(4,Math.min(16,Math.floor(16/Math.max(1,roadsideStageCostMs[job.stage]))))),subset=job.stage===0?{props:[],guardrails:items.slice(offset,end)}:{props:items.slice(offset,end),guardrails:[]};
 try{
 // Keep all fallback stages visible until the complete detail chunk is ready for the shared LOD transition.
 const stageAt=performance.now();
 [()=>buildRoadside(subset,false),()=>buildProps(subset),()=>buildRamps(subset),()=>buildElevationProps(subset)][job.stage]();
 roadsideStageCostMs[job.stage]=roadsideStageCostMs[job.stage]*0.8+Math.max(0.1,performance.now()-stageAt)*0.2;
 for(const m of roadside.children.slice(start)){m.visible=false;m.userData.roadsideChunk=q.key;m.userData.roadsideStage=job.stage;m.frustumCulled=true;job.meshes.push(m);}
 if(end<items.length){job.offset=end;return;}job.offset=0;if(++job.stage<4)return;
 for(const m of job.meshes){m.material.transparent=true;m.material.opacity=m.visible?1:0;m.material.depthWrite=m.visible;}
 roadsideBuilt.set(q.key,job.meshes);roadsideTransitions.set(q.key,{start:performance.now(),out:false});
 job.queue.complete(q.key,q.token);roadsidePartial=null;
 }catch(e){for(const m of roadsideFallbacks.get(q.key)||[])m.visible=true;for(const m of new Set([...job.meshes,...roadside.children.slice(start)])){roadside.remove(m);m.dispose?.();if(m.geometry!==roadsideUnitBox)m.geometry?.dispose();m.material?.dispose();}job.queue.complete(q.key,q.token);roadsidePartial=null;throw e;}
}
function buildRoadsideChunk(key,bucket){
 const start=roadside.children.length;const subset={props:bucket.props||[],guardrails:bucket.guardrails||[]};
 buildRoadside(subset,false);buildProps(subset);buildRamps(subset);buildElevationProps(subset);
 const meshes=roadside.children.slice(start);for(const mesh of meshes){mesh.userData.roadsideChunk=key;mesh.frustumCulled=true;}return meshes;
}
function guardrailSurface(stone){const key=stone?'roadside-rail:stone':'roadside-rail:wood';if(!surfaces.has(key))surfaces.set(key,surface(stone?'stone':'wood',null,stone?'stone-guardrail':'wood-guardrail'));return surfaces.get(key);}
function buildRoadside(p,reset=true,far=false){if(reset)clear(roadside);const rails=p.guardrails||[];for(const type of ['guardrail-wood','guardrail-stone']){const list=rails.filter(r=>r.objectId===type);if(!list.length)continue;const stone=type.endsWith('stone'),mat=far?new THREE.MeshBasicMaterial({color:stone?0x88847b:0x725039}):new THREE.MeshStandardMaterial({color:0xffffff,roughness:.92,...guardrailSurface(stone),normalScale:new THREE.Vector2(.65,.65)}),geo=roadsideUnitBox,parts=stone?[[0,.38,1,.76,.45]]:[[0,.72,1,.16,.16],[-.38,.5,.13,1,.2],[.38,.5,.13,1,.2]];const mesh=new THREE.InstancedMesh(geo,mat,list.length*parts.length),o=new THREE.Object3D();let i=0;for(const r of list){const d=r.geometryProfile?.dimensions;const h=Number.isFinite(d?.height)&&d.height>0?d.height:1,depth=Number.isFinite(d?.depth)&&d.depth>0?d.depth/(stone?.45:.2):1,w=Number.isFinite(d?.width)&&d.width>0?d.width:5,c=Math.cos(r.yaw),s=Math.sin(r.yaw);for(const [dx,dy,sx,sy,sz] of parts){o.position.set(r.x+c*dx*r.length,r.y+dy*h,r.z-s*dx*r.length);o.rotation.set(0,r.yaw,0);o.scale.set(dx===0?sx*r.length:sx*w/5,sy*h,sz*depth);o.updateMatrix();mesh.setMatrixAt(i++,o.matrix)}}mesh.instanceMatrix.needsUpdate=true;mesh.computeBoundingSphere();mesh.userData.dungeonSurface=true;mesh.userData.sharedRoadsideSurface=!far;roadside.add(mesh)}}
// DEV uses the unified streaming path; legacy rollback remains available through Git history.
const nearStreamMode=fastWorld?'static-batched':'streaming';

let nearBuildingStream=null;
let incrementalBuildingTiming=null;
const nearFallbacks=new Map(),buildingTransitions=new Map();const fallbackBatchMeshes=new Map();let fallbackBatchBuilds=0;
function clearFallbackBatches(){clearNearBatches();for(const mesh of fallbackBatchMeshes.values()){buildings.remove(mesh);disposeMapBuildings(mesh);}fallbackBatchMeshes.clear();}
const nearBatchMeshes=new Map();let nearBatchPending=null,nearBatchEpoch=0;
function clearNearBatches(){nearBatchEpoch++;nearBatchPending=null;for(const mesh of nearBatchMeshes.values()){buildings.remove(mesh);disposeMapBuildings(mesh);}nearBatchMeshes.clear();}
function syncNearBatches(p){
 if(!p?.buildings)return;
 const details=collectNearBatchDetails();
 const placements=p.buildings.placements.filter(x=>details.has(x.id));
 const plans=planNearBuildingBatches(placements,ERYNDOR_LEGACY_OPTIMIZATION.building.chunkSizeM);
 for(const [key,mesh] of nearBatchMeshes){
 const plan=plans.get(key);
 if(plan&&mesh.userData.batchSignature===JSON.stringify(plan.placements.map(x=>x.id).sort()))continue;
 for(const id of mesh.userData.placementIds){const detail=buildings.children.find(x=>x.userData.nearPlacementId===id);if(detail)for(const child of detail.children)child.visible=true;}
 buildings.remove(mesh);disposeMapBuildings(mesh);nearBatchMeshes.delete(key);
 }
 if(nearBatchPending)return;
 for(const [key,plan] of plans){
 if(plan.placements.length<2||nearBatchMeshes.has(key))continue;
 if(!currentFrameBudget.reserve({estimatedMs:2}))break;
 const epoch=nearBatchEpoch,token={};nearBatchPending=token;
 buildNearBuildingBatchIncremental(THREE,p.buildings,plan,{isCurrent:()=>epoch===nearBatchEpoch}).then(mesh=>{
 if(epoch!==nearBatchEpoch){disposeMapBuildings(mesh);return;}
 mesh.visible=false;mesh.userData.batchSignature=JSON.stringify(plan.placements.map(x=>x.id).sort());buildings.add(mesh);nearBatchMeshes.set(key,mesh);
 }).catch(e=>{if(epoch===nearBatchEpoch)console.warn('Near batch build failed',e);}).finally(()=>{if(nearBatchPending===token)nearBatchPending=null;});
 break;
 }
}
function collectNearBatchDetails(){
 const details=new Map();
 for(const mesh of buildings.children){
 const id=mesh.userData.nearPlacementId;
 if(id!=null&&mesh.visible&&!buildingTransitions.has(mesh))details.set(id,mesh);
 }
 return details;
}
function applyNearBatchCoverage(batch,details){
 const states=batch.userData.placementVisibility??=new Map();
 let active=0;
 for(const id of batch.userData.placementIds){
 const detail=details.get(id);
 const visible=!!detail?.visible&&!buildingTransitions.has(detail);
 const covered=visible&&batch.userData.placementIndex.has(id);
 if(states.get(id)!==covered){setFallbackPlacementVisible(THREE,batch.userData.placementIndex,id,covered);states.set(id,covered);}
 if(covered)active++;
 if(detail)for(const child of detail.children)child.visible=!covered;
 }
 batch.visible=active>0;
}
function applyFallbackBatchCoverage(){
 const covered=new Map();
 for(const mesh of fallbackBatchMeshes.values()){
 let activeCount=0;
 for(const id of mesh.userData.placementIds){
 const fallback=nearFallbacks.get(id);
 const visible=!!fallback?.visible&&fallback.userData.fallbackLOD===mesh.userData.fallbackLOD&&mesh.userData.placementIndex.has(id);
 const states=mesh.userData.placementVisibility??=new Map();if(states.get(id)!==visible){setFallbackPlacementVisible(THREE,mesh.userData.placementIndex,id,visible);states.set(id,visible);}
 if(visible){covered.set(id,mesh);activeCount++;}
 }
 mesh.visible=activeCount>0;
 }
 for(const [id,fallback] of nearFallbacks){
 const individualVisible=!covered.has(id);
 for(const child of fallback.children)child.visible=individualVisible;
 }
}
function syncFallbackBatches(p){
 if(!p?.buildings)return;
 const plans=planBuildingFallbackBatches(nearFallbacks,ERYNDOR_LEGACY_OPTIMIZATION.building.chunkSizeM);
 for(const [key,plan] of plans){
 const old=fallbackBatchMeshes.get(key);
 const signature=JSON.stringify(plan.placements.map(p=>p.id).sort());
 const retainLimit=Math.min(plan.placements.length*2,plan.placements.length+16);
 if(old?.userData.batchSignature===signature||old&&old.userData.placementIds.length<=retainLimit&&plan.placements.every(p=>old.userData.placementIndex.has(p.id)))continue;
 if(!currentFrameBudget.reserve({estimatedMs:2}))continue;
 const retainedIds=new Set(old?.userData.placementIds??[]);
 for(const placement of plan.placements)retainedIds.add(placement.id);
 // Bound retained inactive instances relative to the currently required batch.
 const activeIds=new Set(plan.placements.map(placement=>placement.id));
 const retainedLimit=Math.max(activeIds.size,Math.min(activeIds.size*2,activeIds.size+16));
 const selectedIds=new Set(activeIds);
 for(const id of retainedIds){if(selectedIds.size>=retainedLimit)break;selectedIds.add(id);}
 const retainedPlacements=p.buildings.placements.filter(placement=>selectedIds.has(placement.id));
 const mesh=buildFallbackBatch(THREE,p.buildings,{...plan,placements:retainedPlacements});
 mesh.userData.batchSignature=JSON.stringify(retainedPlacements.map(p=>p.id).sort());
 buildings.add(mesh);fallbackBatchMeshes.set(key,mesh);fallbackBatchBuilds++;
 if(old){buildings.remove(old);disposeMapBuildings(old);}
 break;
 }
 for(const [key,mesh] of fallbackBatchMeshes){if(plans.has(key))continue;buildings.remove(mesh);disposeMapBuildings(mesh);fallbackBatchMeshes.delete(key);}
}

const buildingLODHistory={switches:0,reversals:0,recent:[]};function recordBuildingLOD(id,from,to){if(from===to)return;const now=performance.now();const previous=buildingLODHistory.recent.findLast(e=>e.id===id);buildingLODHistory.switches++;if(previous&&previous.from===to&&previous.to===from&&now-previous.at<1000)buildingLODHistory.reversals++;buildingLODHistory.recent.push({id,from,to,at:now});if(buildingLODHistory.recent.length>128)buildingLODHistory.recent.shift();}let buildingResetting=false;
function releaseBuildingDetail(mesh){lodAdmission.finish(mesh);buildingTransitions.delete(mesh);buildings.remove(mesh);disposeMapBuildings(mesh);}
function flushBuildingTransitions(){for(const [mesh,t] of buildingTransitions)if(t.out)releaseBuildingDetail(mesh);for(const mesh of buildingTransitions.keys())lodAdmission.finish(mesh);buildingTransitions.clear();}
const preparedWorldTextures=new WeakMap();
const trackedWorldTextures=new WeakSet();
let worldUploadMs=0,worldUploadCount=0,worldUploadPeakMs=0;
let textureUploadCostMs=.5;
function rememberPreparedWorldTexture(tex){const at=performance.now();renderer.initTexture(tex);const elapsed=performance.now()-at;textureUploadCostMs=Math.max(.5,Math.min(2,textureUploadCostMs*.8+elapsed*.2));worldUploadMs+=elapsed;worldUploadCount++;worldUploadPeakMs=Math.max(worldUploadPeakMs,elapsed);preparedWorldTextures.set(tex,tex.version);if(!trackedWorldTextures.has(tex)){trackedWorldTextures.add(tex);tex.addEventListener('dispose',()=>preparedWorldTextures.delete(tex));}}
function prepareWorldTexture(mesh,t){if(typeof renderer.initTexture!=='function')return true;if(!t.textureList){const textures=new Set();(Array.isArray(mesh)?mesh:[mesh]).forEach(root=>root.traverse(node=>{for(const m of Array.isArray(node.material)?node.material:[node.material]){if(!m)continue;for(const key of ['map','normalMap','roughnessMap','metalnessMap','aoMap','emissiveMap','alphaMap'])if(m[key]?.isTexture)textures.add(m[key]);}}));t.textureList=[...textures];}const next=t.textureList.find(tex=>preparedWorldTextures.get(tex)!==tex.version);if(!next)return true;const bytes=Math.ceil((next.image?.width||1)*(next.image?.height||1)*4*4/3);if(!currentFrameBudget.reserve({estimatedMs:textureUploadCostMs,uploadBytes:Math.min(bytes,4*1024*1024)}))return false;rememberPreparedWorldTexture(next);return false;}
let buildingShaderPending=0;
function tickBuildingTransitions(now){const cached=[...buildingTransitions].filter(([,t])=>t.cached);if(cached.length){cached.sort((a,b)=>(a[1].cachedAt??0)-(b[1].cachedAt??0));if(cached.length>16||now-(cached[0][1].cachedAt??now)>15000){if(currentFrameBudget.reserve({estimatedMs:.5}))releaseBuildingDetail(cached[0][0]);}}for(const [mesh,t] of buildingTransitions){if(t.cached){if(t.fallback?.userData.desiredFallbackLOD==='far')releaseBuildingDetail(mesh);continue;}if(t.out&&!t.admitted&&t.fallback?.userData.desiredFallbackLOD==='near')continue;if(!t.out&&!prepareWorldTexture(mesh,t))continue;if(!t.out&&typeof renderer.compileAsync==='function'){if(!t.shaderPreparation){if(buildingShaderPending>=1||!currentFrameBudget.reserve({estimatedMs:1}))continue;buildingShaderPending++;t.shaderPreparation='pending';Promise.resolve().then(()=>renderer.compileAsync(mesh,camera,scene)).then(()=>{t.shaderPreparation='ready';},e=>{t.shaderPreparation='fallback';console.warn('Building shader preparation failed',e);}).finally(()=>{buildingShaderPending--;});continue;}if(t.shaderPreparation==='pending')continue;}if(!t.admitted){if(!lodAdmission.tryStart(mesh,currentFrameBudget))continue;t.admitted=true;t.start=now;}if(!t.out)mesh.visible=true;const w=optimizationLODTransition({fromId:'middle',toId:'near',ready:true,elapsedMs:now-t.start});for(const [m,original] of t.materials){m.opacity=(t.out?(original.initial??original.opacity):(original.initial??0)*w.fromWeight+original.opacity*w.toWeight);if(w.complete&&!t.out){m.transparent=original.transparent;m.depthWrite=original.depthWrite;m.needsUpdate=true;}}if(w.complete){if(t.out){if(t.fallback?.userData.desiredFallbackLOD==='near'){lodAdmission.finish(mesh);t.admitted=false;continue;}if(t.fallback){if(!t.fallback.visible)recordBuildingLOD(mesh.userData.nearPlacementId,'near',t.fallback.userData.fallbackLOD);t.fallback.visible=true;}if(t.fallback?.userData.desiredFallbackLOD==='middle'){mesh.visible=false;lodAdmission.finish(mesh);t.admitted=false;t.cached=true;t.cachedAt=now;continue;}releaseBuildingDetail(mesh);}else{if(t.fallback){if(t.fallback.visible)recordBuildingLOD(mesh.userData.nearPlacementId,t.fallback.userData.fallbackLOD,'near');t.fallback.visible=false;}buildingTransitions.delete(mesh);lodAdmission.finish(mesh);}}}}
let preparedBuildingStream=null;
function resetNearBuildingStream(p){
 preparedBuildingStream?.close();preparedBuildingStream=null;
 buildingResetting=true;nearBuildingStream?.close();flushBuildingTransitions();buildingResetting=false;nearBuildingStream=null;clearFallbackBatches();nearFallbacks.clear();
 if(!p.buildings)return;
 const prepared=roadside.userData.preparedBuildingBuilder;
 if(prepared)preparedBuildingStream=createPreparedBuildingStream(prepared,{schedule:fn=>setTimeout(fn,0),prepare:async mesh=>{
 const textures=new Set();
 mesh.traverse(node=>{for(const m of Array.isArray(node.material)?node.material:[node.material]){if(!m)continue;for(const key of ['map','normalMap','roughnessMap','metalnessMap','aoMap','emissiveMap','alphaMap'])if(m[key]?.isTexture)textures.add(m[key]);}});
 if(typeof renderer.initTexture!=='function'||typeof renderer.compileAsync!=='function')throw Error('GPU preparation unavailable');
 for(const tex of textures){if(preparedWorldTextures.get(tex)===tex.version)continue;await frameYield();if(preparedWorldTextures.get(tex)!==tex.version)rememberPreparedWorldTexture(tex);}
 await renderer.compileAsync(mesh,camera,scene);
 },dispose:mesh=>{buildings.remove(mesh);disposeMapBuildings(mesh);}});
 const index=roadside.userData.nearBuildingIndex;
 const fallbacks=new Map();
 for(const placement of p.buildings.placements){const sx=p.spawn.x*p.tileSize,sz=p.spawn.z*p.tileSize,bounds=index?.bounds?.get(placement.id);const distance=bounds?distanceToOptimizationBounds(sx,sz,bounds):Math.hypot(placement.position[0]-sx,placement.position[2]-sz);const tier=distance>=ERYNDOR_WORLD_LOD.objects.lod.find(t=>t.id==='far').enterM?'far':'middle';const mesh=restoreDeferredBuilding(THREE,p.buildings,placement,tier);mesh.userData.lodPlacement=placement;mesh.userData.fallbackLOD=tier;mesh.userData.fallbackState=createOptimizationLODState(ERYNDOR_WORLD_LOD.objects,tier);nearFallbacks.set(placement.id,mesh);fallbacks.set(placement.id,mesh);buildings.add(mesh);}
 nearBuildingStream=createNearBuildingStream(index,async placement=>{
 for(const [existing,t] of buildingTransitions){if(t.out&&existing.userData.nearPlacementId===placement.id){buildingTransitions.delete(existing);lodAdmission.finish(existing);existing.userData.resumeNearFade=t;existing.visible=true;return existing;}}
 const mesh=await restoreDeferredBuildingIncremental(THREE,p.buildings,placement);
 incrementalBuildingTiming={placementId:placement.id,...mesh.userData.incrementalBuildTiming};
 mesh.userData.nearPlacementId=placement.id;return mesh;
 },mesh=>{const fallback=fallbacks.get(mesh.userData.nearPlacementId);if(buildingResetting||!mesh.parent){releaseBuildingDetail(mesh);return;}const previous=buildingTransitions.get(mesh);const materials=new Map();mesh.traverse(node=>{if(!node.isMesh||!node.material)return;for(const m of Array.isArray(node.material)?node.material:[node.material]){if(materials.has(m))continue;const original=previous?.materials.get(m);materials.set(m,{opacity:original?.opacity??m.opacity,transparent:original?.transparent??m.transparent,depthWrite:original?.depthWrite??m.depthWrite,initial:m.opacity});m.transparent=true;m.depthWrite=false;m.needsUpdate=true;}});buildingTransitions.set(mesh,{start:performance.now(),materials,fallback,out:true,admitted:previous?.admitted??false});},mesh=>{buildings.add(mesh);const fallback=fallbacks.get(mesh.userData.nearPlacementId);const materials=new Map();const resume=mesh.userData.resumeNearFade;delete mesh.userData.resumeNearFade;if(!resume)mesh.visible=false;mesh.traverse(node=>{if(!node.isMesh||!node.material)return;const clone=m=>{if(resume){const original=resume.materials.get(m);materials.set(m,{opacity:original?.opacity??m.opacity,transparent:original?.transparent??m.transparent,depthWrite:original?.depthWrite??m.depthWrite,initial:m.opacity});return m;}return cloneFresh(m);};const cloneFresh=m=>{const copy=m.clone();materials.set(copy,{opacity:m.opacity,transparent:m.transparent,depthWrite:m.depthWrite});copy.opacity=0;copy.transparent=true;copy.depthWrite=false;return copy;};node.material=Array.isArray(node.material)?node.material.map(clone):clone(node.material);});buildingTransitions.set(mesh,{start:performance.now(),materials,fallback});});
}
const TERRAIN_TEXTURE_MAX=mobileTextureLimit('terrain');async function decodeTerrainBitmap(blob){const bitmap=await createImageBitmap(blob,{imageOrientation:'flipY'});const scale=Math.min(1,TERRAIN_TEXTURE_MAX/Math.max(bitmap.width,bitmap.height));if(scale===1)return bitmap;try{return await createImageBitmap(bitmap,{resizeWidth:Math.max(1,Math.round(bitmap.width*scale)),resizeHeight:Math.max(1,Math.round(bitmap.height*scale)),resizeQuality:'high'});}finally{bitmap.close();}}
const prefetchedImages=new Map();let prefetchGeneration=0,prefetchPackage=null;const bitmapBytes=b=>b.width*b.height*4;async function prefetch(p){if(p.buildings?.architectureMaterials&&Object.keys(p.buildings.architectureMaterials).length){try{await preloadArchitectureTextures(p.buildings.architectureMaterials);}catch(error){console.warn('Neighbor architecture prefetch unavailable',error);}}if(prefetchPackage!==p){prefetchPackage=p;prefetchGeneration++;for(const bitmap of prefetchedImages.values())bitmap.close();prefetchedImages.clear();}const generation=prefetchGeneration;if(typeof createImageBitmap!=='function')return;for(const c of p.chunks.slice(0,16)){for(const blob of [c.color,c.normal]){if(!blob||prefetchedImages.has(blob))continue;try{const bitmap=await decodeTerrainBitmap(blob);if(generation!==prefetchGeneration||prefetchedImages.has(blob)||bitmapBytes(bitmap)>32*1024*1024){bitmap.close();continue;}while(prefetchedImages.size&&(prefetchedImages.size>=32||[...prefetchedImages.values()].reduce((sum,b)=>sum+bitmapBytes(b),0)+bitmapBytes(bitmap)>32*1024*1024)){const [key,value]=prefetchedImages.entries().next().value;value.close();prefetchedImages.delete(key)}prefetchedImages.set(blob,bitmap)}catch{}}}}
async function prepare(p,progress=()=>{},options={}){
 validatePackage(p);environmentOnly=options.environmentOnly===true;if(environmentOnly){if(!hero)buildActor(p.person)}else await loadHeroine(progress);if(baked===p)return;
 if(p.buildings?.architectureMaterials&&Object.keys(p.buildings.architectureMaterials).length){progress('建物テクスチャを事前読み込み');try{await preloadArchitectureTextures(p.buildings.architectureMaterials);}catch(error){console.warn('Architecture texture preload unavailable; using existing generator',error);}}
 const loader=new THREE.TextureLoader(); async function texture(blob,color){const bitmap=prefetchedImages.get(blob)||(typeof createImageBitmap==='function'?await decodeTerrainBitmap(blob).catch(()=>null):null);if(bitmap){prefetchedImages.delete(blob);const t=new THREE.Texture(bitmap);t.flipY=false;t.colorSpace=color?THREE.SRGBColorSpace:THREE.NoColorSpace;t.anisotropy=Math.min(4,renderer.capabilities.getMaxAnisotropy());t.needsUpdate=true;t.addEventListener('dispose',()=>bitmap.close());return t}const url=URL.createObjectURL(blob);try{const t=await loader.loadAsync(url);t.colorSpace=color?THREE.SRGBColorSpace:THREE.NoColorSpace;t.anisotropy=Math.min(4,renderer.capabilities.getMaxAnisotropy());return t}finally{URL.revokeObjectURL(url)}}

 const acquireTexture=(blob,color)=>{let keys=terrainTextureKeys.get(blob);if(!keys){keys=[{},{}];terrainTextureKeys.set(blob,keys)}return terrainTextureCache.acquire(keys[color?1:0],async()=>{const value=await texture(blob,color);return {value,bytes:(value.image?.width||1)*(value.image?.height||1)*4*4/3}})};const make=async c=>{const a=await acquireTexture(c.color,true);let n;try{n=await acquireTexture(c.normal,false)}catch(e){a.release();throw e}const albedo=a.value,normal=n.value;const flat=!c.heights||c.heights.every(h=>h===c.heights[0]);const geo=new THREE.PlaneGeometry(c.w*p.tileSize,c.h*p.tileSize,flat?1:c.w,flat?1:c.h);geo.rotateX(-Math.PI/2);const pos=geo.attributes.position;for(let i=0;i<pos.count;i++)pos.setY(i,flat?(c.heights?.[0]??0):c.heights[i]);geo.computeVertexNormals();const mesh=new THREE.Mesh(geo,new THREE.MeshStandardMaterial({map:albedo,normalMap:normal,normalScale:new THREE.Vector2(.65,.65),roughness:1}));mesh.position.set((c.x+c.w/2)*p.tileSize,0,(c.y+c.h/2)*p.tileSize);mesh.userData.terrainTextureLeases=[a,n];mesh.userData.terrainSource=c;mesh.userData.terrainTileSize=p.tileSize;mesh.userData.environmentMask=c.environmentMask||null;attachEnvironmentMaterial(mesh,c);return mesh};
 streamGeneration++;const generation=streamGeneration;streamLast=0;streamMake=make;streamPackage=p;terrainQueuePackage=null;
 if(p.buildings&&!fastWorld){progress('建物分類データを事前生成');await prewarmNearDefinitionBuckets(p.buildings,{isCurrent:()=>generation===streamGeneration});if(generation!==streamGeneration)return;}
 const previousTerrain=[...terrain.children],next=[],reused=new Map(),available=new Map();for(const m of previousTerrain){const c=m.userData.terrainSource;if(c&&m.userData.terrainTileSize===p.tileSize){if(!available.has(c.color))available.set(c.color,[]);available.get(c.color).push(m);}}try{for(const c of p.chunks.filter(c=>fastWorld||chunkDistance(c,p,p.spawn.x,p.spawn.z)<=100)){const m=available.get(c.color)?.find(m=>!reused.has(m)&&m.userData.terrainSource.normal===c.normal&&m.userData.terrainSource.heights===c.heights&&m.userData.terrainSource.w===c.w&&m.userData.terrainSource.h===c.h);if(m){reused.set(m,c);continue;}const fresh=await make(c);if(generation!==streamGeneration){releaseTerrain(fresh);for(const n of next)releaseTerrain(n);return;}next.push(fresh);}}catch(e){for(const m of next)releaseTerrain(m);throw e}const nextBuildings=new THREE.Group();if(generation!==streamGeneration){for(const m of next)releaseTerrain(m);disposeMapBuildings(nextBuildings);return;}for(const m of previousTerrain)if(!reused.has(m))releaseTerrain(m);for(const [m,c] of reused){m.position.set((c.x+c.w/2)*p.tileSize,0,(c.y+c.h/2)*p.tileSize);m.userData.terrainSource=c;m.userData.chunkKey=c.x+','+c.y;}for(const m of next){const c=m.userData.terrainSource;m.userData.chunkKey=c.x+','+c.y;terrain.add(m);}updateTerrainFallback(p);
 baked=p;const preparedBuildingLoad=loadPreparedBuildingBuilder(THREE,p.buildings,p.buildingPreparedManifest,p.buildingSourceRevision);roadside.userData.preparedBuildingBuilder=preparedBuildingLoad.builder;roadside.userData.preparedBuildingStatus=preparedBuildingLoad.reason;roadside.userData.nearBuildingIndex=indexNearBuildings(p.buildings);roadside.userData.nearPlacementIndex=indexNearPlacements({vegetation:p.vegetation||[],props:p.props||[],guardrails:(p.guardrails||[]).map(r=>({...r,position:[r.x,r.y,r.z]}))});if(fastWorld){progress('地域オブジェクトを一括配置中');for(const child of [...roadside.children])if(child.isGroup){disposeMapBuildings(child);roadside.remove(child);}buildRoadside(p,true,true);buildProps(p,true);buildRamps(p,false);buildElevationProps(p,false);buildVegetation(p,true);if(p.buildings?.placements?.length){for(const plan of planNearBuildingBatches(p.buildings.placements,80).values()){if(generation!==streamGeneration){disposeMapBuildings(nextBuildings);return;}nextBuildings.add(restoreDeferredBuildingBatch(THREE,p.buildings,plan.placements,'near'));await new Promise(resolve=>setTimeout(resolve,0));}}}else{buildChunkRoadside(p);buildChunkVegetation(p);}buildDungeonShell(p);buildDungeonStairs(p);await buildFarScenery(p);buildingResetting=true;nearBuildingStream?.close();flushBuildingTransitions();buildingResetting=false;nearBuildingStream=null;clearFallbackBatches();for(const child of [...buildings.children]){disposeMapBuildings(child);buildings.remove(child)}buildings.add(nextBuildings);if(!fastWorld)resetNearBuildingStream(p);envTint=null;indexEnvironment(p);signature='';if(fastWorld){progress('GPU描画の事前準備中');try{await renderer.compileAsync(scene,camera);const textures=new Set();scene.traverse(o=>{for(const m of Array.isArray(o.material)?o.material:[o.material])if(m)for(const v of Object.values(m))if(v?.isTexture)textures.add(v)});for(const t of textures)if(preparedWorldTextures.get(t)!==t.version)rememberPreparedWorldTexture(t);}catch(error){console.warn('GPU warmup',error);}categorySampleAt=-Infinity;}

}
let nearLoadTurn=0,lastRenderCost=0,lastWorldCpuCost=0,worldWorkFrame=0;
let previousFrameAt=null,frameIntervalEMA=16.67;
let nearRetainedRequestKeys=[];
let nearPlanPackage=null,nearPlanLast=-Infinity,nearPlanKeys=[],nearPlanStats=null,nearPlanPosition=null;
let categorySampleAt=-Infinity,categoryGeometryStats=null;function sampleCategoryGeometry(now){if(now-categorySampleAt<2000)return categoryGeometryStats;categorySampleAt=now;const result={};for(const [key,root] of Object.entries({terrain,terrainFallback,buildings,roadside,actor,enemies:enemyView.root,skyGroup})){let triangles=0,meshes=0,estimatedDrawCalls=0;root.traverseVisible(node=>{if(!node.isMesh||!node.geometry)return;const g=node.geometry;const count=Math.min(g.index?.count??g.attributes.position?.count??0,g.drawRange.count);triangles+=Math.floor(count/3)*(node.isInstancedMesh?node.count:1);meshes++;if(!node.isInstancedMesh||node.count>0)estimatedDrawCalls+=Array.isArray(node.material)?g.groups.filter(group=>node.material[group.materialIndex]?.visible!==false&&node.material[group.materialIndex]).length:(node.material&&node.material.visible!==false?1:0);});result[key]={triangles,meshes,estimatedDrawCalls};}categoryGeometryStats=result;return result;}

function updateNearPlan(p,x,z,now,yaw,timings={}){
 if(!p)return;
 if(nearPlanPackage!==p){nearPlanPackage=p;nearRetainedRequestKeys=[];nearPlanKeys=[];nearPlanLast=-Infinity;nearPlanPosition=null;}
 if(now-nearPlanLast<100)return;nearPlanLast=now;
 const dx=nearPlanPosition?x-nearPlanPosition[0]:0,dz=nearPlanPosition?z-nearPlanPosition[1]:0;nearPlanPosition=[x,z];const direction=Math.hypot(dx,dz)>.001?[dx,dz]:[0,0];const plan=nearChunkPlan(x*p.tileSize,z*p.tileSize,nearPlanKeys,direction);
 nearPlanKeys=nearPlanKeys.filter(k=>!plan.release.includes(k)).concat(plan.load);
 // Register all near requests immediately; vegetation generates at most one chunk per budgeted turn.
 const buildingRequestKeys=[...new Set([...nearPlanKeys,...plan.requests])];
 // Retain already requested chunks inside the hysteresis ring, including pending builds.
 const [centerX,centerZ]=plan.center.split(',').map(Number);
 for(const key of nearRetainedRequestKeys){const [kx,kz]=key.split(',').map(Number);if(Math.max(Math.abs(kx-centerX),Math.abs(kz-centerZ))<=ERYNDOR_LEGACY_OPTIMIZATION.building.retainRadiusChunks&&!buildingRequestKeys.includes(key))buildingRequestKeys.push(key);}
 nearRetainedRequestKeys=buildingRequestKeys;
 // Experimental prefetch only: keep existing visible fallback meshes until swap validation.
 if(preparedBuildingStream&&p.enablePreparedBuildingPrefetch===true){
 const size=p.buildingPreparedManifest.chunkSize;
 const cx=Math.floor((x+direction[0])*p.tileSize/size),cz=Math.floor((z+direction[1])*p.tileSize/size);
 const offsets=[[0,0],[1,0],[-1,0],[0,1],[0,-1],[1,1],[-1,1],[1,-1],[-1,-1]];
 const keys=offsets.flatMap(([ox,oz])=>['middle','far'].map(tier=>[cx+ox,cz+oz,tier].join(',')));
 // Restore individual drawing before any prepared chunk can be evicted.
 for(const fallback of nearFallbacks.values())for(const child of fallback.children){if(child.userData.preparedOriginalVisibility!==undefined){child.visible=child.userData.preparedOriginalVisibility;delete child.userData.preparedOriginalVisibility;}}
 preparedBuildingStream.request(keys);
 // Shadow evaluation only: do not hide authoritative fallback meshes yet.
 const visibilityPlan=planPreparedBuildingVisibility(preparedBuildingStream.entries(),nearFallbacks,mesh=>mesh.userData.preparedGpuReady===true);
 // Clear stale batches even when no placement remains eligible.
 for(const [,mesh] of preparedBuildingStream.entries())mesh.visible=false;
 if(p.enablePreparedBuildingSwap===true){
 for(const {mesh,active} of visibilityPlan.batches){
 const ids=new Set(active);
 for(const id of mesh.userData.placementIds)setPreparedPlacementVisible(THREE,mesh.userData.placementIndex,id,ids.has(id));
 mesh.visible=active.length>0;
 if(!mesh.parent)buildings.add(mesh);
 }
 for(const id of visibilityPlan.covered){const fallback=nearFallbacks.get(id);if(!fallback)continue;for(const child of fallback.children){child.userData.preparedOriginalVisibility=child.visible;child.visible=false;}}
 }
 roadside.userData.preparedBuildingVisibilityStats={...preparedBuildingStream.stats(),candidateBatches:visibilityPlan.batches.length,coveredPlacements:visibilityPlan.covered.size};
 }
 let nearPhaseAt=performance.now();nearBuildingStream?.update(buildingRequestKeys);timings.nearRequestMs=performance.now()-nearPhaseAt;nearPhaseAt=performance.now();
 // Track the desired fallback tier without replacing a visible building prematurely.
 for(const mesh of nearFallbacks.values()){const placement=mesh.userData.lodPlacement;if(!placement)continue;const [bx,,bz]=placement.position;mesh.userData.desiredFallbackLOD=mesh.userData.fallbackState.update(roadside.userData.nearBuildingIndex?.bounds?.has(placement.id)?distanceToOptimizationBounds(x*p.tileSize,z*p.tileSize,roadside.userData.nearBuildingIndex.bounds.get(placement.id)):Math.hypot(bx-x*p.tileSize,bz-z*p.tileSize)).desired;}
 if(!(preparedBuildingStream&&p.enablePreparedBuildingPrefetch===true&&p.freezeLegacyBuildingFallback===true)&&currentFrameBudget.stats().remainingStarts>1){for(const mesh of nearFallbacks.values()){const u=mesh.userData;if(!mesh.visible||!u.lodPlacement||mesh.children.some(child=>child.userData.preparedOriginalVisibility!==undefined))continue;const tier=u.desiredFallbackLOD==='far'?'far':'middle';if(u.fallbackLOD===tier)continue;if(!currentFrameBudget.reserve({estimatedMs:1}))break;const replacement=restoreDeferredBuilding(THREE,p.buildings,u.lodPlacement,tier);for(const child of [...mesh.children]){mesh.remove(child);disposeMapBuildings(child);}for(const child of [...replacement.children])mesh.add(child);recordBuildingLOD(u.lodPlacement.id,u.fallbackLOD,tier);u.fallbackLOD=tier;break;}}
 timings.nearFallbackMs=performance.now()-nearPhaseAt;nearPhaseAt=performance.now();
 const nearBudget=currentFrameBudget;
 {
 let dispatchAt=performance.now();prioritizeRoadside(x*p.tileSize,z*p.tileSize,direction);timings.nearRoadsidePriorityMs=performance.now()-dispatchAt;
 if(nearBudget.stats().remainingStarts>0&&nearBudget.stats().remainingMs>=1){
  nearLoadTurn++;dispatchAt=performance.now();nearBuildingStream?.tick(1,nearBudget).catch(e=>console.warn('Near building stream failed',e));timings.nearBuildingDispatchMs=performance.now()-dispatchAt;
 }
 if(nearBudget.stats().remainingStarts>0&&nearBudget.stats().remainingMs>=1&&nearBudget.reserve({estimatedMs:1})){dispatchAt=performance.now();updateChunkVegetation(buildingRequestKeys,[plan.center,...new Set([...plan.requests,...buildingRequestKeys].filter(key=>key!==plan.center))],x*p.tileSize,z*p.tileSize);timings.nearVegetationDispatchMs=performance.now()-dispatchAt;}
 }
 timings.nearDispatchMs=performance.now()-nearPhaseAt;
 const index=roadside.userData.nearBuildingIndex;
 const placementIndex=roadside.userData.nearPlacementIndex;
 const placementCounts={vegetation:0,props:0,guardrails:0};
 for(const key of nearPlanKeys){const bucket=placementIndex?.chunks.get(key);for(const group of Object.keys(placementCounts))placementCounts[group]+=bucket?.[group]?.length||0;}
 nearPlanStats={categoryGeometry:sampleCategoryGeometry(now),preparedBuildings:{...(roadside.userData.preparedBuildingVisibilityStats??{}),enabled:p.enablePreparedBuildingPrefetch===true,swap:p.enablePreparedBuildingSwap===true,legacyFrozen:p.freezeLegacyBuildingFallback===true,drawCalls:renderer.info.render.calls,triangles:renderer.info.render.triangles,textures:renderer.info.memory.textures,geometries:renderer.info.memory.geometries},center:plan.center,plannedChunks:nearPlanKeys.length,pending:plan.pending,buildingRequestChunks:buildingRequestKeys.length,buildingCount:index?buildingsForChunks(index,buildingRequestKeys).length:0,placementCounts,frameIntervalEMA,estimatedFPS:1000/frameIntervalEMA,stream:nearBuildingStream?.stats()||null};
}
let streamGeneration=0,streamLast=0,streamMake=null,streamPackage=null;
function chunkDistance(c,p,x,z){const t=p.tileSize;return distanceToOptimizationBounds(x*t,z*t,[c.x*t,c.y*t,(c.x+c.w)*t,(c.y+c.h)*t])}
const terrainDisposalQueue=[],terrainDisposalScheduled=new WeakSet();
function releaseTerrain(m){if(terrainDisposalScheduled.has(m))return;terrainDisposalScheduled.add(m);lodAdmission.finish(m);terrainTransitions.delete(m);terrain.remove(m);if(footChunks.get(m.userData.chunkKey)===m)footChunks.delete(m.userData.chunkKey);terrainDisposalQueue.push(m);}
function pumpTerrainDisposals(){if(!terrainDisposalQueue.length)return;if(!currentFrameBudget.reserve({estimatedMs:.25})&&terrainDisposalQueue.length<32)return;disposeTerrainResources(terrainDisposalQueue.shift());}
function disposeTerrainResources(m){m.userData.footTex?.dispose();m.userData.envTexture?.dispose();if(m.userData.terrainTextureLeases){for(const lease of m.userData.terrainTextureLeases)lease.release()}else{m.material.map?.dispose();m.material.normalMap?.dispose()}m.material.dispose();m.geometry.dispose()}
function terrainLookAhead(p,x,z,yaw,speed){const lead=Math.min(40,Math.max(0,speed)*5)/p.tileSize;return [x+Math.sin(yaw)*lead,z+Math.cos(yaw)*lead];}
function streamPriority(c,p,x,z,yaw,speed){const d=chunkDistance(c,p,x,z);if(d<=30)return d;const [ax,az]=terrainLookAhead(p,x,z,yaw,speed);const ahead=chunkDistance(c,p,ax,az);return 30+Math.max(0,ahead-30)*.75+(d-30)*.25;}
const terrainTextureKeys=new WeakMap(),terrainTextureCache=createOptimizationCache({maxEntries:32,maxBytes:64*1024*1024,dispose:t=>t.dispose()});
const sharedFrameBudget=createOptimizationFrameBudget({targetFps:60,maxWorkMs:2,maxStarts:3});let currentFrameBudget=null;
let terrainRequestQueue=createOptimizationRequestQueue(),terrainQueuePackage=null,terrainSpatialPackage=null,terrainSpatialIndex=null,terrainDeferredSince=null;
const terrainTransitions=new Map();
function tickTerrainTransitions(now){for(const [m,t] of terrainTransitions){if(!m.parent||t.gen!==streamGeneration){terrainTransitions.delete(m);lodAdmission.finish(m);continue;}if(!t.admitted){if(!lodAdmission.tryStart(m,currentFrameBudget))continue;t.admitted=true;t.start=now;}if(!t.out)m.visible=true;const w=optimizationLODTransition({fromId:'far',toId:'near',ready:true,elapsedMs:now-t.start});m.material.opacity=t.out?t.initial*w.fromWeight:(t.initial??0)*w.fromWeight+t.opacity*w.toWeight;if(w.complete){if(t.out){const state=terrainLODStates.get(m);if(state&&state.stats().desired!=='far'){terrainTransitions.set(m,{...t,start:now,initial:m.material.opacity,out:false});continue;}t.fallback.visible=true;terrainTransitions.delete(m);releaseTerrain(m);continue;}m.material.transparent=t.transparent;m.material.depthWrite=t.depthWrite;m.material.needsUpdate=true;if(t.fallback.parent===terrainFallback){if(t.fallback.userData.terrainFallbackSlots)showTerrainFallback(t.fallback,m.userData.chunkKey,false);else{terrainFallback.remove(t.fallback);t.fallback.geometry.dispose();t.fallback.material.dispose();}}terrainTransitions.delete(m);const state=terrainLODStates.get(m);if(state){const current=state.stats();if(current.desired==='near')state.commit('near',current.revision);}lodAdmission.finish(m);}}}
const terrainLODStates=new WeakMap();
function terrainLODState(mesh,distance){let state=terrainLODStates.get(mesh);if(!state){state=createOptimizationLODState(ERYNDOR_WORLD_LOD.terrain,'near');terrainLODStates.set(mesh,state);}return state.update(distance);}
function streamTerrain(p,x,z,now,yaw=0,speed=0){if(!p||p!==streamPackage||now-streamLast<100)return;streamLast=now;const gen=streamGeneration;let released=false;const [lookX,lookZ]=terrainLookAhead(p,x,z,yaw,speed);for(const m of [...terrain.children]){const c=envIndex.get(m.userData.chunkKey);if(!c)continue;const lod=terrainLODState(m,Math.min(chunkDistance(c,p,x,z),chunkDistance(c,p,lookX,lookZ)));m.userData.desiredTerrainLOD=lod.desired;if(lod.desired!=='far'&&!terrainTransitions.has(m)&&m.userData.appliedTerrainLOD!==lod.desired){const middle=lod.desired==='middle';const normal=m.userData.terrainTextureLeases?.[1]?.value??null;const nextNormal=middle?null:normal;if(m.material.normalMap!==nextNormal){m.material.normalMap=nextNormal;m.material.needsUpdate=true;}m.material.normalScale.set(.65,.65);m.userData.appliedTerrainLOD=lod.desired;const state=terrainLODStates.get(m);state.commit(lod.desired,lod.revision);}if(lod.desired==='far'){{const prev=terrainTransitions.get(m);if(prev?.out)continue;updateTerrainFallback(p,m.userData.chunkKey);const fallback=findTerrainFallback(m.userData.chunkKey);if(fallback){showTerrainFallback(fallback,m.userData.chunkKey,true);terrainTransitions.set(m,{start:performance.now(),gen,fallback,opacity:prev?.opacity??m.material.opacity,initial:m.material.opacity,transparent:prev?.transparent??m.material.transparent,depthWrite:prev?.depthWrite??m.material.depthWrite,out:true,admitted:prev?.admitted??false});m.material.transparent=true;m.material.depthWrite=false;m.material.needsUpdate=true;continue;}}releaseTerrain(m);released=true}else{const prev=terrainTransitions.get(m);if(prev?.out&&lod.desired!=='far')terrainTransitions.set(m,{...prev,start:performance.now(),initial:m.material.opacity,out:false});}}if(released)updateTerrainFallback(p);const loaded=new Set([...terrain.children.map(m=>m.userData.chunkKey),...terrainUploadQueue.filter(q=>q.gen===gen&&q.p===p).map(q=>q.mesh.userData.chunkKey)]);const radius=ERYNDOR_LEGACY_OPTIMIZATION.terrain.loadRadiusM,t=p.tileSize;if(terrainSpatialPackage!==p){terrainSpatialIndex=createOptimizationChunkIndex(CHUNK*t);for(const c of p.chunks)terrainSpatialIndex.upsert({id:c.x+','+c.y,boundsM:[c.x*t,c.y*t,(c.x+c.w)*t,(c.y+c.h)*t],chunk:c});terrainSpatialPackage=p}const ax=lookX,az=lookZ;const requests=terrainSpatialIndex.query([Math.min(x,ax)*t-radius,Math.min(z,az)*t-radius,Math.max(x,ax)*t+radius,Math.max(z,az)*t+radius]).map(q=>q.chunk).filter(c=>!loaded.has(c.x+','+c.y)&&Math.min(chunkDistance(c,p,x,z),chunkDistance(c,p,ax,az))<=radius).map(c=>({key:c.x+','+c.y,priority:-streamPriority(c,p,x,z,yaw,speed),chunk:c}));if(terrainQueuePackage!==p){terrainRequestQueue=createOptimizationRequestQueue({agingPerSecond:2,maxAgeBoost:30});terrainQueuePackage=p;terrainDeferredSince=null}const queue=terrainRequestQueue;queue.retainOnly(requests.map(q=>q.key));queue.enqueueAll(requests);const budget=currentFrameBudget;if(!requests.length){terrainDeferredSince=null;return}if(terrainUploadQueue.length>=4||terrainDisposalQueue.length>=32)return;terrainDeferredSince??=now;let starts=0;while(starts<Math.min(1,requests.length)&&budget.reserve({estimatedMs:.5}))starts++;if(!starts)return;const batch=queue.take(starts,starts===2?2:1);if(!batch.length)return;terrainDeferredSince=null;for(const request of batch){const next=request.chunk;streamMake(next).then(m=>{const accepted=queue.complete(request.key,request.token);if(gen!==streamGeneration||p!==streamPackage||!accepted||terrain.children.some(existing=>existing.userData.chunkKey===request.key)){releaseTerrain(m);return}terrainUploadQueue.push({mesh:m,gen,p});}).catch(e=>console.warn('Terrain stream failed',e)).finally(()=>{queue.complete(request.key,request.token)})}}
const terrainUploadQueue=[];
function pumpTerrainUploads(){const item=terrainUploadQueue[0];if(!item)return;const {mesh:m,gen,p}=item;if(gen!==streamGeneration||p!==streamPackage||terrain.children.some(existing=>existing.userData.chunkKey===m.userData.chunkKey)){terrainUploadQueue.shift();releaseTerrain(m);return;}const textures=[m.material.map,m.material.normalMap].filter(Boolean);if(typeof renderer.initTexture==='function'){const next=textures.find(t=>preparedWorldTextures.get(t)!==t.version);if(next){const bytes=Math.ceil((next.image?.width||1)*(next.image?.height||1)*4*4/3);if(!currentFrameBudget.reserve({estimatedMs:textureUploadCostMs,uploadBytes:Math.min(bytes,4*1024*1024)}))return;rememberPreparedWorldTexture(next);return;}}if(!currentFrameBudget.reserve({estimatedMs:.5}))return;terrainUploadQueue.shift();terrain.add(m);const fallback=findTerrainFallback(m.userData.chunkKey);if(fallback){terrainTransitions.set(m,{start:performance.now(),gen,fallback,opacity:m.material.opacity,transparent:m.material.transparent,depthWrite:m.material.depthWrite});m.visible=false;m.material.opacity=0;m.material.transparent=true;m.material.depthWrite=false;m.material.needsUpdate=true;}footChunks.set(m.userData.chunkKey,m);footDirty.add(m.userData.chunkKey);envTint=null}
const weatherGeo=new THREE.BufferGeometry(),weatherPos=new Float32Array(450*3);for(let i=0;i<450;i++){weatherPos[i*3]=(Math.random()-.5)*24;weatherPos[i*3+1]=Math.random()*16;weatherPos[i*3+2]=(Math.random()-.5)*24}weatherGeo.setAttribute('position',new THREE.BufferAttribute(weatherPos,3));const weatherMat=new THREE.PointsMaterial({color:0xdce8ff,size:.055,transparent:true,opacity:.65,depthWrite:false});const precipitation=new THREE.Points(weatherGeo,weatherMat);precipitation.frustumCulled=false;precipitation.visible=false;scene.add(precipitation);let weatherType='clear',weatherLast=performance.now();
const skyGroup=new THREE.Group();scene.add(skyGroup);const sun=new THREE.Mesh(new THREE.SphereGeometry(3,12,8),new THREE.MeshBasicMaterial({color:0xffe5a0,fog:false})),moon=new THREE.Mesh(new THREE.SphereGeometry(2,12,8),new THREE.MeshBasicMaterial({color:0xdce5ff,fog:false}));skyGroup.add(sun,moon);const starGeo=new THREE.BufferGeometry(),starPos=[];for(let i=0;i<240;i++){const a=i*2.39996323,b=.12+(i+.5)/240*1.35;starPos.push(100*Math.cos(b)*Math.cos(a),100*Math.sin(b),100*Math.cos(b)*Math.sin(a))}starGeo.setAttribute('position',new THREE.Float32BufferAttribute(starPos,3));const stars=new THREE.Points(starGeo,new THREE.PointsMaterial({color:0xe9efff,size:.22,fog:false}));skyGroup.add(stars);const cloudCanvas=canvasOf(256,128),cc=cloudCanvas.getContext('2d');for(const [x,y,r] of [[60,75,43],[105,49,48],[155,58,50],[200,78,36]]){const g=cc.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,'rgba(255,255,255,.85)');g.addColorStop(1,'rgba(255,255,255,0)');cc.fillStyle=g;cc.fillRect(x-r,y-r,r*2,r*2)}const cloudTex=new THREE.CanvasTexture(cloudCanvas);const clouds=[];for(let i=0;i<8;i++){const m=new THREE.SpriteMaterial({map:cloudTex,transparent:true,depthWrite:false,fog:false});const c=new THREE.Sprite(m);c.position.set(Math.cos(i*.785)*75,25+i%3*8,Math.sin(i*.785)*75);c.scale.set(35,17,1);skyGroup.add(c);clouds.push(c)}
const horizonCanvas=canvasOf(mobileTextureLimit('horizon'),mobileTextureLimit('horizon')/8),hc=horizonCanvas.getContext('2d');hc.scale(mobileTextureLimit('horizon')/2048,mobileTextureLimit('horizon')/2048);for(let layer=0;layer<3;layer++){hc.fillStyle=['#8396a0','#647e83','#425e56'][layer];hc.beginPath();hc.moveTo(0,256);for(let x=0;x<=2048;x+=4){const t=x/2048*Math.PI*2;const y=110+layer*35+Math.sin(t*5+layer)*25+Math.sin(t*11+layer)*12+Math.sin(t*23)*5;hc.lineTo(x,y)}hc.lineTo(2048,256);hc.closePath();hc.fill()}const horizonTex=new THREE.CanvasTexture(horizonCanvas);horizonTex.colorSpace=THREE.SRGBColorSpace;const horizonMat=new THREE.MeshBasicMaterial({map:horizonTex,side:THREE.BackSide,transparent:true,depthWrite:false,fog:false});const horizon=new THREE.Mesh(new THREE.CylinderGeometry(130,130,65,48,1,true),horizonMat);horizon.position.y=7;skyGroup.add(horizon);
const fallingBaseMatrices=new WeakMap();
function updateFallingParts(falls){if(!falls?.length)return;const byPath=new Map(falls.map(f=>[f.path,f.position]));for(const group of [buildings,roadside])group.traverse(o=>{if(!o.isInstancedMesh||!Array.isArray(o.userData.paths))return;let bases=fallingBaseMatrices.get(o);let changed=false;for(let i=0;i<o.userData.paths.length;i++){const p=byPath.get(o.userData.paths[i]);if(!p)continue;if(!bases){bases=new Map();fallingBaseMatrices.set(o,bases);}if(!bases.has(i)){const m=new THREE.Matrix4();o.getMatrixAt(i,m);bases.set(i,m);}const m=bases.get(i).clone();m.elements[12]+=p[0];m.elements[13]+=p[1];m.elements[14]+=p[2];o.setMatrixAt(i,m);changed=true;}if(changed)o.instanceMatrix.needsUpdate=true;});}
const debrisPool=[],dustPool=[],firePool=[];let fireGeometry=null;
function updateFireEffects(parts){fireGeometry??=new THREE.ConeGeometry(1,1,5);for(let i=0;i<Math.min(24,parts.length);i++){const p=parts[i];let mesh=firePool[i];if(!mesh){mesh=new THREE.Mesh(fireGeometry,new THREE.MeshBasicMaterial({color:0xff751a,transparent:true,opacity:.7,depthWrite:false}));scene.add(mesh);firePool.push(mesh);}mesh.position.set((p.min[0]+p.max[0])/2,p.min[1]+.4,(p.min[2]+p.max[2])/2);mesh.scale.set(.25,.8,.25);mesh.visible=true;}for(let i=parts.length;i<firePool.length;i++)firePool[i].visible=false;}let debrisGeometry=null,dustGeometry=null;
function spawnDust(part){dustGeometry??=new THREE.SphereGeometry(1,6,4);for(let i=0;i<4;i++){let p=dustPool.find(p=>!p.mesh.visible);if(!p){if(dustPool.length>=20)break;const mesh=new THREE.Mesh(dustGeometry,new THREE.MeshBasicMaterial({color:0xb4a99a,transparent:true,depthWrite:false}));scene.add(mesh);p={mesh,v:new THREE.Vector3()};dustPool.push(p);}p.mesh.position.set(...part.min.map((v,j)=>(v+part.max[j])*.5));p.mesh.scale.setScalar(.18);p.mesh.material.opacity=.22;p.v.set((Math.random()-.5)*1.5,.35+Math.random()*.5,(Math.random()-.5)*1.5);p.life=1.1;p.mesh.visible=true;}}
function spawnDestructionEffect(part,material='generic'){if(!part?.min||!part?.max)return;if(!/glass|metal|iron/.test(material))spawnDust(part);debrisGeometry??=new THREE.BoxGeometry(1,1,1);const color=/wood|timber/.test(material)?0x886344:/glass/.test(material)?0xbadce0:/iron|metal/.test(material)?0x626a70:/brick/.test(material)?0x9d5540:0x999087;for(let i=0;i<8;i++){let p=debrisPool.find(p=>!p.mesh.visible);if(!p){if(debrisPool.length>=48)break;const mesh=new THREE.Mesh(debrisGeometry,new THREE.MeshBasicMaterial());scene.add(mesh);p={mesh,v:new THREE.Vector3()};debrisPool.push(p);}p.mesh.material.color.setHex(color);p.mesh.rotation.set(0,0,0);p.mesh.position.set(...part.min.map((v,j)=>(v+part.max[j])*.5));p.mesh.scale.setScalar(.08+Math.random()*.14);p.v.set((Math.random()-.5)*4,1+Math.random()*3,(Math.random()-.5)*4);p.life=.6+Math.random()*.4;p.mesh.visible=true;}}
let debrisTime=null;
function clearDestructionEffects(){for(const mesh of firePool)mesh.visible=false;for(const p of [...debrisPool,...dustPool])p.mesh.visible=false;debrisTime=null;}
function tickDestructionEffects(now){const dt=debrisTime===null?0:Math.min(.05,Math.max(0,(now-debrisTime)/1000));debrisTime=now;for(let i=0;i<firePool.length;i++){const m=firePool[i];if(m.visible){m.scale.y=.8+Math.sin(now*.012+i)*.2;m.material.opacity=.65+Math.sin(now*.017+i)*.15;}}for(const p of dustPool){if(!p.mesh.visible)continue;p.life-=dt;if(p.life<=0){p.mesh.visible=false;continue;}p.mesh.position.addScaledVector(p.v,dt);p.mesh.scale.addScalar(dt*.6);p.mesh.material.opacity=.22*p.life/1.1;}for(const p of debrisPool){if(!p.mesh.visible)continue;p.life-=dt;if(p.life<=0){p.mesh.visible=false;continue;}p.v.y-=9.81*dt;p.mesh.position.addScaledVector(p.v,dt);p.mesh.rotation.x+=dt*4;}}
function applyCharredParts(paths){if(!paths?.size)return;const soot=new THREE.Color(0x40352e);for(const group of [buildings,roadside])group.traverse(o=>{if(!o.isInstancedMesh||!Array.isArray(o.userData.paths))return;let changed=false;for(let i=0;i<o.userData.paths.length;i++)if(paths.has(o.userData.paths[i])){o.setColorAt(i,soot);changed=true;}if(changed&&o.instanceColor)o.instanceColor.needsUpdate=true;});}
function hideDestroyedParts(paths){if(!paths?.size)return;const zero=new THREE.Matrix4().makeScale(0,0,0);for(const group of [buildings,roadside])group.traverse(o=>{if(!o.isInstancedMesh||!Array.isArray(o.userData.paths))return;let changed=false;for(let i=0;i<o.userData.paths.length;i++)if(paths.has(o.userData.paths[i])){o.setMatrixAt(i,zero);changed=true;}if(changed)o.instanceMatrix.needsUpdate=true;});}
return {prepare,prefetch,setActorMode,destructionMotionDuration(){const clip=['slash_down','slash_diag','attack'].map(n=>heroClips.find(c=>c.name===n)).find(Boolean);return clip&&Number.isFinite(clip.duration)&&clip.duration>0?clip.duration*1000:null;},weaponMotionDuration(drawn){const clip=heroClips.find(c=>c.name===(drawn?'draw_sword':'sheathe_sword'));return clip&&Number.isFinite(clip.duration)&&clip.duration>0?clip.duration*1000:null;},applyCharredParts,updateFireEffects,clearDestructionEffects,spawnDestructionEffect,hideDestroyedParts,updateFallingParts,setEnvironment(e){const key=[e.season,e.weather,e.hour].join(':');if(key===environmentKey&&envTint!==null)return;environmentKey=key;envSeason=e.season;envSnow.value=e.weather==='snow'?.85:e.season==='winter'?.45:0;envWind.value=e.weather==='storm'?1.1:e.weather==='rain'?.55:.25;const tint={spring:0xffffff,summer:0xe4f4d4,autumn:0xe9c99c,winter:0xdce8f4}[e.season]??0xffffff;if(tint!==envTint){envTint=tint;for(const m of terrain.children)if(m.material.map)m.material.color.set(tint);}weatherType=e.weather;precipitation.visible=['rain','snow','storm'].includes(weatherType);weatherMat.size=weatherType==='snow'?.13:.055;weatherGeo.setDrawRange(0,weatherType==='storm'?450:250);const night=e.hour<6||e.hour>=19;horizon.visible=e.weather!=='fog';horizonMat.color.set(night?0x47566e:e.weather==='storm'?0x89939f:0xffffff);const angle=(e.hour-6)/13*Math.PI;sun.position.set(95*Math.cos(angle),95*Math.sin(angle),-15);moon.position.set(-65,55,-45);sun.visible=!night&&e.weather==='clear';moon.visible=stars.visible=night&&e.weather==='clear';for(let i=0;i<clouds.length;i++){clouds[i].visible=e.weather!=='fog'&&(e.weather!=='clear'||i<3);clouds[i].material.opacity=night?.18:e.weather==='clear'?.65:.9;}const colors={clear:0xa5c3d2,cloudy:0x909ba5,rain:0x647887,snow:0xc6d3df,fog:0xb4bec2,storm:0x414c60};const color=night?0x18243d:(colors[e.weather]??colors.clear);scene.background.set(color);scene.fog.color.set(color);scene.fog.near=e.weather==='fog'?8:e.weather==='storm'?25:65;scene.fog.far=e.weather==='fog'?35:e.weather==='storm'?65:110;lightWeather={night,weather:e.weather};},draw({w,h,map,defs,person,x,z,yaw,pitch=0,bodyYaw=Math.PI,groundSpeed=0,thirdPerson=true,crouching=false,tileSize,actorY=null,packageData=null,indoors=false,nearBuilding=false,nearEnemy=false,cameraBlocked=null,enemyPlacements=[],combat=false,combatAction=null,fireLights=[]}){if(w<=0||h<=0)return;const mobileRatio=fastWorld?Math.min(devicePixelRatio,1,Math.sqrt(650000/(w*h))):Math.min(devicePixelRatio,coarsePointer?1.25:1.5,[900,720,648,576,540][qualityLevel]/Math.min(w,h),Math.sqrt([1600000,1200000,950000,750000,600000][qualityLevel]/(w*h)));if(w!==lastW||h!==lastH||Math.abs(renderer.getPixelRatio()-mobileRatio)>.001){renderer.setPixelRatio(mobileRatio);renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix();lastW=w;lastH=h}if(packageData){if(baked!==packageData)throw Error('マップ未準備')}else{const sig=map.tiles.join(',')+':'+map.width+':'+tileSize;if(baked||sig!==signature){build(map,defs,tileSize);signature=sig}}const now=performance.now(),dt=Math.min(.05,(now-weatherLast)/1000);weatherLast=now;if(packageData&&!hero&&!environmentOnly)throw Error('女主人公未準備');if(!packageData&&actorKey!==person.id){buildActor(person);actorKey=person.id}
actor.position.set(x*tileSize,actorY??heightAt(packageData||map,x,z),z*tileSize);
const indoor=!!(indoors||map.interior),profile=sceneLightProfile({...lightWeather,indoors:indoor});skyLight.intensity=profile.ambient;light.intensity=profile.directional;
if(lightPackage!==packageData){lightPackage=packageData;lightSources=worldBuildingLights(packageData?.buildings);lightSelection=[];lastLightAt=-Infinity;}
if(now-lastLightAt>=150){lastLightAt=now;const eye=[actor.position.x,actor.position.y+1.25,actor.position.z];const fireSources=fireLights.map(f=>({id:'fire/'+f.path,position:[(f.min[0]+f.max[0])/2,f.max[1]+.25,(f.min[2]+f.max[2])/2],color:'#ff873c',range:9,intensity:24,flicker:true}));lightSelection=selectBuildingLights([...lightSources,...fireSources],eye,{blocked:(a,b)=>{if(!cameraBlocked)return false;const d=Math.hypot(...a.map((v,i)=>v-b[i]));const n=Math.max(2,Math.ceil(d/.5));for(let i=1;i<n;i++){const t=i/n,q=a.map((v,j)=>v+(b[j]-v)*t);if(cameraBlocked(...q))return true;}return false;}});}
for(let i=0;i<localLights.length;i++){const l=localLights[i],src=lightSelection[i];if(src){l.position.set(...src.position);l.color.set(src.color);l.distance=src.range;l.intensity=src.intensity*(src.flicker?1+.09*Math.sin(now*.013+i*3):1);}else l.intensity=0;}

if(packageData){actor.visible=thirdPerson||crouching;actor.rotation.y+=Math.atan2(Math.sin(bodyYaw-actor.rotation.y),Math.cos(bodyYaw-actor.rotation.y))*(1-Math.exp(-dt*16));if(actorMode==='hero')animateHero(groundSpeed,crouching,dt,combat,combatAction);
 const eye=actor.position.clone().add(new THREE.Vector3(0,crouching?1.05:1.65,0)),forward=new THREE.Vector3(-Math.sin(yaw),0,-Math.cos(yaw)),p=fastWorld&&thirdPerson&&!indoors&&!nearEnemy?Math.max(-.25,Math.min(.18,pitch)):Math.max(-.65,Math.min(1.05,pitch));if(cameraPackage!==packageData){cameraPackage=packageData;cameraZoom=null}cameraZoom=smoothWorldCamera(cameraZoom,worldCameraTarget({interior:!!(indoors||map.interior),nearBuilding,nearEnemy:!!nearEnemy,moving:groundSpeed>2.5}),dt);const back=cameraZoom.distance;
 if(actor.visible){const boom=forward.clone().multiplyScalar(-back*Math.cos(p));boom.y=cameraZoom.height-back*Math.sin(p);const desired=eye.clone().add(boom);const terrainData=packageData||map;
  // Sample the whole camera boom, shortening it at terrain before it enters the ground.
  let fraction=1;const steps=Math.max(12,Math.min(32,Math.ceil(eye.distanceTo(desired)/.4)));for(let i=1;i<=steps;i++){const t=i/steps,q=cameraSample.copy(eye).lerp(desired,t);if(q.y<heightAt(terrainData,q.x/tileSize,q.z/tileSize)+.35||cameraBlocked?.(q.x,q.y,q.z)){fraction=Math.max(.05,(i-1)/steps);break}}
  camera.position.copy(eye).lerp(desired,fraction);const actualDistance=camera.position.distanceTo(eye);if(actualDistance<1.8){actor.visible=false;camera.lookAt(eye.clone().addScaledVector(forward,Math.cos(p)).add(new THREE.Vector3(0,Math.sin(p),0)));}else{camera.lookAt(actor.position.clone().add(new THREE.Vector3(0,1.15,0)).addScaledVector(forward,.65));}
 }else{camera.position.copy(eye);camera.lookAt(eye.clone().addScaledVector(forward,Math.cos(p)).add(new THREE.Vector3(0,Math.sin(p),0)))}
}else{actor.visible=true;actor.rotation.y=yaw;camera.position.set(actor.position.x+Math.sin(yaw)*5,actor.position.y+3.2,actor.position.z+Math.cos(yaw)*5);camera.lookAt(actor.position.x,actor.position.y+1.1+Math.tan(pitch)*5,actor.position.z)}
tickDestructionEffects(now);const worldCpuStart=performance.now();const enemyPreview=enemyView.update({placements:enemyPlacements,x:x*tileSize,z:z*tileSize,camera,now,quality:qualityLevel,enabled:!!packageData});envClock.value=now*.001;if(previousFrameAt!==null){const elapsed=now-previousFrameAt;if(elapsed>0&&elapsed<5000)frameIntervalEMA=frameIntervalEMA*.9+Math.min(elapsed,500)*.1;}previousFrameAt=now;currentFrameBudget=sharedFrameBudget.beginFrame({frameMs:Math.max(0,frameIntervalEMA),cpuMs:Math.max(0,lastWorldCpuCost)});worldUploadMs=0;worldUploadCount=0;worldUploadPeakMs=0;const optimizationTimings={};if(!fastWorld){let phaseAt=performance.now();updateNearPlan(packageData,x,z,now,bodyYaw,optimizationTimings);optimizationTimings.nearPlanningMs=performance.now()-phaseAt;phaseAt=performance.now();pumpTerrainDisposals();optimizationTimings.disposalMs=performance.now()-phaseAt;phaseAt=performance.now();worldWorkFrame++;const worldOverBudget=frameIntervalEMA>25;const roadsideSlot=worldWorkFrame%(worldOverBudget?4:3)===1;if(!roadsideSlot)pumpTerrainUploads();optimizationTimings.uploadAdmissionMs=performance.now()-phaseAt;phaseAt=performance.now();streamTerrain(packageData,x,z,now,bodyYaw,groundSpeed);optimizationTimings.terrainSchedulingMs=performance.now()-phaseAt;phaseAt=performance.now();{if((roadsideSlot||(!worldOverBudget&&!terrainUploadQueue.length&&currentFrameBudget.stats().remainingStarts>0&&currentFrameBudget.stats().remainingMs>=1)))pumpRoadside(currentFrameBudget);optimizationTimings.roadsideBuildMs=performance.now()-phaseAt;phaseAt=performance.now();tickRoadsideTransitions(now);tickVegetationTransitions(now);tickBuildingTransitions(now);const batchAt=performance.now();/* Runtime fallback batch construction suspended pending offline preparation. */applyFallbackBatchCoverage();/* Near batch admission disabled pending performance regression investigation. */optimizationTimings.buildingBatchMs=performance.now()-batchAt;optimizationTimings.fallbackBatchBuilds=fallbackBatchBuilds;optimizationTimings.fallbackBatchCount=fallbackBatchMeshes.size;optimizationTimings.fallbackBatchRetainedPlacements=0;optimizationTimings.fallbackBatchActivePlacements=0;for(const batch of fallbackBatchMeshes.values()){optimizationTimings.fallbackBatchRetainedPlacements+=batch.userData.placementIds.length;for(const active of batch.userData.placementVisibility?.values()??[])if(active)optimizationTimings.fallbackBatchActivePlacements++;}tickTerrainTransitions(now);}optimizationTimings.transitionsMs=performance.now()-phaseAt;optimizationTimings.worldTextureUploadMs=worldUploadMs;optimizationTimings.worldTextureUploadCount=worldUploadCount;optimizationTimings.worldTextureUploadPeakMs=worldUploadPeakMs;phaseAt=performance.now();updateQuality(now);const grassAt=performance.now();updateGrass(packageData,x,z,now,bodyYaw,groundSpeed);optimizationTimings.grassMs=performance.now()-grassAt;const footprintsAt=performance.now();updateFootprints(packageData,x,z,bodyYaw,groundSpeed,now);optimizationTimings.footprintsMs=performance.now()-footprintsAt;optimizationTimings.environmentMs=performance.now()-phaseAt;}else{categoryGeometryStats=sampleCategoryGeometry(now);}skyGroup.position.copy(camera.position);if(precipitation.visible){precipitation.position.copy(actor.position);const speed=weatherType==='snow'?1.5:weatherType==='storm'?18:12;for(let i=0;i<weatherGeo.drawRange.count;i++){const k=i*3;weatherPos[k+1]-=speed*dt;if(weatherPos[k+1]<0)weatherPos[k+1]+=16;weatherPos[k]+=(weatherType==='storm'?5:.4)*dt;if(weatherPos[k]>12)weatherPos[k]-=24}weatherGeo.attributes.position.needsUpdate=true}const drawCategories={};const hooks=[];if(drawDiagnostics){const categoryRoots=new Map([[terrain,'terrain'],[terrainFallback,'terrain'],[buildings,'buildings'],[roadside,'roadside'],[actor,'actor'],[enemyView.root,'enemies'],[grassMesh,'grass'],[skyGroup,'environment'],[precipitation,'environment']]);scene.traverseVisible(node=>{if(!(node.isMesh||node.isPoints||node.isLine||node.isSprite))return;let root=node;while(root.parent&&root.parent!==scene)root=root.parent;const category=categoryRoots.get(root)||'other';const previous=node.onAfterRender;hooks.push([node,previous]);node.onAfterRender=function(...args){drawCategories[category]=(drawCategories[category]||0)+1;return previous?.apply(this,args);};});}const start=performance.now();try{renderer.render(scene,camera);}finally{for(const [node,previous] of hooks)node.onAfterRender=previous;}lastRenderCost=performance.now()-start;lastWorldCpuCost=performance.now()-worldCpuStart;optimizationTimings.worldCpuMs=lastWorldCpuCost;optimizationTimings.renderMs=lastRenderCost;const peaks=renderer.userDataOptimizationPeaks??=(Object.create(null));for(const [key,value] of Object.entries(optimizationTimings))peaks[key]=Math.max(peaks[key]??0,value);const buildingLODCounts={near:0,middle:0,far:0,cached:0,transitioning:0};for(const mesh of nearFallbacks.values()){if(mesh.visible)buildingLODCounts[mesh.userData.fallbackLOD==='far'?'far':'middle']++;else buildingLODCounts.near++;}for(const t of buildingTransitions.values()){if(t.cached)buildingLODCounts.cached++;else buildingLODCounts.transitioning++;}return {enemyPreview,drawCategories,categoryGeometry:categoryGeometryStats,nearStreamMode,buildingLODCounts,buildingLODHistory:{switches:buildingLODHistory.switches,reversals:buildingLODHistory.reversals},optimizationTimings,incrementalBuildingTiming,architectureTiming:getArchitectureTiming(THREE),roadsideStageCostMs:[...roadsideStageCostMs],optimizationPeakTimings:{...peaks},terrainUploadPending:terrainUploadQueue.length,terrainDisposalPending:terrainDisposalQueue.length,frameIntervalMs:frameIntervalEMA,nearPlan:nearPlanStats,renderMs:performance.now()-start,environmentQuality:qualityLevel,grassClumps:grassMesh?.count||0,footprints:footMarks.length,triangles:renderer.info.render.triangles,drawCalls:renderer.info.render.calls,textures:renderer.info.memory.textures,geometries:renderer.info.memory.geometries}}};
}
