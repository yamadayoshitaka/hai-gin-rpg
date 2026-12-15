import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';
import {CHUNK,elevation,waterSample,riverProfile,coastDistance} from './world-heightfield.mjs';
const terrainIds=['grass','soil','straight','corner','cross','junction','slope','hill','river','riverbank','cliff','sea','shore','deepsea','mountain','valley'].map(n=>'tile-'+n);
const propIds=['rock-review','bush-review'];
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
export function selectMapChip(layout,x,z){
 const d=coastDistance(layout,x,z),h=elevation(layout,x,z);
 if(d>=1)return d>1.2?'tile-deepsea':'tile-sea';
 if(d>.94)return 'tile-shore';
 const r=riverProfile(layout,x,z);if(r&&r.distance<r.width+3)return r.distance<r.width?'tile-river':'tile-riverbank';
 if(Math.abs(x)<12&&Math.abs(z)<710)return 'tile-straight';if(layout.regions?.some(b=>b.type==='wasteland'&&Math.hypot(x-b.center[0],z-b.center[1])<b.radius))return 'tile-soil';
 const dx=elevation(layout,x+8,z)-elevation(layout,x-8,z),dz=elevation(layout,x,z+8)-elevation(layout,x,z-8),s=Math.hypot(dx,dz)/16;
 if(s>.72)return 'tile-cliff';if(h>45)return 'tile-mountain';if(s>.26)return 'tile-slope';
 if(h>22)return 'tile-hill';if(h<12&&elevation(layout,x+16,z)+elevation(layout,x-16,z)+elevation(layout,x,z+16)+elevation(layout,x,z-16)>4*h+2.5)return 'tile-valley';if(h<4&&d>.7)return 'tile-soil';
 return 'tile-grass';
}
export async function createMapChipLibrary(report=()=>{}){
 const catalogURL=new URL('./stage-output/review-catalog.json',location.href);
 const response=await fetch(catalogURL,{cache:'no-cache'});if(!response.ok)throw Error('城マップチップ登録一覧が読めません');
 const rows=(await response.json()).models??[],registry=new Map(),templates=new Map(),textureCache=new Map(),loader=new GLTFLoader();
 for(const id of [...terrainIds,...propIds]){
 const e=rows.find(a=>a.id===id&&a.shared_mapchip===true);if(!e)throw Error('城マップチップ未登録：'+id);registry.set(id,e);
 }
 function shareMaterial(m){for(const k of ['map','normalMap','roughnessMap','metalnessMap','aoMap']){const t=m[k];if(!t)continue;const name=t.name;if(!name)continue;const id=name+'|'+k+'|'+t.colorSpace+'|'+t.image?.width+'x'+t.image?.height;const old=textureCache.get(id);if(old){if(t!==old)t.dispose();m[k]=old;}else textureCache.set(id,t);}return m;}
 async function get(id){if(templates.has(id))return templates.get(id);const e=registry.get(id);if(!e)throw Error('未登録マップチップ '+id);
 const promise=(async()=>{const g=(await loader.loadAsync(new URL(e.url,catalogURL).href)).scene;g.updateMatrixWorld(true);const parts=[],grass=[],water=[],groundBox=new T.Box3(),all=new T.Box3().setFromObject(g);
 g.traverse(o=>{if(!o.isMesh||Array.isArray(o.material))return;let n=o.name;for(let a=o.parent;a&&a!==g;a=a.parent)n+=' '+a.name;const geo=o.geometry.clone().applyMatrix4(o.matrixWorld);geo.computeBoundingBox();const p={geo,mat:shareMaterial(o.material),name:n};
 if(/water_|ocean_/i.test(n))water.push(p);else if(/grass_meadow/i.test(n))grass.push(p);else {parts.push(p);groundBox.union(geo.boundingBox);}
 });
 if(groundBox.isEmpty())groundBox.copy(all);
 const size=groundBox.getSize(new T.Vector3());if(id.startsWith('tile-')&&(!parts.length&&!water.length||size.x<=0||size.z<=0))throw Error('無効な地形GLB '+id);
 return {id,parts,grass,water,box:groundBox,size};})();templates.set(id,promise);try{return await promise;}catch(e){templates.delete(id);throw e;}}
 const core=['tile-grass','tile-soil','tile-straight','tile-slope','tile-hill','tile-mountain','tile-valley','tile-cliff','tile-river','tile-riverbank','tile-shore','tile-sea','tile-deepsea','rock-review','bush-review'];
 const loaded=new Map();let done=0;await Promise.all([0,1].map(async n=>{for(let i=n;i<core.length;i+=2){const id=core[i];const t=await get(id);loaded.set(id,t);report('城マップチップ '+(++done)+'/'+core.length+' '+id);}}));
 const fallback=loaded.get('tile-grass').parts[0].mat;
 // Source GLB geometry and material are used directly. The only deformation
 // is fitting tile boundaries to the world elevation and castle footprint.
 function terrain(layout,cx,cz,height,rects,far=false){
 const startX=cx*CHUNK,startZ=cz*CHUNK,step=far?32:16;
 const axis=(start,edges)=>[...new Set([...Array.from({length:CHUNK/step+1},(_,i)=>start+i*step),...edges.filter(v=>v>start&&v<start+CHUNK)])].sort((a,b)=>a-b);
 const xs=axis(startX,rects.flatMap(r=>r.slice(0,2))),zs=axis(startZ,rects.flatMap(r=>r.slice(2,4))),batches=new Map();
 const inRect=(x,z,r)=>x>r[0]&&x<r[1]&&z>r[2]&&z<r[3];
 for(let j=0;j<zs.length-1;j++)for(let i=0;i<xs.length-1;i++){
 const x0=xs[i],z0=zs[j],w=xs[i+1]-x0,d=zs[j+1]-z0,x=x0+w/2,z=z0+d/2;if(rects.some(r=>inRect(x,z,r)))continue;
 const id=selectMapChip(layout,x,z),src=loaded.get(id)??loaded.get('tile-grass');
 // Ocean is a separate animated registered water surface. Ground below it uses soil.
 const land=src.parts.length?src:loaded.get('tile-soil');
 for(const p of land.parts){const g=p.geo.clone();g.morphAttributes={};const a=g.attributes.position,uv=g.attributes.uv;for(let k=0;k<a.count;k++){
 const u=clamp((a.getX(k)-land.box.min.x)/land.size.x,0,1),v=clamp((a.getZ(k)-land.box.min.z)/land.size.z,0,1),wx=x0+w*u,wz=z0+d*v;
 // Keep common boundary elevations exact; do not introduce artificial gaps.
 a.setXYZ(k,wx,height(wx,wz),wz);if(uv)uv.setXY(k,wx/2,wz/2);
 }a.needsUpdate=true;if(uv)uv.needsUpdate=true;g.computeVertexNormals();
 for(const k of Object.keys(g.attributes))if(!['position','normal','uv'].includes(k))g.deleteAttribute(k);
 if(!g.attributes.uv)g.setAttribute('uv',new T.Float32BufferAttribute(new Float32Array(a.count*2),2));
 const batchKey=p.mat.uuid+'|'+Math.floor(x/32)+','+Math.floor(z/32)+'|'+!!g.index;if(!batches.has(batchKey))batches.set(batchKey,{mat:p.mat,geos:[]});batches.get(batchKey).geos.push(g);
 }
 }
 const out=[];for(const {mat,geos} of batches.values()){const g=geos.length===1?geos[0]:mergeGeometries(geos,false);if(g){if(geos.length>1)for(const q of geos)q.dispose();g.computeBoundingSphere();out.push(new T.Mesh(g,mat));}else for(const q of geos)out.push(new T.Mesh(q,mat));}return out;
 }
 function prop(id,placements){const src=loaded.get(id),out=[],dummy=new T.Object3D();if(!src||!placements.length)return out;const center=src.box.getCenter(new T.Vector3());for(const part of src.parts){const g=part.geo.clone();g.translate(-center.x,-src.box.min.y,-center.z);const mesh=new T.InstancedMesh(g,part.mat,placements.length);placements.forEach((p,i)=>{dummy.position.set(p.x,p.y,p.z);dummy.rotation.set(0,p.yaw,0);dummy.scale.setScalar(p.scale);dummy.updateMatrix();mesh.setMatrixAt(i,dummy.matrix);});mesh.computeBoundingSphere();out.push(mesh);}return out;}
 function grassPatches(placements){const src=loaded.get('tile-grass'),out=[],dummy=new T.Object3D();if(!src?.grass.length||!placements.length)return out;const center=src.box.getCenter(new T.Vector3());for(const part of src.grass){const g=part.geo.clone();g.morphAttributes={};g.translate(-center.x,-src.box.min.y,-center.z);const mesh=new T.InstancedMesh(g,part.mat,placements.length);placements.forEach((p,i)=>{dummy.position.set(p.x,p.y,p.z);dummy.rotation.set(0,p.yaw,0);dummy.updateMatrix();mesh.setMatrixAt(i,dummy.matrix);});mesh.computeBoundingSphere();out.push(mesh);}return out;}
 function waterMaterial(id){const src=loaded.get(id);return src?.water[0]?.mat??null;}
 return {terrain,prop,grassPatches,waterMaterial,loaded,registry,groundMaterial:fallback};
}
