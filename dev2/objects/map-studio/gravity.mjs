// Fixed-bound lightweight vertical physics for terrain traversal.
// Caller owns horizontal collision; groundAt provides authoritative floor.
export const GRAVITY_MPS2=9.81;
export function advanceVertical(body,ground,dt,{gravity=GRAVITY_MPS2,terminalSpeed=35}={}){
 if(!body||![body.y,body.vy??0,dt,gravity,terminalSpeed].every(Number.isFinite)||dt<0||dt>.1||gravity<0||terminalSpeed<=0)throw Error('invalid gravity step');
 const velocity=Math.max(-terminalSpeed,(body.vy??0)-gravity*dt);
 const nextY=body.y+velocity*dt;
 if(ground!==null&&Number.isFinite(ground)&&nextY<=ground){
  return {...body,y:ground,vy:0,grounded:true,landed:!body.grounded&&velocity<0};
 }
 return {...body,y:nextY,vy:velocity,grounded:false,landed:false};
}
export function canStepDown(previousHeight,nextHeight,maxDrop=.35){
 if(![previousHeight,nextHeight,maxDrop].every(Number.isFinite)||maxDrop<0)throw Error('invalid step heights');
 return nextHeight>=previousHeight-maxDrop;
}
