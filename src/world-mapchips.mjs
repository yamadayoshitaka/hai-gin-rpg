import {limitPreviewTextures} from './world-field-detail.mjs';
import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';
import {CHUNK,elevation,waterSample,riverProfile,coastDistance} from './world-heightfield.mjs';
import {fieldSurface,fieldTint} from './world-landscape-variants.mjs';
const terrainIds=['grass','soil','straight','corner','cross','junction','slope','hill','river','riverbank','cliff','sea','shore','deepsea','mountain','valley'].map(n=>'tile-'+n);
const extraIds=['mud','farm','rice_paddy','garden','courtyard','beach'].map(n=>'tile-'+n);
const propIds=['rock-review','bush-review'];
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
// Hysteresis keeps mapchip LOD stable near distance boundaries.
export function selectMapChipLOD(distance,previous=0){
 if(!Number.isFinite(distance)||distance<0)return 0;
 if(previous===2)return distance>=135?2:distance>=40?1:0;
 if(previous===1)return distance>=165?2:distance<40?0:1;
 return distance>=165?2:distance>=55?1:0;
}
export function selectMapChip(layout,x,z){
 const d=coastDistance(layout,x,z),h=elevation(layout,x,z);
 if(d>=1)return d>1.2?'tile-deepsea':'tile-sea';
 if(d>.94)return 'tile-shore';
 const r=riverProfile(layout,x,z);if(r&&r.distance<r.width+3)return r.distance<r.width?'tile-river':'tile-riverbank';
 if(Math.abs(x)<12&&Math.abs(z)<710)return 'tile-straight';if(layout.regions?.some(b=>b.type==='wasteland'&&Math.hypot(x-b.center[0],z-b.center[1])<b.radius))return 'tile-soil';
 const dx=elevation(layout,x+8,z)-elevation(layout,x-8,z),dz=elevation(layout,x,z+8)-elevation(layout,x,z-8),s=Math.hypot(dx,dz)/16;
 if(s>.72)return 'tile-cliff';if(h>45)return 'tile-mountain';if(s>.26)return 'tile-slope';
 if(d>.90&&h<12)return 'tile-beach';
 if(h>22)return 'tile-hill';if(h<12&&elevation(layout,x+16,z)+elevation(layout,x-16,z)+elevation(layout,x,z+16)+elevation(layout,x,z-16)>4*h+2.5)return 'tile-valley';if(h<4&&d>.7)return 'tile-soil';
 return 'tile-grass';
}
export function regionalSurface(sites,x,z,base){
 if(base!=='tile-grass'&&base!=='tile-soil')return base;
 for(const {bounds:[west,east,south,north]} of sites){
  const dx=Math.max(west-x,0,x-east),dz=Math.max(south-z,0,z-north);
  if(dx>48||dz>48)continue;
  if(!dx&&!dz)return 'tile-courtyard';
  if(Math.max(dx,dz)<=16)return 'tile-garden';
  if(dx&&dz)return 'tile-mud';
  return dz?'tile-farm':'tile-rice_paddy';
 }
 return base;
}
export async function createMapChipLibrary(report=()=>{},sites=[]){
 const settlements=sites.filter(s=>['town','capital'].includes(s.type)&&s.bounds);
 const catalogURL=new URL('./stage-output/object-master.json',location.href);
 const response=await fetch(catalogURL,{cache:'no-cache'});if(!response.ok)throw Error('城マップチップ登録一覧が読めません');
 const rows=(await response.json()).models??[],registry=new Map(),templates=new Map(),textureCache=new Map(),loader=new GLTFLoader();
 for(const id of [...terrainIds,...propIds,...extraIds]){
 const e=rows.find(a=>a.id===id&&a.shared_mapchip===true);if(!e)throw Error('城マップチップ未登録：'+id);registry.set(id,e);
 }
 function shareMaterial(m){for(const k of ['map','normalMap','roughnessMap','metalnessMap','aoMap']){const t=m[k];if(!t)continue;t.anisotropy=Math.max(t.anisotropy||1,2);t.needsUpdate=true;const name=t.name;if(!name)continue;const id=name+'|'+k+'|'+t.colorSpace+'|'+t.image?.width+'x'+t.image?.height;const old=textureCache.get(id);if(old){if(t!==old)t.dispose();m[k]=old;}else textureCache.set(id,t);}return m;}
 async function get(id,level=0){const cacheKey=id+'|'+level;if(templates.has(cacheKey))return templates.get(cacheKey);const e=registry.get(id);if(!e)throw Error('未登録マップチップ '+id);
 const promise=(async()=>{const url=new URL(e.lod_variants?.[String(level)]??e.url,catalogURL).href;const g=(await loader.loadAsync(url)).scene;T.Cache?.remove(url);if(level)await limitPreviewTextures(g,level===2?256:512);g.updateMatrixWorld(true);const parts=[],grass=[],water=[],groundBox=new T.Box3(),all=new T.Box3().setFromObject(g);
 g.traverse(o=>{if(!o.isMesh||Array.isArray(o.material))return;let n=o.name;for(let a=o.parent;a&&a!==g;a=a.parent)n+=' '+a.name;const geo=o.geometry.clone().applyMatrix4(o.matrixWorld);geo.computeBoundingBox();const p={geo,mat:shareMaterial(o.material),name:n};
 if(/water_|ocean_/i.test(n))water.push(p);else if(/grass_meadow/i.test(n))grass.push(p);else {parts.push(p);groundBox.union(geo.boundingBox);}
 });
 if(groundBox.isEmpty())groundBox.copy(all);
 const size=groundBox.getSize(new T.Vector3());if(id.startsWith('tile-')&&(!parts.length&&!water.length||size.x<=0||size.z<=0))throw Error('無効な地形GLB '+id);
 return {id,parts,grass,water,box:groundBox,size};})();templates.set(cacheKey,promise);try{return await promise;}catch(e){templates.delete(cacheKey);if(level!==0)return get(id,0);throw e;}}
 const pendingLOD=new Map();let activeLOD=0;
 function prefetchLOD(id,level){
  if(!registry.get(id)?.lod_variants?.[String(level)]||templates.has(id+'|'+level))return;
  const key=id+'|'+level;
  if(!pendingLOD.has(key)&&pendingLOD.size<24)pendingLOD.set(key,{id,level});
  pumpLOD();
 }
 function pumpLOD(){
  while(activeLOD<2&&pendingLOD.size){
   const [key,job]=pendingLOD.entries().next().value;pendingLOD.delete(key);
   if(templates.has(key))continue;
   activeLOD++;
   get(job.id,job.level).catch(()=>{}).finally(()=>{activeLOD--;pumpLOD();});
  }
 }
 const core=['tile-grass','tile-soil','tile-straight','tile-slope','tile-hill','tile-mountain','tile-valley','tile-cliff','tile-river','tile-riverbank','tile-shore','tile-sea','tile-deepsea','rock-review','bush-review',...extraIds];
 const loaded=new Map();let done=0;await Promise.all([0,1].map(async n=>{for(let i=n;i<core.length;i+=2){const id=core[i];const t=await get(id,extraIds.includes(id)?2:0);loaded.set(id,t);report('城マップチップ '+(++done)+'/'+core.length+' '+id);}}));
 const fallback=loaded.get('tile-grass').parts[0].mat;const terrainMaterials=new Map();
 // Source GLB geometry and material are used directly. The only deformation
 // is fitting tile boundaries to the world elevation and castle footprint.
 // Resample the registered terrain materials onto a continuous world-space lattice.
 // Different source GLB subdivisions must never create T-junctions or cracks.
 function terrain(layout,cx,cz,height,rects,far=false){
 const sx=cx*CHUNK,sz=cz*CHUNK,step=4;
 const axis=(start,edges)=>[...new Set([...Array.from({length:CHUNK/step+1},(_,i)=>start+i*step),...edges.filter(v=>v>start&&v<start+CHUNK)])].sort((a,b)=>a-b);
 const xs=axis(sx,rects.flatMap(r=>r.slice(0,2))),zs=axis(sz,rects.flatMap(r=>r.slice(2,4))),batches=new Map(),materials=new Map();
 const inRect=(x,z,r)=>x>r[0]&&x<r[1]&&z>r[2]&&z<r[3];
 const surfaceNames={'tile-beach':/sand/i,'tile-courtyard':/gravel/i,'tile-farm':/soil/i,'tile-garden':/leaf/i,'tile-mud':/mud/i,'tile-rice_paddy':/water|sand/i};
 function material(id){const src=loaded.get(id),road=/^tile-(straight|corner|cross|junction)$/.test(id),p=(surfaceNames[id]?src?.parts.find(q=>surfaceNames[id].test(q.mat.name)):null)??(road?src?.parts.find(q=>/gravel|road/i.test(q.mat.name)):null)??src?.parts[0]??loaded.get('tile-soil').parts[0];if(!terrainMaterials.has(p.mat)){const m=p.mat.clone();m.vertexColors=true;terrainMaterials.set(p.mat,m);}return terrainMaterials.get(p.mat);}
 const heights=new Map();function sample(x,z){const k=x+","+z;if(!heights.has(k))heights.set(k,height(x,z));return heights.get(k);}function point(x,z){const y=sample(x,z),dx=(sample(x+4,z)-sample(x-4,z))*.125,dz=(sample(x,z+4)-sample(x,z-4))*.125,n=Math.hypot(dx,1,dz);return [x,y,z,-dx/n,1/n,-dz/n,x/2,z/2];}
 const vertices=zs.map(z=>xs.map(x=>point(x,z)));
 for(let j=0;j<zs.length-1;j++)for(let i=0;i<xs.length-1;i++){
 const x=(xs[i]+xs[i+1])/2,z=(zs[j]+zs[j+1])/2;if(rects.some(r=>inRect(x,z,r)))continue;
 const ix=Math.floor(x/16),iz=Math.floor(z/16),idKey=ix+','+iz;let entry=materials.get(idKey);if(!entry){const px=ix*16+8,pz=iz*16+8,base=selectMapChip(layout,px,pz),id=regionalSurface(settlements,px,pz,fieldSurface(layout,px,pz,elevation(layout,px,pz),base));entry={id,mat:material(id)};materials.set(idKey,entry);}const {id,mat}=entry;
 const key=mat.uuid;if(!batches.has(key))batches.set(key,{mat,pos:[],nor:[],uv:[],col:[],idx:[],verts:new Map()});
 const b=batches.get(key);function index(ii,jj){const k=(jj*xs.length+ii)+'|'+id;if(b.verts.has(k))return b.verts.get(k);const p=vertices[jj][ii],v=b.pos.length/3;b.pos.push(...p.slice(0,3));b.nor.push(...p.slice(3,6));b.uv.push(...p.slice(6));const rgb=fieldTint(layout,p[0],p[2],p[1],id);
 const band=Math.cos(p[0]*Math.PI/4),wave=Math.sin(p[2]*.31+p[0]*.17);
 if(id==='tile-straight'){
  const shoulder=Math.min(1,Math.abs(p[0])/12),rut=Math.exp(-((Math.abs(p[0])-4)**2)/3);
  rgb[0]*=1.06-.16*rut+.04*wave;rgb[1]*=.98+.09*shoulder-.18*rut;rgb[2]*=.9-.12*rut;
 }
 if(id==='tile-courtyard'){const joint=.94+.045*band*Math.cos(p[2]*Math.PI/4);rgb[0]*=joint*1.04;rgb[1]*=joint;rgb[2]*=joint*.96;}
 if(id==='tile-garden'){rgb[0]*=.9+.05*wave;rgb[1]*=1.05+.06*wave;rgb[2]*=.91;}
 if(id==='tile-farm'){rgb[1]*=1.04+.16*band;rgb[0]*=.94-.08*band;}
 if(id==='tile-rice_paddy'){rgb[0]*=.71;rgb[1]*=.93+.09*band;rgb[2]*=1.06+.07*wave;}
 if(id==='tile-beach'){rgb[0]*=1.08;rgb[1]*=1.02;rgb[2]*=.9+.04*wave;}
 if(id==='tile-mud'){rgb[0]*=.82+.07*wave;rgb[1]*=.77;rgb[2]*=.71;}
 b.col.push(...rgb);b.verts.set(k,v);return v;}
 const a=index(i,j),d=index(i,j+1),e=index(i+1,j),f=index(i+1,j+1);b.idx.push(a,d,e,e,d,f);
 }
 return [...batches.values()].map(b=>{const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(b.pos,3));g.setAttribute('normal',new T.Float32BufferAttribute(b.nor,3));g.setAttribute('uv',new T.Float32BufferAttribute(b.uv,2));g.setAttribute('color',new T.Float32BufferAttribute(b.col,3));g.setIndex(b.idx);g.computeBoundingSphere();const m=new T.Mesh(g,b.mat);return m;});
 }
 function prop(id,placements){const src=loaded.get(id),out=[],dummy=new T.Object3D();if(!src||!placements.length)return out;const center=src.box.getCenter(new T.Vector3());for(const part of src.parts){const g=part.geo.clone();g.translate(-center.x,-src.box.min.y,-center.z);const mesh=new T.InstancedMesh(g,part.mat,placements.length);placements.forEach((p,i)=>{dummy.position.set(p.x,p.y,p.z);dummy.rotation.set(0,p.yaw,0);dummy.scale.setScalar(p.scale);dummy.updateMatrix();mesh.setMatrixAt(i,dummy.matrix);});mesh.computeBoundingSphere();out.push(mesh);}return out;}
 function grassPatches(placements,season='summer',lod=0){const src=loaded.get('tile-grass'),out=[],dummy=new T.Object3D();if(!src?.grass.length||!placements.length)return out;const center=src.box.getCenter(new T.Vector3());for(const part of src.grass){const g=part.geo.clone();g.morphAttributes={};g.translate(-center.x,-src.box.min.y,-center.z);const selected=lod===1?placements.filter((p,i)=>i%2===0):placements;const mesh=new T.InstancedMesh(g,part.mat,selected.length);selected.forEach((p,i)=>{dummy.position.set(p.x,p.y,p.z);dummy.rotation.set(0,p.yaw,0);dummy.scale.set(1,season==='winter'?.3:season==='spring'?.85:1,1);dummy.updateMatrix();mesh.setMatrixAt(i,dummy.matrix);const c=new T.Color().setScalar(.83+.17*(.5+.5*Math.sin(p.x*2.19+p.z*1.47)));mesh.setColorAt(i,c);});mesh.computeBoundingSphere();out.push(mesh);}return out;}
 function waterMaterial(id){const src=loaded.get(id);return src?.water[0]?.mat??null;}
 const plantMaterials=new Map();for(const id of ['tile-grass','bush-review']){const src=loaded.get(id);for(const p of [...(src?.grass??[]),...(id==='bush-review'?src?.parts??[]:[])])if(p.mat.color)plantMaterials.set(p.mat,p.mat.color.clone());}function season(name,snow){const tint=new T.Color(({spring:0xb7e58b,summer:0xffffff,autumn:0xc29a57,winter:0xb5b39a})[name]??0xffffff);for(const [m,base] of plantMaterials)m.color.copy(base).multiply(tint).lerp(new T.Color(0xdce4e7),snow*.3);}return {terrain,prop,grassPatches,waterMaterial,loaded,registry,season,prefetchLOD,getLOD:(id,level)=>get(id,level===2?2:level===1?1:0),groundMaterial:fallback};
}
