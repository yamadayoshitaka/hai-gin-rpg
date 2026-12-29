// DEV2 r26 — one coordinate contract. World (x,z): east/south; +Y up.
// Bearing is clockwise from north. Canvas Y grows down, Three.js rotationY
// instead follows the right-hand rule. Never read the model's Euler angle as a bearing.
export const WALK_BUILD='third-person-coordinate-r26';
export const WORLD=Object.freeze({columns:40,rows:20,sectorSize:256});
export const TAU=Math.PI*2;
export const EPS=1e-9;
export const clamp=(v,min,max)=>Math.max(min,Math.min(max,v));
export const normalizeBearing=h=>((h%TAU)+TAU)%TAU;
export function bearingOf(dx,dz){
  return Math.hypot(dx,dz)>EPS?normalizeBearing(Math.atan2(dx,-dz)):null;
}
export function basis(h){
  return {forward:{x:Math.sin(h),z:-Math.cos(h)},right:{x:Math.cos(h),z:Math.sin(h)}};
}
export function worldFromInput(forward,right,h){
  const b=basis(h);
  return {x:b.forward.x*forward+b.right.x*right,z:b.forward.z*forward+b.right.z*right};
}
// Inputs: DOM stick dy is down; keyboard forward is positive. Normalize after
// summing so diagonal or mixed keyboard+stick never exceeds full speed.
export function inputVector(stickX,stickY,keyForward=0,keyRight=0,deadZone=.08){
  const forward=keyForward-stickY,right=keyRight+stickX,len=Math.hypot(forward,right);
  if (!Number.isFinite(len)||len<=EPS||len<=deadZone) return {forward:0,right:0,magnitude:0};
  const magnitude=Math.min(1,len);
  return {forward:forward/len*magnitude,right:right/len*magnitude,magnitude};
}
export function stepPosition({x,z,heading},input,viewHeading,speed,dt,bounds){
  const d=worldFromInput(input.forward,input.right,viewHeading);
  const nextX=clamp(x+d.x*speed*dt,bounds.minX,bounds.maxX);
  const nextZ=clamp(z+d.z*speed*dt,bounds.minZ,bounds.maxZ);
  const dx=nextX-x,dz=nextZ-z;
  const movementHeading=bearingOf(dx,dz);
  return {x:nextX,z:nextZ,dx,dz,heading:movementHeading??heading,moving:movementHeading!==null};
}
export function modelRotationY(heading,localForwardHeadingDeg){
  if(!Number.isFinite(localForwardHeadingDeg))throw Error('GLB local forward heading missing');
  return localForwardHeadingDeg*Math.PI/180-heading;
}
// Output is camera position and look target. Same horizontal basis, irrespective
// of model presence, orbit pitch, zoom or radar mode.
export function cameraPose(x,z,ground,heading,distance,pitch){
  const {forward}=basis(heading);
  return {
    position:{x:x-forward.x*distance,y:ground+3.4,z:z-forward.z*distance},
    target:{x:x+forward.x*2,y:ground+1.5+Math.tan(pitch)*7,z:z+forward.z*2}
  };
}
export const FAR='far',NEAR='near';
export const radarHeading=(mode,viewHeading)=>mode===FAR?0:viewHeading;
export function radarVector(dx,dz,h){
  const {forward,right}=basis(h);
  return {x:dx*right.x+dz*right.z,y:-(dx*forward.x+dz*forward.z)};
}
export function radarPoint(x,z,centerX,centerZ,scale,w,h,heading){
  const p=radarVector(x-centerX,z-centerZ,heading);
  return {x:w/2+p.x*scale,y:h/2+p.y*scale};
}
export function radarArrowAngle(heading,displayHeading){
  return normalizeBearing(heading-displayHeading);
}
export function sectorAt(x,z,world=WORLD){
  return [clamp(Math.floor(x/world.sectorSize),0,world.columns-1),clamp(Math.floor(z/world.sectorSize),0,world.rows-1)];
}
export function sectorCenter(sx,sz,world=WORLD){
  return {x:(sx+.5)*world.sectorSize,z:(sz+.5)*world.sectorSize};
}
export const bearingLabel=h=>['北','北東','東','南東','南','南西','西','北西'][Math.round(normalizeBearing(h)/(Math.PI/4))%8];
// Keep action/avatar selections. Retire old direction/offset overrides on every
// storage access so outdated tabs cannot reintroduce mirrored logical axes.
export function retireLegacyMovementOverrides(storage){
  try {
    storage.removeItem('sr-commander-movement-test');
    storage.setItem('sr-commander-movement-schema','4');
  } catch { /* storage may be unavailable; coordinates never depend on it */ }
}
