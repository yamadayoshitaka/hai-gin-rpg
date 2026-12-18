// CPU-side scheduling budget; GPU timings must be supplied by renderer.
export function createOptimizationFrameBudget({targetFps=60,maxWorkMs=3,maxStarts=4,maxUploadBytes=4194304,maxResidentBytes=Infinity}={}){
 if(!Number.isFinite(targetFps)||targetFps<=0||!Number.isFinite(maxWorkMs)||maxWorkMs<=0||!Number.isSafeInteger(maxStarts)||maxStarts<1||!Number.isSafeInteger(maxUploadBytes)||maxUploadBytes<1)throw new RangeError('Invalid frame budget');
 if(maxResidentBytes!==Infinity&&(!Number.isSafeInteger(maxResidentBytes)||maxResidentBytes<1))throw new RangeError('Invalid resident budget');
 const target=1000/targetFps;let ema=target,scale=1,starvedFrames=0;
 return Object.freeze({
 beginFrame({frameMs,cpuMs,gpuMs=0,residentBytes=0}){
  if(![frameMs,cpuMs,gpuMs].every(v=>Number.isFinite(v)&&v>=0))throw new RangeError('Invalid frame measurement');
  if(!Number.isSafeInteger(residentBytes)||residentBytes<0)throw new RangeError('Invalid resident estimate');
  ema=.85*ema+.15*frameMs;
  const pressure=Math.max(ema/target,cpuMs/target,gpuMs/target);
  scale=pressure>1.1?Math.max(.125,scale*.7):pressure<=1.02?Math.min(1,scale+.05):scale;
  const normalWorkMs=Math.max(0,Math.min(maxWorkMs*scale,target-Math.max(cpuMs,gpuMs)));starvedFrames=normalWorkMs<1?starvedFrames+1:0;const recovery=starvedFrames>=12;if(recovery)starvedFrames=0;const workMs=recovery?Math.max(normalWorkMs,Math.min(1,maxWorkMs)):normalWorkMs;
  let remainingMs=workMs,remainingStarts=recovery?1:workMs>0?Math.max(1,Math.floor(maxStarts*scale)):0,remainingBytes=Math.floor(maxUploadBytes*scale),remainingResidentBytes=Math.max(0,maxResidentBytes-residentBytes);
  return Object.freeze({
   reserve({estimatedMs=0,uploadBytes=0,residentIncreaseBytes=0}={}){
    if(!Number.isFinite(estimatedMs)||estimatedMs<0||!Number.isSafeInteger(uploadBytes)||uploadBytes<0||!Number.isSafeInteger(residentIncreaseBytes)||residentIncreaseBytes<0)throw new RangeError('Invalid work estimate');
    if(remainingStarts<=0||estimatedMs>remainingMs||uploadBytes>remainingBytes||residentIncreaseBytes>remainingResidentBytes)return false;
    remainingStarts--;remainingMs-=estimatedMs;remainingBytes-=uploadBytes;remainingResidentBytes-=residentIncreaseBytes;return true;
   },
   stats(){return {workMs,remainingMs,remainingStarts,remainingBytes,remainingResidentBytes,residentBytes,maxResidentBytes,scale,recovery,frameMsEMA:ema};}
  });
 }
 });
}
