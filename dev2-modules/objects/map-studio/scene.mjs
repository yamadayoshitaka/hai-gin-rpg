import * as THREE from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {terrainMesh,placementTransform} from './terrain.mjs';
export async function showMap(container,map,tiles,assets){
 const scene=new THREE.Scene();scene.background=new THREE.Color(0x91b4d1);
 const renderer=new THREE.WebGLRenderer({antialias:true});renderer.setPixelRatio(Math.min(devicePixelRatio,1.5));container.replaceChildren(renderer.domElement);
 const camera=new THREE.PerspectiveCamera(55,1,.1,500),controls=new OrbitControls(camera,renderer.domElement);
 const w=map.width*map.cellSizeM,d=map.height*map.cellSizeM;camera.position.set(w*.9,Math.max(w,d)*.8,d*1.1);controls.target.set(w/2,0,d/2);controls.update();
 scene.add(new THREE.HemisphereLight(0xffffff,0x62634a,2));const sun=new THREE.DirectionalLight(0xffffff,2);sun.position.set(30,60,20);scene.add(sun);
 const groups=new Map();map.cells.forEach((c,i)=>{const tile=tiles.get(c.tile),m=terrainMesh(tile,c.height,map.cellSizeM),x=(i%map.width+.5)*map.cellSizeM,z=(Math.floor(i/map.width)+.5)*map.cellSizeM;let g=groups.get(tile.id);if(!g){g={v:[],i:[],tile};groups.set(tile.id,g)}const offset=g.v.length/3;for(let k=0;k<m.vertices.length;k+=3)g.v.push(m.vertices[k]+x,m.vertices[k+1],m.vertices[k+2]+z);g.i.push(...m.indices.map(n=>n+offset));});
 for(const g of groups.values()){const geo=new THREE.BufferGeometry();geo.setAttribute('position',new THREE.Float32BufferAttribute(g.v,3));geo.setIndex(g.i);geo.computeVertexNormals();scene.add(new THREE.Mesh(geo,new THREE.MeshStandardMaterial({color:g.tile.color,roughness:.9,side:THREE.DoubleSide})));}
 const loader=new GLTFLoader(),cache=new Map(),errors=[];
 await Promise.all(map.instances.map(async p=>{try{const row=assets.get(p.assetId);if(!cache.has(p.assetId))cache.set(p.assetId,loader.loadAsync(new URL('../'+row.candidateModel,location.href).href));const gltf=await cache.get(p.assetId),obj=gltf.scene.clone(true),t=placementTransform(p,map);obj.position.set(...t.position);obj.rotation.y=t.rotationY;scene.add(obj);}catch(e){errors.push(p.assetId+': '+e.message)}}));
 const resize=()=>{const w=Math.max(1,container.clientWidth),h=Math.max(1,container.clientHeight);renderer.setSize(w,h);camera.aspect=w/h;camera.updateProjectionMatrix()};const observer=new ResizeObserver(resize);observer.observe(container);resize();renderer.setAnimationLoop(()=>{controls.update();renderer.render(scene,camera)});
 return {errors,dispose(){renderer.setAnimationLoop(null);observer.disconnect();controls.dispose();const geometries=new Set(),materials=new Set(),textures=new Set();scene.traverse(o=>{if(o.geometry)geometries.add(o.geometry);for(const m of [].concat(o.material||[])){materials.add(m);for(const v of Object.values(m))if(v?.isTexture)textures.add(v)}});textures.forEach(t=>t.dispose());materials.forEach(m=>m.dispose());geometries.forEach(g=>g.dispose());renderer.dispose();container.replaceChildren();}};
}
