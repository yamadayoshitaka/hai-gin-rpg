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
export {disposeBuildingModel};

 // Conservative world-space part bounds; horizontal deck surfaces only.
export function buildingCollision(baked){
 const result=[];for(const p of baked?.placements||[]){const c=Math.cos(p.yaw),s=Math.sin(p.yaw),k=p.scale;for(const leaf of baked.definitions[p.objectId].leaves){if(!leaf.collision)continue;const points=leaf.corners.map(([x,y,z])=>[p.position[0]+k*(c*x+s*z),p.position[1]+k*y,p.position[2]+k*(-s*x+c*z)]);const min=[0,1,2].map(i=>Math.min(...points.map(v=>v[i]))),max=[0,1,2].map(i=>Math.max(...points.map(v=>v[i])));result.push({min,max,walkable:leaf.collision.walkable===true&&leaf.shape==='box'&&Math.abs(leaf.matrix[1])+Math.abs(leaf.matrix[9])<1e-6,path:p.id+'/'+leaf.path})}}return result;
}
export function buildingGround(parts,x,z,base,feet,step=.35){let y=base;for(const p of parts||[])if(p.walkable&&x>=p.min[0]&&x<=p.max[0]&&z>=p.min[2]&&z<=p.max[2]&&p.max[1]<=feet+step)y=Math.max(y,p.max[1]);return y}
export function buildingBlocked(parts,x,z,feet,radius,height){return (parts||[]).some(p=>p.max[1]>feet+.35&&p.min[1]<feet+height-.05&&Math.hypot(Math.max(p.min[0]-x,0,x-p.max[0]),Math.max(p.min[2]-z,0,z-p.max[2]))<radius)}

 // Spatially bounded LOD groups, preserving the same placement IDs.
export function restoreBuildingChunks(T,baked,chunkSize=80){
 const root=new T.Group();if(!baked)return root;const chunks=new Map();
 for(const p of baked.placements){const key=Math.floor(p.position[0]/chunkSize)+','+Math.floor(p.position[2]/chunkSize);if(!chunks.has(key))chunks.set(key,[]);chunks.get(key).push(p)}
 for(const placements of chunks.values()){
 const near=restoreBuildings(T,{...baked,placements}),far=new T.Group();
 const bounds=new T.Box3().setFromObject(near),center=bounds.getCenter(new T.Vector3());
 const geometry=new T.BoxGeometry(1,1,1),material=new T.MeshStandardMaterial({color:0x93897b,roughness:1}),mesh=new T.InstancedMesh(geometry,material,placements.length),o=new T.Object3D();
 placements.forEach((p,i)=>{const b=baked.definitions[p.objectId].bounds;const local=new T.Vector3(...b.min).add(new T.Vector3(...b.max)).multiplyScalar(.5*p.scale).applyAxisAngle(new T.Vector3(0,1,0),p.yaw);o.position.set(...p.position).add(local);o.rotation.set(0,p.yaw,0);o.scale.set(...b.max.map((v,j)=>Math.max(.1,(v-b.min[j])*p.scale)));o.updateMatrix();mesh.setMatrixAt(i,o.matrix)});mesh.instanceMatrix.needsUpdate=true;mesh.computeBoundingSphere();far.add(mesh);
 const lod=new T.LOD();lod.position.copy(center);near.position.copy(center).negate();far.position.copy(center).negate();lod.addLevel(near,0);lod.addLevel(far,85,.12);lod.addLevel(new T.Group(),155,.12);root.add(lod);
 }return root;
}
