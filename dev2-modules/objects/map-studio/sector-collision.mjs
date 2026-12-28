import * as THREE from 'three';
export function collectMeshObstacles(root){
 root.updateWorldMatrix(true,true);
 const result=[];
 root.traverse(mesh=>{
  if(!mesh.isMesh)return;
  const b=new THREE.Box3().setFromObject(mesh);
  if(b.isEmpty())return;
  result.push({minX:b.min.x,maxX:b.max.x,minY:b.min.y,maxY:b.max.y,minZ:b.min.z,maxZ:b.max.z,walkSurface:/floor|tread|step|landing|床|踏板|踊り場/i.test(mesh.name)&&b.max.y-b.min.y<=.4});
 });
 return result;
}
export async function prepareSectorCollision(data,loadRegistered,{signal}={}){
 const obstacles=[];
 for(const p of data.compiled.instances){
  signal?.throwIfAborted();
  if(p.compiledSurface||p.placementType==='map_tile'||p.collision?.type==='none')continue;
  const gltf=await loadRegistered(p.assetId,data.compiled);
  const obj=gltf.scene.clone(true);
  obj.position.set(...p.position);obj.rotation.set(0,0,0);
  if(Number.isInteger(p.widthCells)&&Number.isInteger(p.depthCells)&&(p.widthCells>1||p.depthCells>1)){
   const size=new THREE.Box3().setFromObject(obj).getSize(new THREE.Vector3());
   if(size.x>.001&&size.z>.001){obj.scale.x*=p.widthCells*data.map.cellSizeM/size.x;obj.scale.z*=p.depthCells*data.map.cellSizeM/size.z;}
  }
  if(Array.isArray(p.scale))obj.scale.multiply(new THREE.Vector3(...p.scale));
  obj.rotation.set(p.rotationX||0,p.rotationY||0,p.rotationZ||0);
  if(p.assemblyParts?.length)throw Error('assembly collision requires registered child resolver: '+p.assetId);
  obstacles.push(...collectMeshObstacles(obj));
 }
 signal?.throwIfAborted();
 return {...data,obstacles,collisionReady:true};
}
