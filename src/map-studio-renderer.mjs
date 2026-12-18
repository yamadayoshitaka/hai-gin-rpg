import {createOptimizationCache} from './optimization-cache.mjs';
import {createOptimizationFrameBudget} from './optimization-frame-budget.mjs';
import {createOptimizationChunkIndex} from './optimization-chunk-index.mjs';
import {createOptimizationRequestQueue} from './optimization-request-queue.mjs';
import {distanceToOptimizationBounds,optimizationLODTransition,createOptimizationLODAdmission,createOptimizationLODState} from './optimization-lod.mjs';
import {ERYNDOR_LEGACY_OPTIMIZATION} from './optimization-legacy-settings.mjs';
import {indexNearPlacements,indexNearBuildings,nearChunkPlan,buildingsForChunks,createNearBuildingStream} from './near-chunk-policy.mjs';
import {bakeBuildings,restoreBuildingChunks,disposeMapBuildings,restoreDeferredBuilding} from './map-studio-buildings.mjs';
import {materialPixels} from './map-studio-material-pixels.mjs';
import * as THREE from 'https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js';

// Deterministic seamless material maps, generated once and shared by all tile instances.
function surface(id,tint=null,variant=id){const {color,normal,N}=materialPixels(id,tint,variant,512);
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
function canvasOf(w,h){const c=document.createElement('canvas');c.width=w;c.height=h;return c}
function toBlob(c,type,quality){return new Promise((resolve,reject)=>c.toBlob(b=>b?resolve(b):reject(Error('画像生成失敗')),type,quality))}
export async function compileMap(map,defs,person,tileSize,progress=()=>{},objectMaster=null,previous=null){
  if(map.tiles.length!==map.width*map.height||map.tiles.some(id=>!defs.has(id)))throw Error('マップデータが不正です');
  const start=performance.now(),sources=new Map(),chunks=[],collision=map.tiles.map(id=>defs.get(id).walkable?1:0);
  async function prepareSource(id){if(sources.has(id))return;
    progress('素材画像を準備: '+id);await frameYield();
    const c=canvasOf(512,512),n=canvasOf(512,512),cg=c.getContext('2d'),ng=n.getContext('2d');
    if(['grass','dirt','road','water','stone','sand'].includes(defs.get(id).baseTileId||id)){
      const t=surface(defs.get(id).baseTileId||id,defs.get(id).color,id);cg.putImageData(new ImageData(new Uint8ClampedArray(t.map.image.data),512,512),0,0);ng.putImageData(new ImageData(new Uint8ClampedArray(t.normalMap.image.data),512,512),0,0);t.map.dispose();t.normalMap.dispose();
    }else{cg.fillStyle=defs.get(id).color;cg.fillRect(0,0,512,512);ng.fillStyle='rgb(128,128,255)';ng.fillRect(0,0,512,512)}
    sources.set(id,{c,n});
  }
  const total=Math.ceil(map.width/CHUNK)*Math.ceil(map.height/CHUNK),prior=new Map((previous?.width===map.width&&previous?.height===map.height&&previous?.tileSize===tileSize?previous.chunks:[]).map(c=>[c.x+','+c.y,c]));let reusedChunks=0;
  for(let y=0;y<map.height;y+=CHUNK)for(let x=0;x<map.width;x+=CHUNK){
    progress('地面・道路を統合 '+(chunks.length+1)+' / '+total);await frameYield();
    const w=Math.min(CHUNK,map.width-x),h=Math.min(CHUNK,map.height-y),ids=[],heightValues=[];for(let j=Math.max(0,y-1);j<Math.min(map.height,y+h+1);j++)for(let i=Math.max(0,x-1);i<Math.min(map.width,x+w+1);i++)ids.push(map.tiles[j*map.width+i]);for(let j=y;j<=y+h;j++)for(let i=x;i<=x+w;i++)heightValues.push(map.heights?.[j*(map.width+1)+i]??0);const unique=[...new Set(ids)],chunkKey=JSON.stringify([1,x,y,w,h,ids,heightValues,unique.map(id=>defs.get(id))]),old=prior.get(x+','+y);if(old?.chunkKey===chunkKey){chunks.push(old);reusedChunks++;continue}for(const id of unique)await prepareSource(id);const c=canvasOf(w*PIXELS,h*PIXELS),n=canvasOf(c.width,c.height),cg=c.getContext('2d'),ng=n.getContext('2d');
    for(let j=0;j<h;j++)for(let i=0;i<w;i++){const tx=x+i,tz=y+j,id=map.tiles[tz*map.width+tx],t=sources.get(id);cg.drawImage(t.c,i*PIXELS,j*PIXELS,PIXELS,PIXELS);ng.drawImage(t.n,i*PIXELS,j*PIXELS,PIXELS,PIXELS);
      // Bake soft land-material transitions; water boundaries stay exact for shoreline masks.
      for(const [dx,dz] of [[-1,0],[1,0],[0,-1],[0,1]]){const ax=tx+dx,az=tz+dz;if(ax<0||az<0||ax>=map.width||az>=map.height)continue;const other=map.tiles[az*map.width+ax];if(other===id||((environmentFlags(defs.get(id))|environmentFlags(defs.get(other)))&4))continue;const neighbor=sources.get(other),p=PIXELS,band=16,ox=i*p,oy=j*p;const bx=dx<0?0:dx>0?p-band:0,by=dz<0?0:dz>0?p-band:0,bw=dx?band:p,bh=dz?band:p;
      for(let k=0;k<band;k++){const q=1-k/band,alpha=.5*q*q,xx=dx<0?bx+k:dx>0?bx+band-1-k:bx,yy=dz<0?by+k:dz>0?by+band-1-k:by,sw=dx?1:bw,sh=dz?1:bh;for(const [ctx,img] of [[cg,neighbor.c],[ng,neighbor.n]]){ctx.globalAlpha=alpha;ctx.drawImage(img,xx*4,yy*4,sw*4,sh*4,ox+xx,oy+yy,sw,sh);ctx.globalAlpha=1}}}
    }
    const [color,normal]=await Promise.all([toBlob(c,'image/webp',.92),toBlob(n,'image/png')]);const heights=Array.from({length:(w+1)*(h+1)},(_,i)=>map.heights?.[(y+Math.floor(i/(w+1)))*(map.width+1)+x+i%(w+1)]??0);const environmentMask=Array.from({length:w*h},(_,i)=>environmentFlags(defs.get(map.tiles[(y+Math.floor(i/w))*map.width+x+i%w])).toString(16)).join('');const waterEdges=Array.from({length:w*h},(_,k)=>{if(!(parseInt(environmentMask[k],16)&4))return '0';const i=x+k%w,j=y+Math.floor(k/w);let bits=0;for(const [dx,dz,bit] of [[-1,0,1],[1,0,2],[0,-1,4],[0,1,8]]){const a=i+dx,b=j+dz;if(a>=0&&b>=0&&a<map.width&&b<map.height&&!(environmentFlags(defs.get(map.tiles[b*map.width+a]))&4))bits|=bit}return bits.toString(16)}).join('');chunks.push({x,y,w,h,color,normal,heights,environmentMask,waterEdges,chunkKey});
  }
  const bakedBuildings=map.buildings?.length?bakeBuildings(map,objectMaster):null;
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
  return {format:'sr-map-baked-v1',width:map.width,height:map.height,tileSize,heights:map.heights,spawn:structuredClone(map.spawn),person:structuredClone(person),collision,chunks,guardrails:structuredClone(clearRails).map(r=>{if(!['guardrail-wood','guardrail-stone'].includes(r.objectId))return r;const catalog=Array.isArray(objectMaster)?objectMaster:objectMaster?.objects;const def=objectMaster instanceof Map?objectMaster.get(r.objectId):Array.isArray(catalog)?catalog.find(x=>x.id===r.objectId):objectMaster?.[r.objectId];return def?.dimensions?{...r,geometryProfile:{dimensions:structuredClone(def.dimensions),material:def.material}}:r}),props:structuredClone(map.props||[]).map(q=>{const catalog=Array.isArray(objectMaster)?objectMaster:objectMaster?.objects;const def=objectMaster instanceof Map?objectMaster.get(q.objectId):Array.isArray(catalog)?catalog.find(x=>x.id===q.objectId):objectMaster?.[q.objectId];return (def?.categoryId==='signpost'||['ramp','step','cliff','stairs'].includes(def?.model?.type))&&def.dimensions?{...q,geometryProfile:{dimensions:structuredClone(def.dimensions),material:def.material,model:structuredClone(def.model),collision:structuredClone(def.collision)}}:q}),vegetation:structuredClone(map.vegetation||[]),scenery:structuredClone(map.scenery||null),interior:map.interior?{...structuredClone(map.interior),tiles:map.tiles.slice()}:null,buildings:bakedBuildings,sourceKey:JSON.stringify([map,person,tileSize,[...defs.values()],6,map.buildings?.length?objectMaster:null]),metrics:{reusedChunks,rebuiltChunks:chunks.length-reusedChunks,beforeTriangles:map.tiles.length*2,afterTriangles:chunks.reduce((n,c)=>n+(c.heights.every(h=>h===c.heights[0])?2:c.w*c.h*2),0),imageBytes:chunks.reduce((n,c)=>n+c.color.size+c.normal.size,0),compileMs:performance.now()-start}};
}
function validatePackage(p){
 if(p?.guardrails!==undefined&&(!Array.isArray(p.guardrails)||p.guardrails.length>100000||p.guardrails.some(r=>!['guardrail-wood','guardrail-stone'].includes(r.objectId)||![r.x,r.y,r.z,r.yaw,r.length].every(Number.isFinite)||r.length<=0||r.length>5.01)))throw Error('ガードレール配置データが不正です');
  if(p?.format!=='sr-map-baked-v1'||!Number.isInteger(p.width)||!Number.isInteger(p.height)||p.width<1||p.height<1||!Number.isFinite(p.tileSize)||p.tileSize<=0||p.collision?.length!==p.width*p.height||!p.person||!p.spawn||!Array.isArray(p.chunks)||!p.chunks.length)throw Error('最適化済みマップが不正です');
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

export function createMapRenderer(canvas){
const renderer=new THREE.WebGLRenderer({canvas,antialias:true,powerPreference:'high-performance'});renderer.setPixelRatio(Math.min(devicePixelRatio,1.5));const scene=new THREE.Scene();scene.background=new THREE.Color(0xa5c3d2);scene.fog=new THREE.Fog(0xa5c3d2,85,165);const camera=new THREE.PerspectiveCamera(65,1,.1,220);scene.add(new THREE.HemisphereLight(0xffffff,0x65704e,2));const light=new THREE.DirectionalLight(0xffffff,2);light.position.set(20,35,15);scene.add(light);const terrain=new THREE.Group();scene.add(terrain);const terrainFallback=new THREE.Group();scene.add(terrainFallback);function clearTerrainFallback(){for(const m of [...terrainFallback.children]){terrainFallback.remove(m);m.geometry.dispose();m.material.dispose()}}let fallbackPackage=null;function updateTerrainFallback(p,forceKey=null){if(fallbackPackage!==p){clearTerrainFallback();fallbackPackage=p}const loaded=new Set(terrain.children.map(m=>m.userData.chunkKey)),existing=new Set(terrainFallback.children.map(m=>m.userData.chunkKey));for(const c of p.chunks){if((loaded.has(c.x+','+c.y)&&forceKey!==c.x+','+c.y)||existing.has(c.x+','+c.y))continue;const flat=!c.heights||c.heights.every(h=>h===c.heights[0]);const g=new THREE.PlaneGeometry(c.w*p.tileSize,c.h*p.tileSize,flat?1:c.w,flat?1:c.h);g.rotateX(-Math.PI/2);const pos=g.attributes.position;for(let i=0;i<pos.count;i++)pos.setY(i,(flat?(c.heights?.[0]??0):(c.heights?.[i]??0))-.025);if(!flat)g.computeVertexNormals();const m=new THREE.Mesh(g,new THREE.MeshStandardMaterial({color:0x647c48,roughness:1}));m.position.set((c.x+c.w/2)*p.tileSize,0,(c.y+c.h/2)*p.tileSize);m.userData.chunkKey=c.x+','+c.y;terrainFallback.add(m)}}const buildings=new THREE.Group();scene.add(buildings);const roadside=new THREE.Group();scene.add(roadside);const actor=new THREE.Group();scene.add(actor);let baked=null,signature='',actorKey='',lastW=0,lastH=0,hero=null,heroAction=null,heroMixer=null,heroClips=[];const matrix=new THREE.Matrix4();const surfaces=new Map();
const envClock={value:0},envSnow={value:0},envWind={value:.3};
const envQuality={value:1};let qualityLevel=0,frameSum=0,frameCount=0,qualityAt=0,goodWindows=0,lastFrame=0;
let footLast=null,footSide=1,footMarks=[],footDirty=new Set(),footChunks=new Map(),footFadeAt=0;
let envTint=null;let envSeason='spring',envIndex=new Map(),envKey='',envLast=0,grassMesh=null,grassTexture=null;
function grassInit(){
 if(grassMesh)return;
 const c=canvasOf(512,512),g=c.getContext('2d');
 let seed=713;const rnd=()=>((seed=Math.imul(seed,1664525)+1013904223|0)>>>0)/4294967296;
 for(let i=0;i<42;i++){const x=75+rnd()*362,h=120+rnd()*365,w=3+rnd()*10,bend=(rnd()-.5)*160,tip=x+bend;const grad=g.createLinearGradient(x,510,tip,510-h);grad.addColorStop(0,'#304321');grad.addColorStop(.55,['#537b31','#729343','#41672c'][i%3]);grad.addColorStop(1,'#a8bd67');g.fillStyle=grad;g.beginPath();g.moveTo(x-w,510);g.quadraticCurveTo(x+bend*.2-w,510-h*.55,tip,510-h);g.quadraticCurveTo(x+bend*.35+w,510-h*.48,x+w,510);g.fill();g.strokeStyle='rgba(190,210,120,.38)';g.lineWidth=1;g.beginPath();g.moveTo(x,510);g.quadraticCurveTo(x+bend*.2,510-h*.55,tip,510-h);g.stroke()}
 grassTexture=new THREE.CanvasTexture(c);grassTexture.colorSpace=THREE.SRGBColorSpace;
 const geo=new THREE.PlaneGeometry(.75,.65);geo.translate(0,.325,0);
 const mat=new THREE.MeshBasicMaterial({map:grassTexture,alphaTest:.48,side:THREE.DoubleSide});
 mat.onBeforeCompile=sh=>{sh.uniforms.envClock=envClock;sh.uniforms.envWind=envWind;sh.vertexShader='uniform float envClock; uniform float envWind;\n'+sh.vertexShader;sh.vertexShader=sh.vertexShader.replace('#include <begin_vertex>',`#include <begin_vertex>
 vec3 root=instanceMatrix[3].xyz;vec2 d=cameraPosition.xz-root.xz;vec2 right=normalize(vec2(d.y,-d.x)+vec2(.0001));float sway=sin(envClock*2.0+dot(root.xz,vec2(.8,.43)))*envWind*position.y*position.y;transformed.xz=right*position.x+vec2(sway,sway*.3);`);};
 grassMesh=new THREE.InstancedMesh(geo,mat,1000);grassMesh.count=0;grassMesh.frustumCulled=false;grassMesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);scene.add(grassMesh);
}
function indexEnvironment(p){footLast=null;footMarks=[];footDirty.clear();footChunks=new Map(terrain.children.filter(m=>m.userData.footUniform).map(m=>[m.userData.chunkKey,m]));envIndex=new Map(p.chunks.map(c=>[c.x+','+c.y,c]));envKey='';if(grassMesh)grassMesh.count=0}
function grassUnderBuilding(p,x,z){for(const q of p?.buildings?.placements||[]){const b=p.buildings.definitions[q.objectId]?.bounds;if(!b||!q.scale)continue;const dx=x-q.position[0],dz=z-q.position[2],a=q.yaw||0,u=(dx*Math.cos(a)-dz*Math.sin(a))/q.scale,v=(dx*Math.sin(a)+dz*Math.cos(a))/q.scale;if(u>=b.min[0]&&u<=b.max[0]&&v>=b.min[2]&&v<=b.max[2])return true}return false}
let grassSlotKeys=[];let grassCachePackage=null;const grassPlacementCache=new Map();function updateGrass(p,x,z,now){if(grassCachePackage!==p){grassPlacementCache.clear();grassCachePackage=p;grassSlotKeys=[];}if(!p){if(grassMesh)grassMesh.count=0;return}const key=[Math.floor(x),Math.floor(z),envSeason,weatherType,qualityLevel].join(':');if(key===envKey||now-envLast<ERYNDOR_LEGACY_OPTIMIZATION.grass.updateIntervalMs)return;envKey=key;envLast=now;grassInit();let n=0,dirtyStart=Infinity,dirtyEnd=-1;const size=p.tileSize,limit=ERYNDOR_LEGACY_OPTIMIZATION.grass.radiusByQualityM[qualityLevel],cap=ERYNDOR_LEGACY_OPTIMIZATION.grass.maxInstancesByQuality[qualityLevel],r=Math.ceil(limit/size),cx=Math.floor(x),cz=Math.floor(z),season=envSeason==='winter'?.2:envSeason==='autumn'?.7:1;grassMesh.material.color.set(envSeason==='autumn'?0xc9ae79:envSeason==='winter'?0xb4b49b:0xffffff);
 const add=(i,j,near)=>{if(n>=cap||i<0||j<0||i>=p.width||j>=p.height)return;const c=envIndex.get(Math.floor(i/CHUNK)*CHUNK+','+Math.floor(j/CHUNK)*CHUNK);if(!c?.environmentMask||!(parseInt(c.environmentMask[(j-c.y)*c.w+i-c.x],16)&1))return;const cacheKey=i+','+j;let placements=grassPlacementCache.get(cacheKey);if(!placements){placements=[];let seed=Math.imul(i+1,73856093)^Math.imul(j+1,19349663);const rnd=()=>((seed=Math.imul(seed,1664525)+1013904223|0)>>>0)/4294967296;for(let k=0;k<16;k++){const a=i+rnd(),b=j+rnd(),scale=.55+rnd()*.65;placements.push(grassUnderBuilding(p,a*size,b*size)?null:[a*size,heightAt(p,a,b),b*size,scale]);}grassPlacementCache.set(cacheKey,placements);if(grassPlacementCache.size>ERYNDOR_LEGACY_OPTIMIZATION.grass.cacheTiles)grassPlacementCache.delete(grassPlacementCache.keys().next().value);}const count=Math.max(0,Math.floor((near?16:4)*season*(weatherType==='snow'?.5:1)));for(let k=0;k<count&&n<cap;k++){const q=placements[k];if(!q)continue;const [a,y,b,scale]=q;const slotKey=cacheKey+':'+k;if(grassSlotKeys[n]!==slotKey){matrix.makeScale(scale,scale,scale);matrix.setPosition(a,y,b);grassMesh.setMatrixAt(n,matrix);grassSlotKeys[n]=slotKey;dirtyStart=Math.min(dirtyStart,n);dirtyEnd=n;}n++}};
 for(const near of [true,false])for(let j=cz-r;j<=cz+r;j++)for(let i=cx-r;i<=cx+r;i++){const d=Math.hypot(i+.5-x,j+.5-z)*size;if(d<=limit&&(d<=15)===near)add(i,j,near)}grassMesh.count=n;if(dirtyEnd>=0){const attr=grassMesh.instanceMatrix;if(typeof attr.addUpdateRange==='function')attr.addUpdateRange(dirtyStart*16,(dirtyEnd-dirtyStart+1)*16);attr.needsUpdate=true;}
}
const blankFoot=new THREE.DataTexture(new Uint8Array(1),1,1,THREE.RedFormat);blankFoot.needsUpdate=true;
function updateQuality(now){if(lastFrame){const ms=now-lastFrame;if(ms>0&&ms<5000){frameSum+=ms;frameCount++}}lastFrame=now;if(now-qualityAt<1000)return;qualityAt=now;if(frameCount<1){frameSum=frameCount=0;return}const fps=1000*frameCount/frameSum;frameSum=frameCount=0;const target=fps<30?4:fps<40?3:fps<50?2:fps<57?1:0;if(target>qualityLevel){qualityLevel++;goodWindows=0}else if(target<qualityLevel&&fps>=59){if(++goodWindows>=5){qualityLevel--;goodWindows=0}}else goodWindows=0;envQuality.value=1-qualityLevel*.25;}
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

function clear(group){for(const m of [...group.children]){group.remove(m);if(m.isInstancedMesh)m.dispose?.();m.userData.footTex?.dispose();m.userData.envTexture?.dispose();if(m.userData.dungeonSurface){m.material.map?.dispose();m.material.normalMap?.dispose()}if(!m.userData.sharedVegetation){if(m.geometry!==roadsideUnitBox)m.geometry?.dispose();m.material?.dispose()}else if(m.userData.vegetationFadeMaterial)m.material?.dispose()}}
function build(map,defs,size){if(baked){for(const m of terrain.children){m.material.map?.dispose();m.material.normalMap?.dispose()}baked=null}clear(terrain);envTint=null;const buckets=new Map();map.tiles.forEach((id,i)=>{if(!buckets.has(id))buckets.set(id,[]);buckets.get(id).push(i)});for(const [id,indices] of buckets){const geo=new THREE.PlaneGeometry(size,size);geo.rotateX(-Math.PI/2);const def=defs.get(id),base=def.baseTileId||id,textured=['grass','dirt','road','water','stone','sand'].includes(base);if(textured&&!surfaces.has(id))surfaces.set(id,surface(base,def.color,id));const mat=new THREE.MeshStandardMaterial({color:textured?0xffffff:defs.get(id).color,roughness:1,...(surfaces.get(id)||{}),normalScale:new THREE.Vector2(.65,.65)});const mesh=new THREE.InstancedMesh(geo,mat,indices.length);indices.forEach((i,k)=>{matrix.makeTranslation((i%map.width+.5)*size,0,(Math.floor(i/map.width)+.5)*size);mesh.setMatrixAt(k,matrix)});mesh.instanceMatrix.needsUpdate=true;mesh.computeBoundingSphere();terrain.add(mesh)}}
function buildActor(p){clear(actor);const h=p.height,r=p.radius;const body=new THREE.Mesh(new THREE.CapsuleGeometry(r*.65,h*.36,4,8),new THREE.MeshStandardMaterial({color:p.appearance.color}));body.position.y=h*.48;actor.add(body);const head=new THREE.Mesh(new THREE.SphereGeometry(h*.105,12,8),new THREE.MeshStandardMaterial({color:0xc7aa89}));head.position.y=h*.87;actor.add(head);for(const side of [-1,1]){const leg=new THREE.Mesh(new THREE.CapsuleGeometry(r*.24,h*.24,3,6),new THREE.MeshStandardMaterial({color:0x303c4b}));leg.position.set(side*r*.34,h*.19,0);actor.add(leg)}}
// Reuse the production Open World action export; never register or create a substitute actor.
async function loadHeroine(progress){
 if(hero)return;
 const root=new URL(location.pathname.includes('/map-studio-dev/')?'../':'./',location.href);
 const id='commander-female';
 let cache=null,key=null,blob=null;
 try{
  const snapshot=await fetch(new URL('src/snapshot.json',root),{cache:'no-cache'}).then(r=>r.ok?r.json():null);
  const {registeredHero}=await import(new URL('src/hero-master-v781.js',root).href);
  const record=await registeredHero(id);
  if(record?.batchRevision&&snapshot?.source_commit&&'caches' in window){
   cache=await caches.open('world-player-motion-v2');
   key=new URL('stage-motion-cache/'+encodeURIComponent(id)+'/'+encodeURIComponent(record.batchRevision+'-'+snapshot.source_commit+'-master-job-v1'),root).href;
   const hit=await cache.match(key);if(hit)blob=await hit.blob();
  }
 }catch(e){console.warn('Existing world actor cache unavailable',e);cache=null;key=null;}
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
   const bytes=await frame.contentWindow.stageExportCast(id);
   blob=new Blob([bytes],{type:'model/gltf-binary'});result=await parse(blob);
  }finally{frame.remove()}
  if(cache&&key)try{await cache.put(key,new Response(blob,{headers:{'Content-Type':'model/gltf-binary'}}))}catch(e){console.warn('World actor cache write unavailable',e)}
 }
 const {gltf,profile,names,bones}=result;
 finishGear(gltf.scene);gltf.scene.updateMatrixWorld(true);const bounds=new THREE.Box3().setFromObject(gltf.scene);
 if(!Number.isFinite(bounds.min.y)||bounds.isEmpty())throw Error('女主人公のモデル範囲が不正');
 clear(actor);hero=gltf.scene;hero.position.y-=bounds.min.y;actor.add(hero);
 heroMixer=new THREE.AnimationMixer(hero);heroClips=gltf.animations;actorKey='';
 window.mapStudioHeroAudit={id,source:'world-action-export.html',bones,clips:names,height:profile.heightM,bytes:blob.size};
}
function animateHero(speed,crouch,dt){
 if(!heroMixer)return;
 const moving=speed>.012,running=moving&&speed>(heroAction?.getClip().name==='run'?3.15:3.65);
 const name=crouch?(moving?'crouch_walk':'crouch_idle'):running?'run':moving?'walk':'idle';
 if(heroAction?.getClip().name!==name){const next=heroMixer.clipAction(heroClips.find(a=>a.name===name));next.reset().setLoop(THREE.LoopRepeat,Infinity).setEffectiveWeight(1).fadeIn(.15).play();heroAction?.fadeOut(.15);heroAction=next}
 const stride=name==='run'?2.95:name==='crouch_walk'?.78:1.75;
 heroAction.setEffectiveTimeScale(moving?Math.max(.45,Math.min(3.3,speed*heroAction.getClip().duration/stride)):1);
 heroMixer.update(dt);
}
let environmentOnly=false,actorMode='hero',lightActor=null;
async function setActorMode(mode,p,progress=()=>{}){if(!['hero','light','none'].includes(mode))throw Error('Invalid actor mode');if(mode==='hero'){if(lightActor){for(const m of lightActor.children){m.geometry?.dispose();m.material?.dispose()}actor.remove(lightActor);lightActor=null}await loadHeroine(progress);if(hero&&hero.parent!==actor)actor.add(hero);if(hero)hero.visible=true;}else{if(hero)hero.visible=false;if(!lightActor){const saved=hero;if(saved)actor.remove(saved);buildActor(p);lightActor=new THREE.Group();for(const m of [...actor.children])lightActor.add(m);actor.add(lightActor);if(saved)actor.add(saved)}lightActor.visible=mode==='light'}actorMode=mode;}

