// Explicit ownership: never dispose shared registry GLB geometry or textures.
export function createSectorRenderResources(){
 const owned=new Set();let disposed=false;
 return {
  own(resource){if(disposed)throw Error('resources closed');if(!resource||typeof resource.dispose!=='function')throw Error('invalid resource');owned.add(resource);return resource;},
  dispose(){if(disposed)return;disposed=true;for(const r of owned)r.dispose();owned.clear();},
  size:()=>owned.size
 };
}
export async function prepareSectorRender(data,{buildGroup,signal}){
 if(data.collisionReady!==true)throw Error('collision not ready');
 const resources=createSectorRenderResources();
 let group;
 try{
  signal?.throwIfAborted();
  group=await buildGroup(data,{resources,signal});
  signal?.throwIfAborted();
  if(!group?.isObject3D)throw Error('invalid render group');
  return {...data,renderGroup:group,renderResources:resources};
 }catch(error){group?.removeFromParent?.();resources.dispose();throw error;}
}
export function disposeSectorRender(data){
 data?.renderGroup?.removeFromParent?.();
 data?.renderResources?.dispose();
}
