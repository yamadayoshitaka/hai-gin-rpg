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

// Action selection reads the shared master; animation and physics remain separate.
export function locomotionAction(speed,master){
 if(!Number.isFinite(speed)||speed<0)throw Error('invalid locomotion speed');
 const p=master?.policy?.locomotion;
 if(!p)throw Error('locomotion action policy missing');
 const id=speed< p.walkThresholdMps?p.idleAction:p.runEnabled&&speed>=p.runThresholdMps?p.runAction:p.walkAction;
 const action=master.actions?.find(a=>a.id===id);
 if(!action||!action.clipBinding)throw Error('locomotion action missing: '+id);
 return action;
}

// Resolve a character's actual GLB clip names without changing the shared action IDs.
export function bindLocomotionClips(clips,master,overrides={}){
 const result={};
 for(const id of ['idle','walk','run']){
  const action=master?.actions?.find(a=>a.id===id);
  if(!action?.clipBinding)throw Error('missing action clip binding: '+id);
  const candidates=[overrides[id],action.clipBinding,id].filter(Boolean);
  const aliases=id==='idle'?/idle|stand|待機|静止/i:id==='walk'?/walk|locomotion|歩行|移動/i:/run|sprint|走行|走る/i;
  result[id]=clips.find(c=>candidates.some(name=>c.name.toLowerCase()===name.toLowerCase()))||clips.find(c=>aliases.test(c.name))||null;
 }
 return result;
}
// Keep transitions exclusive, smooth, and deterministic; no direct physics changes.
export function transitionLocomotion(previous,next,seconds=.18){
 if(previous===next)return next;
 if(previous)previous.fadeOut(seconds);
 if(next){next.reset();next.enabled=true;next.setEffectiveWeight(1);next.fadeIn(seconds).play();}
 return next;
}
