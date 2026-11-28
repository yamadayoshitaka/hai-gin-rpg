export const ATTACKS=Object.freeze(['slash_down','slash_diag','slash_horizontal','thrust','double_slash','rising_cut','step_slash','low_cut','jump_slash','riposte','reverse_cut']);
export const DEFAULTS=Object.freeze({advance:.1337879428500048,reach:.07387288851959965,aim:.9455814307919923});
const clamp=(x,a=0,b=1)=>Math.max(a,Math.min(b,x));
const ease=x=>{x=clamp(x);return x*x*(3-2*x)};
export function travel(u,kind,advance=DEFAULTS.advance){if(kind==='jump_slash')return advance*ease((u-.18)/.48)*(1-ease((u-.76)/.24));return advance*ease((u-.12)/.39)*(1-ease((u-.68)/.32))}
export function footReturn(u){return ease((u-.72)/.28)}
export function attackWindow(id,u){return id==='double_slash'?(u>.26&&u<.43||u>.58&&u<.78):id==='riposte'?u>.58&&u<.78:u>.40&&u<.68}
export function segmentDistance(a,b,p){const d=b.map((x,i)=>x-a[i]),v=p.map((x,i)=>x-a[i]),t=clamp(v.reduce((s,x,i)=>s+x*d[i],0)/Math.max(1e-12,d.reduce((s,x)=>s+x*x,0)));return Math.hypot(...v.map((x,i)=>x-t*d[i]))}
export function bladeCapsuleDistance(a,b,center,half=.26){let d=Infinity;for(let i=0;i<=12;i++)d=Math.min(d,segmentDistance(a,b,[center[0],center[1]+half*(i/6-1),center[2]]));return d}
export function candidate(i){const frac=x=>x-Math.floor(x);return {advance:.12+.22*frac(i*.61803398875),reach:.06+.22*frac(i*.41421356237),aim:.60+.40*frac(i*.73205080757)}}
export function score(rows){if(!rows.length||rows.some(r=>!Number.isFinite(r.distance)||!Number.isFinite(r.grip)||!Number.isFinite(r.sole)))return Infinity;return rows.reduce((s,r)=>s+Math.max(0,r.distance-.12)*10+Math.max(0,r.grip-.025)*8+Math.max(0,r.sole-.018)*6+r.distance*.12+r.grip*.1,0)/rows.length}
