import {compileBuilding,createBuildingModel,disposeBuildingModel} from './building-compiler.mjs';
// Store one compiled definition per object ID and independent placement transforms.
export function bakeBuildings(map,master){
 const definitions={},placements=[],ids=new Set();
 for(const p of map.buildings||[]){
  if(typeof p.id!=='string'||!p.id||ids.has(p.id)||typeof p.objectId!=='string'||!Array.isArray(p.position)||p.position.length!==3||!p.position.every(Number.isFinite)||!Number.isFinite(p.yaw??0)||!Number.isFinite(p.scale??1)||(p.scale??1)<=0)throw Error('Invalid building placement');
  ids.add(p.id);if(!Object.hasOwn(definitions,p.objectId))Object.defineProperty(definitions,p.objectId,{value:compileBuilding(master,p.objectId),enumerable:true});
  placements.push({id:p.id,objectId:p.objectId,position:p.position.slice(),yaw:p.yaw??0,scale:p.scale??1});
 }
 return {version:1,definitions,placements,architectureMaterials:structuredClone(master.architectureMaterials||{})};
}
export function restoreBuildings(T,baked){
 const group=new T.Group();if(!baked)return group;
 const master={architectureMaterials:baked.architectureMaterials};
 // Combine instances of each material/shape across all placements.
 const buckets=new Map();
 for(const p of baked.placements){const def=baked.definitions[p.objectId];if(!def)throw Error('Missing compiled building');
 const transform=new T.Matrix4().compose(new T.Vector3(...p.position),new T.Quaternion().setFromAxisAngle(new T.Vector3(0,1,0),p.yaw),new T.Vector3().setScalar(p.scale));
 for(const leaf of def.leaves){const key=leaf.shape+'|'+leaf.material;if(!buckets.has(key))buckets.set(key,[]);buckets.get(key).push({...leaf,matrix:transform.clone().multiply(new T.Matrix4().fromArray(leaf.matrix)).toArray()})}}
 if(buckets.size)group.add(createBuildingModel(T,master,{objectId:'map-buildings',groups:[...buckets.values()],stats:{drawCallsAfter:buckets.size}},true));
 return group;
}
export function disposeMapBuildings(group){const targets=new Set(),images=new Set();group.traverse(o=>{if(o.userData.impostorTarget)targets.add(o.userData.impostorTarget);if(o.userData.impostorImage)images.add(o.userData.impostorImage)});for(const i of images)i.dispose();disposeBuildingModel(group);for(const t of targets)t.dispose()}

 // Conservative world-space part bounds; horizontal deck surfaces only.
export function buildingCollision(baked){
 const result=[];for(const p of baked?.placements||[]){const c=Math.cos(p.yaw),s=Math.sin(p.yaw),k=p.scale;for(const leaf of baked.definitions[p.objectId].leaves){if(!leaf.collision)continue;const points=leaf.corners.map(([x,y,z])=>[p.position[0]+k*(c*x+s*z),p.position[1]+k*y,p.position[2]+k*(-s*x+c*z)]);const min=[0,1,2].map(i=>Math.min(...points.map(v=>v[i]))),max=[0,1,2].map(i=>Math.max(...points.map(v=>v[i])));result.push({min,max,walkable:leaf.collision.walkable===true&&leaf.shape==='box'&&Math.abs(leaf.matrix[1])+Math.abs(leaf.matrix[9])<1e-6,path:p.id+'/'+leaf.path})}}return result;
}
export function buildingGround(parts,x,z,base,feet,step=.35){let y=base;for(const p of parts||[])if(p.walkable&&x>=p.min[0]&&x<=p.max[0]&&z>=p.min[2]&&z<=p.max[2]&&p.max[1]<=feet+step)y=Math.max(y,p.max[1]);return y}
export function buildingBlocked(parts,x,z,feet,radius,height){return (parts||[]).some(p=>p.max[1]>feet+.35&&p.min[1]<feet+height-.05&&Math.hypot(Math.max(p.min[0]-x,0,x-p.max[0]),Math.max(p.min[2]-z,0,z-p.max[2]))<radius)}

 // Spatially bounded LOD groups, preserving the same placement IDs.
