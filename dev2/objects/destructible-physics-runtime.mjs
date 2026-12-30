// DEV2 reusable breakable-part simulation; no rendering dependency.
// Integrate with registered GLB part IDs and existing action collision pipeline.
export function createBreakableAssembly(definition, materials, gravity=9.81) {
 const parts=definition.parts.map(p=>{
  const material=materials[p.materialId];
  if(!material)throw Error('Unknown registered material: '+p.materialId);
  const massKg=p.volumeM3*material.densityKgM3;
  return {...p,massKg,health:p.health??massKg*material.healthPerKg,velocityY:0,offsetY:0,detached:false,resting:false};
 });
 return {id:definition.id,parts,gravity,broken:false};
}
export function strikeBreakable(assembly,hit) {
 const part=assembly.parts.find(p=>p.id===hit.partId);
 if(!part||part.resting)return {applied:false,reason:'unknown_or_resting'};
 const damage=Math.max(0,hit.damage??0),impulse=Math.max(0,hit.impulseNs??0);
 part.health=Math.max(0,part.health-damage);
 const fracture=part.health===0||impulse>=part.fractureImpulseNs;
 if(fracture){part.detached=true;part.velocityY=Math.max(part.velocityY,impulse/Math.max(.1,part.massKg)*.15);assembly.broken=true;}
 return {applied:true,fracture,health:part.health,detached:part.detached};
}
export function stepBreakable(assembly,dt,groundOffset=0) {
 if(!(dt>=0&&dt<=.1))throw Error('invalid physics step');
 for(const p of assembly.parts){
  if(!p.detached||p.resting)continue;
  p.velocityY-=assembly.gravity*dt;
  p.offsetY+=p.velocityY*dt;
  if(p.offsetY<=groundOffset){p.offsetY=groundOffset;p.velocityY=0;p.resting=true;}
 }
 return assembly;
}
export function breakableColliderEnabled(part){return !part.detached;}
