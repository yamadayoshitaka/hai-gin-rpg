// Outdoor movement profile from swordsman-arena-v64.js, unlocked 1:1.
export function explorationGait(magnitude,crouching,sprint=false){
 const m=Math.max(0,Math.min(1,magnitude));
 if(m<=.12)return {name:crouching?'crouch_idle':'idle',speed:0};
 if(crouching)return {name:'crouch_walk',speed:2.65*m};
 const walk=m<.62;return {name:walk?'walk':'run',speed:(walk?2.65:sprint?7:5.6)*m};
}
export function smoothMoveSpeed(current,target,dt){return target<=0?0:current+(target-current)*(1-Math.exp(-Math.max(0,dt)*30));}
