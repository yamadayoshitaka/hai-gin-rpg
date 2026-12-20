// One speed and gait contract for the analogue stick, physics and animation.
export const RUN_THRESHOLD=3.65;
export const MAX_RUN_SPEED=4.8;
export function movementVector(dx,dz,yaw,{crouching=false,tileSize=5,dt=0}={}){
 if(![dx,dz,yaw,tileSize,dt].every(Number.isFinite)||tileSize<=0||dt<0)return {a:0,b:0,magnitude:0,speed:0};
 const length=Math.hypot(dx,dz),magnitude=Math.min(1,length);
 if(magnitude<=.08)return {a:0,b:0,magnitude:0,speed:0};
 const n=Math.max(1,length);
 const v=(crouching?1.64:2.2+(MAX_RUN_SPEED-2.2)*magnitude*magnitude)/tileSize*dt;
 return {a:(dx*Math.cos(yaw)+dz*Math.sin(yaw))/n*v,b:(-dx*Math.sin(yaw)+dz*Math.cos(yaw))/n*v,magnitude,speed:v*tileSize*magnitude/Math.max(dt,.0001)};
}
export function movementGait(speed,{crouching=false,combat=false}={}){
 const moving=speed>.012;
 if(crouching&&!combat)return moving?'crouch_walk':'crouch_idle';
 if(combat)return moving?'combat_walk':'combat_idle';
 return !moving?'idle':speed>RUN_THRESHOLD?'run':'walk';
}
