// Reusable low-cost locomotion helpers for map traversal test avatars.
export function movementHeading(dx,dz,previous=0){
 if(![dx,dz,previous].every(Number.isFinite))throw Error('invalid movement');
 if(Math.hypot(dx,dz)<.001)return previous;
 return Math.atan2(dx,dz);
}
export function gaitPose(elapsed,speed){
 if(!Number.isFinite(elapsed)||!Number.isFinite(speed))throw Error('invalid gait');
 const amplitude=Math.min(.55,Math.max(0,speed)*.15),phase=elapsed*8;
 return {leftLeg:Math.sin(phase)*amplitude,rightLeg:-Math.sin(phase)*amplitude,
  leftArm:-Math.sin(phase)*amplitude*.7,rightArm:Math.sin(phase)*amplitude*.7,
  bob:Math.abs(Math.sin(phase))*amplitude*.045};
}
