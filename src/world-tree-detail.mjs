import {loadApprovedTreeLODs} from './tree-lod-policy.mjs';
import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';
const paths=['stage-output/object-master.json'];
const variants=['oak','pine','birch','cedar','willow'];
const normalize=s=>String(s??'').toLowerCase().replaceAll('_','-');
export function chooseTreeEntry(rows,type){
 const exact=rows.filter(e=>[e.id,e.name,e.url,e.glb].some(v=>{const s=normalize(v).split('?')[0];return s==='tree-'+type||s.split('/').includes('tree-'+type);}));
 const generic=rows.filter(e=>[e.id,e.name,e.url,e.glb].some(v=>{const s=normalize(v).split('?')[0];return s==='tree-review'||s.split('/').includes('tree-review');}));
 return (exact.length?exact:type==='oak'?generic:[]).filter(e=>e.url||e.glb).sort((a,b)=>Number(/materials\/material-review\.glb/.test(b.url??b.glb))-Number(/materials\/material-review\.glb/.test(a.url??a.glb)))[0];
}
export function createDetailedTrees(scene){
 const models=new Map(),meshes=[],ids=new Set();let signature='',loadPromise=null,registered=0;
 const loader=new GLTFLoader(),dummy=new T.Object3D(),tint=new T.Color();
 let approvedLODs=new Map();
 const lodCache=new Map();
 async function loadLOD(type,level){
 const key=type+':'+level;
 if(lodCache.has(key))return lodCache.get(key);
 const url=approvedLODs.get(type)?.levels.get(level);
 if(!url)return null;
 const promise=(async()=>{
 try{
 const root=(await loader.loadAsync(url)).scene;
 root.updateMatrixWorld(true);
 const bounds=new T.Box3().setFromObject(root);
 const height=bounds.max.y-bounds.min.y;
 if(!Number.isFinite(height)||height<=0)throw Error('Invalid tree bounds');
 const center=bounds.getCenter(new T.Vector3());
 const parts=[];
 root.traverse(o=>{
 if(!o.isMesh||!o.geometry||Array.isArray(o.material))return;
 const geometry=o.geometry.clone();
 geometry.applyMatrix4(o.matrixWorld);
 geometry.translate(-center.x,-bounds.min.y,-center.z);
 geometry.scale(1/height,1/height,1/height);
 geometry.computeBoundingSphere();
 parts.push({geometry,material:o.material,key:/leaf|crown|foliage|needle/i.test(o.name+' '+o.material?.name)?'leaf':'wood'});
 });
 return parts.length?parts:null;
 }catch(e){console.warn('Tree LOD load failed',type,level,e);lodCache.delete(key);return null;}
 })();
 lodCache.set(key,promise);return promise;
 }

 async function load(){
 if(loadPromise)return loadPromise;
 loadPromise=(async()=>{const rows=[];
 for(const path of paths)try{const url=new URL(path,location.href),res=await fetch(url,{signal:AbortSignal.timeout(12000)});if(!res.ok)continue;const c=await res.json();for(const e of c.models??c.assets??[])if(e.shared_mapchip&&(e.url||e.glb))rows.push({...e,base:url.href});}catch(e){console.warn('Tree catalog',e);}
 registered=variants.filter(t=>chooseTreeEntry(rows,t)).length;
 approvedLODs=await loadApprovedTreeLODs();
 for(const [type,v] of approvedLODs)if(chooseTreeEntry(rows,type)?.id!==v.sourceId)approvedLODs.delete(type);
 for(const type of variants){
 const entry=chooseTreeEntry(rows,type);if(!entry)continue;
 try{const root=(await loader.loadAsync(new URL(entry.url||entry.glb,entry.base).href)).scene;root.updateMatrixWorld(true);root.traverse(o=>{if(!o.isMesh)return;for(const m of [].concat(o.material||[]))for(const k of ['map','normalMap','roughnessMap','aoMap'])if(m[k]){m[k].anisotropy=Math.max(m[k].anisotropy||1,4);m[k].needsUpdate=true;}});
 const bounds=new T.Box3().setFromObject(root),h=bounds.max.y-bounds.min.y;if(!Number.isFinite(h)||h<=0)continue;
 const center=bounds.getCenter(new T.Vector3()),groups=new Map();
 root.traverse(o=>{if(!o.isMesh||!o.geometry||Array.isArray(o.material))return;const key=(o.name+' '+o.material?.name).toLowerCase(),leaf=/leaf|crown|foliage|needle/.test(key);
 const g=o.geometry.index?o.geometry.toNonIndexed():o.geometry.clone();g.applyMatrix4(o.matrixWorld);g.translate(-center.x,-bounds.min.y,-center.z);g.scale(1/h,1/h,1/h);
 for(const attr of Object.keys(g.attributes))if(!['position','normal','uv'].includes(attr))g.deleteAttribute(attr);
 if(!g.getAttribute('normal'))g.computeVertexNormals();if(!g.getAttribute('uv'))g.setAttribute('uv',new T.BufferAttribute(new Float32Array(g.getAttribute('position').count*2),2));g.clearGroups();
 const k=o.material.uuid;if(!groups.has(k))groups.set(k,{key:leaf?'leaf':'wood',material:o.material.clone(),geos:[]});groups.get(k).geos.push(g);
 });
 const parts=[];for(const group of groups.values()){const geometry=mergeGeometries(group.geos);for(const g of group.geos)g.dispose();if(geometry){geometry.computeBoundingSphere();parts.push({key:group.key,geometry,material:group.material,base:group.material.color?.clone()});}else group.material.dispose();}
 const triangles=parts.reduce((sum,p)=>sum+p.geometry.attributes.position.count/3,0);
 if(parts.length&&triangles<=100000&&parts.some(p=>p.key==='wood')&&parts.some(p=>p.key==='leaf'))models.set(type,{parts,triangles,source:entry.id??entry.name});
 else {for(const p of parts){p.geometry.dispose();p.material.dispose();}console.warn('Tree geometry budget or parts',type,triangles);}
 root.traverse(o=>{if(o.isMesh)o.geometry.dispose();});
 }catch(e){console.warn('Detailed tree unavailable',type,e);}
 }return models.size;})();return loadPromise;}
 function update(placements,x,z,quality=1){const range=[26,38,48][quality]??38,limit=[8,14,22][quality]??14,budget=[100000,180000,300000][quality]??180000;
 const selected=[],candidates=placements.filter(t=>models.has(t.type)&&!t.fallen&&!t.burning&&!t.frozen&&!t.charred&&!t.scorched&&Math.hypot(t.x-x,t.z-z)<range+(ids.has(t.id)?8:0)).sort((a,b)=>(Math.hypot(a.x-x,a.z-z)-(ids.has(a.id)?4:0))-(Math.hypot(b.x-x,b.z-z)-(ids.has(b.id)?4:0)));
 let triangles=0;for(const t of candidates){const n=models.get(t.type).triangles;if(selected.length>=limit)break;if(triangles+n>budget)continue;triangles+=n;selected.push(t);}
 const next=selected.map(t=>t.id).sort().join('|');if(next===signature)return false;signature=next;for(const m of meshes){scene.remove(m);m.dispose();}meshes.length=0;ids.clear();
 for(const t of selected)ids.add(t.id);
 for(const [type,{parts}] of models){const trees=selected.filter(t=>t.type===type);if(!trees.length)continue;const cells=new Map();for(const t of trees){const key=Math.floor(t.x/24)+','+Math.floor(t.z/24);if(!cells.has(key))cells.set(key,[]);cells.get(key).push(t);}for(const cell of cells.values())for(const p of parts){const m=new T.InstancedMesh(p.geometry,p.material,cell.length);cell.forEach((t,i)=>{dummy.position.set(t.x,t.y,t.z);dummy.scale.setScalar(({oak:5.8,pine:8.5,birch:7,cedar:9,willow:5.2}[type]??5)*t.scale);dummy.rotation.set(0,t.yaw,0);dummy.updateMatrix();m.setMatrixAt(i,dummy.matrix);});m.userData.seasonLeaf=p.key==='leaf'&&!['pine','cedar'].includes(type);m.visible=!(activeSeason==='winter'&&m.userData.seasonLeaf);m.computeBoundingSphere();scene.add(m);meshes.push(m);}}
 return true;}
 let activeSeason='spring';function season(name,snow){activeSeason=name;for(const {parts} of models.values())for(const p of parts)if(p.key==='leaf'&&p.base){p.material.color.copy(p.base).multiply(tint.setHex(({spring:0xddeebc,summer:0xffffff,autumn:0xdb943c,winter:0xbac7c8})[name]??0xffffff)).lerp(tint.setHex(0xffffff),snow*.25);}for(const m of meshes)m.visible=!(name==='winter'&&m.userData.seasonLeaf);}
 function fallingModel(t){const src=models.get(t.type);if(!src)return null;const g=new T.Group();g.position.set(t.x,t.y,t.z);g.rotation.y=t.yaw;g.scale.setScalar(({oak:5.8,pine:8.5,birch:7,cedar:9,willow:5.2}[t.type]??5)*t.scale);for(const p of src.parts)g.add(new T.Mesh(p.geometry,p.material));return g;}return {load,update,season,fallingModel,ids,loadLOD,get approvedLODs(){return approvedLODs;},get registered(){return registered;},get types(){return [...models.keys()];}};
}
