// One stable height surface for all camera distances. Dense profiles are
// derived from an unchanged near GLB in glTF X,Z coordinates and hash-bound.
export const RELIEF_STEPS=4;
export function reliefSteps(profile){return profile?.length===1089?32:profile?.length===289?16:4;}
export function canonicalRelief(profile){
 if(!Array.isArray(profile)||![25,289,1089].includes(profile.length)||!profile.every(Number.isFinite))return null;
 const s=reliefSteps(profile),w=s+1;
 return profile.map((h,i)=>i<w||i>=s*w||i%w===0||i%w===s?0:h);
}
export function registeredRuntimeRelief(asset){
 const p=asset?.runtimeRelief;
 if([16,32].includes(p?.steps)&&p.sourceSha256===asset?.candidateRevision&&/^[a-f0-9]{64}$/.test(p.sourceSha256)&&p.heightSamples?.length===(p.steps+1)**2&&p.uvRepeatPer4m===2){
  const heights=canonicalRelief(p.heightSamples);if(heights)return {heights,uvRepeat:2};
 }
 return {heights:canonicalRelief(asset?.surfaceRelief),uvRepeat:1};
}
export function reliefVertex(h,profile,ix,iz){
 const s=reliefSteps(profile),u=ix/s,v=iz/s;
 return h[0]*(1-u)*(1-v)+h[1]*u*(1-v)+h[2]*(1-u)*v+h[3]*u*v+(profile?.[iz*(s+1)+ix]??0);
}
export function reliefHeight(h,profile,u,v){
 u=Math.max(0,Math.min(1,u));v=Math.max(0,Math.min(1,v));
 const s=reliefSteps(profile),ix=Math.min(s-1,Math.floor(u*s)),iz=Math.min(s-1,Math.floor(v*s)),U=u*s-ix,V=v*s-iz;
 const A=reliefVertex(h,profile,ix,iz),B=reliefVertex(h,profile,ix+1,iz),D=reliefVertex(h,profile,ix,iz+1),E=reliefVertex(h,profile,ix+1,iz+1);
 return U<=V?A*(1-V)+D*(V-U)+E*U:A*(1-U)+E*V+B*(U-V);
}
export function reliefGradient(profile,ix,iz,cellSize){
 const s=reliefSteps(profile),w=s+1;
 if(!profile||ix===0||ix===s||iz===0||iz===s)return [0,0];
 const k=iz*w+ix,step=cellSize/s;
 return [(profile[k+1]-profile[k-1])/(2*step),(profile[k+w]-profile[k-w])/(2*step)];
}
