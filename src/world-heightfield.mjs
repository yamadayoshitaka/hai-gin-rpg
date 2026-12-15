// Shared-vertex heightfield per chunk; world-coordinate sampling keeps boundaries identical.
export const CHUNK=128;
export function coastDistance(layout,x,z){return Math.min(...layout.continents.map(a=>Math.hypot((x-a.centerKm[0]*1000)/(a.radiusKm[0]*1000),(z-a.centerKm[1]*1000)/(a.radiusKm[1]*1000))))+.045*Math.sin(x/90)*Math.cos(z/110);}
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
export function elevation(layout,x,z,craters=[]){
 const d=coastDistance(layout,x,z);
 const coast=clamp((1-d)*7,0,1);
 const castle=clamp((Math.hypot(x,z+25)-60)/90,0,1);
 const ridge=Math.pow(.5+.5*Math.sin(x/175+Math.sin(z/260)),3)*Math.pow(.5+.5*Math.cos(z/210),2);
 let h=d>=1?-Math.min(25,(d-1)*25):coast*(2+castle*(8+ridge*58+3*Math.sin(x/37)*Math.cos(z/51)));
 for(const c of craters){const t=Math.hypot(x-c.x,z-c.z)/c.radius;if(t<1)h-=c.depth*(1-t*t)**2;}
 return h;
}
export function buildChunk(layout,cx,cz,craters=[],steps=32){
 const n=steps+1,positions=new Float32Array(n*n*3),normals=new Float32Array(n*n*3),uv=new Float32Array(n*n*2),colors=new Float32Array(n*n*3),indices=new Uint32Array(steps*steps*6);
 for(let j=0;j<n;j++)for(let i=0;i<n;i++){const x=cx*CHUNK+i*CHUNK/steps,z=cz*CHUNK+j*CHUNK/steps,k=j*n+i,h=elevation(layout,x,z,craters),d=coastDistance(layout,x,z);
 const dx=(elevation(layout,x+.5,z,craters)-elevation(layout,x-.5,z,craters)),dz=(elevation(layout,x,z+.5,craters)-elevation(layout,x,z-.5,craters)),len=Math.hypot(dx,1,dz);
 positions.set([x,h,z],k*3);normals.set([-dx/len,1/len,-dz/len],k*3);uv.set([x/4,z/4],k*2);
 const rock=clamp((Math.hypot(dx,dz)-.35)/.8+h/90,0,1),sand=clamp((d-.91)/.09,0,1),road=Math.abs(x)<8&&Math.abs(z)<700?1:0;
 const g=[.20,.37,.13],s=[.59,.48,.29],a=[.33,.32,.30],p=[.40,.31,.21];const mix=(x,y,t)=>x+(y-x)*t;
 colors.set(g.map((v,q)=>mix(mix(mix(v,a[q],rock),s[q],sand),p[q],road)),k*3);
 }
 let k=0;for(let j=0;j<steps;j++)for(let i=0;i<steps;i++){const a=j*n+i;indices.set([a,a+n,a+1,a+1,a+n,a+n+1],k);k+=6;}
 return {positions,normals,uv,colors,indices};
}
export function affectedChunks(x,z,r){const out=[];for(let i=Math.floor((x-r)/CHUNK);i<=Math.floor((x+r)/CHUNK);i++)for(let j=Math.floor((z-r)/CHUNK);j<=Math.floor((z+r)/CHUNK);j++)out.push(i+','+j);return out;}
