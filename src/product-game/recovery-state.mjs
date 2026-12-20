import {launchRecovery,stepRecovery} from './recovery-physics.mjs';
const directions=new Set(['front','back','left','right']);
export function beginRecovery(position,direction,{orientation='back',launch=true,speed=3,vertical=6}={}){
 const side=directions.has(orientation)?orientation:'back';
 return {physics:launch?launchRecovery(position,direction,{speed,vertical}):null,phase:launch?'airborne':'falling',orientation:side,elapsed:0,clip:launch?(speed>0?'knockup_diagonal':'knockup_vertical'):'down_'+side};
}
export function updateRecovery(s,dt,sweep){
 if(!Number.isFinite(dt)||dt<0)throw new TypeError('Invalid delta');
 if(s.phase==='airborne'){
  stepRecovery(s.physics,dt,sweep);
  if(s.physics.phase==='down'){s.phase='falling';s.elapsed=0;s.clip='down_'+s.orientation;}
  return s;
 }
 s.elapsed+=dt;
 const transitions={falling:[.75,'down','idle_down_'+s.orientation],down:[2.5,'getting-up','getup_'+s.orientation],'getting-up':[1.4,'returning','recover_guard'],returning:[.5,'ready',null]};
 let t=transitions[s.phase];
 while(t&&s.elapsed>=t[0]){s.elapsed-=t[0];s.phase=t[1];s.clip=t[2];t=transitions[s.phase];}
 return s;
}
export const recoveryBlocksAttack=s=>!!s&&s.phase!=='ready';
