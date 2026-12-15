import * as T from 'three';
import {CHUNK,buildChunk,elevation,waterSample,coastDistance} from './world-heightfield.mjs';
import {forestPlacements,makeForestRenderer} from './world-forest.mjs';
import {createDetailedTrees} from './world-tree-detail.mjs';
import {createMapChipLibrary} from './world-mapchips.mjs';
import {createGroundCover} from './world-ground-cover.mjs';
import {createWaterRenderer} from './world-water.mjs';
import {createWorldRadar} from './world-radar.mjs';

const key=(x,z)=>x+','+z;
const distRect=(x,z,r)=>Math.hypot(Math.max(r[0]-x,0,x-r[1]),Math.max(r[2]-z,0,z-r[3]));
const inRect=(x,z,r)=>x>r[0]&&x<r[1]&&z>r[2]&&z<r[3];
// Existing castle/town positions remain untouched; translate only the landscape.
export async function createSeamlessLandscape(scene,frame,report){
 const layout=await fetch('./world-preview/design/silver-reign/world-tile-layout.json').then(r=>{if(!r.ok)throw Error('世界地形登録なし');return r.json();});
 const group=new T.Group();group.name='seamless_world_landscape';scene.add(group);
 const o=frame.origin,box=frame.castleBounds;
 const centerX=(box[0]+box[1])/2,centerZ=(box[2]+box[3])/2;
 const ox=centerX,oz=centerZ+55,oy=-elevation(layout,0,-55);
 group.position.set(ox,oy,oz);group.updateMatrixWorld(true);
 const castle=[box[0]-ox,box[1]-ox,box[2]-oz,box[3]-oz],town=[o[0]-33-ox,o[0]+33-ox,o[2]-oz,o[2]+96-oz];
 const excluded=(x,z)=>distRect(x,z,castle)<2||distRect(x,z,town)<2;
 const height=(x,z)=>{const t=T.MathUtils.smoothstep(Math.min(distRect(x,z,castle),distRect(x,z,town)),0,22);return T.MathUtils.lerp(-oy-.10,elevation(layout,x,z),t);};
 const forest=makeForestRenderer(group),detail=createDetailedTrees(group),cover=createGroundCover(group),ocean=createWaterRenderer(group);
 const chips=await createMapChipLibrary(report);const mat=chips.groundMaterial.clone();mat.vertexColors=false;ocean.setTemplates(chips.loaded);
 const trunkGeo=new T.CylinderGeometry(.16,.24,1,8),proxyMat=new T.MeshBasicMaterial(),chunks=new Map();
 const bounds=new WeakMap(),proxyGrid=new Map(),v=new T.Vector3(),sky=new T.Color(0x9cc9e4),sun=new T.Vector3(30,90,20);
 let grassKey='',grassMeshes=[];function refreshGrass(p,quality){const w=toWorld(p),gx=Math.floor(w.x/6),gz=Math.floor(w.z/6),key= gx+','+gz+','+quality;if(key===grassKey)return;grassKey=key;for(const m of grassMeshes){group.remove(m);m.geometry.dispose();m.dispose();}const spots=[];const radius=quality===0?2:3;for(let i=-radius;i<=radius;i++)for(let j=-radius;j<=radius;j++){const x=(gx+i+.5)*6,z=(gz+j+.5)*6;if(i*i+j*j>radius*radius||excluded(x,z)||Math.abs(x)<12||waterSample(layout,x,z).depth>0)continue;spots.push({x,y:height(x,z),z,yaw:0});}grassMeshes=chips.grassPatches(spots);for(const m of grassMeshes)group.add(m);}let wanted=new Set(),queue=[],center='',tickAt=0,detailAt=0,visAt=0,elapsed=0,ready=false,disposed=false,boundMap=null;
 function toWorld(p){return {x:p.x-ox,z:p.z-oz};}
 function groundGeometry(cx,cz){
 const d=buildChunk(layout,cx,cz,[],32),indices=[];
 // Insert exact footprint edges so the outdoor ground cannot cover a basement,
 // first-floor interior, or the original town river.
 const axis=(start,edges)=>[...new Set([...Array.from({length:33},(_,i)=>start+i*4),...edges.filter(x=>x>start&&x<start+CHUNK)])].sort((a,b)=>a-b);
 const xs=axis(cx*CHUNK,[castle[0],castle[1],town[0],town[1]]),zs=axis(cz*CHUNK,[castle[2],castle[3],town[2],town[3]]),pos=[],uv=[],colors=[];
 for(const z of zs)for(const x of xs){pos.push(x,height(x,z),z);uv.push(x/4,z/4);const i=Math.max(0,Math.min(32,Math.round((x-cx*CHUNK)/4))),j=Math.max(0,Math.min(32,Math.round((z-cz*CHUNK)/4))),k=(j*33+i)*3;colors.push(d.colors[k],d.colors[k+1],d.colors[k+2]);}
 for(let j=0;j<zs.length-1;j++)for(let i=0;i<xs.length-1;i++){const x=(xs[i]+xs[i+1])/2,z=(zs[j]+zs[j+1])/2;if(inRect(x,z,castle)||inRect(x,z,town))continue;const a=j*xs.length+i;indices.push(a,a+xs.length,a+1,a+1,a+xs.length,a+xs.length+1);}
 const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(pos,3));g.setAttribute('uv',new T.Float32BufferAttribute(uv,2));g.setAttribute('color',new T.Float32BufferAttribute(colors,3));g.setIndex(indices);g.computeVertexNormals();g.computeBoundingSphere();return g;
 }
 function registerProxy(m,proxies){m.layers.set(4);group.add(m);m.updateWorldMatrix(true,false);bounds.set(m,new T.Box3().setFromObject(m));const k=key(Math.floor(m.position.x/8),Math.floor(m.position.z/8));if(!proxyGrid.has(k))proxyGrid.set(k,new Set());proxyGrid.get(k).add(m);m.userData.worldProxyCell=k;proxies.push(m);}
 function add(cx,cz){
 const id=key(cx,cz);if(chunks.has(id))return;
 const [mx,mz]=center.split(',').map(Number),far=Math.max(Math.abs(cx-mx),Math.abs(cz-mz))>1;const ground=chips.terrain(layout,cx,cz,height,[castle,town],far);for(const m of ground){m.name='world_terrain_ground_'+id;m.userData.damageable=false;group.add(m);m.updateWorldMatrix(true,false);bounds.set(m,new T.Box3().setFromObject(m));}
 const placements=forestPlacements(layout,cx,cz).filter(t=>!excluded(t.x,t.z)).map(t=>({...t,y:height(t.x,t.z)}));
 const trees=forest.build(placements.filter(t=>!detail.ids.has(t.id)),far),proxies=[];
 for(const t of placements){const h=({oak:5.8,pine:8.5,birch:7,cedar:9,willow:5.2}[t.type]??5)*t.scale,m=new T.Mesh(trunkGeo,proxyMat);m.name='world_tree_trunk_collision_'+t.id;m.userData.damageable=false;m.position.set(t.x,t.y+h*.35,t.z);m.scale.set(t.scale,h*.7,t.scale);registerProxy(m,proxies);}
 let water=null;if(!((cx+1)*CHUNK>town[0]&&cx*CHUNK<town[1]&&(cz+1)*CHUNK>town[2]&&cz*CHUNK<town[3]))water=ocean.build(layout,cx,cz);
 if(water)water.frustumCulled=true;
 const props=[];if(!far){for(const kind of ['rock-review','bush-review']){const items=[];for(let i=0;i<32;i++){const x=cx*CHUNK+((Math.sin((cx*31+cz*73+i*19+1)*123.14)*43758.5453)%1+1)%1*CHUNK,z=cz*CHUNK+((Math.sin((cx*71+cz*17+i*23+3)*91.71)*34137.9)%1+1)%1*CHUNK;if(excluded(x,z)||Math.abs(x)<12||waterSample(layout,x,z).depth>0)continue;const scale=.55+(i%5)*.19,y=height(x,z);items.push({x,y,z,scale,yaw:i*2.39996});if(kind==='rock-review'){const m=new T.Mesh(trunkGeo,proxyMat);m.name='world_rock_collision';m.position.set(x,y+.25*scale,z);m.scale.set(scale*2,.5*scale,scale*2);registerProxy(m,proxies);}}for(const m of chips.prop(kind,items)){group.add(m);props.push(m);}}}chunks.set(id,{ground,placements,trees,proxies,water,props,cover:null,far});
 }
 function remove(id){const c=chunks.get(id);if(!c)return;for(const m of c.ground){group.remove(m);boundMap?.delete(m);m.geometry.dispose();}for(const m of c.props??[]){group.remove(m);m.geometry.dispose();m.dispose();}forest.remove(c.trees);for(const p of c.proxies){group.remove(p);boundMap?.delete(p);const k=p.userData.worldProxyCell,cell=proxyGrid.get(k);cell?.delete(p);if(cell&&!cell.size)proxyGrid.delete(k);}if(c.cover)cover.remove(c.cover);ocean.remove(c.water);chunks.delete(id);}
 function schedule(p){const w=toWorld(p),cx=Math.floor(w.x/CHUNK),cz=Math.floor(w.z/CHUNK),id=key(cx,cz);if(id===center)return;center=id;wanted=new Set();queue=[];const half=layout.worldScale.widthMeters/2;
 for(let x=cx-2;x<=cx+2;x++)for(let z=cz-2;z<=cz+2;z++){if(x*CHUNK>half||z*CHUNK>half||(x+1)*CHUNK<-half||(z+1)*CHUNK<-half)continue;const k=key(x,z);wanted.add(k);if(!chunks.has(k))queue.push([x,z]);}
 queue.sort((a,b)=>Math.hypot(a[0]-cx,a[1]-cz)-Math.hypot(b[0]-cx,b[1]-cz));for(const k of chunks.keys())if(!wanted.has(k))remove(k);else{const c=chunks.get(k),[x,z]=k.split(',').map(Number),far=Math.max(Math.abs(x-cx),Math.abs(z-cz))>1;if(far!==c.far){remove(k);queue.push([x,z]);}}
 }
 function updateDetails(p,quality){const w=toWorld(p),prev=new Set(detail.ids),all=[...chunks.values()].flatMap(c=>c.placements);if(!detail.update(all,w.x,w.z,quality))return;for(const c of chunks.values())if(c.placements.some(t=>prev.has(t.id)||detail.ids.has(t.id))){forest.remove(c.trees);c.trees=forest.build(c.placements.filter(t=>!detail.ids.has(t.id)),c.far);}}
 async function warm(p){schedule(p);const w=toWorld(p),cx=Math.floor(w.x/CHUNK),cz=Math.floor(w.z/CHUNK);const near=queue.filter(([x,z])=>Math.max(Math.abs(x-cx),Math.abs(z-cz))<=1);for(let i=0;i<near.length;i++){const q=near[i];report('世界地形 '+(i+1)+'/'+near.length);add(...q);queue=queue.filter(v=>key(...v)!==key(...q));await new Promise(r=>requestAnimationFrame(r));}report('樹木の詳細GLBを準備中');await detail.load();if(disposed)return;ready=true;updateDetails(p,1);if(detail.types.length!==5)throw Error('城の樹木GLB不足：'+detail.types.length+'/5');report('城マップチップ・樹木5種を準備完了');}
 function nearby(p,collisionBounds){boundMap=collisionBounds;const w=toWorld(p),cx=Math.floor(w.x/CHUNK),cz=Math.floor(w.z/CHUNK),items=[];function take(m){const b=bounds.get(m);if(b&&b.distanceToPoint(p)<9){collisionBounds.set(m,b);items.push(m);}}for(let x=cx-1;x<=cx+1;x++)for(let z=cz-1;z<=cz+1;z++){const c=chunks.get(key(x,z));if(c)for(const m of c.ground)take(m);}const gx=Math.floor(w.x/8),gz=Math.floor(w.z/8);for(let x=gx-2;x<=gx+2;x++)for(let z=gz-2;z<=gz+2;z++)for(const m of proxyGrid.get(key(x,z))??[])take(m);return items;}
 // This is a terrain constraint, not a second player movement implementation.
 function waterBlocked(p){const w=toWorld(p);if(excluded(w.x,w.z))return false;return coastDistance(layout,w.x,w.z)>=1||waterSample(layout,w.x,w.z).depth>.65;}
 function tick(p,camera,dt,quality,now){if(disposed)return;elapsed+=dt;schedule(p);if(queue.length&&now-tickAt>120){tickAt=now;add(...queue.shift());}if(ready&&now-detailAt>600){detailAt=now;updateDetails(p,quality);}forest.wind(elapsed,.25);ocean.update({time:elapsed,wind:.25,wave:.2,sky,sun,light:.8,fogNear:110,fogFar:280});
 if(now-visAt>200){visAt=now;refreshGrass(p,quality);const w=toWorld(p);for(const c of chunks.values()){for(const m of c.trees){const b=m.boundingSphere;if(!b)continue;m.visible=Math.hypot(b.center.x-w.x,b.center.z-w.z)<[90,145,200][quality]+b.radius;}if(c.cover){for(const m of c.cover)m.visible=true;}}}
 }
 const radarButton=document.createElement('button');radarButton.setAttribute('aria-label','世界地図');radarButton.style.cssText='position:fixed;right:8px;top:52px;width:106px;height:106px;border-radius:50%;padding:0;overflow:hidden;z-index:29;background:#183247';const radarCanvas=document.createElement('canvas');radarCanvas.width=radarCanvas.height=144;radarCanvas.style.cssText='width:100%;height:100%;display:block';radarButton.append(radarCanvas);document.body.append(radarButton);
 const dialog=document.createElement('dialog');dialog.style.cssText='background:#172939;color:white;width:min(90vw,520px);max-height:90vh;border:1px solid #8da9b7;padding:12px';const title=document.createElement('strong');title.textContent='世界地図';const close=document.createElement('button');close.textContent='閉じる';close.style.float='right';const map=document.createElement('canvas');map.width=map.height=512;map.style.cssText='width:100%;height:auto;display:block';dialog.append(title,close,map);document.body.append(dialog);
 const radar=createWorldRadar(layout,radarCanvas,map,dialog);
 return {warm,nearby,waterBlocked,tick,radar(p,yaw,now){radar.update(toWorld(p),yaw,now);},get mapOpen(){return radar.open;},get count(){return chunks.size;},get treeCount(){return detail.ids.size;},dispose(){disposed=true;for(const k of [...chunks.keys()])remove(k);for(const m of grassMeshes){group.remove(m);m.geometry.dispose();m.dispose();}scene.remove(group);radarButton.remove();dialog.remove();}};
}
