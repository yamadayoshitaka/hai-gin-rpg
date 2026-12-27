// Stable runtime surface: all camera distances share one registered near-derived
// height profile. GLB LODs remain independent evidence, not terrain replacement.
export const RELIEF_STEPS=4;
export function canonicalRelief(profile){
 if(!Array.isArray(profile)||profile.length!==25||!profile.every(Number.isFinite))return null;
 // Seam heights belong to the shared world grid, never a per-asset offset.
 return profile.map((h,i)=>i<5||i>=20||i%5===0||i%5===4?0:h);
}
export function reliefVertex(h,profile,ix,iz){
 const u=ix/4,v=iz/4;
 return h[0]*(1-u)*(1-v)+h[1]*u*(1-v)+h[2]*(1-u)*v+h[3]*u*v+(profile?.[iz*5+ix]??0);
}
export function reliefHeight(h,profile,u,v){
 u=Math.max(0,Math.min(1,u));v=Math.max(0,Math.min(1,v));
 const ix=Math.min(3,Math.floor(u*4)),iz=Math.min(3,Math.floor(v*4)),U=u*4-ix,V=v*4-iz;
 const A=reliefVertex(h,profile,ix,iz),B=reliefVertex(h,profile,ix+1,iz),D=reliefVertex(h,profile,ix,iz+1),E=reliefVertex(h,profile,ix+1,iz+1);
 return U<=V?A*(1-V)+D*(V-U)+E*U:A*(1-U)+E*V+B*(U-V);
}
export function reliefGradient(profile,ix,iz,cellSize){
 // Identical shared normals on each perimeter; add sampled relief derivative only inside.
 if(!profile||ix===0||ix===4||iz===0||iz===4)return [0,0];
 const k=iz*5+ix,step=cellSize/4;
 return [(profile[k+1]-profile[k-1])/(2*step),(profile[k+5]-profile[k-5])/(2*step)];
}
