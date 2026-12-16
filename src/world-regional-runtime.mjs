import * as T from 'three';
import {regionalRenderVisible,regionalStreamPlan} from './world-render-policy.mjs';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';
const inside=(b,x,z,p=0)=>x>=b[0]-p&&x<=b[1]+p&&z>=b[2]-p&&z<=b[3]+p;
const distance=(b,x,z)=>Math.hypot(Math.max(b[0]-x,0,x-b[1]),Math.max(b[2]-z,0,z-b[3]));
export async function createRegionalRuntime(group,offset,report=()=>{}){
 const baseURL=new URL('./world-preview/regional/manifest.json',location.href);
 const manifest=await fetch(baseURL,{cache:'no-cache'}).then(r=>r.ok?r.json():null).catch(()=>null);
 const sites=manifest?.sites??[],byId=new Map(sites.map(s=>[s.id,s])),loaded=new Map(),pending=new Map(),failed=new Map(),loader=new GLTFLoader();let disposed=false,last=0,activeId=null,revision=0,lastObserver=null,lastQuality=1,lastPressure=0;
 const conditions=new Map();
 const ox=offset[0],oy=offset[1],oz=offset[2],key=(x,z)=>x+','+z;
 const world=p=>({x:p.x-ox,z:p.z-oz});
 const at=(x,z,pad=0)=>sites.find(s=>inside(s.bounds,x,z,pad))??null;
 const position=(s,x=0,y=0,z=0)=>({x:s.position[0]+ox+x,y:s.baseHeight+oy+y,z:s.position[1]+oz+z});
 function entry(s){return position(s,s.entry[0],.04,s.entry[1]);}
 function floorTarget(s,n){const f=s.floors?.find(q=>q.level===n);if(!f)return null;const [x,z,w,d]=f.rooms[0].rect;return {...position(s,x+w/2-s.size[0]/2,(s.type==='tower'?1:-1)*n*4.8+.04,s.size[1]/2-z-d/2),floorY:s.baseHeight+oy+(s.type==='tower'?1:-1)*n*4.8,regionalId:s.id,label:s.name+' / '+(s.type==='tower'?(n+1)+'F':n===0?'1F':'B'+n+'F')};}
 function disposeNode(n){const geos=new Set(),mats=new Set(),tex=new Set();n.traverse(o=>{if(o.geometry)geos.add(o.geometry);for(const m of [].concat(o.material||[])){mats.add(m);for(const v of Object.values(m))if(v?.isTexture)tex.add(v);}});for(const g of geos)g.dispose();for(const m of mats)m.dispose();for(const t of tex)t.dispose();}
 // Regional assets are static. Merge compatible opaque meshes spatially, preserving every original collision mesh and visibility interval.
 function staticBatches(node,items){const groups=new Map(),out=[],inverse=node.matrixWorld.clone().invert();for(const item of items){const o=item.o,g=o.geometry;if(o.isSkinnedMesh||o.isInstancedMesh||Array.isArray(o.material)||!o.material||o.material.transparent||!g.attributes.position||g.morphAttributes.position?.length||g.groups.length>1||g.attributes.position.count>12000||!(item.mask&1))continue;const attrs=Object.entries(g.attributes).map(([k,a])=>k+':'+a.itemSize+':'+a.normalized+':'+a.array.constructor.name).sort().join('|'),b=item.box,k=[o.material.uuid,item.mask,o.castShadow,o.receiveShadow,attrs,Math.floor((b.min.x+b.max.x)/32),Math.floor((b.min.y+b.max.y)/8),Math.floor((b.min.z+b.max.z)/32)].join(';');if(!groups.has(k))groups.set(k,[]);groups.get(k).push(item);}function merge(list){if(list.length<3)return;const copies=[],entries=[];let n=0;try{for(const item of list){const g=item.o.geometry.clone();copies.push(g);g.applyMatrix4(inverse.clone().multiply(item.o.matrixWorld));if(!g.index)g.setIndex(Array.from({length:g.attributes.position.count},(_,i)=>i));entries.push({item,start:n,count:g.index.count});n+=g.index.count;}const geometry=mergeGeometries(copies,false);if(!geometry)return;geometry.computeBoundingSphere();const mesh=new T.Mesh(geometry,list[0].o.material);mesh.castShadow=list[0].o.castShadow;mesh.receiveShadow=list[0].o.receiveShadow;mesh.layers.mask=list[0].mask;mesh.raycast=()=>{};node.add(mesh);const batch={mesh,entries,indices:geometry.index.array.slice(),dirty:true};for(const item of list)item.batch=batch;out.push(batch);}catch(e){console.warn('Regional batch fallback',e);}finally{for(const g of copies)g.dispose();}}for(const list of groups.values()){let part=[],count=0;for(const item of list){const n=item.o.geometry.attributes.position.count;if(part.length>=64||count+n>24000){merge(part);part=[];count=0;}part.push(item);count+=n;}merge(part);}return out;}
 function applyVisibility(s,e,p,quality,pressure){const base=s.baseHeight+oy,insideSite=s.id===activeId&&!!s.floors,level=Math.round((p.y-base)/4.8);for(const item of e.items){const dy=item.box.min.y-base,policy=regionalRenderVisible({name:item.o.name,distance:item.box.distanceToPoint(p),verticalDistance:Math.abs(dy-(p.y-base)),inside:insideSite,levelDelta:Math.round(dy/4.8)-level,quality,previous:item.band??-1,previousVisible:item.show??false,pressure});item.band=policy.band;let show=policy.visible;for(let o=item.o;show&&o;o=o.parent){if(o===e.node)break;if(!o.visible)show=false;}if(item.show!==show&&item.batch)item.batch.dirty=true;item.show=show;const mask=show&&!item.batch?item.mask:4;if(item.o.layers.mask!==mask)item.o.layers.mask=mask;}for(const b of e.batches){if(!b.dirty)continue;b.dirty=false;let end=0;const index=b.mesh.geometry.index;for(const x of b.entries)if(x.item.show){index.array.set(b.indices.subarray(x.start,x.start+x.count),end);end+=x.count;}index.needsUpdate=true;b.mesh.geometry.setDrawRange(0,end);b.mesh.visible=end>0;}}
 // Distant variants are visual-only; original collision cells remain authoritative.
 function updateLod(s,e,p){
  if(e.condition&&e.condition!=='intact'){e.wantedLod=0;if(e.proxy){group.remove(e.proxy);disposeNode(e.proxy);e.proxy=null;}return;}
  const q=world(p),d=distance(s.bounds,q.x,q.z),old=e.lodLevel??0;
  const level=s.id===activeId||d<65?0:d>(old===2?135:165)?2:d>(old===0?85:65)?1:0;
  e.wantedLod=level;
  if(e.proxy&&e.proxyLevel!==level){group.remove(e.proxy);disposeNode(e.proxy);e.proxy=null;}
  if(!level||!s.lod_variants?.['lod-'+level]?.url||e.proxy||e.lodPending)return;
  e.lodPending=true;
  const url=new URL('../../stage-output/'+s.lod_variants['lod-'+level].url,baseURL);
  loader.loadAsync(url.href).then(g=>{
   if(disposed||loaded.get(s.id)!==e||e.wantedLod!==level){disposeNode(g.scene);return;}
   e.proxy=g.scene;e.proxyLevel=level;e.proxy.position.copy(e.node.position);
   e.proxy.traverse(o=>{o.raycast=()=>{};});group.add(e.proxy);
  }).catch(err=>{e.lodFailedAt=performance.now();console.warn('Regional LOD fallback',err);}).finally(()=>{e.lodPending=false;});
 }
 function unload(id){const e=loaded.get(id);if(!e)return;if(e.proxy){group.remove(e.proxy);disposeNode(e.proxy);}group.remove(e.node);disposeNode(e.node);loaded.delete(id);revision++;}
 async function ensure(s){if(!s||disposed)return false;if(loaded.has(s.id))return true;if(pending.has(s.id))return pending.get(s.id);if(failed.has(s.id)&&performance.now()-failed.get(s.id)<15000)return false;const work=(async()=>{let node=null;try{const gltf=await loader.loadAsync(new URL(s.asset.replace(/^regional\//,''),baseURL).href);node=gltf.scene;if(disposed){disposeNode(node);return false;}node.name='regional_site_'+s.id;const interior=!!s.floors;node.position.set(s.position[0]-(interior?s.size[0]/2:0),s.baseHeight,s.position[1]+(interior?s.size[1]/2:0));group.add(node);node.updateWorldMatrix(true,true);
 const cells=new Map(),items=[];node.traverse(o=>{if(!o.isMesh||!o.geometry)return;o.userData.regionalId=s.id;o.userData.damageable=false;const box=new T.Box3().setFromObject(o);if(box.isEmpty())return;const item={o,box,mask:o.layers.mask};items.push(item);for(let x=Math.floor((box.min.x-ox)/8);x<=Math.floor((box.max.x-ox)/8);x++)for(let z=Math.floor((box.min.z-oz)/8);z<=Math.floor((box.max.z-oz)/8);z++){const k=key(x,z);if(!cells.has(k))cells.set(k,[]);cells.get(k).push(item);}});const entry={node,cells,items,batches:staticBatches(node,items),awayAt:null,condition:conditions.get(s.id)??'intact'};loaded.set(s.id,entry);applyCondition(entry);if(lastObserver)applyVisibility(s,entry,lastObserver,lastQuality,lastPressure);else for(const item of items)if(item.batch)item.o.layers.mask=4;failed.delete(s.id);revision++;return true;
 }catch(e){if(node){group.remove(node);disposeNode(node);}failed.set(s.id,performance.now());console.warn('Regional model '+s.id,e);return false;}finally{pending.delete(s.id);}})();pending.set(s.id,work);return work;}
 async function prepare(p,id){const q=world(p),s=id?byId.get(id):at(q.x,q.z,18);if(!s)return true;activeId=s.id;lastObserver=p.clone();const ok=await ensure(s);if(ok)applyVisibility(s,loaded.get(s.id),p,lastQuality,lastPressure);lastObserver=null;return ok;}
 function tick(p,now,quality=1,pressure=0){if(disposed||now-last<350)return;last=now;const q=world(p),plan=regionalStreamPlan(sites,q.x,q.z,quality,pressure),oldActive=activeId;activeId=at(q.x,q.z,5)?.id??null;const refresh=!lastObserver||lastObserver.distanceToSquared(p)>1||oldActive!==activeId||lastQuality!==quality||lastPressure!==pressure;if(refresh)lastObserver=p.clone();lastQuality=quality;lastPressure=pressure;
 for(const [id,e] of loaded){if(id===activeId||plan.retained.has(id))e.awayAt=null;else {e.awayAt??=now;if(now-e.awayAt>12000){unload(id);continue;}}if(refresh)applyVisibility(byId.get(id),e,p,quality,pressure);if(!e.lodFailedAt||now-e.lodFailedAt>15000)updateLod(byId.get(id),e,p);e.lodLevel=e.proxy?e.proxyLevel:0;for(const item of e.items)if(e.proxy)item.o.layers.mask=4;else if(!item.batch)item.o.layers.mask=item.show?item.mask:4;for(const b of e.batches)b.mesh.visible=!e.proxy&&b.mesh.geometry.drawRange.count>0;}
 // Warm regional GLBs in the far/fog band, retaining loaded sites across camera movement.
 const nearest=plan.near.slice(0,4);if(activeId&&!nearest.some(o=>o.s.id===activeId))nearest.unshift({s:byId.get(activeId),d:0});for(const o of nearest){if(pending.size>=plan.concurrency)break;if(o.s&&!loaded.has(o.s.id)&&!pending.has(o.s.id)&&(!failed.has(o.s.id)||now-failed.get(o.s.id)>15000))void ensure(o.s);}
 }
 function nearby(p,bounds){const q=world(p),out=[],seen=new Set(),gx=Math.floor(q.x/8),gz=Math.floor(q.z/8);for(const e of loaded.values())for(let x=gx-1;x<=gx+1;x++)for(let z=gz-1;z<=gz+1;z++)for(const i of e.cells.get(key(x,z))??[]){if(seen.has(i.o)||i.box.distanceToPoint(p)>9)continue;seen.add(i.o);bounds.set(i.o,i.box);out.push(i.o);}return out;}
 function current(p){const q=world(p),s=at(q.x,q.z);if(!s||!loaded.has(s.id))return null;const base=s.baseHeight+oy,n=s.floors?Math.max(0,Math.min(s.floors.length-1,Math.round((p.y-base)*(s.type==='tower'?1:-1)/4.8))):null;return {...s,floor:n,baseY:base};}
 function interaction(p){const q=world(p),s=at(q.x,q.z,6);if(!s?.floors||!loaded.has(s.id))return null;const e=entry(s),f=s.floors.map(q=>floorTarget(s,q.level)),dist=a=>Math.hypot(p.x-a.x,p.y-a.y,p.z-a.z);const outside=dist(e)<5,near=f.some(a=>dist(a)<5);if(!outside&&!near)return null;return {site:s,entry:e,floors:f};}
 // Condition tint is a reversible visual fallback, not structural destruction.
 function applyCondition(e){
  const state=e.condition??'intact',tint={intact:0xffffff,damaged:0xb0a39a,burning:0x9c7050,ruined:0x77716b}[state];
  const materials=new Set();
  e.node.traverse(o=>{for(const m of [].concat(o.material||[]))if(m?.color)materials.add(m);});
  for(const m of materials){
   if(!m.userData.regionalOriginalColor)m.userData.regionalOriginalColor=m.color.toArray();
   m.color.fromArray(m.userData.regionalOriginalColor).multiply(new T.Color(tint));
  }
 }
 function importConditions(snapshot){
  if(!snapshot||typeof snapshot!=='object'||Array.isArray(snapshot))return 0;
  let n=0;for(const [id,state] of Object.entries(snapshot))if(setCondition(id,state))n++;return n;
 }
 function setCondition(id,condition){const e=loaded.get(id);if(!byId.has(id)||!['intact','damaged','burning','ruined'].includes(condition))return false;conditions.set(id,condition);if(!e){revision++;return true;}e.condition=condition;applyCondition(e);e.wantedLod=0;if(e.proxy){group.remove(e.proxy);disposeNode(e.proxy);e.proxy=null;}if(lastObserver)applyVisibility(byId.get(id),e,lastObserver,lastQuality,lastPressure);revision++;return true;}
 return {sites,at,entry,position,floorTarget,prepare,tick,nearby,current,interaction,setCondition,importConditions,getCondition:id=>conditions.get(id)??'intact',exportConditions:()=>Object.fromEntries(conditions),get revision(){return revision;},get count(){return loaded.size;},dispose(){disposed=true;for(const id of [...loaded.keys()])unload(id);}};
}
