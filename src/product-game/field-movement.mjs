// One speed and gait contract for the analogue stick, physics and animation.
export const RUN_THRESHOLD=3.65;
export const MAX_RUN_SPEED=4.8;
export function movementVector(dx,dz,yaw,{crouching=false,dashing=false,tileSize=5,dt=0}={}){
 if(![dx,dz,yaw,tileSize,dt].every(Number.isFinite)||tileSize<=0||dt<0)return {a:0,b:0,magnitude:0,speed:0};
 const length=Math.hypot(dx,dz),magnitude=Math.min(1,length);
 if(magnitude<=.08)return {a:0,b:0,magnitude:0,speed:0};
 const n=Math.max(1,length);
 const v=(crouching?1.64:(dashing?7.2:2.2+(MAX_RUN_SPEED-2.2)*magnitude*magnitude))/tileSize*dt;
 return {a:(dx*Math.cos(yaw)+dz*Math.sin(yaw))/n*v,b:(-dx*Math.sin(yaw)+dz*Math.cos(yaw))/n*v,magnitude,speed:v*tileSize*magnitude/Math.max(dt,.0001)};
}
export function movementGait(speed,{crouching=false,combat=false}={}){
 const moving=speed>.012;
 if(crouching&&!combat)return moving?'crouch_walk':'crouch_idle';
 if(combat)return moving?'combat_walk':'combat_idle';
 return !moving?'idle':speed>RUN_THRESHOLD?'run':'walk';
}

// Combat-relative movement: forward approaches the target, lateral preserves depth.
export function combatStepVector(kind,player,target){
 if(!['dash','backstep','sidestep-left','sidestep-right'].includes(kind)||![player?.x,player?.z,target?.x,target?.z].every(Number.isFinite))return null;
 const dx=target.x-player.x,dz=target.z-player.z,d=Math.hypot(dx,dz);if(d<.001)return null;
 const x=dx/d,z=dz/d;
 if(kind==='dash')return {x,z,distance:Math.max(0,Math.min(2.4,d-1.45)),duration:.32};
 if(kind==='backstep')return {x:-x,z:-z,distance:1.8,duration:.32};
 const sign=kind==='sidestep-left'?1:-1;return {x:-z*sign,z:x*sign,distance:1.6,duration:.30};
}

// Resolve a combat step incrementally through the caller's shared collision predicate.
export function sweepCombatStep(origin,step,canStand){
 if(!step||typeof canStand!=='function'||![origin?.x,origin?.z,step.x,step.z,step.distance].every(Number.isFinite)||step.distance<0||step.distance>3)return null;
 const count=Math.max(1,Math.ceil(step.distance/.1));let result={x:origin.x,z:origin.z,distance:0};
 for(let i=1;i<=count;i++){const distance=step.distance*i/count,x=origin.x+step.x*distance,z=origin.z+step.z*distance;if(!canStand(x,z,result.x,result.z))break;result={x,z,distance};}
 return result;
}
