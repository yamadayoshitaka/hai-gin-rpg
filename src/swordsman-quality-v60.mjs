export const ATTACKS=Object.freeze(['slash_down','slash_diag','slash_horizontal','thrust','double_slash','rising_cut','step_slash','low_cut','jump_slash','riposte','reverse_cut']);
export const EXTRA_ATTACKS=['dash_slash','circle_slash','triple_slash','guard_counter','low_cut_true','low_sweep','high_quick','high_heavy','pursuit_stab'];
export function engagement(distance){const run=Math.max(0,distance-1.25);return {run,seconds:run>0.06?Math.max(.35,run/2.5):0};}
export function movingTarget(mode,time,distance){const t=Math.max(0,time);return [mode==='move'?.22*Math.sin(t*2.7):mode==='evade'?.44*Math.sin(t*3.3):0,distance+(mode==='move'?.12*Math.sin(t*1.7):mode==='evade'?.14*(1-Math.cos(t*3)):mode==='counter'?-.25*Math.sin(Math.min(t,1.2)*Math.PI/1.2):0)];}
export const DEFAULTS=Object.freeze({advance:.1337879428500048,reach:.07387288851959965,aim:.9455814307919923});
const clamp=(x,a=0,b=1)=>Math.max(a,Math.min(b,x));
const ease=x=>{x=clamp(x);return x*x*(3-2*x)};
export function travel(u,kind,advance=DEFAULTS.advance){if(kind==='jump_slash'||kind==='pursuit_stab')return advance*ease((u-.18)/.48)*(1-ease((u-.76)/.24));return advance*ease((u-.12)/.39)*(1-ease((u-.68)/.32))}
export function footReturn(u){return ease((u-.72)/.28)}
export function attackWindow(id,u){return id==='pursuit_stab'?u>=.58&&u<=.78:id==='triple_slash'?(u>.23&&u<.34||u>.42&&u<.54||u>.71&&u<.83):id==='double_slash'?(u>.26&&u<.43||u>.58&&u<.78):id==='riposte'?u>.58&&u<.78:u>.40&&u<.68}
export function segmentDistance(a,b,p){const d=b.map((x,i)=>x-a[i]),v=p.map((x,i)=>x-a[i]),t=clamp(v.reduce((s,x,i)=>s+x*d[i],0)/Math.max(1e-12,d.reduce((s,x)=>s+x*x,0)));return Math.hypot(...v.map((x,i)=>x-t*d[i]))}
export function bladeCapsuleDistance(a,b,center,half=.26){let d=Infinity;for(let i=0;i<=12;i++)d=Math.min(d,segmentDistance(a,b,[center[0],center[1]+half*(i/6-1),center[2]]));return d}
export function candidate(i){const frac=x=>x-Math.floor(x);return {advance:.12+.22*frac(i*.61803398875),reach:.06+.22*frac(i*.41421356237),aim:.60+.40*frac(i*.73205080757)}}
export function score(rows){if(!rows.length||rows.some(r=>!Number.isFinite(r.distance)||!Number.isFinite(r.grip)||!Number.isFinite(r.sole)))return Infinity;return rows.reduce((s,r)=>s+Math.max(0,r.distance-.12)*10+Math.max(0,r.grip-.025)*8+Math.max(0,r.sole-.018)*6+r.distance*.12+r.grip*.1,0)/rows.length}

export function swordContact(a,b,c,d){const sub=(x,y)=>x.map((v,i)=>v-y[i]),dot=(x,y)=>x.reduce((n,v,i)=>n+v*y[i],0),add=(x,y,t)=>x.map((v,i)=>v+y[i]*t);const u=sub(b,a),v=sub(d,c),w=sub(a,c),aa=dot(u,u),bb=dot(u,v),cc=dot(v,v),dd=dot(u,w),ee=dot(v,w),den=aa*cc-bb*bb;let s=den>1e-12?clamp((bb*ee-cc*dd)/den):0,t=cc>1e-12?(bb*s+ee)/cc:0;if(t<0){t=0;s=aa>1e-12?clamp(-dd/aa):0}else if(t>1){t=1;s=aa>1e-12?clamp((bb-dd)/aa):0}if(cc<1e-12){t=0;s=aa>1e-12?clamp(-dd/aa):0}const p=add(a,u,s),q=add(c,v,t);return {distance:Math.hypot(...sub(p,q)),point:p.map((x,i)=>(x+q[i])/2)}}
export const GUARD_BY_HEIGHT=Object.freeze({low:'low_guard',mid:'sword_guard',high:'high_guard'});
export function guardResult({guardHeight,attackHeight,distance,age,stamina}){if(guardHeight!==attackHeight||!Number.isFinite(distance)||distance>.055||stamina<12)return 'hit';return age<=.16?'perfect':'block'}

// Arena timings are independent of the studio's slow inspection clips.
export function comboDecision({active,strength,hit,phase,count,queued,limit=3}){if(!active||!queued||strength!=='weak'||count>=limit)return false;return hit?phase>=.58:phase>=.88}
export function impactProfile(kind){return kind==='down'?{distance:2.05,time:.55,stop:.085,stun:1.6}:kind==='strong'?{distance:1.35,time:.36,stop:.07,stun:.78}:kind==='guard'?{distance:.23,time:.18,stop:.035,stun:.24}:{distance:.82,time:.32,stop:.045,stun:.44}}
export function impactProgress(u){u=clamp(u);return 1-(1-u)*(1-u)}

// Quarter-circle depth maneuver around the opponent, preserving current spacing.
export function orbitDelta(side,previous,next){const ease=u=>{u=clamp(u);return u*u*(3-2*u)};return -Math.sign(side)*Math.PI/2*Math.max(0,ease(next)-ease(previous))}
export function arenaDamage(hp,raw){return Math.max(0,Math.round((hp-raw*.1)*10)/10)}
export function arenaCameraDistance(distance,aspect=1){return Math.min(16,Math.max(7.5,(5.7+distance*.85)/Math.min(1,Math.max(.5,aspect))))}

// Weak strike pressure is per enemy, not per player combo. A varied finisher can break guard.
export function weakPressure(previous,clock,level,technique=false){const p=previous||{count:0,at:-Infinity,level:null,guardUntil:0};if(technique)return {blocked:false,next:{count:0,at:clock,level:null,guardUntil:0}};if(clock<p.guardUntil)return {blocked:true,next:p};const count=clock-p.at>1.8?1:p.count+1,limit=level===p.level?2:3;if(count>limit)return {blocked:true,next:{count:0,at:clock,level,guardUntil:clock+.72}};return {blocked:false,next:{count,at:clock,level,guardUntil:0}}}
