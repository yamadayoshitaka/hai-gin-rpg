// Scene adapter: retain one renderer/avatar/camera and swap prepared sector groups.
export function createSectorSceneAdapter({scene,camera,avatar,controls,onLod=()=>{}}){
 let active=null;
 function activate({next,data,lod,previous}){
  const group=data?.renderGroup;
  if(!group?.isObject3D||data.collisionReady!==true)throw Error('sector render not ready');
  const dx=previous?next.worldX-next.x-(previous.worldX-previous.x):0;
  const dz=previous?next.worldZ-next.z-(previous.worldZ-previous.z):0;
  // Preserve orientation, relative camera position and avatar animation state.
  if(active!==group){scene.add(group);if(active)scene.remove(active);active=group;}
  if(previous){
   camera.position.x-=dx;camera.position.z-=dz;
   if(controls?.target){controls.target.x-=dx;controls.target.z-=dz;}
   avatar.position.x=next.x;avatar.position.z=next.z;
  }
  onLod(lod,next);
 }
 return {activate,detach(){if(active)scene.remove(active);active=null;}};
}
