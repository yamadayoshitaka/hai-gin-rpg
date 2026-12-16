import fs from 'node:fs';
import {ACTIONS,originalActionDuration,sampleOriginal,AGING} from '../../src/original-body-motion-v2.mjs';
import {COMBAT,REGENT_COMBAT,JOB_COMBAT,sampleCombat} from '../../src/job-combat-motion-v5.mjs';
import {JOB_CATALOG} from '../../src/job-catalog.js';
import {gaitTargets,STYLES} from '../../src/body-motion-refinement-v4.mjs';
const out=process.argv[2]||'quality-out/action';fs.mkdirSync(out,{recursive:true});
const flatten=(v,p='',o={})=>{if(typeof v==='number'){if(!Number.isFinite(v))throw Error('Nonfinite '+p);o[p]=v;}else if(typeof v==='boolean'||typeof v==='string')o[p]=v;else if(v&&typeof v==='object')for(const [k,x] of Object.entries(v))flatten(x,p?p+'.'+k:k,o);return o};
function error(a,b,t,c){let max=0;for(const [k,v] of Object.entries(c)){if(k==='u')continue;if(typeof v==='number'){const x=a[k],y=b[k];if(!Number.isFinite(x)||!Number.isFinite(y))throw Error('Channel '+k);max=Math.max(max,Math.abs(v-(x+(y-x)*t)));}else if(v!==(t<1?a[k]:b[k]))return Infinity;}return max;}
function sample(id,duration,fn,loop=false){
 const n=Math.max(2,Math.ceil(duration*120)),frames=Array.from({length:n+1},(_,i)=>flatten(fn(duration*i/n)));
 // Every frame is measured at 120 Hz. Search progressively smaller error budgets;
 // preserve categorical/contact changes by keeping the surrounding samples.
 const trials=[];let best=null;
 for(const tolerance of [.02,.01,.005,.0025,.001]){
   const keep=new Set([0,n]);function split(l,r){if(r-l<2)return;let worst=0,at=-1;for(let i=l+1;i<r;i++){const e=error(frames[l],frames[r],(i-l)/(r-l),frames[i]);if(e>worst){worst=e;at=i;}}if(worst>tolerance){keep.add(at);split(l,at);split(at,r);}}
   split(0,n);const inds=[...keep].sort((a,b)=>a-b);let measured=0;
   for(let k=1;k<inds.length;k++)for(let i=inds[k-1]+1;i<inds[k];i++)measured=Math.max(measured,error(frames[inds[k-1]],frames[inds[k]],(i-inds[k-1])/(inds[k]-inds[k-1]),frames[i]));
   trials.push({tolerance,keys:inds.length,maxError:measured});if(measured<=.005&&(!best||inds.length<best.inds.length))best={inds,measured,tolerance};
 }
 if(!best)throw Error('Motion parity failed '+id);
 return {id,duration,loop,referenceHz:120,frames:n+1,keys:best.inds.map(i=>({t:i*duration/n,pose:frames[i]})),maxError:best.measured,trials};
}
const basic=[],combat=[],gait=[],blocked=[];
const audit={clips:0,keys:0,poses:0,maxBladeNormError:0,maxMirrorError:0,failures:[]};
for(const [job,ids] of Object.entries(JOB_COMBAT))for(const id of ids){
 const clip=(job==='regent'?REGENT_COMBAT[id]:null)||COMBAT[id];if(!clip)continue;
 audit.clips++;audit.keys+=clip.keys.length;
 for(let i=1;i<clip.keys.length;i++)if(!(clip.keys[i].t>clip.keys[i-1].t))audit.failures.push({job,id,reason:'non-increasing key times'});
 for(let i=0;i<=120;i++){
  const t=clip.duration*i/120,r=sampleCombat(id,t,{job,hand:'r'}),l=sampleCombat(id,t,{job,hand:'l'});audit.poses+=2;
  flatten(r);flatten(l);
  if(clip.sword){
   const q=sampleCombat(id,t,{job,hand:'r',weaponLength:.7,gripSpacing:.12,twoHanded:true});
   const distance=(a,b)=>Math.hypot(...a.map((v,j)=>v-b[j]));
   const left=sampleCombat(id,t,{job,hand:'l',weaponLength:.7,gripSpacing:.12,twoHanded:true});
   flatten(q);flatten(left);
   if(q.secondaryGrip&&distance(q.off,q.secondaryGrip)>1e-6)audit.failures.push({job,id,t,reason:'off-hand grip mismatch'});
   for(const k of ['weaponGrip','weaponTip','secondaryGrip','off'])if(q[k]&&left[k])for(let j=0;j<3;j++)audit.maxMirrorError=Math.max(audit.maxMirrorError,Math.abs(q[k][j]-(j===0?-left[k][j]:left[k][j])));
   if(!q.weaponGrip||!q.weaponTip||!q.secondaryGrip||Math.abs(distance(q.weaponGrip,q.weaponTip)-.7)>1e-6||Math.abs(distance(q.weaponGrip,q.secondaryGrip)-.12)>1e-6)audit.failures.push({job,id,t,reason:'equipment grip geometry mismatch'});
  }
  if(clip.sword)audit.maxBladeNormError=Math.max(audit.maxBladeNormError,Math.abs(Math.hypot(...r.blade)-1),Math.abs(Math.hypot(...l.blade)-1));
  for(const k of ['hand','off','blade','shift'])for(let j=0;j<r[k].length;j++)audit.maxMirrorError=Math.max(audit.maxMirrorError,Math.abs(r[k][j]-(j===0?-l[k][j]:l[k][j])));
 }
}
if(audit.maxBladeNormError>1e-6||audit.maxMirrorError>1e-6)audit.failures.push({reason:'weapon norm or handedness mismatch'});
fs.writeFileSync(out+'/motion-audit.json',JSON.stringify(audit,null,2));
if(audit.failures.length)throw Error('Motion audit failed: '+JSON.stringify(audit.failures));
for(const id of Object.keys(ACTIONS)){const d=originalActionDuration(id);if(!d){blocked.push({id,reason:'no original duration'});continue;}for(const age of Object.keys(AGING))basic.push(sample(id+':'+age,d,t=>sampleOriginal(id,t,{age,side:'both'}),['walk','run','idle'].includes(id)));}
for(const [job,ids] of Object.entries(JOB_COMBAT))for(const id of ids){const c=(job==='regent'?REGENT_COMBAT[id]:null)||COMBAT[id];if(!c){blocked.push({job,id,reason:'missing combat clip'});continue;}for(const hand of ['l','r'])combat.push({...sample(job+':'+id+':'+hand,c.duration,t=>sampleCombat(id,t,{job,hand})),job,action:id,hand,chant:c.chant||'',reading:c.reading||''});}
for(const a of ['walk','run'])for(const style of Object.keys(STYLES))for(const combat of [false,true])gait.push(sample(a+':'+style+':'+combat,1,t=>gaitTargets(a,t,{style,combat}),true));
const coverage=Object.entries(JOB_CATALOG).map(([id,j])=>({id,name:j.name,motionSet:j.motionSet,combat:JOB_COMBAT[id]?.length||0,explicitCombat:!!JOB_COMBAT[id]}));
for(const [name,rows] of Object.entries({basic,combat,gait}))fs.writeFileSync(out+'/'+name+'.json',JSON.stringify(rows));
fs.writeFileSync(out+'/report.json',JSON.stringify({basic:basic.length,combat:combat.length,gait:gait.length,coverage,blocked,method:'adaptive resampling of authored curves; not new mocap or artistic approval',runtimeAdopted:false},null,2));console.log('ACTION',basic.length,combat.length,gait.length,'blocked',blocked.length);
if(blocked.length)process.exitCode=1;
