// Shared terrain-base contact mechanics. No independent per-sector gravity.
// Uses the same layer-1 triangle height and normal as the rendered 800-sector mesh.
export const WORLD_GRAVITY_MPS2=9.81;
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
