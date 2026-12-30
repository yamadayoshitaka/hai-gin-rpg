// Shared layer-3 registration gate. This validates references; it never creates a placement.
export function validateLayer3Placement({placement,objectRegistry,motionRegistry,actionRegistry,production=false}){
 if(!placement||typeof placement.objectId!=='string'||!placement.objectId)throw Error('layer3 objectId required');
 if(!Array.isArray(objectRegistry)||!Array.isArray(motionRegistry)||!Array.isArray(actionRegistry))throw Error('master registries required');
 const obj=objectRegistry.find(x=>x.id===placement.objectId);
 if(!obj)throw Error('unregistered layer3 object');
 if(production&&(obj.approved!==true||obj.active!==true))throw Error('layer3 object not approved');
 const actionIds=placement.actionIds??obj.actionIds??[];
 if(!Array.isArray(actionIds))throw Error('invalid action assignments');
 for(const id of actionIds){
  const action=actionRegistry.find(x=>x.id===id);
  if(!action)throw Error('unregistered action: '+id);
  if(!Array.isArray(action.motionIds)||action.motionIds.length===0)throw Error('action missing real motion assignment: '+id);
  for(const motionId of action.motionIds){
   const motion=motionRegistry.find(x=>x.id===motionId);
   if(!motion||typeof motion.glbPath!=='string'||!motion.glbPath.toLowerCase().endsWith('.glb')||motion.verified!==true)throw Error('unverified real motion GLB: '+motionId);
  }
 }
 if(obj.requiresMotion===true&&actionIds.length===0)throw Error('required layer3 motion not assigned');
 if(!Number.isFinite(placement.x)||!Number.isFinite(placement.z))throw Error('invalid layer3 coordinates');
 return {objectId:obj.id,actionIds:[...actionIds],productionReady:obj.approved===true&&obj.active===true};
}
