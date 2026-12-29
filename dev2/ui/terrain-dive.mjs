// T05 buoyancy controller. The layer-1 terrain is the only seabed authority.
export function stepDive({y,terrainY,waterY,neckHeightM,dt,diving,swimming,alive=true,exhausted=false}){
 if(![terrainY,waterY,neckHeightM,dt].every(Number.isFinite)||dt<0||dt>1||neckHeightM<=0)throw Error('invalid dive state');
 const surfaceY=waterY-neckHeightM+0.12;
 if(!swimming)return {y:Number.isFinite(y)?y:surfaceY,submerged:false};
 if(!alive){const stoppedY=Number.isFinite(y)?y:surfaceY;return {y:stoppedY,submerged:stoppedY+neckHeightM<waterY-0.20};}
 const floorY=terrainY+0.15;
 const initialY=Number.isFinite(y)?y:surfaceY;
 // Exhaustion removes active flotation: the avatar sinks until supported by seabed.
 // Otherwise diving descends and passive buoyancy returns the avatar to the surface.
 const next=exhausted?initialY-0.6*dt:diving?initialY-1.5*dt:initialY+0.9*dt;
 const result=Math.max(floorY,Math.min(surfaceY,next));
 return {y:result,submerged:result+neckHeightM<waterY-0.20};
}