function buildFarGround(p){const f=p.scenery?.ground;if(!f)return;const pos=[],colors=[],uv=[],s=p.tileSize||5,[ox,oz]=f.offset;const palette=id=>/^water/.test(id)?0x426c83:/^road|^dirt/.test(id)?0x9a8060:/^rock|^stone/.test(id)?0x89877f:0x647c48;for(let z=0;z<f.height;z++)for(let x=0;x<f.width;x++){const a=ox+x*s,b=oz+z*s;if(a>=0&&b>=0&&a<p.width*s&&b<p.height*s)continue;const stride=f.width+1,h=(i,j)=>f.heights[j*stride+i],col=new THREE.Color(palette(f.tiles[z*f.width+x]));const v=[[a,h(x,z),b],[a,h(x,z+1),b+s],[a+s,h(x+1,z),b],[a+s,h(x+1,z+1),b+s]];for(const i of [0,1,2,2,1,3]){pos.push(...v[i]);colors.push(col.r,col.g,col.b);uv.push(v[i][0]/s,v[i][2]/s)}}if(!pos.length)return;const geo=new THREE.BufferGeometry();geo.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));geo.setAttribute('color',new THREE.Float32BufferAttribute(colors,3));geo.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));geo.computeVertexNormals();const canvas=canvasOf(64,64),ctx=canvas.getContext('2d'),image=ctx.createImageData(64,64);for(let j=0;j<4096;j++){const v=225+Math.floor((Math.sin(j*12.9898)*43758.5453%1+1)%1*30);image.data.set([v,v,v,255],j*4)}ctx.putImageData(image,0,0);const tex=new THREE.CanvasTexture(canvas);tex.wrapS=tex.wrapT=THREE.RepeatWrapping;tex.colorSpace=THREE.SRGBColorSpace;roadside.add(new THREE.Mesh(geo,new THREE.MeshStandardMaterial({map:tex,vertexColors:true,roughness:1})))}
function buildFarScenery(p){if(!p.scenery)return;buildFarGround(p);buildVegetation({vegetation:p.scenery.vegetation},true);const o=new THREE.Object3D();for(const [kind,list] of Object.entries(p.scenery).filter(([kind])=>kind==='buildings')){if(!list.length)continue;const trees=kind==='vegetation',parts=trees?[[new THREE.ConeGeometry(1.5,5,5),0x405b39,2.5]]:[[new THREE.BoxGeometry(1,1,1),0x918778,0],[new THREE.ConeGeometry(1,1,4),0x72534a,1]];for(const [geo,color,offset] of parts){const mesh=new THREE.InstancedMesh(geo,new THREE.MeshStandardMaterial({color,roughness:1}),list.length);list.forEach((q,i)=>{const [x,y,z]=q.position,k=q.scale||1,castle=q.objectId.includes('castle'),tower=q.objectId.includes('tower'),w=castle?20:tower?4:8,h=castle?6:tower?9:3.5,d=castle?16:tower?4:6;o.position.set(x,y+(trees?offset:offset?h+1:h/2)*k,z);o.rotation.set(0,(q.yaw||0)+(offset&&!trees?Math.PI/4:0),0);o.scale.set(trees?k:w*k*(offset?.72:1),trees?k:(offset?2:h)*k,trees?k:d*k*(offset?.72:1));o.updateMatrix();mesh.setMatrixAt(i,o.matrix)});mesh.instanceMatrix.needsUpdate=true;mesh.computeBoundingSphere();roadside.add(mesh)}}}
function buildDungeonStairs(p){if(!p.interior)return;const portals=[p.interior.stairsDown,p.interior.stairsUp].filter(Boolean);if(!portals.length)return;const mesh=new THREE.InstancedMesh(new THREE.BoxGeometry(1,1,1),new THREE.MeshStandardMaterial({color:0x888178,roughness:.95}),portals.length*8),o=new THREE.Object3D();let n=0;for(const q of portals){const up=q===p.interior.stairsUp;for(let i=0;i<8;i++){const h=(up?i+1:8-i)*.15;o.position.set(q.x*p.tileSize,h/2,q.z*p.tileSize+(i-3.5)*.35);o.scale.set(2.4,h,.35);o.updateMatrix();mesh.setMatrixAt(n++,o.matrix)}}mesh.instanceMatrix.needsUpdate=true;mesh.computeBoundingSphere();roadside.add(mesh)}
function buildDungeonShell(p){if(!p.interior)return;const {tiles,walkableTiles}=p.interior,walk=new Set(walkableTiles),s=p.tileSize,H=4,boxes=[];const open=(x,z)=>x>=0&&z>=0&&x<p.width&&z<p.height&&walk.has(tiles[z*p.width+x]);for(let z=0;z<p.height;z++)for(let x=0;x<p.width;x++){if(!open(x,z))continue;const X=(x+.5)*s,Z=(z+.5)*s;boxes.push([X,H+.2,Z,s,.4,s]);for(const [dx,dz] of [[1,0],[-1,0],[0,1],[0,-1]])if(!open(x+dx,z+dz))boxes.push([X+dx*s/2,H/2,Z+dz*s/2,dx?.35:s,H,dz?.35:s]);}if(!boxes.length)return;const mesh=new THREE.InstancedMesh(new THREE.BoxGeometry(1,1,1),new THREE.MeshStandardMaterial({color:0xffffff,roughness:.96,...surface('stone',p.interior.type==='cave'?'#625d55':'#77716a',p.interior.type==='cave'?'rock-weathered':'stone-dark'),normalScale:new THREE.Vector2(.8,.8)}),boxes.length),o=new THREE.Object3D();boxes.forEach(([x,y,z,a,b,c],i)=>{o.position.set(x,y,z);o.scale.set(a,b,c);o.updateMatrix();mesh.setMatrixAt(i,o.matrix)});mesh.instanceMatrix.needsUpdate=true;mesh.computeBoundingSphere();mesh.userData.dungeonSurface=true;roadside.add(mesh);const lamps=[];for(let z=0;z<p.height;z++)for(let x=0;x<p.width;x++)if(open(x,z)&&((x+z*3)%11===0))lamps.push([(x+.5)*s,2.7,(z+.5)*s]);const glow=new THREE.InstancedMesh(new THREE.SphereGeometry(.15,6,4),new THREE.MeshBasicMaterial({color:0xffbc68}),lamps.length);lamps.forEach(([x,y,z],i)=>{o.position.set(x,y,z);o.scale.setScalar(1);o.updateMatrix();glow.setMatrixAt(i,o.matrix)});glow.instanceMatrix.needsUpdate=true;roadside.add(glow);for(const pos of lamps.slice(0,4)){const light=new THREE.PointLight(0xffbd76,18,16,2);light.position.set(...pos);roadside.add(light)}}
const vegetationResources=new Map();
function vegetationResource(type,far,index,part){
 const key=type+':'+far+':'+index;
 if(!vegetationResources.has(key))vegetationResources.set(key,{geometry:part.g,material:new THREE.MeshStandardMaterial({color:part.c,roughness:.95})});
 else part.g.dispose();
 return vegetationResources.get(key);
}
const vegetationChunks=new Map();
function buildChunkVegetation(p){
 for(const chunk of vegetationChunks.values())lodAdmission.finish(chunk);vegetationChunks.clear();mergedNearVegetation=[];mergedNearSignature='[]';
 const index=indexNearPlacements({vegetation:p.vegetation||[]});
 for(const [key,bucket] of index.chunks){const start=roadside.children.length;buildVegetation({vegetation:bucket.vegetation||[]},true);const fallback=roadside.children.slice(start);vegetationChunks.set(key,{list:bucket.vegetation||[],fallback,near:null});}
}
let mergedNearVegetation=[],mergedNearSignature='';
function updateChunkVegetation(keys,requestKeys=keys){
 const wanted=new Set(keys),requested=new Set(requestKeys);
 for(const [key,c] of vegetationChunks)if(c.buildParts&&!requested.has(key)){for(const m of c.buildParts){roadside.remove(m);m.dispose?.();}delete c.buildParts;delete c.buildType;delete c.buildOffset;}
 for(const [key,c] of vegetationChunks)if(c.near){if(!wanted.has(key)&&!c.fadeOut){c.fadeFrom=c.near[0]?.material.opacity??1;c.fadeStart=performance.now();c.fadeOut=true;for(const m of c.near){m.material.transparent=true;m.material.depthWrite=false;m.material.needsUpdate=true;}}else if(requested.has(key)&&c.fadeOut){c.fadeFrom=c.near[0]?.material.opacity??0;c.fadeStart=performance.now();c.fadeOut=false;}}
 for(const key of requestKeys){const c=vegetationChunks.get(key);if(!c||c.near)continue;const type=c.buildType??0;const types=['tree-pine','tree-oak'];const list=c.list.filter(q=>q.objectId===types[type]);const offset=c.buildOffset??0;const end=Math.min(list.length,offset+32);const start=roadside.children.length;buildVegetation({vegetation:list.slice(offset,end)});const batch=roadside.children.slice(start);for(const m of batch)m.visible=false;c.buildParts??=[];c.buildParts.push(...batch);if(end<list.length){c.buildOffset=end;break;}delete c.buildOffset;c.buildType=type+1;if(c.buildType<types.length)break;c.near=c.buildParts;delete c.buildParts;delete c.buildType;if(c.near.length){for(const m of c.near)m.visible=true;c.fadeStart=performance.now();for(const m of c.near){m.material=m.material.clone();m.userData.vegetationFadeMaterial=true;m.userData.vegetationOriginal={opacity:m.material.opacity,transparent:m.material.transparent,depthWrite:m.material.depthWrite};m.material.transparent=true;m.material.opacity=0;m.material.depthWrite=false;}}break;}
}
function tickVegetationTransitions(now){
 for(const c of vegetationChunks.values()){if(c.fadeStart==null||!c.near)continue;if(!c.fadeAdmitted){if(!lodAdmission.tryStart(c,currentFrameBudget))continue;c.fadeAdmitted=true;c.fadeStart=now;}const w=optimizationLODTransition({fromId:'far',toId:'near',ready:true,elapsedMs:now-c.fadeStart});for(const m of c.near){m.material.opacity=c.fadeOut?(c.fadeFrom??1):(c.fadeFrom??0)*w.fromWeight+(m.userData.vegetationOriginal?.opacity??1)*w.toWeight;if(w.complete&&!c.fadeOut){m.material.transparent=m.userData.vegetationOriginal?.transparent??false;m.material.depthWrite=m.userData.vegetationOriginal?.depthWrite??true;m.material.needsUpdate=true;}}if(w.complete){if(c.fadeOut){for(const m of c.fallback)m.visible=true;for(const m of c.near){roadside.remove(m);m.dispose?.();if(m.userData.vegetationFadeMaterial)m.material.dispose();}c.near=null;}else for(const m of c.fallback)m.visible=false;c.fadeStart=null;c.fadeFrom=0;c.fadeOut=false;c.fadeAdmitted=false;lodAdmission.finish(c);}}
}
function buildVegetation(p,far=false){
 const o=new THREE.Object3D();
 for(const type of ['tree-pine','tree-oak']){
 const list=(p.vegetation||[]).filter(q=>q.objectId===type&&Array.isArray(q.position)&&q.position.length===3&&q.position.every(Number.isFinite));if(!list.length)continue;
 const pine=type==='tree-pine',parts=[{g:new THREE.CylinderGeometry(.13,.24,3.6,far?3:6),y:1.8,c:0x705039},{g:pine?new THREE.ConeGeometry(1.35,3.5,far?4:8):new THREE.IcosahedronGeometry(1.65,far?0:1),y:3.7,c:pine?0x345438:0x526b35},{g:pine?new THREE.ConeGeometry(.9,2.5,far?4:8):new THREE.IcosahedronGeometry(1.25,far?0:1),y:5,c:pine?0x45613b:0x607b40}];
 for(const [partIndex,part] of parts.entries()){const resource=vegetationResource(type,far,partIndex,part);const mesh=new THREE.InstancedMesh(resource.geometry,resource.material,list.length);mesh.userData.sharedVegetation=true;list.forEach((q,i)=>{const [x,y,z]=q.position,s=Math.max(.4,Math.min(2,q.scale||1));o.position.set(x,y+part.y*s,z);o.rotation.set(0,q.yaw||0,0);o.scale.setScalar(s);o.updateMatrix();mesh.setMatrixAt(i,o.matrix);mesh.setColorAt(i,new THREE.Color().setScalar(.85+(i%7)*.035))});mesh.instanceMatrix.needsUpdate=true;mesh.computeBoundingSphere();roadside.add(mesh)}
 }
}
function buildElevationProps(p,far=false){for(const id of ['step-stone','cliff-rock','stairs-stone']){const list=(p.props||[]).filter(q=>q.objectId===id);if(!list.length)continue;const profile=elevationGeometryProfile(list[0].geometryProfile);if(!profile)continue;if(far&&profile.type==='stairs')profile.parts=[{position:[0,profile.height/2,0],size:[profile.width,profile.height,profile.depth]}];const key='roadside-prop:stone';if(!surfaces.has(key))surfaces.set(key,surface('stone',null,'stone-signpost'));const mesh=new THREE.InstancedMesh(roadsideUnitBox,(far?new THREE.MeshBasicMaterial({color:0x88847b}):new THREE.MeshStandardMaterial({color:0xffffff,roughness:.92,...surfaces.get(key)})),list.length*profile.parts.length),o=new THREE.Object3D();let i=0;for(const q of list){const [x,y,z]=q.position,a=q.yaw||0,s=q.scale||1;for(const part of profile.parts){const [dx,dy,dz]=part.position;o.position.set(x+(dx*Math.cos(a)+dz*Math.sin(a))*s,y+dy*s,z+(-dx*Math.sin(a)+dz*Math.cos(a))*s);o.rotation.set(0,a,0);o.scale.set(...part.size.map(v=>v*s));o.updateMatrix();mesh.setMatrixAt(i++,o.matrix)}}mesh.instanceMatrix.needsUpdate=true;mesh.computeBoundingSphere();roadside.add(mesh)}}
function buildRamps(p,far=false){for(const id of ['slope-gentle','slope-steep']){const list=(p.props||[]).filter(q=>q.objectId===id);if(!list.length)continue;const profile=rampGeometryProfile(list[0].geometryProfile);if(!profile)continue;const key='roadside-prop:stone';if(!surfaces.has(key))surfaces.set(key,surface('stone',null,'stone-signpost'));const mesh=new THREE.InstancedMesh(createRampGeometry(profile),(far?new THREE.MeshBasicMaterial({color:0x88847b}):new THREE.MeshStandardMaterial({color:0xffffff,roughness:.92,...surfaces.get(key)})),list.length),o=new THREE.Object3D();list.forEach((q,i)=>{o.position.set(...q.position);o.rotation.set(0,q.yaw||0,0);o.scale.setScalar(q.scale||1);o.updateMatrix();mesh.setMatrixAt(i,o.matrix)});mesh.instanceMatrix.needsUpdate=true;mesh.computeBoundingSphere();roadside.add(mesh)}}
function buildProps(p,far=false){const shapes={'signpost-wood':[[0,.9,0,.12,1.8,.12,0x725039],[0,1.65,0,.9,.32,.12,0x956b42]],'signpost-junction':[[0,1,0,.14,2,.14,0x725039],[0,1.7,0,1.1,.3,.14,0x956b42]],'warning-sign':[[0,.8,0,.12,1.6,.12,0x725039],[0,1.45,0,.65,.55,.12,0xa78645]],'signpost-stone':[[0,.55,0,.45,1.1,.35,0x88847b]],'milestone-stone':[[0,.4,0,.35,.8,.35,0x88847b]],'border-marker':[[0,.5,0,.4,1,.4,0x88847b]]};for(const [id,fallback] of Object.entries(shapes)){const list=(p.props||[]).filter(q=>q.objectId===id);if(!list.length)continue;const profile=list[0].geometryProfile,d=profile?.dimensions;let parts=fallback;if(d&&[d.width,d.height,d.depth].every(v=>Number.isFinite(v)&&v>0)){const {width:w,height:h,depth:z}=d;if(profile.model?.type==='milestone')parts=[[0,h/2,0,w,h,z,0x88847b]];else if(profile.model?.type==='signpost'){const n=Math.max(1,Math.min(8,Math.floor(profile.model.boards||1))),bh=Math.min(h*.22,h*.65/n);parts=[[0,h/2,0,Math.min(w*.13,z),h,z*.65,0x725039]];for(let j=0;j<n;j++)parts.push([0,h-bh/2-j*bh*1.15,0,w,bh,z*.5,0x956b42])}}const materialId=['wood','stone'].includes(profile?.material)?profile.material:(id.includes('stone')||id==='border-marker'?'stone':'wood');const key='roadside-prop:'+materialId;if(!surfaces.has(key))surfaces.set(key,surface(materialId,null,materialId+'-signpost'));for(const [dx,dy,dz,sx,sy,sz,color] of parts){const mesh=new THREE.InstancedMesh(roadsideUnitBox,(far?new THREE.MeshBasicMaterial({color:0x88847b}):new THREE.MeshStandardMaterial({color:0xffffff,roughness:.9,...surfaces.get(key),normalScale:new THREE.Vector2(.65,.65)})),list.length),o=new THREE.Object3D();list.forEach((q,i)=>{const [x,y,z]=q.position,s=q.scale||1,a=q.yaw||0;o.position.set(x+(dx*Math.cos(a)+dz*Math.sin(a))*s,y+dy*s,z+(-dx*Math.sin(a)+dz*Math.cos(a))*s);o.rotation.set(0,a,0);o.scale.set(sx*s,sy*s,sz*s);o.updateMatrix();mesh.setMatrixAt(i,o.matrix)});mesh.instanceMatrix.needsUpdate=true;mesh.computeBoundingSphere();roadside.add(mesh)}}}
const roadsideUnitBox=new THREE.BoxGeometry(1,1,1);
let roadsideQueue=null,roadsideBuckets=null;const roadsideBuilt=new Map(),roadsideFallbacks=new Map(),roadsideTransitions=new Map();
function buildRoadsideFallbacks(){
 for(const [key,b] of roadsideBuckets){const start=roadside.children.length;buildRoadside({guardrails:b.guardrails||[]},false,true);buildProps({props:b.props||[]},true);buildRamps({props:b.props||[]},true);buildElevationProps({props:b.props||[]},true);roadsideFallbacks.set(key,roadside.children.slice(start));}
}
function installRoadsideDetail(key){const meshes=buildRoadsideChunk(key,roadsideBuckets.get(key));roadsideBuilt.set(key,meshes);roadsideTransitions.set(key,{start:performance.now(),out:false});for(const m of meshes){m.material.transparent=true;m.material.opacity=0;m.material.depthWrite=false;}
}
const lodAdmission=createOptimizationLODAdmission();
function tickRoadsideTransitions(now){
 for(const [key,t] of roadsideTransitions){if(!t.admitted){if(!lodAdmission.tryStart('roadside:'+key,currentFrameBudget))continue;t.admitted=true;t.start=now;}const w=optimizationLODTransition({fromId:'far',toId:'near',ready:true,elapsedMs:now-t.start});for(const m of roadsideBuilt.get(key)||[]){m.material.opacity=t.out?t.initial:(t.initial??0)*w.fromWeight+w.toWeight;if(w.complete&&!t.out){m.material.transparent=false;m.material.depthWrite=true;m.material.needsUpdate=true;}}if(w.complete){if(t.out){for(const m of roadsideFallbacks.get(key)||[])m.visible=true;for(const m of roadsideBuilt.get(key)||[]){roadside.remove(m);m.dispose?.();if(m.geometry!==roadsideUnitBox)m.geometry?.dispose();m.material?.dispose();}roadsideBuilt.delete(key);}else for(const m of roadsideFallbacks.get(key)||[])m.visible=false;roadsideTransitions.delete(key);lodAdmission.finish('roadside:'+key);}}
}
function prioritizeRoadside(x,z,direction=[0,0]){
 if(!roadsideQueue||!roadsideBuckets)return;
 const n=Math.hypot(...direction),ux=n?direction[0]/n:0,uz=n?direction[1]/n:0;
 const cx=Math.floor(x/30),cz=Math.floor(z/30),wanted=[];
 // Roadside visibility uses a wider window than high-detail buildings.
 for(let dz=-4;dz<=4;dz++)for(let dx=-4;dx<=4;dx++){const key=(cx+dx)+','+(cz+dz),b=roadsideBuckets.get(key);if(!roadsideBuilt.has(key)&&(b?.props?.length||b?.guardrails?.length))wanted.push({key,priority:-Math.hypot(dx,dz)+.65*(dx*ux+dz*uz)});}
 roadsideQueue.retainOnly(wanted.map(q=>q.key));roadsideQueue.enqueueAll(wanted);
 for(const [key,meshes] of roadsideBuilt){const [a,b]=key.split(',').map(Number);if(Math.max(Math.abs(a-cx),Math.abs(b-cz))<=5){if(roadsideTransitions.get(key)?.out){roadsideTransitions.set(key,{start:performance.now(),out:false,initial:meshes[0]?.material.opacity??0,admitted:roadsideTransitions.get(key)?.admitted??false});}continue;}if(roadsideTransitions.get(key)?.out)continue;const initial=meshes[0]?.material.opacity??1;for(const m of meshes){m.material.transparent=true;m.material.depthWrite=false;m.material.needsUpdate=true;}roadsideTransitions.set(key,{start:performance.now(),out:true,initial,admitted:roadsideTransitions.get(key)?.admitted??false});}
}
function buildChunkRoadside(p){
 clear(roadside);
 // Visual chunk index only: baked collision and elevation data remain authoritative.
 const index=roadside.userData.nearPlacementIndex||indexNearPlacements({props:p.props||[],guardrails:(p.guardrails||[]).map(r=>({...r,position:[r.x,r.y,r.z]}))});
 roadsideBuilt.clear();roadsideFallbacks.clear();for(const key of roadsideTransitions.keys())lodAdmission.finish('roadside:'+key);roadsideTransitions.clear();roadsideBuckets=index.chunks;buildRoadsideFallbacks();roadsideQueue=createOptimizationRequestQueue({agingPerSecond:1,maxAgeBoost:10});
 const sx=p.spawn.x*p.tileSize,sz=p.spawn.z*p.tileSize;
 prioritizeRoadside(sx,sz);
 // Keep initial spawn vicinity available before the first frame.
 for(const q of roadsideQueue.take(1,1)){try{installRoadsideDetail(q.key)}finally{roadsideQueue.complete(q.key,q.token)}}
}
function pumpRoadside(budget){
 if(!roadsideQueue?.stats().pending||!budget.reserve({estimatedMs:1}))return;
 for(const q of roadsideQueue.take(1,1)){try{installRoadsideDetail(q.key)}finally{roadsideQueue.complete(q.key,q.token)}}
}
function buildRoadsideChunk(key,bucket){
 const start=roadside.children.length;const subset={props:bucket.props||[],guardrails:bucket.guardrails||[]};
 buildRoadside(subset,false);buildProps(subset);buildRamps(subset);buildElevationProps(subset);
 const meshes=roadside.children.slice(start);for(const mesh of meshes){mesh.userData.roadsideChunk=key;mesh.frustumCulled=true;}return meshes;
}
function buildRoadside(p,reset=true,far=false){if(reset)clear(roadside);const rails=p.guardrails||[];for(const type of ['guardrail-wood','guardrail-stone']){const list=rails.filter(r=>r.objectId===type);if(!list.length)continue;const stone=type.endsWith('stone'),mat=far?new THREE.MeshBasicMaterial({color:stone?0x88847b:0x725039}):new THREE.MeshStandardMaterial({color:0xffffff,roughness:.92,...surface(stone?'stone':'wood',null,stone?'stone-guardrail':'wood-guardrail'),normalScale:new THREE.Vector2(.65,.65)}),geo=roadsideUnitBox,parts=far?[[0,stone?.38:.72,1,stone?.76:.16,stone?.45:.16]]:stone?[[0,.38,1,.76,.45]]:[[0,.72,1,.16,.16],[-.38,.45,.13,.9,.2],[.38,.45,.13,.9,.2]];const mesh=new THREE.InstancedMesh(geo,mat,list.length*parts.length),o=new THREE.Object3D();let i=0;for(const r of list){for(const [dx,dy,sx,sy,sz] of parts){const d=r.geometryProfile?.dimensions;const h=Number.isFinite(d?.height)&&d.height>0?d.height:1,depth=Number.isFinite(d?.depth)&&d.depth>0?d.depth/(stone?.45:.2):1,w=Number.isFinite(d?.width)&&d.width>0?d.width:5;o.position.set(r.x+Math.cos(r.yaw)*dx*r.length,r.y+dy*h,r.z-Math.sin(r.yaw)*dx*r.length);o.rotation.set(0,r.yaw,0);o.scale.set(dx===0?sx*r.length:sx*w/5,sy*h,sz*depth);o.updateMatrix();mesh.setMatrixAt(i++,o.matrix)}}mesh.instanceMatrix.needsUpdate=true;mesh.computeBoundingSphere();mesh.userData.dungeonSurface=true;roadside.add(mesh)}}
const nearStreamMode=new URLSearchParams(location.search).get('nearStream')==='0'?'legacy':'streaming';
const experimentalNearStream=nearStreamMode==='streaming';
let nearBuildingStream=null;
const nearFallbacks=new Map(),buildingTransitions=new Map();let buildingResetting=false;
function releaseBuildingDetail(mesh){lodAdmission.finish(mesh);buildingTransitions.delete(mesh);buildings.remove(mesh);disposeMapBuildings(mesh);}
function flushBuildingTransitions(){for(const [mesh,t] of buildingTransitions)if(t.out)releaseBuildingDetail(mesh);for(const mesh of buildingTransitions.keys())lodAdmission.finish(mesh);buildingTransitions.clear();}
function tickBuildingTransitions(now){for(const [mesh,t] of buildingTransitions){if(!t.admitted){if(!lodAdmission.tryStart(mesh,currentFrameBudget))continue;t.admitted=true;t.start=now;}const w=optimizationLODTransition({fromId:'middle',toId:'near',ready:true,elapsedMs:now-t.start});for(const [m,original] of t.materials){m.opacity=(t.out?(original.initial??original.opacity):(original.initial??0)*w.fromWeight+original.opacity*w.toWeight);if(w.complete&&!t.out){m.transparent=original.transparent;m.depthWrite=original.depthWrite;m.needsUpdate=true;}}if(w.complete){if(t.out){if(t.fallback)t.fallback.visible=true;releaseBuildingDetail(mesh);}else{if(t.fallback)t.fallback.visible=false;buildingTransitions.delete(mesh);lodAdmission.finish(mesh);}}}}
function resetNearBuildingStream(p){
 buildingResetting=true;nearBuildingStream?.close();flushBuildingTransitions();buildingResetting=false;nearBuildingStream=null;nearFallbacks.clear();
 if(!experimentalNearStream||!p.buildings)return;
 const index=roadside.userData.nearBuildingIndex;
 const fallbacks=new Map();
 for(const placement of p.buildings.placements){const mesh=restoreDeferredBuilding(THREE,p.buildings,placement,'middle');nearFallbacks.set(placement.id,mesh);fallbacks.set(placement.id,mesh);buildings.add(mesh);}
 nearBuildingStream=createNearBuildingStream(index,async placement=>{
 for(const [existing,t] of buildingTransitions){if(t.out&&existing.userData.nearPlacementId===placement.id){buildingTransitions.delete(existing);lodAdmission.finish(existing);existing.userData.resumeNearFade=t;return existing;}}
 const mesh=restoreDeferredBuilding(THREE,p.buildings,placement,'near');
 mesh.userData.nearPlacementId=placement.id;return mesh;
 },mesh=>{const fallback=fallbacks.get(mesh.userData.nearPlacementId);if(buildingResetting||!mesh.parent){releaseBuildingDetail(mesh);return;}const previous=buildingTransitions.get(mesh);const materials=new Map();mesh.traverse(node=>{if(!node.isMesh||!node.material)return;for(const m of Array.isArray(node.material)?node.material:[node.material]){if(materials.has(m))continue;const original=previous?.materials.get(m);materials.set(m,{opacity:original?.opacity??m.opacity,transparent:original?.transparent??m.transparent,depthWrite:original?.depthWrite??m.depthWrite,initial:m.opacity});m.transparent=true;m.depthWrite=false;m.needsUpdate=true;}});buildingTransitions.set(mesh,{start:performance.now(),materials,fallback,out:true,admitted:previous?.admitted??false});},mesh=>{buildings.add(mesh);const fallback=fallbacks.get(mesh.userData.nearPlacementId);const materials=new Map();const resume=mesh.userData.resumeNearFade;delete mesh.userData.resumeNearFade;mesh.traverse(node=>{if(!node.isMesh||!node.material)return;const clone=m=>{if(resume){const original=resume.materials.get(m);materials.set(m,{opacity:original?.opacity??m.opacity,transparent:original?.transparent??m.transparent,depthWrite:original?.depthWrite??m.depthWrite,initial:m.opacity});return m;}return cloneFresh(m);};const cloneFresh=m=>{const copy=m.clone();materials.set(copy,{opacity:m.opacity,transparent:m.transparent,depthWrite:m.depthWrite});copy.opacity=0;copy.transparent=true;copy.depthWrite=false;return copy;};node.material=Array.isArray(node.material)?node.material.map(clone):clone(node.material);});buildingTransitions.set(mesh,{start:performance.now(),materials,fallback});});
}
let prefetchedBuilding=null;const prefetchedImages=new Map();let prefetchGeneration=0,prefetchPackage=null;const bitmapBytes=b=>b.width*b.height*4;async function prefetch(p){if(prefetchPackage!==p){prefetchPackage=p;prefetchGeneration++;for(const bitmap of prefetchedImages.values())bitmap.close();prefetchedImages.clear();}const generation=prefetchGeneration;if(!experimentalNearStream&&prefetchedBuilding?.package!==p){if(prefetchedBuilding)disposeMapBuildings(prefetchedBuilding.group);prefetchedBuilding=null;const group=await restoreBuildingChunks(THREE,p.buildings,80,renderer);prefetchedBuilding={package:p,group};}if(typeof createImageBitmap!=='function')return;for(const c of p.chunks.slice(0,16)){for(const blob of [c.color,c.normal]){if(!blob||prefetchedImages.has(blob))continue;try{const bitmap=await createImageBitmap(blob,{imageOrientation:'flipY'});if(generation!==prefetchGeneration||prefetchedImages.has(blob)||bitmapBytes(bitmap)>32*1024*1024){bitmap.close();continue;}while(prefetchedImages.size&&(prefetchedImages.size>=32||[...prefetchedImages.values()].reduce((sum,b)=>sum+bitmapBytes(b),0)+bitmapBytes(bitmap)>32*1024*1024)){const [key,value]=prefetchedImages.entries().next().value;value.close();prefetchedImages.delete(key)}prefetchedImages.set(blob,bitmap)}catch{}}}}
async function prepare(p,progress=()=>{},options={}){
 validatePackage(p);environmentOnly=options.environmentOnly===true;if(environmentOnly){if(!hero)buildActor(p.person)}else await loadHeroine(progress);if(baked===p)return;
 const loader=new THREE.TextureLoader(); async function texture(blob,color){const bitmap=prefetchedImages.get(blob);if(bitmap){prefetchedImages.delete(blob);const t=new THREE.Texture(bitmap);t.flipY=false;t.colorSpace=color?THREE.SRGBColorSpace:THREE.NoColorSpace;t.anisotropy=Math.min(4,renderer.capabilities.getMaxAnisotropy());t.needsUpdate=true;t.addEventListener('dispose',()=>bitmap.close());return t}const url=URL.createObjectURL(blob);try{const t=await loader.loadAsync(url);t.colorSpace=color?THREE.SRGBColorSpace:THREE.NoColorSpace;t.anisotropy=Math.min(4,renderer.capabilities.getMaxAnisotropy());return t}finally{URL.revokeObjectURL(url)}}

 const acquireTexture=(blob,color)=>{let keys=terrainTextureKeys.get(blob);if(!keys){keys=[{},{}];terrainTextureKeys.set(blob,keys)}return terrainTextureCache.acquire(keys[color?1:0],async()=>{const value=await texture(blob,color);return {value,bytes:(value.image?.width||1)*(value.image?.height||1)*4*4/3}})};const make=async c=>{const a=await acquireTexture(c.color,true);let n;try{n=await acquireTexture(c.normal,false)}catch(e){a.release();throw e}const albedo=a.value,normal=n.value;const flat=!c.heights||c.heights.every(h=>h===c.heights[0]);const geo=new THREE.PlaneGeometry(c.w*p.tileSize,c.h*p.tileSize,flat?1:c.w,flat?1:c.h);geo.rotateX(-Math.PI/2);const pos=geo.attributes.position;for(let i=0;i<pos.count;i++)pos.setY(i,flat?(c.heights?.[0]??0):c.heights[i]);geo.computeVertexNormals();const mesh=new THREE.Mesh(geo,new THREE.MeshStandardMaterial({map:albedo,normalMap:normal,normalScale:new THREE.Vector2(.65,.65),roughness:1}));mesh.position.set((c.x+c.w/2)*p.tileSize,0,(c.y+c.h/2)*p.tileSize);mesh.userData.terrainTextureLeases=[a,n];mesh.userData.environmentMask=c.environmentMask||null;attachEnvironmentMaterial(mesh,c);return mesh};
 streamGeneration++;const generation=streamGeneration;streamLast=0;streamMake=make;streamPackage=p;terrainQueuePackage=null;
 const previousTerrain=[...terrain.children];const next=[];try{for(const c of p.chunks.filter(c=>chunkDistance(c,p,p.spawn.x,p.spawn.z)<=100)){const m=await make(c);if(generation!==streamGeneration){releaseTerrain(m);return}next.push(m)}}catch(e){for(const m of next)releaseTerrain(m);throw e}let nextBuildings;try{if(experimentalNearStream){nextBuildings=new THREE.Group();}else if(prefetchedBuilding?.package===p){nextBuildings=prefetchedBuilding.group;prefetchedBuilding=null;}else{nextBuildings=await restoreBuildingChunks(THREE,p.buildings,80,renderer);}}catch(e){for(const m of next)releaseTerrain(m);throw e}if(generation!==streamGeneration){for(const m of next)releaseTerrain(m);disposeMapBuildings(nextBuildings);return;}for(const m of previousTerrain)releaseTerrain(m);for(const m of next)terrain.add(m);updateTerrainFallback(p);
 baked=p;roadside.userData.nearBuildingIndex=indexNearBuildings(p.buildings);roadside.userData.nearPlacementIndex=indexNearPlacements({vegetation:p.vegetation||[],props:p.props||[],guardrails:(p.guardrails||[]).map(r=>({...r,position:[r.x,r.y,r.z]}))});if(experimentalNearStream)buildChunkRoadside(p);else{buildRoadside(p);buildProps(p);buildRamps(p);buildElevationProps(p);}if(experimentalNearStream)buildChunkVegetation(p);else buildVegetation(p);buildDungeonShell(p);buildDungeonStairs(p);buildFarScenery(p);buildingResetting=true;nearBuildingStream?.close();flushBuildingTransitions();buildingResetting=false;nearBuildingStream=null;for(const child of [...buildings.children]){disposeMapBuildings(child);buildings.remove(child)}buildings.add(nextBuildings);resetNearBuildingStream(p);envTint=null;indexEnvironment(p);signature='';

}
let nearLoadTurn=0,lastRenderCost=0;
let previousFrameAt=null,frameIntervalEMA=16.67;
let nearRetainedRequestKeys=[];
let nearPlanPackage=null,nearPlanLast=-Infinity,nearPlanKeys=[],nearPlanStats=null,nearPlanPosition=null;
function updateNearPlan(p,x,z,now,yaw){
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
 nearBuildingStream?.update(buildingRequestKeys);
 const nearBudget=currentFrameBudget;
 if(experimentalNearStream){
 prioritizeRoadside(x*p.tileSize,z*p.tileSize,direction);
 if(nearLoadTurn%2===0){if(nearBudget.reserve({estimatedMs:1})){updateChunkVegetation(buildingRequestKeys,buildingRequestKeys);nearLoadTurn++;}}
 else if(nearBudget.stats().remainingStarts>0&&nearBudget.stats().remainingMs>=1){
  nearLoadTurn++;nearBuildingStream?.tick(1,nearBudget).catch(e=>console.warn('Near building stream failed',e));
 }
 }
 const index=roadside.userData.nearBuildingIndex;
 const placementIndex=roadside.userData.nearPlacementIndex;
 const placementCounts={vegetation:0,props:0,guardrails:0};
 for(const key of nearPlanKeys){const bucket=placementIndex?.chunks.get(key);for(const group of Object.keys(placementCounts))placementCounts[group]+=bucket?.[group]?.length||0;}
 nearPlanStats={center:plan.center,plannedChunks:nearPlanKeys.length,pending:plan.pending,buildingRequestChunks:buildingRequestKeys.length,buildingCount:index?buildingsForChunks(index,buildingRequestKeys).length:0,placementCounts,frameIntervalEMA,estimatedFPS:1000/frameIntervalEMA,stream:nearBuildingStream?.stats()||null};
}
let streamGeneration=0,streamLast=0,streamMake=null,streamPackage=null;
function chunkDistance(c,p,x,z){const t=p.tileSize;return distanceToOptimizationBounds(x*t,z*t,[c.x*t,c.y*t,(c.x+c.w)*t,(c.y+c.h)*t])}
const terrainDisposalQueue=[],terrainDisposalScheduled=new WeakSet();
function releaseTerrain(m){if(terrainDisposalScheduled.has(m))return;terrainDisposalScheduled.add(m);lodAdmission.finish(m);terrainTransitions.delete(m);terrain.remove(m);if(footChunks.get(m.userData.chunkKey)===m)footChunks.delete(m.userData.chunkKey);terrainDisposalQueue.push(m);}
function pumpTerrainDisposals(){if(!terrainDisposalQueue.length)return;if(!currentFrameBudget.reserve({estimatedMs:.25})&&terrainDisposalQueue.length<32)return;disposeTerrainResources(terrainDisposalQueue.shift());}
function disposeTerrainResources(m){m.userData.footTex?.dispose();m.userData.envTexture?.dispose();if(m.userData.terrainTextureLeases){for(const lease of m.userData.terrainTextureLeases)lease.release()}else{m.material.map?.dispose();m.material.normalMap?.dispose()}m.material.dispose();m.geometry.dispose()}
function streamPriority(c,p,x,z,yaw,speed){const d=chunkDistance(c,p,x,z),lead=Math.min(40,Math.max(0,speed)*5)/p.tileSize;return d<=30?d:30+Math.min(d-30,chunkDistance(c,p,x+Math.sin(yaw)*lead,z+Math.cos(yaw)*lead))*.75+d*.25}
const terrainTextureKeys=new WeakMap(),terrainTextureCache=createOptimizationCache({maxEntries:32,maxBytes:64*1024*1024,dispose:t=>t.dispose()});
const sharedFrameBudget=createOptimizationFrameBudget();let currentFrameBudget=null;
let terrainRequestQueue=createOptimizationRequestQueue(),terrainQueuePackage=null,terrainSpatialPackage=null,terrainSpatialIndex=null,terrainDeferredSince=null;
const terrainTransitions=new Map();
function tickTerrainTransitions(now){for(const [m,t] of terrainTransitions){if(!m.parent||t.gen!==streamGeneration){terrainTransitions.delete(m);lodAdmission.finish(m);continue;}if(!t.admitted){if(!lodAdmission.tryStart(m,currentFrameBudget))continue;t.admitted=true;t.start=now;}const w=optimizationLODTransition({fromId:'far',toId:'near',ready:true,elapsedMs:now-t.start});m.material.opacity=t.out?t.initial:(t.initial??0)*w.fromWeight+t.opacity*w.toWeight;if(w.complete){if(t.out){t.fallback.visible=true;terrainTransitions.delete(m);releaseTerrain(m);continue;}m.material.transparent=t.transparent;m.material.depthWrite=t.depthWrite;m.material.needsUpdate=true;if(t.fallback.parent===terrainFallback){terrainFallback.remove(t.fallback);t.fallback.geometry.dispose();t.fallback.material.dispose();}terrainTransitions.delete(m);const state=terrainLODStates.get(m);if(state){const current=state.stats();state.commit('near',current.revision);}lodAdmission.finish(m);}}}
const terrainLODStates=new WeakMap();
function terrainLODState(mesh,distance){let state=terrainLODStates.get(mesh);if(!state){const {loadRadiusM,retainRadiusM}=ERYNDOR_LEGACY_OPTIMIZATION.terrain;state=createOptimizationLODState({lod:[{id:'near'},{id:'far',enterM:loadRadiusM,exitM:retainRadiusM}]},'near');terrainLODStates.set(mesh,state);}return state.update(distance);}
function streamTerrain(p,x,z,now,yaw=0,speed=0){if(!p||p!==streamPackage||now-streamLast<100)return;streamLast=now;const gen=streamGeneration;let released=false;for(const m of [...terrain.children]){const c=envIndex.get(m.userData.chunkKey);if(!c)continue;const lod=terrainLODState(m,chunkDistance(c,p,x,z));if(lod.desired==='far'){if(experimentalNearStream){const prev=terrainTransitions.get(m);if(prev?.out)continue;updateTerrainFallback(p,m.userData.chunkKey);const fallback=terrainFallback.children.find(q=>q.userData.chunkKey===m.userData.chunkKey);if(fallback){if(!prev)fallback.visible=false;terrainTransitions.set(m,{start:performance.now(),gen,fallback,opacity:prev?.opacity??m.material.opacity,initial:m.material.opacity,transparent:prev?.transparent??m.material.transparent,depthWrite:prev?.depthWrite??m.material.depthWrite,out:true,admitted:prev?.admitted??false});m.material.transparent=true;m.material.depthWrite=false;m.material.needsUpdate=true;continue;}}releaseTerrain(m);released=true}else{const prev=terrainTransitions.get(m);if(prev?.out&&lod.desired==='near')terrainTransitions.set(m,{...prev,start:performance.now(),initial:m.material.opacity,out:false});}}if(released)updateTerrainFallback(p);const loaded=new Set([...terrain.children.map(m=>m.userData.chunkKey),...terrainUploadQueue.filter(q=>q.gen===gen&&q.p===p).map(q=>q.mesh.userData.chunkKey)]);const radius=ERYNDOR_LEGACY_OPTIMIZATION.terrain.loadRadiusM,t=p.tileSize;if(terrainSpatialPackage!==p){terrainSpatialIndex=createOptimizationChunkIndex(CHUNK*t);for(const c of p.chunks)terrainSpatialIndex.upsert({id:c.x+','+c.y,boundsM:[c.x*t,c.y*t,(c.x+c.w)*t,(c.y+c.h)*t],chunk:c});terrainSpatialPackage=p}const requests=terrainSpatialIndex.query([x*t-radius,z*t-radius,x*t+radius,z*t+radius]).map(q=>q.chunk).filter(c=>!loaded.has(c.x+','+c.y)&&chunkDistance(c,p,x,z)<=radius).map(c=>({key:c.x+','+c.y,priority:-streamPriority(c,p,x,z,yaw,speed),chunk:c}));if(terrainQueuePackage!==p){terrainRequestQueue=createOptimizationRequestQueue({agingPerSecond:2,maxAgeBoost:30});terrainQueuePackage=p;terrainDeferredSince=null}const queue=terrainRequestQueue;queue.retainOnly(requests.map(q=>q.key));queue.enqueueAll(requests);const budget=currentFrameBudget;if(!requests.length){terrainDeferredSince=null;return}if(terrainUploadQueue.length>=4||terrainDisposalQueue.length>=32)return;terrainDeferredSince??=now;let starts=0;while(starts<Math.min(1,requests.length)&&budget.reserve({estimatedMs:.5}))starts++;if(!starts)return;const batch=queue.take(starts,starts===2?2:1);if(!batch.length)return;terrainDeferredSince=null;for(const request of batch){const next=request.chunk;streamMake(next).then(m=>{const accepted=queue.complete(request.key,request.token);if(gen!==streamGeneration||p!==streamPackage||!accepted||terrain.children.some(existing=>existing.userData.chunkKey===request.key)){releaseTerrain(m);return}terrainUploadQueue.push({mesh:m,gen,p});}).catch(e=>console.warn('Terrain stream failed',e)).finally(()=>{queue.complete(request.key,request.token)})}}
const terrainUploadQueue=[];
function pumpTerrainUploads(){const item=terrainUploadQueue[0];if(!item)return;const {mesh:m,gen,p}=item;if(gen!==streamGeneration||p!==streamPackage||terrain.children.some(existing=>existing.userData.chunkKey===m.userData.chunkKey)){terrainUploadQueue.shift();releaseTerrain(m);return;}const textures=[m.material.map,m.material.normalMap].filter(Boolean);const bytes=textures.reduce((sum,t)=>sum+(t.image?.width||1)*(t.image?.height||1)*4*4/3,0);if(!currentFrameBudget.reserve({estimatedMs:.5,uploadBytes:Math.min(Math.ceil(bytes),4*1024*1024)}))return;terrainUploadQueue.shift();terrain.add(m);const fallback=terrainFallback.children.find(q=>q.userData.chunkKey===m.userData.chunkKey);if(fallback){if(experimentalNearStream){terrainTransitions.set(m,{start:performance.now(),gen,fallback,opacity:m.material.opacity,transparent:m.material.transparent,depthWrite:m.material.depthWrite});m.material.opacity=0;m.material.transparent=true;m.material.depthWrite=false;m.material.needsUpdate=true;}else{terrainFallback.remove(fallback);fallback.geometry.dispose();fallback.material.dispose()}}footChunks.set(m.userData.chunkKey,m);footDirty.add(m.userData.chunkKey);envTint=null}
const weatherGeo=new THREE.BufferGeometry(),weatherPos=new Float32Array(450*3);for(let i=0;i<450;i++){weatherPos[i*3]=(Math.random()-.5)*24;weatherPos[i*3+1]=Math.random()*16;weatherPos[i*3+2]=(Math.random()-.5)*24}weatherGeo.setAttribute('position',new THREE.BufferAttribute(weatherPos,3));const weatherMat=new THREE.PointsMaterial({color:0xdce8ff,size:.055,transparent:true,opacity:.65,depthWrite:false});const precipitation=new THREE.Points(weatherGeo,weatherMat);precipitation.frustumCulled=false;precipitation.visible=false;scene.add(precipitation);let weatherType='clear',weatherLast=performance.now();
const skyGroup=new THREE.Group();scene.add(skyGroup);const sun=new THREE.Mesh(new THREE.SphereGeometry(3,12,8),new THREE.MeshBasicMaterial({color:0xffe5a0,fog:false})),moon=new THREE.Mesh(new THREE.SphereGeometry(2,12,8),new THREE.MeshBasicMaterial({color:0xdce5ff,fog:false}));skyGroup.add(sun,moon);const starGeo=new THREE.BufferGeometry(),starPos=[];for(let i=0;i<240;i++){const a=i*2.39996323,b=.12+(i+.5)/240*1.35;starPos.push(100*Math.cos(b)*Math.cos(a),100*Math.sin(b),100*Math.cos(b)*Math.sin(a))}starGeo.setAttribute('position',new THREE.Float32BufferAttribute(starPos,3));const stars=new THREE.Points(starGeo,new THREE.PointsMaterial({color:0xe9efff,size:.22,fog:false}));skyGroup.add(stars);const cloudCanvas=canvasOf(256,128),cc=cloudCanvas.getContext('2d');for(const [x,y,r] of [[60,75,43],[105,49,48],[155,58,50],[200,78,36]]){const g=cc.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,'rgba(255,255,255,.85)');g.addColorStop(1,'rgba(255,255,255,0)');cc.fillStyle=g;cc.fillRect(x-r,y-r,r*2,r*2)}const cloudTex=new THREE.CanvasTexture(cloudCanvas);const clouds=[];for(let i=0;i<8;i++){const m=new THREE.SpriteMaterial({map:cloudTex,transparent:true,depthWrite:false,fog:false});const c=new THREE.Sprite(m);c.position.set(Math.cos(i*.785)*75,25+i%3*8,Math.sin(i*.785)*75);c.scale.set(35,17,1);skyGroup.add(c);clouds.push(c)}
const horizonCanvas=canvasOf(2048,256),hc=horizonCanvas.getContext('2d');for(let layer=0;layer<3;layer++){hc.fillStyle=['#8396a0','#647e83','#425e56'][layer];hc.beginPath();hc.moveTo(0,256);for(let x=0;x<=2048;x+=4){const t=x/2048*Math.PI*2;const y=110+layer*35+Math.sin(t*5+layer)*25+Math.sin(t*11+layer)*12+Math.sin(t*23)*5;hc.lineTo(x,y)}hc.lineTo(2048,256);hc.closePath();hc.fill()}const horizonTex=new THREE.CanvasTexture(horizonCanvas);horizonTex.colorSpace=THREE.SRGBColorSpace;const horizonMat=new THREE.MeshBasicMaterial({map:horizonTex,side:THREE.BackSide,transparent:true,depthWrite:false,fog:false});const horizon=new THREE.Mesh(new THREE.CylinderGeometry(130,130,65,48,1,true),horizonMat);horizon.position.y=7;skyGroup.add(horizon);
return {prepare,prefetch,setActorMode,setEnvironment(e){envSeason=e.season;envSnow.value=e.weather==='snow'?.85:e.season==='winter'?.45:0;envWind.value=e.weather==='storm'?1.1:e.weather==='rain'?.55:.25;const tint={spring:0xffffff,summer:0xe4f4d4,autumn:0xe9c99c,winter:0xdce8f4}[e.season]??0xffffff;if(tint!==envTint){envTint=tint;for(const m of terrain.children)if(m.material.map)m.material.color.set(tint);}weatherType=e.weather;precipitation.visible=['rain','snow','storm'].includes(weatherType);weatherMat.size=weatherType==='snow'?.13:.055;weatherGeo.setDrawRange(0,weatherType==='storm'?450:250);const night=e.hour<6||e.hour>=19;horizon.visible=e.weather!=='fog';horizonMat.color.set(night?0x47566e:e.weather==='storm'?0x89939f:0xffffff);const angle=(e.hour-6)/13*Math.PI;sun.position.set(95*Math.cos(angle),95*Math.sin(angle),-15);moon.position.set(-65,55,-45);sun.visible=!night&&e.weather==='clear';moon.visible=stars.visible=night&&e.weather==='clear';for(let i=0;i<clouds.length;i++){clouds[i].visible=e.weather!=='fog'&&(e.weather!=='clear'||i<3);clouds[i].material.opacity=night?.18:e.weather==='clear'?.65:.9;}const colors={clear:0xa5c3d2,cloudy:0x909ba5,rain:0x647887,snow:0xc6d3df,fog:0xb4bec2,storm:0x414c60};const color=night?0x18243d:(colors[e.weather]??colors.clear);scene.background.set(color);scene.fog.color.set(color);scene.fog.near=e.weather==='fog'?8:e.weather==='storm'?25:65;scene.fog.far=e.weather==='fog'?35:e.weather==='storm'?65:110;light.intensity=night?.25:e.weather==='clear'?2:.7;for(const l of scene.children)if(l.isHemisphereLight)l.intensity=night?.55:1.6;},draw({w,h,map,defs,person,x,z,yaw,pitch=0,bodyYaw=Math.PI,groundSpeed=0,thirdPerson=true,crouching=false,tileSize,actorY=null,packageData=null}){if(w<=0||h<=0)return;if(w!==lastW||h!==lastH){renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix();lastW=w;lastH=h}if(packageData){if(baked!==packageData)throw Error('マップ未準備')}else{const sig=map.tiles.join(',')+':'+map.width+':'+tileSize;if(baked||sig!==signature){build(map,defs,tileSize);signature=sig}}const now=performance.now(),dt=Math.min(.05,(now-weatherLast)/1000);weatherLast=now;if(packageData&&!hero&&!environmentOnly)throw Error('女主人公未準備');if(!packageData&&actorKey!==person.id){buildActor(person);actorKey=person.id}
actor.position.set(x*tileSize,actorY??heightAt(packageData||map,x,z),z*tileSize);
if(packageData){actor.visible=thirdPerson||crouching;actor.rotation.y+=Math.atan2(Math.sin(bodyYaw-actor.rotation.y),Math.cos(bodyYaw-actor.rotation.y))*(1-Math.exp(-dt*16));if(actorMode==='hero')animateHero(groundSpeed,crouching,dt);
 const eye=actor.position.clone().add(new THREE.Vector3(0,crouching?1.05:1.65,0)),forward=new THREE.Vector3(-Math.sin(yaw),0,-Math.cos(yaw)),p=Math.max(-.65,Math.min(1.05,pitch)),back=3.2;
 if(actor.visible){const boom=forward.clone().multiplyScalar(-back*Math.cos(p));boom.y=.8-back*Math.sin(p);const desired=eye.clone().add(boom);const terrainData=packageData||map;
  // Sample the whole camera boom, shortening it at terrain before it enters the ground.
  let fraction=1;for(let i=1;i<=16;i++){const t=i/16,q=eye.clone().lerp(desired,t);if(q.y<heightAt(terrainData,q.x/tileSize,q.z/tileSize)+.35){fraction=Math.max(0,(i-1)/16);break}}
  camera.position.copy(eye).lerp(desired,fraction);camera.lookAt(actor.position.clone().add(new THREE.Vector3(0,1.15,0)).addScaledVector(forward,.65));
 }else{camera.position.copy(eye);camera.lookAt(eye.clone().addScaledVector(forward,Math.cos(p)).add(new THREE.Vector3(0,Math.sin(p),0)))}
}else{actor.visible=true;actor.rotation.y=yaw;camera.position.set(actor.position.x+Math.sin(yaw)*5,actor.position.y+3.2,actor.position.z+Math.cos(yaw)*5);camera.lookAt(actor.position.x,actor.position.y+1.1+Math.tan(pitch)*5,actor.position.z)}
envClock.value=now*.001;if(previousFrameAt!==null){const elapsed=now-previousFrameAt;if(elapsed>0&&elapsed<250)frameIntervalEMA=frameIntervalEMA*.9+elapsed*.1;}previousFrameAt=now;currentFrameBudget=sharedFrameBudget.beginFrame({frameMs:Math.max(0,frameIntervalEMA),cpuMs:Math.max(0,lastRenderCost)});const optimizationTimings={};let phaseAt=performance.now();pumpTerrainDisposals();optimizationTimings.disposalMs=performance.now()-phaseAt;phaseAt=performance.now();pumpTerrainUploads();optimizationTimings.uploadAdmissionMs=performance.now()-phaseAt;phaseAt=performance.now();streamTerrain(packageData,x,z,now,bodyYaw,groundSpeed);optimizationTimings.terrainSchedulingMs=performance.now()-phaseAt;phaseAt=performance.now();updateNearPlan(packageData,x,z,now,bodyYaw);optimizationTimings.nearPlanningMs=performance.now()-phaseAt;phaseAt=performance.now();if(experimentalNearStream){pumpRoadside(currentFrameBudget);optimizationTimings.roadsideBuildMs=performance.now()-phaseAt;phaseAt=performance.now();tickRoadsideTransitions(now);tickVegetationTransitions(now);tickBuildingTransitions(now);tickTerrainTransitions(now);}optimizationTimings.transitionsMs=performance.now()-phaseAt;phaseAt=performance.now();updateQuality(now);updateGrass(packageData,x,z,now);updateFootprints(packageData,x,z,bodyYaw,groundSpeed,now);optimizationTimings.environmentMs=performance.now()-phaseAt;skyGroup.position.copy(camera.position);if(precipitation.visible){precipitation.position.copy(actor.position);const speed=weatherType==='snow'?1.5:weatherType==='storm'?18:12;for(let i=0;i<weatherGeo.drawRange.count;i++){const k=i*3;weatherPos[k+1]-=speed*dt;if(weatherPos[k+1]<0)weatherPos[k+1]+=16;weatherPos[k]+=(weatherType==='storm'?5:.4)*dt;if(weatherPos[k]>12)weatherPos[k]-=24}weatherGeo.attributes.position.needsUpdate=true}const start=performance.now();renderer.render(scene,camera);lastRenderCost=performance.now()-start;optimizationTimings.renderMs=lastRenderCost;const peaks=renderer.userDataOptimizationPeaks??=(Object.create(null));for(const [key,value] of Object.entries(optimizationTimings))peaks[key]=Math.max(peaks[key]??0,value);return {nearStreamMode,optimizationTimings,optimizationPeakTimings:{...peaks},terrainUploadPending:terrainUploadQueue.length,terrainDisposalPending:terrainDisposalQueue.length,frameIntervalMs:frameIntervalEMA,nearPlan:nearPlanStats,renderMs:performance.now()-start,environmentQuality:qualityLevel,grassClumps:grassMesh?.count||0,footprints:footMarks.length,triangles:renderer.info.render.triangles,drawCalls:renderer.info.render.calls,textures:renderer.info.memory.textures,geometries:renderer.info.memory.geometries}}};
}
