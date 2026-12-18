// Keep legacy visibility authoritative. The renderer may apply this plan only
// after GPU preparation, and must restore legacy drawing before eviction.
export function planPreparedBuildingVisibility(entries,fallbacks,isReady){
 const claimed=new Set(),batches=[],covered=new Set();
 for(const [key,mesh] of entries){
  if(!isReady(mesh))continue;
  const active=[];
  for(const id of mesh.userData.placementIds??[]){
   const fallback=fallbacks.get(id);
   if(!fallback?.visible||claimed.has(id)||fallback.userData.fallbackLOD!==mesh.userData.fallbackLOD||!mesh.userData.placementIndex?.has(id))continue;
   active.push(id);claimed.add(id);covered.add(id);
  }
  batches.push({key,mesh,active});
 }
 return {batches,covered};
}
