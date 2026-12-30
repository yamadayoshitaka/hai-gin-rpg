// Shared terrain-base contact mechanics. No independent per-sector gravity.
// Uses the same layer-1 triangle height and normal as the rendered 800-sector mesh.
export const WORLD_GRAVITY_MPS2=9.81;
// Provisional gameplay friction coefficients keyed by registered surface IDs.
// These are tuning values, not measured physical properties.
export const BASE_SURFACE_FRICTION=Object.freeze({
 ERD_SURFACE_SAND:.72,ERD_SURFACE_ROCK:.28,
 ERD_SURFACE_FOREST_FLOOR:.62,ERD_SURFACE_GRASSLAND:.55
});
export function baseSurfaceFriction(id){return BASE_SURFACE_FRICTION[id]??.55;}
export function terrainContact(layer,x,z,material={staticFriction:.8,dynamicFriction:.65}){
 const y=layer.height(x,z),n=layer.normalAt(x,z);
 if(!Number.isFinite(y)||n.length!==3||n.some(v=>!Number.isFinite(v)))throw Error('invalid base contact');
 const len=Math.hypot(...n),normal=n.map(v=>v/len);
 return {y,normal,material,slopeDeg:Math.acos(Math.max(-1,Math.min(1,normal[1])))*180/Math.PI};
}
export function projectToContactPlane(v,normal){
 const dot=v[0]*normal[0]+v[1]*normal[1]+v[2]*normal[2];
 return v.map((x,i)=>x-dot*normal[i]);
}
export function resolveBaseMotion({layer,x,z,targetX,targetZ,maxSlopeDeg=40,dt=1/60,friction=.65}){
 const contact=terrainContact(layer,x,z);
 const next=terrainContact(layer,targetX,targetZ);
 const dx=targetX-x,dz=targetZ-z;
 // Walkable slopes follow the surface tangent rather than horizontal tunneling.
 if(next.slopeDeg<=maxSlopeDeg)return {x:targetX,z:targetZ,contact:next,sliding:false};
 // Steep uphill is blocked. Downhill responds to tangential gravity.
 const dh=next.y-contact.y;
 if(dh>0)return {x,z,contact,sliding:false,blocked:true};
 const g=projectToContactPlane([0,-WORLD_GRAVITY_MPS2,0],contact.normal);
 const slideX=g[0]*dt*dt*.5*(1-friction),slideZ=g[2]*dt*dt*.5*(1-friction);
 return {x:x+slideX,z:z+slideZ,contact,sliding:true};
}

// Gravity projected onto the registered base face. Horizontal acceleration is
// bounded and frame-rate independent; no downhill movement on walkable ground.
export function slopeGravityStep({normal,dt,maxSlopeDeg=40,friction=.35,maxSpeed=4,velocityX=0,velocityZ=0}){
 if(!Array.isArray(normal)||normal.length!==3||normal.some(v=>!Number.isFinite(v))||dt<=0)return {dx:0,dz:0,velocityX:0,velocityZ:0,sliding:false};
 const length=Math.hypot(...normal);if(length<1e-8)return {dx:0,dz:0,velocityX:0,velocityZ:0,sliding:false};
 const n=normal.map(v=>v/length),slope=Math.acos(Math.max(-1,Math.min(1,n[1])))*180/Math.PI;
 if(slope<=maxSlopeDeg)return {dx:0,dz:0,velocityX:0,velocityZ:0,sliding:false};
 const a=projectToContactPlane([0,-WORLD_GRAVITY_MPS2,0],n),scale=Math.max(0,1-friction),h=Math.min(dt,1/20);
 const vx=velocityX+a[0]*scale*h,vz=velocityZ+a[2]*scale*h,speed=Math.hypot(vx,vz),limit=speed>maxSpeed?maxSpeed/speed:1;
 return {dx:vx*limit*h,dz:vz*limit*h,velocityX:vx*limit,velocityZ:vz*limit,sliding:true};
}

// Determine whether the feet have lost their base support at a cliff edge.
// A downward step greater than the step clearance is a fall, not a walkable ramp.
export function baseSupportTransition({feetY,supportY,stepM=.35,epsilon=.12}){
 if(!Number.isFinite(feetY)||!Number.isFinite(supportY))return {airborne:false,dropM:0};
 const dropM=Math.max(0,feetY-supportY);
 return {airborne:dropM>Math.max(stepM,epsilon),dropM};
}

// Retain tangential velocity across a cliff edge, damp only while airborne.
export function carrySlideMomentum({velocityX=0,velocityZ=0,dt=1/60,airborne=false,swimming=false,drag=.12}){
 if(swimming||!airborne)return {dx:0,dz:0,velocityX:0,velocityZ:0};
 const h=Math.max(0,Math.min(dt,.05)),attenuation=Math.exp(-Math.max(0,drag)*h);
 const vx=velocityX*attenuation,vz=velocityZ*attenuation;
 return {dx:vx*h,dz:vz*h,velocityX:vx,velocityZ:vz};
}

// Classify landing stability from the registered layer-1 surface normal and impact speed.
export function classifySlopeLanding({normal,impactSpeed=0,friction=.55}){
 if(!Array.isArray(normal)||normal.length!==3||!normal.every(Number.isFinite)||!Number.isFinite(impactSpeed)||!Number.isFinite(friction))throw Error('invalid landing contact');
 const magnitude=Math.hypot(...normal);if(magnitude<1e-8)throw Error('zero landing normal');
 const slopeDeg=Math.acos(Math.max(-1,Math.min(1,normal[1]/magnitude)))*180/Math.PI;
 const severity=slopeDeg+Math.max(0,impactSpeed-3)*1.5+(0.55-Math.max(0,Math.min(1,friction)))*12;
 const state=severity>55?'tumble':severity>40?'slide':severity>25?'stagger':'land';
 return {state,slopeDeg,severity,impactSpeed};
}
