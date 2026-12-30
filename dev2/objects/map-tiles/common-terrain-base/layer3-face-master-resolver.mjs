// Master-first layer-3 face resolver. No mutation or implicit placement.
import {resolveProvisionalFaceInstances} from './provisional-face-placement.mjs';
import {validateLayer3Placement} from '../layer3-placement-gate.mjs';
export function resolveLayer3FaceMasterInstances({instances,registry,motionRegistry=[],actionRegistry=[],production=false}){
 if(!Array.isArray(instances)||!Array.isArray(registry?.items))throw Error('invalid layer3 instances or object master');
 const faces=resolveProvisionalFaceInstances(instances,registry);
 return faces.map((face,i)=>{
  if(!face.placeable2D)return {...face,masterValidated:false};
  const input=instances[i];
  try{
   const gate=validateLayer3Placement({placement:{objectId:input.assetId,x:input.x,z:input.z,actionIds:input.actionIds},objectRegistry:registry.items,motionRegistry,actionRegistry,production});
   return {...face,masterValidated:true,actionIds:gate.actionIds,productionReady:gate.productionReady};
  }catch(error){return {...face,placeable2D:false,renderable:false,masterValidated:false,productionReady:false,reason:String(error.message)};}
 });
}
