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
 if(!Array.isArray(clips)||!Array.isArray(master?.actions))throw Error('action master or clips missing');
 const result={};
 const ids=[...new Set(Object.values(master?.policy?.locomotion||{}).filter(v=>typeof v==='string'&&master.actions.some(a=>a.id===v)))];
 for(const id of ids){
  const action=master.actions.find(a=>a.id===id);
  if(!action?.clipBinding)throw Error('missing action clip binding: '+id);
  const candidates=[overrides[id],action.clipBinding].filter(Boolean);
  result[id]=clips.find(c=>candidates.some(name=>c.name.toLowerCase()===name.toLowerCase()))||null;
 }
 return result;
}
// Keep transitions exclusive, smooth, and deterministic; no direct physics changes.
export function transitionLocomotion(previous,next,seconds=.18){
 if(previous===next)return next;
 if(previous){if(next)previous.fadeOut(seconds);else previous.stop();}
 if(next){next.reset();next.enabled=true;next.setEffectiveWeight(1);next.fadeIn(seconds).play();}
 return next;
}

// Only the master-selected action can animate; missing binding means no animation.
export function resolvedLocomotion(speed,master,bindings){
 const action=locomotionAction(speed,master);
 return {action,clip:bindings[action.id]||null};
}
