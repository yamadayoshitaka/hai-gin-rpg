// Pure helpers shared by terrain seam repair and temporary map travel.
export const containsXZ=(r,x,z,pad=0)=>!!r&&x>=r[0]-pad&&x<=r[1]+pad&&z>=r[2]-pad&&z<=r[3]+pad;
export function groundSealRects(rect,excluded=[],step=2){
 const [x0,x1,z0,z1]=rect;if(!(x1>x0&&z1>z0))return [];
 const cuts=excluded.filter(r=>r[1]>x0&&r[0]<x1&&r[3]>z0&&r[2]<z1);
 // Exact edges avoid slivers at the foundation and stair openings.
 const axis=(lo,hi,edges)=>[...new Set([lo,hi,...Array.from({length:Math.ceil((hi-lo)/step)},(_,i)=>lo+i*step),...edges.filter(v=>v>lo&&v<hi)])].sort((a,b)=>a-b);
 const xs=axis(x0,x1,cuts.flatMap(r=>r.slice(0,2))),zs=axis(z0,z1,cuts.flatMap(r=>r.slice(2,4))),out=[];
 for(let j=0;j<zs.length-1;j++)for(let i=0;i<xs.length-1;i++){const x=(xs[i]+xs[i+1])/2,z=(zs[j]+zs[j+1])/2;if(!cuts.some(r=>containsXZ(r,x,z)))out.push([xs[i],xs[i+1],zs[j],zs[j+1]]);}
 return out;
}
export function travelOffsets(max=12){const out=[[0,0]];for(let r=1;r<=max;r+=1)for(let i=0;i<Math.max(8,Math.ceil(r*4));i++){const a=i*Math.PI*2/Math.max(8,Math.ceil(r*4));out.push([Math.cos(a)*r,Math.sin(a)*r]);}return out;}
export function safeTravelPosition(x,z,check,max=12){if(!Number.isFinite(x)||!Number.isFinite(z))return null;for(const [dx,dz] of travelOffsets(max)){const y=check(x+dx,z+dz);if(Number.isFinite(y))return {x:x+dx,y,z:z+dz};}return null;}