export async function restoreBuildingChunks(T,baked,chunkSize=80,renderer=null){
 const root=new T.Group();if(!baked)return root;const chunks=new Map(),textures=new Map();
 for(const p of baked.placements){const key=Math.floor(p.position[0]/chunkSize)+','+Math.floor(p.position[2]/chunkSize);if(!chunks.has(key))chunks.set(key,[]);chunks.get(key).push(p)}
 for(const placements of chunks.values()){
 const near=restoreBuildings(T,{...baked,placements}),far=new T.Group();
 const bounds=new T.Box3().setFromObject(near),center=bounds.getCenter(new T.Vector3());
 const geometry=new T.BoxGeometry(1,1,1),material=new T.MeshStandardMaterial({color:0x93897b,roughness:1}),mesh=new T.InstancedMesh(geometry,material,placements.length),o=new T.Object3D();
 placements.forEach((p,i)=>{const b=baked.definitions[p.objectId].bounds;const local=new T.Vector3(...b.min).add(new T.Vector3(...b.max)).multiplyScalar(.5*p.scale).applyAxisAngle(new T.Vector3(0,1,0),p.yaw);o.position.set(...p.position).add(local);o.rotation.set(0,p.yaw,0);o.scale.set(...b.max.map((v,j)=>Math.max(.1,(v-b.min[j])*p.scale)));o.updateMatrix();mesh.setMatrixAt(i,o.matrix)});mesh.instanceMatrix.needsUpdate=true;mesh.computeBoundingSphere();far.add(mesh);
 const distant=new T.Group();if(renderer){for(const p of placements){const def=baked.definitions[p.objectId];if(!textures.has(p.objectId)){const model=createBuildingModel(T,{architectureMaterials:baked.architectureMaterials},def,true),scene=new T.Scene();scene.add(model,new T.HemisphereLight(0xffffff,0x777777,2));const light=new T.DirectionalLight(0xffffff,2);light.position.set(4,8,5);scene.add(light);const b=new T.Box3().setFromObject(model),mid=b.getCenter(new T.Vector3()),extent=b.getSize(new T.Vector3()),span=Math.max(extent.x,extent.y,extent.z)*1.65,cam=new T.OrthographicCamera(-span/2,span/2,span/2,-span/2,.01,span*8);cam.position.copy(mid).add(new T.Vector3(1,.45,1).normalize().multiplyScalar(span*3));cam.lookAt(mid);const cacheKey='sr-building-impostor-v1:'+p.objectId+':'+JSON.stringify([def.leaves,baked.architectureMaterials]);let cached=null;try{cached=localStorage.getItem(cacheKey)}catch{}if(cached){try{const bytes=Uint8Array.from(atob(cached),c=>c.charCodeAt(0));if(bytes.length!==128*128*4)throw Error('Invalid impostor cache');const texture=new T.DataTexture(bytes,128,128);texture.needsUpdate=true;texture.magFilter=T.LinearFilter;texture.minFilter=T.LinearFilter;textures.set(p.objectId,{target:{texture,dispose:()=>texture.dispose()},span,mid});disposeBuildingModel(model)}catch{cached=null}}if(!cached){const cacheKey='sr:building-impostor:v1:'+p.objectId+':'+impostorHash(JSON.stringify([def.leaves,baked.architectureMaterials]));let cached=null;try{cached=localStorage.getItem(cacheKey)}catch{}const target=new T.WebGLRenderTarget(128,128);const old=renderer.getRenderTarget(),color=renderer.getClearColor(new T.Color()),alpha=renderer.getClearAlpha();try{if(!cached){renderer.setRenderTarget(target);renderer.setClearColor(0,0);renderer.clear();renderer.render(scene,cam);}if(!cached){const pixels=new Uint8Array(128*128*4);renderer.readRenderTargetPixels(target,0,0,128,128,pixels);let raw='';for(let i=0;i<pixels.length;i++)raw+=String.fromCharCode(pixels[i]);try{localStorage.setItem(cacheKey,btoa(raw))}catch{}}}finally{renderer.setRenderTarget(old);renderer.setClearColor(color,alpha);disposeBuildingModel(model)}try{const bytes=new Uint8Array(128*128*4);renderer.readRenderTargetPixels(target,0,0,128,128,bytes);let binary='';for(let i=0;i<bytes.length;i+=8192)binary+=String.fromCharCode(...bytes.subarray(i,i+8192));localStorage.setItem(cacheKey,btoa(binary))}catch{}let image=target.texture;if(cached){try{const raw=atob(cached);if(raw.length!==128*128*4)throw Error('cache length');const data=Uint8Array.from(raw,c=>c.charCodeAt(0));image=new T.DataTexture(data,128,128);image.colorSpace=target.texture.colorSpace;image.needsUpdate=true;target.dispose()}catch{try{localStorage.removeItem(cacheKey)}catch{}renderer.setRenderTarget(target);renderer.setClearColor(0,0);renderer.clear();renderer.render(scene,cam);renderer.setRenderTarget(old);renderer.setClearColor(color,alpha)}}textures.set(p.objectId,{target,image,span,mid})}}const {target,image,span,mid}=textures.get(p.objectId),sprite=new T.Sprite(new T.SpriteMaterial({map:image,transparent:true,depthWrite:false,alphaTest:.15}));sprite.position.set(...p.position);sprite.position.y+=mid.y*p.scale;sprite.scale.set(span*p.scale,span*p.scale,1);sprite.userData.impostorTarget=target;if(image!==target.texture)sprite.userData.impostorImage=image;distant.add(sprite)}}const lod=new T.LOD();lod.position.copy(center);near.position.copy(center).negate();far.position.copy(center).negate();lod.addLevel(near,0);lod.addLevel(far,85,.12);distant.position.copy(center).negate();lod.addLevel(distant,155,.12);lod.addLevel(new T.Group(),175,.12);root.add(lod);
 }return root;
}

function impostorHash(s){let h=2166136261;for(let i=0;i<s.length;i++)h=Math.imul(h^s.charCodeAt(i),16777619);return (h>>>0).toString(16)}
