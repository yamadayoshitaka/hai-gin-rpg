// Shared-vertex heightfield per chunk; world-coordinate sampling keeps boundaries identical.
export const CHUNK=128;
export function coastDistance(layout,x,z){return Math.min(...layout.continents.map(a=>Math.hypot((x-a.centerKm[0]*1000)/(a.radiusKm[0]*1000),(z-a.centerKm[1]*1000)/(a.radiusKm[1]*1000))))+.045*Math.sin(x/90)*Math.cos(z/110);}
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
// Central-continent river: downstream gradient and a short cascade.
export function riverProfile(layout,x,z){
 const main=layout.continents.find(a=>a.id==='eryndor')??layout.continents[0];if(!main)return null;
 const ox=main.centerKm[0]*1000,oz=main.centerKm[1]*1000,rx=main.radiusKm[0]*1000,rz=main.radiusKm[1]*1000;
 const q=(z-oz)/rz;if(q<-.70||q>1.05)return null;
 const center=ox+rx*(.20+.055*Math.sin(q*8)+.025*Math.sin(q*19)),distance=Math.abs(x-center),width=8+4*(q+.70)/1.75;
 const cascade=clamp((-.26-q)/.018,0,1),level=Math.max(0,12*(1-q)/1.7+5*cascade);
 const taper=clamp((q+.70)/.06,0,1);if(taper<=0||distance>width+36)return null;
 return {center,distance,width,level,taper,flow:1+3*(q>-.278&&q<-.26?1:0)};
}
export function elevation(layout,x,z,craters=[]){
 const d=coastDistance(layout,x,z);
 const coast=clamp((1-d)*7,0,1);
 const castle=clamp((Math.hypot(x,z+25)-60)/90,0,1);
 const ridge=Math.pow(.5+.5*Math.sin(x/175+Math.sin(z/260)),3)*Math.pow(.5+.5*Math.cos(z/210),2);
 let h=d>=1?-Math.min(25,(d-1)*25):coast*(2+castle*(8+ridge*58+3*Math.sin(x/37)*Math.cos(z/51)));
 const river=riverProfile(layout,x,z);if(d<1&&river){const t=clamp((river.distance-river.width)/(36),0,1),blend=(1-t*t*(3-2*t))*river.taper;const bed=river.level-1.6+2.2*clamp((river.distance-river.width*.65)/(river.width*.35),0,1);h+=(bed-h)*blend;}
 for(const c of craters){const t=Math.hypot(x-c.x,z-c.z)/c.radius;if(t<1)h-=c.depth*(1-t*t)**2;}
 return h;
}
export function waterSample(layout,x,z){const h=elevation(layout,x,z),d=coastDistance(layout,x,z);if(d>=1)return {height:0,depth:Math.max(0,-h),flow:0};const r=riverProfile(layout,x,z);if(r&&r.distance<r.width&&r.taper>.5&&r.level>h)return {height:r.level,depth:r.level-h,flow:r.flow};return {height:r?.level??0,depth:-1,flow:0};}
export function chunkCraters(craters,cx,cz,padding=1){const x=cx*CHUNK,z=cz*CHUNK;return craters.filter(c=>c.x+c.radius+padding>=x&&c.x-c.radius-padding<=x+CHUNK&&c.z+c.radius+padding>=z&&c.z-c.radius-padding<=z+CHUNK);}
export function meshHeight(data,x,z){const {positions,steps,cx,cz}=data,n=steps+1,step=CHUNK/steps;const u=Math.max(0,Math.min(steps,(x-cx*CHUNK)/step)),v=Math.max(0,Math.min(steps,(z-cz*CHUNK)/step)),i=Math.min(steps-1,Math.floor(u)),j=Math.min(steps-1,Math.floor(v)),a=u-i,b=v-j,k=j*n+i;const h=q=>positions[q*3+1];return a+b<=1?h(k)+(h(k+1)-h(k))*a+(h(k+n)-h(k))*b:h(k+n+1)+(h(k+n)-h(k+n+1))*(1-a)+(h(k+1)-h(k+n+1))*(1-b);}
export function buildChunk(layout,cx,cz,craters=[],steps=32){
 craters=chunkCraters(craters,cx,cz);
 const n=steps+1,positions=new Float32Array(n*n*3),normals=new Float32Array(n*n*3),uv=new Float32Array(n*n*2),colors=new Float32Array(n*n*3),indices=new Uint32Array(steps*steps*6);
 for(let j=0;j<n;j++)for(let i=0;i<n;i++){const x=cx*CHUNK+i*CHUNK/steps,z=cz*CHUNK+j*CHUNK/steps,k=j*n+i,h=elevation(layout,x,z,craters),d=coastDistance(layout,x,z);
 const dx=(elevation(layout,x+.5,z,craters)-elevation(layout,x-.5,z,craters)),dz=(elevation(layout,x,z+.5,craters)-elevation(layout,x,z-.5,craters)),len=Math.hypot(dx,1,dz);
 let renderHeight=h;if(steps>32&&(i===0||j===0||i===steps||j===steps)){const along=i===0||i===steps?z:x,q=Math.floor(along/4)*4,t=(along-q)/4;const a=i===0||i===steps?elevation(layout,x,q,craters):elevation(layout,q,z,craters),b=i===0||i===steps?elevation(layout,x,q+4,craters):elevation(layout,q+4,z,craters);renderHeight=a+(b-a)*t;}positions.set([x,renderHeight,z],k*3);normals.set([-dx/len,1/len,-dz/len],k*3);uv.set([x/4,z/4],k*2);
 const river=riverProfile(layout,x,z),bank=river?clamp(1-Math.abs(river.distance-river.width)/7,0,1):0;
 const rock=clamp((Math.hypot(dx,dz)-.35)/.8+h/90,0,1),sand=clamp((d-.91)/.09,0,1),road=Math.abs(x)<8&&Math.abs(z)<700?1:0;
 const g=[.20,.37,.13],s=[.59,.48,.29],a=[.33,.32,.30],p=[.40,.31,.21];const mix=(x,y,t)=>x+(y-x)*t;
 const damage=Math.max(0,elevation(layout,x,z)-h),scar=clamp(damage/.5,0,1);colors.set(g.map((v,q)=>mix(mix(mix(mix(v,a[q],rock),s[q],Math.max(sand,bank*.8)),p[q],road),[.22,.145,.09][q],scar)),k*3);
 }
 let k=0;for(let j=0;j<steps;j++)for(let i=0;i<steps;i++){const a=j*n+i;indices.set([a,a+n,a+1,a+1,a+n,a+n+1],k);k+=6;}
 return {positions,normals,uv,colors,indices,steps,cx,cz};
}
export function affectedChunks(x,z,r){const out=[];for(let i=Math.floor((x-r)/CHUNK);i<=Math.floor((x+r)/CHUNK);i++)for(let j=Math.floor((z-r)/CHUNK);j<=Math.floor((z+r)/CHUNK);j++)out.push(i+','+j);return out;}
