export function resolveLayer3FaceMasterInstances({registry,instances=[],motionRegistry=[],actionRegistry=[]}={}){
 const items=new Map((registry?.items||[]).map(x=>[x.id,x]));const motions=new Map(motionRegistry.map(x=>[x.id,x]));const actions=new Map(actionRegistry.map(x=>[x.id,x]));
 return instances.map(instance=>{
  const item=items.get(instance.assetId);let motionReady=!item?.requiresMotion;
  if(item?.requiresMotion)motionReady=(instance.actionIds||[]).some(id=>(actions.get(id)?.motionIds||[]).some(mid=>{const m=motions.get(mid);return m?.verified===true&&!!m.glbPath}));
  const masterValidated=!!item?.placementReady&&motionReady;
  const placeable2D=masterValidated&&(item.approved===true||item.temporaryApproval===true);
  const renderable=placeable2D&&item.approved===true&&item.active===true;
  return {...instance,masterValidated,placeable2D,renderable,approval:renderable?'approved':'provisional'};
 });
}
