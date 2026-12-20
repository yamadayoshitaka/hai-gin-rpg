export const GRAVITY=9.81;
export function launchRecovery(position,direction,{speed=3,vertical=6}={}){
 const n=Math.hypot(direction.x,direction.z)||1;
 return {position:{...position},velocity:{x:direction.x/n*speed,y:vertical,z:direction.z/n*speed},phase:'airborne',elapsed:0,landing:null};
}
// sweep(from,to) returns null or {position,normal:{x,y,z}}.
// Adapter must sweep the actor volume against existing world colliders.
export function stepRecovery(state,dt,sweep){
 if(state.phase!=='airborne')return state;
 if(!Number.isFinite(dt)||dt<0||typeof sweep!=='function')throw new TypeError('Invalid physics step');
 let remaining=Math.min(dt,.25);
 while(remaining>1e-8&&state.phase==='airborne'){
  const h=Math.min(remaining,1/120),p=state.position,v=state.velocity;
  const next={x:p.x+v.x*h,y:p.y+v.y*h-GRAVITY*h*h/2,z:p.z+v.z*h};
  v.y-=GRAVITY*h;
  const hit=sweep(p,next);
  if(hit){
   state.position={...hit.position};
   const n=hit.normal,d=v.x*n.x+v.y*n.y+v.z*n.z;
   if(d<0){
    if(n.y>.6&&v.y<=0){
     state.landing={speed:-d,normal:{...n}};
     state.velocity={x:0,y:0,z:0};state.phase='down';
    }else{
     v.x-=d*n.x;v.y-=d*n.y;v.z-=d*n.z;
    }
   }
  }else state.position=next;
  state.elapsed+=h;remaining-=h;
 }
 return state;
}
