// T05 continuous vertical velocity, gravity/buoyancy, same layer-1 seabed.
export function stepDive({y,velocity=0,terrainY,waterY,neckHeightM,dt,diving,swimming,alive=true,exhausted=false}){
 if(![terrainY,waterY,neckHeightM,dt,velocity].every(Number.isFinite)||dt<0||dt>1||neckHeightM<=0||
  (y!==null&&y!==undefined&&!Number.isFinite(y)))throw Error('invalid dive state');
 const surfaceY=waterY-neckHeightM+.12,floorY=terrainY+.15;
 let pos=Number.isFinite(y)?y:surfaceY,v=velocity;
 if(!swimming||!alive)return {y:pos,velocity:0,submerged:pos+neckHeightM<waterY};
 // Integrate at bounded substeps. Positive buoyancy cancels gravity at the
 // equilibrium face height; damping resists motion through water.
 const steps=Math.max(1,Math.ceil(dt*60)),h=dt/steps,g=9.81;
 for(let i=0;i<steps;i++){
  let buoyancy;
  if(exhausted||diving){const desired=exhausted?-.6:-1.5;buoyancy=g+7*(desired-v);}
  else buoyancy=g+15*(surfaceY-pos)-8*v;
  v=Math.max(-5,Math.min(3,v+(buoyancy-g)*h));pos+=v*h;
  if(pos<floorY){pos=floorY;v=Math.max(0,v);}
 }
 return {y:pos,velocity:v,submerged:pos+neckHeightM<waterY};
}
