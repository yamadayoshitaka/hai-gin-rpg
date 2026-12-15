import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';
const paths=['stage-output/review-catalog.json','assets/stage-models/review-catalog.json','assets/stage-models/manifest.json'];
export function createDetailedTrees(scene){
 const models=new Map(),meshes=[],ids=new Set();let signature='';
 const loader=new GLTFLoader(),dummy=new T.Object3D(),tint=new T.Color();
 async function load(){
  for(const path of paths)try{
   const url=new URL(path,location.href),res=await fetch(url);if(!res.ok)continue;
   const catalog=await res.json(),entries=catalog.models??catalog.assets??[];
   for(const type of ['oak','pine']){
    if(models.has(type))continue;
    const entry=entries.find(e=>String(e.id??e.name??'').replaceAll('_','-')==='tree-'+type&&(e.url||e.glb));if(!entry)continue;
    try{
     const root=(await loader.loadAsync(new URL(entry.url||entry.glb,url).href)).scene;root.updateMatrixWorld(true);
     const bounds=new T.Box3().setFromObject(root),h=bounds.max.y-bounds.min.y;if(!Number.isFinite(h)||h<=0)continue;
     const center=bounds.getCenter(new T.Vector3()),groups={wood:[],leaf:[]},materials={};
     root.traverse(o=>{if(!o.isMesh||!o.geometry||Array.isArray(o.material))return;const name=(o.name+' '+o.material?.name).toLowerCase(),key=/leaf|crown|foliage/.test(name)?'leaf':/wood|bark|trunk|branch|stump/.test(name)?'wood':null;if(!key)return;
      const g=o.geometry.index?o.geometry.toNonIndexed():o.geometry.clone();g.applyMatrix4(o.matrixWorld);g.translate(-center.x,-bounds.min.y,-center.z);g.scale(1/h,1/h,1/h);
      for(const attr of Object.keys(g.attributes))if(!['position','normal','uv'].includes(attr))g.deleteAttribute(attr);
      if(!g.getAttribute('normal'))g.computeVertexNormals();if(!g.getAttribute('uv'))g.setAttribute('uv',new T.BufferAttribute(new Float32Array(g.getAttribute('position').count*2),2));g.clearGroups();groups[key].push(g);materials[key]??=o.material.clone();
     });
     const parts=[];for(const key of ['wood','leaf']){if(!groups[key].length)continue;const geometry=mergeGeometries(groups[key]);for(const g of groups[key])g.dispose();if(!geometry)continue;parts.push({key,geometry,material:materials[key]});}
     if(parts.length===2&&parts.reduce((sum,p)=>sum+p.geometry.attributes.position.count,0)<=200000)models.set(type,parts);
     else for(const p of parts){p.geometry.dispose();p.material.dispose();}
    }catch(e){console.warn('Detailed tree fallback',type,e);}
   }
   if(models.size===2)break;
  }catch(e){console.warn('Tree catalog fallback',e);}
  return models.size;
 }
 function update(placements,x,z){const selected=placements.filter(t=>models.has(t.type)&&!t.fallen&&!t.burning&&!t.frozen&&!t.charred&&!t.scorched&&Math.hypot(t.x-x,t.z-z)<45).sort((a,b)=>Math.hypot(a.x-x,a.z-z)-Math.hypot(b.x-x,b.z-z)).slice(0,6);
 const next=selected.map(t=>t.id).sort().join('|');if(next===signature)return false;signature=next;for(const m of meshes){scene.remove(m);m.dispose();}meshes.length=0;ids.clear();
 for(const t of selected)ids.add(t.id);
 for(const [type,parts] of models){const trees=selected.filter(t=>t.type===type);if(!trees.length)continue;for(const p of parts){const m=new T.InstancedMesh(p.geometry,p.material,trees.length);trees.forEach((t,i)=>{dummy.position.set(t.x,t.y,t.z);dummy.scale.setScalar((type==='pine'?7:5)*t.scale);dummy.rotation.set(0,t.yaw,0);dummy.updateMatrix();m.setMatrixAt(i,dummy.matrix);});m.computeBoundingSphere();scene.add(m);meshes.push(m);}}
 return true;}
 function season(name,snow){for(const parts of models.values())for(const p of parts)if(p.key==='leaf'){p.material.color.setHex(({spring:0xddeebc,summer:0xffffff,autumn:0xdb943c,winter:0xbac7c8})[name]??0xffffff).lerp(tint.setHex(0xffffff),snow*.4);}}
 return {load,update,season,ids};
}
